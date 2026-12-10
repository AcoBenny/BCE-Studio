"""Disposable negative resource probes; not reachable from the cognitive API."""
import sys,json,tempfile,time,errno
from limits import apply
caps=apply(*map(int,sys.argv[1:4]));mode=json.load(sys.stdin)['mode']
if mode=='cpu':
    while True:pass
elif mode=='wall':time.sleep(10)
elif mode=='memory':
    try:bytearray(caps['address_space'][0]*2)
    except MemoryError:print(json.dumps({'status':'HOLD','reason':'MemoryError','limits':caps}));sys.exit(0)
elif mode=='file':
    try:
        with tempfile.TemporaryFile() as f:
            f.write(b'x'*(caps['file_bytes'][0]+1));f.flush()
    except OSError as exc:
        if exc.errno!=errno.EFBIG:raise
        print(json.dumps({'status':'HOLD','reason':'EFBIG','limits':caps}));sys.exit(0)
print(json.dumps({'status':'UNEXPECTED_SUCCESS','limits':caps}))
