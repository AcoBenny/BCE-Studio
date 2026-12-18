#pragma once
#include "capture_core.hpp"

namespace ref21 {
constexpr int physical_ctx = 256, q_heads = 8, kv_heads = 4, head_dim = 8;
constexpr double strict_abs = 2e-5;
static_assert(ctx_limit == 128 && physical_ctx == 256);
inline bool admitted_context(unsigned n, unsigned seq) {
    return n == physical_ctx && seq == physical_ctx;
}
inline bool logical_range(int start, size_t count) {
    return start >= 0 && start < ctx_limit && count > 0 && count <= size_t(ctx_limit - start);
}
inline int group(int h) {
    require(h >= 0 && h < q_heads, "query head out of bounds");
    return h / (q_heads / kv_heads);
}
inline void strict_match(double a, double b, const char* reason) {
    require(std::isfinite(a) && std::isfinite(b) && std::abs(a-b) < strict_abs, reason);
}
// Logical position -> observed physical K index. No assumption of identity or contiguous slots.
inline void append_slot(std::vector<int>& slots, int pos, int64_t slot) {
    require(pos >= 0 && pos < ctx_limit && slots.size() == size_t(pos), "KV position history");
    require(slot >= 0 && slot < physical_ctx &&
            std::find(slots.begin(), slots.end(), slot) == slots.end(), "KV physical slot reused/invalid");
    slots.push_back(int(slot));
}
inline void validate_mask(const std::vector<float>& mask,const std::vector<int>& slots) {
    require(mask.size()==physical_ctx && !slots.empty() && slots.size()<=ctx_limit,"mask extent");
    std::array<bool,physical_ctx> visible{};
    for(int s:slots) {require(s>=0 && s<physical_ctx && !visible[s],"invalid mask slot map");visible[s]=true;}
    for(size_t i=0;i<mask.size();++i)
        require(visible[i] ? (mask[i]==0.0f && !std::signbit(mask[i])) :
            mask[i]==-std::numeric_limits<float>::infinity(), "causal/empty/padded mask mismatch");
}
inline void validate_swiglu(const std::vector<float>& gate_act,const std::vector<float>& up,const std::vector<float>& fused) {
    require(gate_act.size()==ff && up.size()==ff && fused.size()==ff,"FFN stage shape");
    for(size_t i=0;i<gate_act.size();++i) strict_match(double(gate_act[i])*up[i],fused[i],"unfused SiLU product differs");
}
struct Attention {
    std::vector<float> logical_kq,logical_softmax;
};
// Source-independent consistency check of snapshots; not an independent evaluator verdict.
// Reference positions are the observed K-write slots, not padded physical offsets.
inline Attention validate_attention(const std::vector<float>& q,
    const std::vector<std::vector<float>>& keys,const std::vector<std::vector<float>>& vals,
    const std::vector<int>& slots,const std::vector<float>& mask,const std::vector<float>& scores,
    const std::vector<float>& probs,const std::vector<float>& attended,float scale,float bias) {
    validate_mask(mask,slots);
    const size_t n=slots.size();
    require(q.size()==q_heads*head_dim && keys.size()==n && vals.size()==n &&
        scores.size()==physical_ctx*q_heads && probs.size()==scores.size() &&
        attended.size()==q_heads*head_dim,"attention stage shape");
    strict_match(scale,1.0/std::sqrt(double(head_dim)),"attention scale mismatch");
    require(bias==0.0f,"unexpected attention bias");
    for(size_t p=0;p<n;++p)require(keys[p].size()==kv_heads*head_dim && vals[p].size()==kv_heads*head_dim,"KV snapshot shape");
    std::array<bool,physical_ctx> visible{};
    for(int s:slots)visible[s]=true;
    Attention result;
    for(int h=0;h<q_heads;++h) {
        const int base=group(h)*head_dim;
        const size_t offset=size_t(h)*physical_ctx;
        double max_score=-std::numeric_limits<double>::infinity(),total=0;
        for(int s=0;s<physical_ctx;++s) {
            require(std::isfinite(scores[offset+s]) && std::isfinite(probs[offset+s]) && probs[offset+s]>=0,"invalid raw attention");
            if(!visible[s]) require(probs[offset+s]==0.0f && !std::signbit(probs[offset+s]),"masked probability nonzero");
        }
        for(size_t p=0;p<n;++p) {
            double dot=0;
            for(int d=0;d<head_dim;++d)dot+=double(q[h*head_dim+d])*keys[p][base+d];
            float actual=scores[offset+slots[p]];
            strict_match(dot,actual,"KQ/GQA mismatch");
            max_score=std::max(max_score,double(actual)*scale);
            result.logical_kq.push_back(actual);
        }
        for(int slot:slots)total+=std::exp(double(scores[offset+slot])*scale-max_score);
        for(int slot:slots) {
            float actual=probs[offset+slot];
            strict_match(std::exp(double(scores[offset+slot])*scale-max_score)/total,actual,"softmax mismatch");
            result.logical_softmax.push_back(actual);
        }
        for(int d=0;d<head_dim;++d) {
            double sum=0;
            for(size_t p=0;p<n;++p)sum+=double(probs[offset+slots[p]])*vals[p][base+d];
            strict_match(sum,attended[h*head_dim+d],"KQV/GQA mismatch");
        }
    }
    return result;
}
}
