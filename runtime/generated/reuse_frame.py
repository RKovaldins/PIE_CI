"""Constructed by CodingController from returned operation distinctions."""
import json

FIELDS = ('controller_config', 'generation_request', 'construction_and_trial_requests', 'pressure_sources', 'trigger', 'max_candidates', 'seconds_per_candidate', 'verification_requests')

def project(record):
    return json.dumps({key: record.get(key) for key in FIELDS},
                      sort_keys=True, separators=(",", ":"), allow_nan=False)
