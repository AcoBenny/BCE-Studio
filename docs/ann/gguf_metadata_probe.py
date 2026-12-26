"""Bounded GGUF header acquisition. No tensor payload fetch, hash or admission."""
import hashlib
import io
import re
import struct
import urllib.parse
import urllib.error
import urllib.request

import model_map  # initializes the existing C13 reader import path
import gguf_inspector as gg

MAX_METADATA_BYTES = 4 * 1024**2
MAX_REQUESTS = 64
MIN_META = 14  # nonempty name, length, type, smallest scalar
MIN_TENSOR = 33  # nonempty name, length, rank, one dimension, type, offset


class HeaderStream:
    """Sequential prefix cache; read ahead only to a format-proven lower bound."""
    def __init__(self, fetch, size, cap=MAX_METADATA_BYTES):
        gg.require(type(size) is int and 24 <= size <= gg.MAX_FILE, "invalid source size")
        gg.require(type(cap) is int and 24 <= cap <= MAX_METADATA_BYTES, "invalid header cap")
        self.fetch = fetch
        self.size = size
        self.cap = min(cap, size)
        self.data = bytearray()
        self.pos = self.floor = self.requests = 0

    def promise(self, minimum):
        # Caller proved at least minimum more header bytes. Never fetch beyond cap.
        gg.require(type(minimum) is int and 0 <= minimum <= self.cap-self.pos,
                   "metadata-only header cap")
        self.floor = max(self.floor, self.pos+minimum)

    def tell(self):
        return self.pos

    def seek(self, offset, whence=0):
        gg.require(whence == 1 and type(offset) is int and 0 <= offset <= self.cap-self.pos,
                   "metadata-only seek")
        self.pos += offset
        return self.pos

    def ensure(self, end):
        gg.require(0 <= end <= self.cap, "metadata-only header cap")
        if end > len(self.data):
            target = max(end, self.floor)
            gg.require(target <= self.cap and self.requests < MAX_REQUESTS, "metadata-only request cap")
            start = len(self.data)
            self.requests += 1
            chunk = self.fetch(start, target-1)
            gg.require(isinstance(chunk, bytes) and len(chunk) == target-start,
                       "metadata-only range length")
            self.data.extend(chunk)

    def read(self, n):
        gg.require(type(n) is int and 0 <= n <= self.cap-self.pos, "metadata-only read cap")
        end = self.pos+n
        self.ensure(end)
        value = bytes(self.data[self.pos:end])
        self.pos = end
        return value


def scan_header(fetch, size, *, cap=MAX_METADATA_BYTES):
    """Use C13 format reader, acquire exactly header including padding, no tensor bytes.

    Bounds exploit only mandatory record minima and already parsed array counts.
    All actual header geometry and ranges are independently validated by C13.
    """
    s = HeaderStream(fetch, size, cap)
    r = gg.Reader(s, size)
    s.promise(24)
    gg.require(r.read(4) == b"GGUF" and r.unpack("I") == 3, "unsupported GGUF header")
    nt,nm = r.unpack("Q"),r.unpack("Q")
    gg.require(1 <= nt <= gg.MAX_TENSORS and 0 <= nm <= gg.MAX_META, "header counts")
    fields, scalars = set(), {}
    alignment = 32
    for i in range(nm):
        tail = (nm-i-1)*MIN_META+nt*MIN_TENSOR
        s.promise(MIN_META+tail)
        key = r.name()
        gg.require(key not in fields, "duplicate metadata key")
        fields.add(key)
        t = r.unpack("I")
        gg.require(t in gg.TYPES, "unknown metadata type")
        if t == 9:
            sub,count = r.unpack("I"),r.unpack("Q")
            gg.require(sub in gg.TYPES and sub != 9 and count <= gg.MAX_ARRAY, "array limit")
            if sub == 8:
                for j in range(count):
                    s.promise((count-j)*8+tail)
                    r.string()
            elif sub == 7:
                s.promise(count+tail)
                # Reuse exact scalar boolean validation without retaining array.
                left = count
                while left:
                    b = r.read(min(left,gg.HASH_CHUNK))
                    gg.require(all(x in (0,1) for x in b), "invalid bool array")
                    left -= len(b)
            else:
                n = count*struct.calcsize("<"+gg.SCALAR[sub])
                s.promise(n+tail)
                r.skip(n)
        else:
            # Retain exact architecture scalar values for variant diagnosis only.
            retain = key.startswith("llama.") or key == "general.alignment"
            value = r.value(t,retain)
            if retain:
                scalars[key] = value
            if key == "general.alignment":
                gg.require(t == 4 and type(value) is int and 8<=value<=4096
                           and value&(value-1)==0, "unsupported alignment")
                alignment = value
    for i in range(nt):
        tail = (nt-i-1)*MIN_TENSOR
        s.promise(MIN_TENSOR+tail)
        r.name()
        nd = r.unpack("I")
        gg.require(1<=nd<=4,"tensor rank")
        s.promise(nd*8+4+8+tail)
        for _ in range(nd):
            r.unpack("Q")
        r.unpack("I");r.unpack("Q")
    end = s.tell()
    data_start = (end+alignment-1)//alignment*alignment
    r.read(data_start-end)
    gg.require(s.tell()==data_start and len(s.data)==data_start and s.floor<=data_start,
               "header range boundary")
    header = bytes(s.data)
    report = model_map._parse_ann_header(io.BytesIO(header),size)
    gg.require(report["data_offset"]==data_start and report["tensor_count"]==nt,
               "header parser mismatch")
    report.update(sha256=None,hash_status="HEADER_ONLY")
    return report,scalars,dict(header_bytes=data_start,header_sha256=hashlib.sha256(header).hexdigest(),
                               range_requests=s.requests,tensor_payload_bytes=0)


