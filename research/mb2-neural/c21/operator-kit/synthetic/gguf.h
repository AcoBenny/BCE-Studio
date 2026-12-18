#pragma once
// TEST DOUBLE ONLY, not gguf upstream ABI or a real reference.
#include <cstdint>
#include <cstring>
#include <cstdlib>
struct gguf_context {};
struct gguf_init_params {bool no_alloc;void *ctx;};
enum gguf_type {GGUF_TYPE_STRING,GGUF_TYPE_UINT32};
inline gguf_context *gguf_init_from_file(const char*,gguf_init_params p){return p.no_alloc&&!p.ctx?new gguf_context:nullptr;}
inline void gguf_free(gguf_context*g){delete g;}
inline uint32_t gguf_get_version(const gguf_context*){return 3;}
inline int64_t gguf_get_n_tensors(const gguf_context*){return 48;}
inline int64_t gguf_find_key(const gguf_context*,const char*k){
    const char* keys[]={"general.architecture","llama.block_count","llama.embedding_length","llama.context_length","llama.attention.head_count","llama.attention.head_count_kv","llama.feed_forward_length"};
    for(int i=0;i<7;++i)if(std::strcmp(k,keys[i])==0)return i;
    return -1;
}
inline gguf_type gguf_get_kv_type(const gguf_context*,int64_t i){return i?GGUF_TYPE_UINT32:GGUF_TYPE_STRING;}
inline const char* gguf_get_val_str(const gguf_context*,int64_t){return "llama";}
inline uint32_t gguf_get_val_u32(const gguf_context*,int64_t i){
    const uint32_t v[]={0,5,64,128,8,4,172};
    return i==2&&std::getenv("MOCK_BAD_GEOMETRY")?65:v[i];
}
