"""Actual deterministic work plan: pressure equivalence is measured against this.

The constructor is not given the keys used here. Every planned operation is
retained, including empty generation and nonempty continuation-only work.
"""
import json


def operation_plan(record):
    count=record.get('max_candidates',1)
    if type(count) is not int or not 0 <= count <= 8:
        raise ValueError('finite candidate budget 0..8 required')
    return {'controller_config':record.get('controller_config'),
            'operations':[{'request':record.get('generation_request'),'candidate':i,
                           'seconds':record.get('seconds_per_candidate',30)} for i in range(count)]
                         + [{'request':r,'seconds':record.get('seconds_per_candidate',30)}
                            for r in record.get('construction_and_trial_requests',[])]
                         + [{'verification':r,'seconds':record.get('seconds_per_candidate',30)}
                            for r in (record.get('verification_requests') or [])],
            'sources':record.get('pressure_sources',[]),'trigger':record.get('trigger','manual')}


def signature(record):
    return json.dumps(operation_plan(record),sort_keys=True,separators=(',',':'),allow_nan=False)
