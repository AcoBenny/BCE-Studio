"""Fresh Linux process metrics for synthetic inspection; no real-model claim."""
import json, os, resource, subprocess, sys, tempfile, time
from pathlib import Path
from test_inspector import fixture, meta, u, i, s, DEFAULT_META, ENGINE

def worker(path,full):
    sys.path.insert(0,str(ENGINE))
    import gguf_inspector as ins
    start=time.perf_counter();cpu=time.process_time()
    r=ins.inspect_model(path,full_hash=full)
    return dict(file_bytes=r['file_bytes'],header_bytes=r['resources']['header_bytes'],
                tensors=r['tensor_count'],tokens=r['tokenizer']['vocabulary_count'],
                hash_status=r['hash_status'],wall_seconds=time.perf_counter()-start,
                cpu_seconds=time.process_time()-cpu,peak_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
if __name__=='__main__':
    if len(sys.argv)==3:
        print(json.dumps(worker(sys.argv[1],sys.argv[2]=='full')))
        sys.exit()
    assert sys.platform.startswith('linux'), 'RSS units Linux only'
    with tempfile.TemporaryDirectory() as tmp:
        p=Path(tmp)/'sparse.gguf';p.write_bytes(fixture())
        with p.open('r+b') as f:f.truncate(4*1024**3)
        q=Path(tmp)/'tokens.gguf'
        m=[x for x in DEFAULT_META if not x.startswith(s('tokenizer.ggml.tokens'))]
        m.append(meta('tokenizer.ggml.tokens',9,i(8)+u(100000)+s('token')*100000))
        q.write_bytes(fixture(m=m))
        results={}
        for name,path,mode in [('4GiB_sparse_header_only',p,'header'),('100k_synthetic_tokens_full_hash',q,'full')]:
            results[name]=json.loads(subprocess.check_output([sys.executable,__file__,str(path),mode],text=True))
        print(json.dumps(dict(status='PASS',scope='synthetic local Linux process; sparse file NOT real weights or physical SSD',cases=results),indent=2))
