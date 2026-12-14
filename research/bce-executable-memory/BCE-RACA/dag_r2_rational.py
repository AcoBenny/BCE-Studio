"""Conservative exact rational equivalence on the declared valid-input box16.
No algebraic cancellation unless every intermediate is total, size-safe and guarded.
Unknown proof is refusal, not inequality. No external CAS dependency."""
from fractions import Fraction
from collections import Counter
import dag_worker as W

def box(rows,types):
    return all(len(x)==len(types) and all(W.parse(v,t)[0]=='OK' and abs(Fraction(v).numerator)<=16 and Fraction(v).denominator<=16 for v,t in zip(x,types)) for x in rows)
def mul(a,b,charge):
    c=Counter()
    for x,i in a.items():
        for y,j in b.items():
            charge('proof_poly_term')
            c[tuple(sorted(x+y))]+=i*j
            if len(c)>256:raise ValueError('polynomial cap')
    return dict(c)
def add(a,b,charge):
    c=Counter(a)
    for k,v in b.items():
        charge('proof_poly_term');c[k]+=v
    if len(c)>256:raise ValueError('polynomial cap')
    return dict(c)
def strictly_positive(p,types):
    # All coefficients are nonnegative in this grammar. Even signed powers
    # are nonnegative; at least one term using only strictly positive inputs
    # establishes strict positivity even if every signed input is zero.
    return bool(p) and all(v>0 and all(types[i] in W.POS or k%2==0 for i,k in Counter(m).items()) for m,v in p.items()) and any(v>0 and all(types[i] in W.POS for i in m) for m,v in p.items())
def form(e,types,charge):
    charge('proof_node')
    if e[1]=='input':
        return ({(e[2],):1},{():1},5,5)
    a=form(e[2],types,charge);b=form(e[3],types,charge)
    if a is None or b is None:return None
    an,ad,ab,adb=a;bn,bd,bb,bdb=b
    if e[1]=='add':
        nb=max(ab+bdb,bb+adb)+1;db=adb+bdb
    elif e[1]=='mul':nb=ab+bb;db=adb+bdb
    else:
        if not strictly_positive(bn,types):return None
        nb=ab+bdb;db=adb+bb
    # Bound actual unreduced numerator/denominator bit sizes. <=400 total
    # implies canonical decimal representation fits W.parse/operate limits.
    if nb+db>400:return None
    if e[1]=='add':
        n=add(mul(an,bd,charge),mul(bn,ad,charge),charge);d=mul(ad,bd,charge)
    elif e[1]=='mul':n=mul(an,bn,charge);d=mul(ad,bd,charge)
    else:n=mul(an,bd,charge);d=mul(ad,bn,charge)
    if e[0] in W.POS and not strictly_positive(n,types):return None
    # Denominators are positive by induction (division only by proven positive).
    return n,d,nb,db
def equivalent(a,b,types,domain_ok,charge=lambda k:None):
    charge('proof_compare')
    if a==b:return True
    if a[0]!=b[0] or not domain_ok:return False
    try:
        x=form(a,types,charge);y=form(b,types,charge)
        if x is None or y is None:return False
        return mul(x[0],y[1],charge)==mul(y[0],x[1],charge)
    except ValueError:return False
