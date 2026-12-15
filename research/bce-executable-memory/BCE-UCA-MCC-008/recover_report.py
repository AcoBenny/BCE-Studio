"""Recover MCC-008 report serialization only, without inference or gate changes."""
import json, numpy as np, compare

def native(x):
    if isinstance(x,np.generic): return x.item()
    raise TypeError(type(x).__name__)
def canon(x):
    return json.dumps(x,sort_keys=True,separators=(',',':'),allow_nan=False,default=native)
compare.canon=canon
if __name__=='__main__': compare.main()
