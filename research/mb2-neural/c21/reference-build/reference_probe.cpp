// Build/link/parameter probe ONLY: no path to a model, context allocation or decode.
#include "llama.h"
#include <iostream>
#include <string_view>

int main(int argc, char **argv) {
    if (argc != 2 || std::string_view(argv[1]) != "--describe") {
        std::cerr << "build admission only; no model input or inference supported\n";
        return 2;
    }
    auto m = llama_model_default_params();
    m.n_gpu_layers = 0;
    m.check_tensors = true;
    m.use_extra_bufts = false;
    m.load_mtp = false;
    m.kv_overrides = nullptr;
    auto c = llama_context_default_params();
    c.n_ctx = c.n_batch = c.n_ubatch = 128;
    c.n_seq_max = 1;
    c.n_threads = c.n_threads_batch = 1;
    c.type_k = c.type_v = GGML_TYPE_F32;
    c.flash_attn_type = LLAMA_FLASH_ATTN_TYPE_DISABLED;
    c.attention_type = LLAMA_ATTENTION_TYPE_CAUSAL;
    c.ctx_type = LLAMA_CONTEXT_TYPE_DEFAULT;
    c.offload_kqv = c.op_offload = c.embeddings = false;
    c.rope_freq_base = c.rope_freq_scale = 0; // source defaults, not an observed effective RoPE value
    c.samplers = nullptr;
    c.n_samplers = 0;
    llama_backend_init();
    const bool gpu = llama_supports_gpu_offload();
    llama_backend_free();
    const bool params_ok = m.n_gpu_layers == 0 && m.check_tensors && !m.use_extra_bufts && !m.load_mtp && !m.kv_overrides
        && c.n_ctx == 128 && c.n_batch == 128 && c.n_ubatch == 128 && c.n_seq_max == 1
        && c.n_threads == 1 && c.n_threads_batch == 1 && c.type_k == GGML_TYPE_F32 && c.type_v == GGML_TYPE_F32
        && c.flash_attn_type == LLAMA_FLASH_ATTN_TYPE_DISABLED && c.attention_type == LLAMA_ATTENTION_TYPE_CAUSAL
        && !c.offload_kqv && !c.op_offload && !c.embeddings && c.rope_freq_base == 0 && c.rope_freq_scale == 0
        && !c.samplers && c.n_samplers == 0;
    std::cout << "{\"kind\":\"MODEL_FREE_BUILD_PROBE\",\"configured_parameters_match\":"
              << (params_ok ? "true" : "false") << ",\"gpu_offload_supported\":" << (gpu ? "true" : "false")
              << ",\"model_loaded\":false,\"context_created\":false,\"inference\":false}\n";
    return params_ok && !gpu ? 0 : 3;
}
