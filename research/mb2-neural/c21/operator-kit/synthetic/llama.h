#pragma once
// TEST DOUBLE ONLY: cannot load bytes, contexts or run a neural operation.
#include <cstdint>
#include <cstdlib>
struct llama_vocab{};
struct llama_model {llama_vocab vocab;};
using llama_token=int32_t;
enum llama_token_attr {LLAMA_TOKEN_ATTR_NORMAL=4,LLAMA_TOKEN_ATTR_BYTE=32};
struct llama_model_params {int n_gpu_layers=1;bool vocab_only=false,no_alloc=false,check_tensors=false,use_extra_bufts=true,load_mtp=true;void*kv_overrides=nullptr;void*tensor_buft_overrides=nullptr;};
inline llama_model_params llama_model_default_params(){return {};}
inline void llama_backend_init(){}
inline void llama_backend_free(){}
inline bool llama_supports_gpu_offload(){return false;}
inline bool llama_supports_rpc(){return false;}
inline llama_model *llama_model_load_from_file(const char*,llama_model_params p){
    return p.vocab_only&&!p.n_gpu_layers&&!p.use_extra_bufts&&!p.load_mtp&&!p.kv_overrides&&!p.tensor_buft_overrides?new llama_model:nullptr;
}
inline void llama_model_free(llama_model*m){delete m;}
inline const llama_vocab*llama_model_get_vocab(const llama_model*m){return &m->vocab;}
inline int32_t llama_vocab_n_tokens(const llama_vocab*){return 512;}
inline llama_token llama_vocab_bos(const llama_vocab*){return 1;}
inline llama_token llama_vocab_eos(const llama_vocab*){return 2;}
inline bool llama_vocab_get_add_bos(const llama_vocab*){return true;}
inline bool llama_vocab_get_add_eos(const llama_vocab*){return false;}
inline bool llama_vocab_is_eog(const llama_vocab*,llama_token i){return i==2;}
inline llama_token_attr llama_vocab_get_attr(const llama_vocab*,llama_token i){return i>=256?LLAMA_TOKEN_ATTR_BYTE:LLAMA_TOKEN_ATTR_NORMAL;}
inline int32_t llama_token_to_piece(const llama_vocab*,llama_token i,char*buf,int32_t n,int32_t lstrip,bool special){
    if(n<1||lstrip||special)return -1;
    if(i<256)return 0;
    buf[0]=char(i-256);if(i==511&&std::getenv("MOCK_BAD_BYTE_MAP"))buf[0]=0;return 1;
}
inline int32_t llama_tokenize(const llama_vocab*,const char*s,int32_t n,llama_token*out,int32_t cap,bool special,bool parse_special){
    if(parse_special||n+int(special)>cap)return -1;
    int pos=0;if(special)out[pos++]=1;
    for(int i=0;i<n;++i)out[pos++]=256+static_cast<unsigned char>(s[i]);
    return pos;
}
