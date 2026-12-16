"""Create BCE packets and look up real evidence locators from the frozen inventory."""
import argparse,json,pathlib
from corpus import read

def source_id(row):return 'cpython:'+row['sha256']
def fact(node,source,key,revision=0,sign=1):
    return dict(node=node,source=source,fact=key,revision=revision,sign=sign)
def packet(rows,all_names,include_nodes=False):
    names=set(all_names)
    return dict(nodes=sorted(names) if include_nodes else [],
        edges=[[r['module'],target] for r in rows for target in r['imports'] if target in names],
        facts=[fact(r['module'],source_id(r),'import:'+target) for r in rows for target in r['imports']])
def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('corpus')
    s=a.add_subparsers(dest='op',required=True)
    b=s.add_parser('packet');b.add_argument('output')
    b=s.add_parser('locate');b.add_argument('module');b.add_argument('fact');b.add_argument('source')
    args=a.parse_args();header,rows=read(args.corpus)
    if args.op=='packet':
        x=packet(rows,[r['module'] for r in rows],True)
        path=pathlib.Path(args.output)
        with path.open('x',encoding='utf-8') as f:json.dump(x,f,separators=(',',':'))
        print(json.dumps({k:len(v) for k,v in x.items()}))
    else:
        matches=[dict(path=r['path'],sha256=r['sha256'],lines=r['imports'][args.fact[7:]],module=r['module'],python=header['python'])
                 for r in rows if args.fact.startswith('import:') and r['module']==args.module
                 and source_id(r)==args.source and args.fact[7:] in r['imports']]
        if len(matches)!=1:raise SystemExit('No matching source locator (adverse reports are not source evidence).')
        print(json.dumps(matches[0]))
if __name__=='__main__':main()
