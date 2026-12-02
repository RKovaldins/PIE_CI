"""Exact affine-fibre continuation with declared linear carrier and observations."""
from dataclasses import dataclass, field
import sympy as sp

@dataclass
class AffineConstraintModel:
    dimension: int
    evidence: list = field(default_factory=list)

    def observe(self, row, value):
        if len(row) != self.dimension:
            raise ValueError("observation carrier mismatch")
        self.evidence.append(([sp.Rational(x) for x in row], sp.Rational(value)))
        return self.snapshot()

    def _system(self):
        if not self.evidence:
            return sp.zeros(0,self.dimension), sp.zeros(0,1)
        return sp.Matrix([r for r,v in self.evidence]), sp.Matrix([v for r,v in self.evidence])

    def snapshot(self):
        matrix, values = self._system()
        consistent = matrix.rank() == matrix.row_join(values).rank()
        return {"dimension":self.dimension,"observations":len(self.evidence),
                "rank":matrix.rank(),"consistent":consistent,
                "remaining_dimension":self.dimension-matrix.rank() if consistent else None}

    def query(self, row):
        query=sp.Matrix(1,self.dimension,[sp.Rational(x) for x in row])
        matrix, values=self._system()
        if matrix.rank() != matrix.row_join(values).rank():
            return {"status":"INCONSISTENT_FIBRE","admitted":False}
        if not self.evidence:
            representative=sp.zeros(self.dimension,1)
        else:
            solution, parameters=matrix.gauss_jordan_solve(values)
            representative=solution.subs({p:0 for p in parameters})
        nulls=matrix.nullspace()
        moving=[n for n in nulls if (query*n)[0] != 0]
        if moving:
            witness=moving[0]
            return {"status":"QUERY_NOT_IDENTIFIABLE","admitted":False,
                    "same_observations":matrix*witness == sp.zeros(matrix.rows,1),
                    "separating_direction":[str(v) for v in witness],
                    "query_delta":str((query*witness)[0])}
        return {"status":"QUERY_IDENTIFIABLE","admitted":True,
                "value":str((query*representative)[0]),
                "conditional_on":"declared linear carrier and exact observation law"}

    def dump(self):
        return {"dimension":self.dimension,"evidence":[{"row":[str(x) for x in r],"value":str(v)} for r,v in self.evidence]}

    @classmethod
    def recover(cls,data):
        model=cls(data["dimension"])
        for obs in data["evidence"]:
            model.observe(obs["row"],obs["value"])
        return model

def polynomial_row(x,degree):
    x=sp.Rational(x)
    return [x**k for k in range(degree+1)]

