#pragma once
// Pinned GGUF metadata-only profile. vocab_only deliberately does not initialize
// upstream neural hparams; never use neural geometry getters on that model.
#include "gguf.h"
#include "capture_core.hpp"
#include <memory>
namespace ref21 {
inline void tokenizer_metadata(const std::string &path) {
    std::unique_ptr<gguf_context,decltype(&gguf_free)> gg(
        gguf_init_from_file(path.c_str(),{true,nullptr}),gguf_free);
    require(bool(gg),"metadata-only GGUF parse failed");
    auto *g=gg.get();
    require(gguf_get_version(g)==3&&gguf_get_n_tensors(g)==48,"GGUF profile");
    auto arch=gguf_find_key(g,"general.architecture");
    require(arch>=0&&gguf_get_kv_type(g,arch)==GGUF_TYPE_STRING&&
        std::string(gguf_get_val_str(g,arch))=="llama","GGUF architecture");
    const std::pair<const char*,uint32_t> expected[]={
        {"llama.block_count",5},{"llama.embedding_length",64},
        {"llama.context_length",128},{"llama.attention.head_count",8},
        {"llama.attention.head_count_kv",4},{"llama.feed_forward_length",172}};
    for(auto &kv:expected){
        auto i=gguf_find_key(g,kv.first);
        require(i>=0&&gguf_get_kv_type(g,i)==GGUF_TYPE_UINT32&&
            gguf_get_val_u32(g,i)==kv.second,"GGUF geometry metadata mismatch");
    }
}
}
