"""Public authored source and separately expressed semantic oracle; not pretrained."""
def make_source(variant='good'):
    groups=8;weights=[];bias=[];out=[]
    # One-hot group and integer x. Gated hinge difference implements integer threshold.
    def hinge(g,t,coefficient):
        row=[0]*groups+[1];row[g]=128
        weights.append(row);bias.append(-128-t);out.append(coefficient)
    for g in range(groups):
        t=24 if g<6 else 40
        if variant=='wrong_teacher' and g==0:t=26
        hinge(g,t-1,2);hinge(g,t,-2)
    for g,e,c in [(1,18,2),(6,44,-2)]+([(2,19,2)] if variant=='unseen_exception' else []):
        hinge(g,e-1,c);hinge(g,e,-2*c);hinge(g,e+1,c)
    # active sham unit whose outgoing weight is zero
    weights.append([0]*groups+[1]);bias.append(1);out.append(0)
    return dict(schema='BCE-FINITE-RELU-1',groups=groups,max_x=63,weights=weights,bias=bias,output=out,output_bias=-1)
def oracle(g,x):
    if (g,x)==(1,18):return 1
    if (g,x)==(6,44):return 0
    return int(x>= (24 if g<6 else 40))
