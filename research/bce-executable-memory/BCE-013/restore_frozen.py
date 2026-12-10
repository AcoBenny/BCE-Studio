"""Restore exact Git blob bytes in the disposable runner checkout only.
Preserves frozen reference hashes across Windows checkout EOL conversions.
No external downloads and no commits. Reject unexpected paths/symlinks.
"""
import hashlib,json,subprocess
from pathlib import Path
ROOT=Path(__file__).resolve().parent
REPO=Path(subprocess.check_output(['git','rev-parse','--show-toplevel'],cwd=ROOT,text=True).strip()).resolve()
PREFIX='research/bce-executable-memory/'
paths=subprocess.check_output(['git','ls-tree','-r','-z','HEAD','--',PREFIX+'BCE-009',PREFIX+'BCE-011-A',PREFIX+'BCE-011-B',PREFIX+'BCE-011-C',PREFIX+'BCE-011-D',PREFIX+'BCE-012',PREFIX+'BCE-013'],cwd=REPO).split(b'\0')
changes=[];count=0
for row in paths:
 if not row:continue
 header,name=row.split(b'\t',1);mode,kind,oid=header.decode().split();rel=name.decode();p=REPO/rel
 assert mode in ('100644','100755') and kind=='blob' and p.resolve().is_relative_to(REPO) and not p.is_symlink(),rel
 raw=subprocess.check_output(['git','cat-file','blob',oid],cwd=REPO)
 assert hashlib.sha1(f'blob {len(raw)}\0'.encode()+raw).hexdigest()==oid,rel
 old=p.read_bytes();count+=1
 if old!=raw:
  changes.append({'path':rel,'before_sha256':hashlib.sha256(old).hexdigest(),'blob_sha256':hashlib.sha256(raw).hexdigest(),'crlf_only':old.replace(b'\r\n',b'\n')==raw})
  # Only restore the observed checkout transformation, not unrelated modifications.
  assert old.replace(b'\r\n',b'\n')==raw,('unexpected checkout difference',rel)
  p.write_bytes(raw)
print('BCE_CHECKOUT_BYTES',json.dumps({'verified':count,'restored':changes},sort_keys=True),flush=True)
