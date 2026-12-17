"""Differential check using pinned upstream GGUFReader on valid synthetic fixtures only.
Run with the upstream gguf modules on PYTHONPATH. No network or model acquisition.
"""
import json, tempfile, time
from pathlib import Path
import numpy as np
from gguf.gguf_reader import GGUFReader
from gguf.constants import GGML_QUANT_SIZES
from test_inspector import fixture, tensor, DEFAULT_META, ins
REFERENCE='77d428cd108ce44220489bd8539ee296d18db498'

def run():
    start=time.perf_counter()
    expected={int(q):(q.name,*sizes) for q,sizes in GGML_QUANT_SIZES.items()}
    assert ins.QUANT==expected, 'quantization table differs'
    descriptors=[];location=0
    for qid,(_,block,width) in expected.items():
        location=(location+31)//32*32
        descriptors.append(tensor('tensor_'+str(qid),[block,2],qid,location))
        location+=2*width
    with tempfile.TemporaryDirectory() as d:
        path=Path(d)/'synthetic.gguf'
        path.write_bytes(fixture(t=descriptors,data=location))
        r=ins.inspect_model(path)
        u=GGUFReader(path,mode='r')
        assert len(u.tensors)==r['tensor_count']
        assert u.data_offset==r['data_offset']
        for left,right in zip(r['tensors'],u.tensors):
            assert (left['name'],left['dimensions'],left['type_id'],left['elements'],left['bytes'],left['file_offset'])==(
                right.name,right.shape.tolist(),int(right.tensor_type),int(right.n_elements),int(right.n_bytes),int(right.data_offset)), left['name']
        assert r['architecture']==u.fields['general.architecture'].contents()
        assert r['tokenizer']['model']==u.fields['tokenizer.ggml.model'].contents()
        assert r['tokenizer']['vocabulary_count']==len(u.fields['tokenizer.ggml.tokens'].contents())
        assert r['tokenizer']['special_ids']['bos_token_id']==u.fields['tokenizer.ggml.bos_token_id'].contents()
        assert r['file_type_declared']==u.fields['general.file_type'].contents()
        assert r['license_declared']==u.fields['general.license'].contents()
        result=dict(status='PASS',reference=REFERENCE,numpy=np.__version__,quant_types=len(expected),
                    tensor_descriptors=len(u.tensors),fields_per_tensor=6,metadata_checks=6,
                    data_offset_match=True,fixture_bytes=path.stat().st_size,
                    wall_seconds=time.perf_counter()-start)
        del u
    print(json.dumps(result,indent=2))
if __name__=='__main__':run()