class HTTPSOnly(urllib.request.HTTPRedirectHandler):
    def redirect_request(self,req,fp,code,msg,headers,newurl):
        parsed=urllib.parse.urlsplit(newurl)
        # Hugging Face resolver/CDN only, no downgrade or userinfo.
        gg.require(parsed.scheme=="https" and not parsed.username and not parsed.password
                   and parsed.hostname is not None
                   and (parsed.hostname=="huggingface.co" or parsed.hostname.endswith(".hf.co")
                        or parsed.hostname.endswith(".huggingface.co")),
                   "metadata-only redirect host")
        return super().redirect_request(req,fp,code,msg,headers,newurl)


class PinnedHFRange:
    """Read-only HTTPS Range source tied to an exact HF revision and linked digest.

    The upstream linked digest is a reported identity, not locally recomputed SHA.
    Refuse full-body or mismatched Range responses before reading their body.
    """
    def __init__(self, repo, revision, filename, size, linked_sha):
        gg.require(re.fullmatch(r"[A-Za-z0-9_.-]+/[A-Za-z0-9_.-]+",repo) is not None
                   and all(x not in (".","..") for x in repo.split("/"))
                   and re.fullmatch(r"[0-9a-f]{40}",revision) is not None
                   and re.fullmatch(r"[A-Za-z0-9_.-]+\.gguf",filename) is not None
                   and re.fullmatch(r"[0-9a-f]{64}",linked_sha) is not None
                   and type(size) is int and 24<=size<=gg.MAX_FILE,"invalid pinned source")
        self.url = "https://huggingface.co/"+repo+"/resolve/"+revision+"/"+filename
        self.opener = urllib.request.build_opener(HTTPSOnly())
        self.size=size;self.revision=revision;self.linked_sha=linked_sha
        self.cdn=None;self.etag=None;self.bound=False

    def verify_link(self):
        class NoRedirect(urllib.request.HTTPRedirectHandler):
            def redirect_request(self,*args):
                return None
        opener=urllib.request.build_opener(NoRedirect())
        try:
            resp=opener.open(urllib.request.Request(self.url,method="HEAD"),timeout=25)
        except urllib.error.HTTPError as error:
            resp=error
        with resp:
            gg.require(resp.status in (200,302,303,307,308)
                       and resp.headers.get("x-repo-commit")==self.revision
                       and resp.headers.get("x-linked-size")==str(self.size)
                       and resp.headers.get("x-linked-etag","").strip('"')==self.linked_sha,
                       "metadata-only linked identity mismatch")
        self.bound=True
        return dict(revision=self.revision,linked_size=self.size,linked_sha256=self.linked_sha,
                    identity="UPSTREAM_LINKED_SHA_NOT_RECOMPUTED")

    def __call__(self,start,end):
        gg.require(self.bound,"metadata-only unverified source")
        gg.require(type(start) is int and type(end) is int and 0<=start<=end<min(self.size,MAX_METADATA_BYTES),
                   "metadata-only absolute range cap")
        req=urllib.request.Request(self.cdn or self.url,
              headers={"Range":f"bytes={start}-{end}","Accept-Encoding":"identity"})
        with self.opener.open(req,timeout=25) as resp:
            n=end-start+1
            gg.require(resp.status==206 and resp.headers.get("Content-Range")==f"bytes {start}-{end}/{self.size}"
                       and resp.headers.get("Content-Length")==str(n)
                       and resp.headers.get("Content-Encoding","identity")=="identity",
                       "metadata-only partial response required")
            etag=resp.headers.get("ETag")
            if self.etag is not None:
                gg.require(etag==self.etag,"metadata-only CDN identity changed")
            self.etag=etag
            self.cdn=resp.geturl()  # temporary signed redirect, never persist or log
            result=resp.read(n)
            gg.require(len(result)==n,"metadata-only truncated response")
            return result
