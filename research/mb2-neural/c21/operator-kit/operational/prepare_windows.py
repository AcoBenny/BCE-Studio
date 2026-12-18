"""Generate operational candidates from exact qualified source; no build or execution."""
import argparse, hashlib
from pathlib import Path
HERE=Path(__file__).resolve().parent
ROOT=HERE.parent.parent
CAPTURE='808f169e6fa111437cd7e653c44e84154357295154d2d64ff7f3959a4ae911f0'
TOKENIZER='68d3207ba229336ececb81517a313fa541ddbf731cf7a4fd5e9b863103f7a548'
PROFILE='30f8fbd7c2b09df7415f4c462bf70f0864ee7f16062bcd71483b1eaacf837607'
def read(rel,expected):
    b=(ROOT/rel).read_bytes()
    if hashlib.sha256(b).hexdigest()!=expected: raise ValueError('pinned source changed: '+rel)
    return b.decode()
def replace(s,a,b):
    if s.count(a)!=1: raise ValueError('patch anchor not unique: '+a[:60])
    return s.replace(a,b)
def generate():
    h=read('reference-capture/tokenizer_profile.hpp',PROFILE)
    h=replace(h,'const std::string &path','FILE *stream')
    h=replace(h,'gguf_init_from_file(path.c_str(),','gguf_init_from_file_ptr(stream,')
    t=read('operator-kit/tokenizer_probe.cpp',TOKENIZER)
    t=replace(t,'#include "../reference-capture/tokenizer_profile.hpp"','#include "operational_source.hpp"\n#include "tokenizer_profile_windows.hpp"')
    t=replace(t,'const std::string &path','win_o2::Source &source')
    t=replace(t,'tokenizer_metadata(path);','tokenizer_metadata(source.stream());')
    t=replace(t,'llama_model_load_from_file(path.c_str(),p)','win_o2::load_model(source,true)')
    t=replace(t,'    auto p=llama_model_default_params();\n    p.n_gpu_layers=0;p.vocab_only=true;p.no_alloc=false;p.check_tensors=true;\n    p.use_extra_bufts=false;p.load_mtp=false;p.kv_overrides=nullptr;p.tensor_buft_overrides=nullptr;\n','')
    start=t.index('#ifdef __linux__');end=t.index('#endif',start)+len('#endif')
    t=t[:start]+'''        auto custody=operational::admit(argc,argv);
        execute(custody.source);custody.verify();return 0;'''+t[end:]
    c=read('reference-capture/reference_capture.cpp',CAPTURE)
    c=replace(c,'#include "tokenizer_profile.hpp"','#include "operational_source.hpp"\n#include "tokenizer_profile_windows.hpp"')
    c=replace(c,'#include <sys/stat.h>\n#include <unistd.h>','')
    c=replace(c,'void inventory(int fd,const std::string&path)','void inventory(win_o2::Source &source)')
    c=replace(c,'gguf_init_from_file(path.c_str(),','gguf_init_from_file_ptr(source.stream(),')
    c=replace(c,'require(pread(fd,raw.data(),bytes,off_t(base+off))==ssize_t(bytes),"short payload read");','operational::read_at(source,base+off,raw.data(),bytes);')
    c=replace(c,'Model model(const std::string&path,bool vocab_only){if(vocab_only)tokenizer_metadata(path);auto p=llama_model_default_params();p.n_gpu_layers=0;p.check_tensors=true;p.use_extra_bufts=false;p.load_mtp=false;p.kv_overrides=nullptr;p.tensor_buft_overrides=nullptr;p.vocab_only=vocab_only;p.no_alloc=false;Model m(llama_model_load_from_file(path.c_str(),p),llama_model_free);','Model model(win_o2::Source &source,bool vocab_only){if(vocab_only)tokenizer_metadata(source.stream());Model m(win_o2::load_model(source,vocab_only),llama_model_free);')
    c=replace(c,'void execute(int fd){struct stat st{};require(fstat(fd,&st)==0&&S_ISREG(st.st_mode)&&size_t(st.st_size)==source_size,"source descriptor/size mismatch");','void execute(win_o2::Source &source){')
    c=replace(c,'std::string path="/proc/self/fd/"+std::to_string(fd);','')
    c=replace(c,'inventory(fd,path)','inventory(source)')
    c=replace(c,'model(path,mode=="tokenizer")','model(source,mode=="tokenizer")')
    c=replace(c,'require(argc==3&&std::string(argv[1])=="--evaluator-fd","use evaluator-controlled launcher; no automatic execution");int fd=numeral(argv[2],3,1024);execute(fd);','auto custody=operational::admit(argc,argv);execute(custody.source);custody.verify();')
    # stdout binary mode avoids CRLF inflation/byte ambiguity; admitted child checks EOF in launcher.
    return {'tokenizer_profile_windows.hpp':h,'tokenizer_windows.cpp':t,'capture_windows.cpp':c}
def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--out',required=True,type=Path);a=p.parse_args()
    a.out.mkdir(parents=False,exist_ok=False)
    for name,s in generate().items():(a.out/name).write_bytes(s.encode())
if __name__=='__main__':main()
