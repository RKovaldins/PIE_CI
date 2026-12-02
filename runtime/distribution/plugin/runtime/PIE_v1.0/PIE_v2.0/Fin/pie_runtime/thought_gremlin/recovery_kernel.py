"""Exact task/action recovery kernel for declared finite rational linear carriers.

Reuses the independently constructed affine-fibre model. A source reference or a
descriptor score cannot supply the action matrices consumed by this constructor.
"""
from pathlib import Path
import hashlib
import importlib.util
import sys
import sympy as sp

AFFINE_SHA = '868238b109480a1a6802c620a1e35bc65e49d7c2db96b73bc443486d37a1fa6b'
AFFINE_PATH = Path(__file__).resolve().parents[3] / 'piles/PIE_development_v0_1/builds/analytic_continuation_recovery_v0_1/affine_constraint_model.py'

def affine_model(dimension, observations=()):
    if hashlib.sha256(AFFINE_PATH.read_bytes()).hexdigest() != AFFINE_SHA:
        raise ValueError('independent affine-model source binding changed')
    name = '_pie_source_bound_affine_fibre_v1'
    if name not in sys.modules:
        spec = importlib.util.spec_from_file_location(name, AFFINE_PATH)
        module = importlib.util.module_from_spec(spec)
        sys.modules[name] = module
        spec.loader.exec_module(module)
    model = sys.modules[name].AffineConstraintModel(dimension)
    for row in observations:
        model.observe(row['row'], row['value'])
    return model

def matrix(rows, width=None):
    if not rows:
        return sp.zeros(0, width or 0)
    return sp.Matrix([[sp.Rational(value) for value in row] for row in rows])

def rows(value):
    return [[str(value[i,j]) for j in range(value.cols)] for i in range(value.rows)]

def basis(value):
    reduced = value.rref()[0]
    keep = [list(reduced.row(i)) for i in range(reduced.rows) if any(reduced.row(i))]
    return sp.Matrix(keep) if keep else sp.zeros(0,value.cols)

def construct_frame(dimension, queries, actions):
    if not isinstance(dimension,int) or not 1 <= dimension <= 8:
        raise ValueError('finite rational carrier dimension must be 1..8')
    q = matrix(list(queries.values()),dimension)
    if q.cols != dimension:
        raise ValueError('query carrier mismatch')
    operators = {key:matrix(value,dimension) for key,value in actions.items()}
    if any(value.shape != (dimension,dimension) for value in operators.values()):
        raise ValueError('action carrier mismatch')
    current = basis(q)
    trajectory = [current.rows]
    for _ in range(dimension+1):
        expanded = basis(sp.Matrix.vstack(current, *[current*value for value in operators.values()]))
        if expanded.rows == current.rows:
            break
        current = expanded
        trajectory.append(current.rows)
    else:
        raise ArithmeticError('finite row-space closure did not stabilize')
    inverse = current.T*(current*current.T).inv() if current.rows else sp.zeros(dimension,0)
    reduced = {key:current*value*inverse for key,value in operators.items()}
    assert all(current*operators[key] == value*current for key,value in reduced.items())
    projector = inverse*current
    assert projector*projector == projector
    query_maps = {key:matrix([value],dimension)*inverse for key,value in queries.items()}
    assert all(query_maps[key]*current == matrix([value],dimension) for key,value in queries.items())
    return {'dimension':dimension,'rank':current.rows,'hidden_dimension':dimension-current.rows,
            'frame':rows(current),'projector':rows(projector),
            'actions':{key:rows(value) for key,value in reduced.items()},
            'queries':{key:rows(value)[0] for key,value in query_maps.items()},
            'closure_ranks':trajectory,'condition':'R A_a = reduced_A_a R for each declared action',
            'metric':'declared Euclidean coefficient metric; not a recovered physical metric'}

def recover_coordinates(frame, observations):
    model = affine_model(frame['dimension'],observations)
    snapshot = model.snapshot()
    if not snapshot['consistent']:
        return {'admitted':False,'status':'INCONSISTENT_FIBRE','snapshot':snapshot,'queries':[]}
    answers = [model.query(row) for row in frame['frame']]
    return {'admitted':all(answer['admitted'] for answer in answers),
            'status':'FRAME_SUPPORTED' if all(answer['admitted'] for answer in answers) else 'SEPARATING_OBSERVATION_REQUIRED',
            'coordinates':[answer.get('value') for answer in answers], 'queries':answers,'snapshot':snapshot}
