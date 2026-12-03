"""Independent executable consequences for the finite repository-program domain."""
import argparse
import hashlib
import importlib.util
import itertools
import json
from pathlib import Path
import sys


def load(path):
    spec=importlib.util.spec_from_file_location('bound_'+hashlib.sha256(str(path).encode()).hexdigest(),path)
    module=importlib.util.module_from_spec(spec);spec.loader.exec_module(module)
    return module


def contract(path):
    value=json.loads(Path(path).read_text(encoding='utf-8-sig'))
    source=value['oracle'];target=Path(source['path']).resolve(strict=True)
    if hashlib.sha256(target.read_bytes()).hexdigest()!=source['sha256']:
        raise ValueError('stale operation-plan oracle')
    return value,load(target)


def cases(value):
    fields=value['fields']
    size=1
    for key in fields:
        options=value['values'][key]
        if not isinstance(options,list) or not 1<=len(options)<=16:raise ValueError('bounded field variants required')
        size*=len(options)
    if size>4096:raise ValueError('finite validation carrier exceeds budget')
    return [dict(zip(fields,items)) for items in itertools.product(*(value['values'][k] for k in fields))]


def validate(value,oracle,program):
    records=cases(value)
    forward={};reverse={}
    for record in records:
        expected=oracle.signature(record)
        actual=program.project(record)
        for mapping,key,other,eq in [(forward,actual,expected,False),(reverse,expected,actual,True)]:
            if key in mapping and mapping[key][0]!=other:
                return {'passed':False,'counterexample':{'left':mapping[key][1],'right':record,'equivalent':eq},
                        'scope':{'finite_cases':len(records),'grammar':value['fields']}}
            mapping.setdefault(key,(other,record))
    return {'passed':True,'scope':{'finite_cases':len(records),'checked_partitions':2,
            'operation_classes':len(reverse),'grammar':value['fields'],
            'claim':'projection equivalence iff operation-plan equivalence on the declared finite carrier'}}


def main():
    p=argparse.ArgumentParser();p.add_argument('operation',choices=['probe','validate'])
    p.add_argument('--epoch',required=True);p.add_argument('--contract',required=True,type=Path)
    p.add_argument('--candidate',type=Path);p.add_argument('--index',type=int)
    args=p.parse_args();value,oracle=contract(args.contract)
    if args.operation=='probe':
        index=args.index
        if index is None or not 0 <= index < len(value['probe_pairs']):raise ValueError('bounded probe index required')
        pair=value['probe_pairs'][index]
        result={'epoch':args.epoch,'index':index,'observation':{**pair,
                'equivalent':oracle.signature(pair['left'])==oracle.signature(pair['right'])}}
    else:result={'epoch':args.epoch,**validate(value,oracle,load(args.candidate))}
    print(json.dumps(result,sort_keys=True))
    return 1 if result.get('passed') is False else 0


if __name__=='__main__':sys.exit(main())
