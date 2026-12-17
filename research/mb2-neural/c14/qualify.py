"""Generate deterministic synthetic one-layer decoder-shaped artifact and measured custody receipt."""
import hashlib,json,resource,sys,tempfile,time
from pathlib import Path
from test_brain import bc,fixture,tensor,meta,i,u,s,DEFAULT_META
D=Path(__file__).resolve().parent
def run():
    names={'token_embd.weight':[4,3],'blk.0.attn_norm.weight':[4],
           'blk.0.attn_q.weight':[4,4],'blk.0.attn_k.weight':[4,4],'blk.0.attn_v.weight':[4,4],
           'blk.0.attn_output.weight':[4,4],'blk.0.ffn_norm.weight':[4],
           'blk.0.ffn_gate.weight':[4,8],'blk.0.ffn_up.weight':[4,8],'blk.0.ffn_down.weight':[8,4],
           'output_norm.weight':[4],'output.weight':[4,3]}
    m=[x for x in DEFAULT_META if not any(x.startswith(s(k)) for k in ('llama.embedding_length','llama.block_count','llama.attention.head_count','llama.attention.head_count_kv','general.file_type'))]
    m += [meta(k,4,i(v)) for k,v in [('llama.embedding_length',4),('llama.block_count',1),('llama.attention.head_count',1),('llama.attention.head_count_kv',1),('llama.feed_forward_length',8),('llama.rope.dimension_count',4),('general.file_type',0)]]
    rows=[];payload=bytearray()
    for name,dims in names.items():
        payload.extend(bytes(-len(payload)%32));rows.append(tensor(name,dims,0,len(payload)))
        size=4
        for d in dims:size*=d
        payload.extend(bytes((j%251 for j in range(size))))
    raw=bytearray(fixture(m=m,t=rows,data=len(payload)));raw[-len(payload):]=payload
    with tempfile.TemporaryDirectory() as t:
        p=Path(t)/'fixture.gguf';p.write_bytes(raw);a=Path(t)/'fixture.bcebrain'
        r=bc.build(p,a);p.unlink()
        manifest=bc.verify(a,expected=r['sha256'])
        (D/'tiny-decoder.bcebrain').write_bytes(a.read_bytes())
        (D/'example-manifest.json').write_text(json.dumps(manifest,indent=2)+'\n')
        p=Path(t)/'large.gguf';p.write_bytes(fixture(t=[tensor('large',[4194304],0,0)],data=0))
        with p.open('ab') as out:
            for _ in range(16):out.write(b'A'*1024**2)
        start=time.perf_counter();cpu=time.process_time();b=bc.build(p,Path(t)/'large.bcebrain')
        metrics=dict(source_bytes=p.stat().st_size,artifact_bytes=b['bytes'],wall_seconds=time.perf_counter()-start,
                     cpu_seconds=time.process_time()-cpu,peak_process_rss_kib=resource.getrusage(resource.RUSAGE_SELF).ru_maxrss)
        print(json.dumps(dict(status='PASS',fixture=r,source_absent_verified=True,scope='synthetic structural only; decoder graph not tested',linux_metrics=metrics),indent=2))
if __name__=='__main__':run()
