"""C21 bounded inventory adapter; C13 remains sole GGUF structural parser."""
import os
from dataclasses import asdict
from pathlib import Path
import brain_container as bc
import gguf_inspector as gg
from conversion_contracts import SourceIdentity, Tensor, Inventory, key

def normalize(report,sha):
    identity=SourceIdentity('GGUF',3,report['file_bytes'],sha)
    rows=tuple(Tensor(t['name'],tuple(t['dimensions']),t['type_id'],t['file_offset'],t['bytes'],t['elements']) for t in report['tensors'])
    meta=key({'architecture':report['architecture_metadata'],'fields':report['metadata_fields'],'tokenizer':report['tokenizer']})
    return Inventory(identity,report['architecture'],report['shard_count'],report['data_offset'],rows,meta,report['quantization_version'])

def external(path,*,expected=None):
    """Single stable handle: parse structure, then hash, then inspect bounded execution metadata."""
    from conversion_contracts import sha
    from model_plan import evaluate
    if expected is not None and not sha(expected):raise ValueError('INVALID_IDENTITY')
    with bc.opened(Path(path)) as f:
        ident=gg._fingerprint(os.fstat(f.fileno()));size=ident[2]
        gg.require(24<=size<=gg.MAX_FILE,'file size outside inspection envelope')
        report=gg._parse(f,size)
        digest=gg._hash_file(f)
        if expected is not None and expected!=digest:raise ValueError('SOURCE_CHANGED')
        inventory=normalize(report,digest)
        decision,plan,probe=evaluate(inventory,f,size,report)
        bc.stable(path,f,ident)
        return report,inventory,decision,plan,probe

def from_brain(reader):
    from model_plan import evaluate
    m=reader.manifest;size=m['source_bytes']
    if m['ir']['format']!='GGUF':raise ValueError('UNSUPPORTED_FEATURE: GGUF dense Llama only')
    view=bc.Segment(reader.f,8,size);report=gg._parse(view,size)
    inventory=normalize(report,m['source_sha256'])
    decision,plan,probe=evaluate(inventory,view,size,report)
    bc.stable(reader.path,reader.f,reader.identity)
    return report,inventory,decision,plan,probe
