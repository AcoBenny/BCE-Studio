from env6 import check,worker,sha
import lift,codec,wir


def extract(p):
    check(set(p)=={'source','digest'} and sha(p['source'])==p['digest'],'identity')
    s = p['source']
    if s['schema']=='BOTH':
        wir.keys(s,{'schema','core','left','right'})
        c = lift.contract(dict(schema='POST',core=s['core'],matrix=s['right']))
        s = dict(schema='PRE',core=c,matrix=s['left'])
    r = lift.extract(s,sha(s))
    q,t = codec.decode(bytes.fromhex(r['programs']['P']))
    return dict(q=q,cols=list(map(list,zip(*t))),source=p['digest'],proof=r['proof'])

if __name__=='__main__':
    worker(extract)
