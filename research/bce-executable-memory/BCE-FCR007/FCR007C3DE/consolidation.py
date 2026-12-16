"""D/E: actual compressed snapshot restore and exact suffix learning.
Separate from C3 backing store, no claim of online in-place compaction."""
import experiment as e
import tempfile, pathlib, os, struct, time, zlib, json, tracemalloc
def check_frame(data):
    if len(data)<13 or zlib.crc32(data[:-4])!=e.U.unpack(data[-4:])[0]:raise ValueError('CRC')
    kind=data[0]; cursor,n=e.PAIR.unpack_from(data,1); q=data[9:-4]
    if kind==1: pairs=e.macro_decode(q)
    elif kind in (0,2):pairs=list(e.PAIR.iter_unpack(zlib.decompress(q) if kind==2 else q))
    else:raise ValueError('codec')
    state=dict(pairs)
    if len(pairs)!=n or len(state)!=n:raise ValueError('count')
    return cursor,state
def run():
    rows=[]
    for name in ('dense','local','sparse','noise','mixed'):
        seq=e.stream(name); expected,_=e.oracle(seq)
        for cut in (len(seq)//2,len(seq)*3//4):
            state,_=e.oracle(seq[:cut])
            for mode in ('raw','macro','zlib','adaptive'):
                tracemalloc.start(); start=time.perf_counter_ns()
                raw=b''.join(e.PAIR.pack(*a) for a in sorted(state.items())); probes=0
                candidates={'raw':raw} if mode in ('raw','adaptive') else {}
                if mode in ('macro','adaptive'):
                    candidates['macro'],probes=e.macro_encode(sorted(state.items()))
                if mode in ('zlib','adaptive'):candidates['zlib']=zlib.compress(raw)
                selected=min(candidates,key=lambda k:len(candidates[k]))
                data=bytes([('raw','macro','zlib').index(selected)])+e.PAIR.pack(cut,len(state))+candidates[selected]
                frame=data+e.U.pack(zlib.crc32(data)); encode_ns=time.perf_counter_ns()-start
                with tempfile.TemporaryDirectory(dir='.') as tmp:
                    p=pathlib.Path(tmp)/'snapshot'
                    start=time.perf_counter_ns()
                    with p.open('wb') as f:f.write(frame);f.flush();os.fsync(f.fileno())
                    write_ns=time.perf_counter_ns()-start
                    size=p.stat().st_size; allocated=p.stat().st_blocks*512
                    start=time.perf_counter_ns(); read=p.read_bytes();cursor,restored=check_frame(read);decode_ns=time.perf_counter_ns()-start
                    e.check(cursor==cut and restored==state)
                    corrupted=bytearray(read);corrupted[9]^=1
                    try:check_frame(corrupted);reject=False
                    except ValueError:reject=True
                    e.check(reject)
                    start=time.perf_counter_ns()
                    for t in range(cursor,len(seq)):
                        k,c=seq[t];restored[k]=e.transition(restored.get(k,0),t,c)
                    suffix_ns=time.perf_counter_ns()-start
                    e.check(restored==expected)
                    _,peak=tracemalloc.get_traced_memory();tracemalloc.stop()
                rows.append(dict(scenario=name,cut=cut,mode=mode,selected=selected,bytes=size,allocated=allocated,
                                 encode_ns=encode_ns,write_ns=write_ns,decode_ns=decode_ns,suffix_ns=suffix_ns,
                                 python_peak_traced=peak,macro_probes=probes,read_bytes=size,write_bytes=size))
    return dict(checks=e.checks,rows=rows,limitations='Standalone snapshots (not atomic replacement or C3 live compaction). RAM dict restored; filesystem roundtrip but no physical SSD qualification. Timings one run, no significance. Adaptive evaluates all candidates and pays all encode cost. Peak Python allocations exclude pre-existing prefix and native memory.')
if __name__=='__main__':print(json.dumps(run(),indent=2))
