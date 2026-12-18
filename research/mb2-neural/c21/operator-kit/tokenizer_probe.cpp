// A separate upstream-only pre-freeze candidate. No context or graph entry points.
#include "../reference-capture/tokenizer_profile.hpp"
#include "llama.h"
#include <iostream>
#include <memory>
#include <set>
using namespace ref21;
namespace {
std::string piece(const llama_vocab*v,int id){
    std::vector<char> b(1024);
    int n=llama_token_to_piece(v,id,b.data(),int(b.size()),0,false);
    require(n>=0&&n<=int(b.size()),"piece API or bound");
    return std::string(b.data(),size_t(n));
}
std::vector<llama_token> ids(const llama_vocab*v,const std::string&s,bool special){
    std::vector<llama_token> t(2048);
    int n=llama_tokenize(v,s.data(),int(s.size()),t.data(),int(t.size()),special,false);
    require(n>=0&&n<=int(t.size()),"tokenizer API or bound");
    t.resize(n);for(int id:t) require(id>=0&&id<512,"ID range");return t;
}
std::string read_input(){
    std::string line;int ch;
    while((ch=std::cin.get())!='\n'){
        require(ch!=EOF&&line.size()<2048,"request bound or missing newline");
        line+=char(ch);
    }
    require(std::cin.get()==EOF,"extra request data");
    return unhex(line);
}
void execute(const std::string &path){
    auto input=read_input();
    tokenizer_metadata(path);
    llama_backend_init();struct Backend{~Backend(){llama_backend_free();}} backend;
    require(!llama_supports_gpu_offload()&&!llama_supports_rpc(),"non-CPU backend");
    auto p=llama_model_default_params();
    p.n_gpu_layers=0;p.vocab_only=true;p.no_alloc=false;p.check_tensors=true;
    p.use_extra_bufts=false;p.load_mtp=false;p.kv_overrides=nullptr;p.tensor_buft_overrides=nullptr;
    using Model=std::unique_ptr<llama_model,decltype(&llama_model_free)>;
    Model m(llama_model_load_from_file(path.c_str(),p),llama_model_free);
    require(bool(m),"vocab-only load failed");
    const auto*v=llama_model_get_vocab(m.get());
    require(v&&llama_vocab_n_tokens(v)==512&&llama_vocab_bos(v)==1&&llama_vocab_eos(v)==2
        &&llama_vocab_get_add_bos(v)&&!llama_vocab_get_add_eos(v),"vocab profile");
    auto a=ids(v,input,true),b=ids(v,input,false);
    std::string out="{\"schema\":\"BCE21B1_PREFREEZE_TOKENIZER_ONLY_V1\",\"input_hex\":"+quote(hex(input.data(),input.size()))
        +",\"with_special\":"+numbers(a)+",\"without_special\":"+numbers(b)
        +",\"with_special_length\":"+std::to_string(a.size())+",\"without_special_length\":"+std::to_string(b.size())
        +",\"eligible_product_prompt\":"+(ascii_prompt(input)?"true":"false")+",\"pieces\":[";
    std::set<unsigned char> bytes;
    for(int id=0;id<512;++id){
        auto raw=piece(v,id);auto attr=llama_vocab_get_attr(v,id);
        if(attr&LLAMA_TOKEN_ATTR_BYTE)require(raw.size()==1&&bytes.insert(static_cast<unsigned char>(raw[0])).second,"byte map");
        out+=(id?",":"")+std::string("{\"id\":")+std::to_string(id)+",\"attr\":"+std::to_string(attr)
            +",\"raw_hex\":"+quote(hex(raw.data(),raw.size()))+",\"eog\":"+(llama_vocab_is_eog(v,id)?"true":"false")+"}";
        require(out.size()<1024*1024-256,"output bound");
    }
    require(bytes.size()==256,"byte inventory");
    out+="],\"vocab_only\":true,\"context_created\":false,\"neural_forward\":false}";
    std::cout<<out<<'\n';require(bool(std::cout),"write failure");
}
}
int main(int argc,char**argv){
    try{
        if(argc==2&&std::string(argv[1])=="--describe"){
            std::cout<<"BCE21B1_PREFREEZE_TOKENIZER_ONLY_V1 / MODEL_FREE / NOT_CERTIFIED\n";return 0;
        }
#ifdef __linux__
        require(argc==3&&std::string(argv[1])=="--source-fd","tokenizer-only FD mode required");
        std::string fd=argv[2];require(!fd.empty()&&fd.size()<=9&&fd.find_first_not_of("0123456789")==std::string::npos,"bad FD");
        execute("/proc/self/fd/"+fd);return 0;
#else
        require(false,"native custody adapter not admitted on this OS");
#endif
    }catch(const std::exception&){std::cerr<<"HOLD_REFERENCE: private tokenizer refused\n";return 2;}
}
