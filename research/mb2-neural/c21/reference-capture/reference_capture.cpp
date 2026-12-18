// Independent capture candidate. No BCE runtime dependencies. Linux FD custody via evaluator_launch.py.
#include "capture_contract.hpp"
#include "tokenizer_profile.hpp"
#include "ggml-cpu.h"
#include "llama.h"
#include "gguf.h"
#include <cerrno>
#include <cstdio>
#include <iostream>
#include <memory>
#include <set>
#include <sstream>
#include <sys/stat.h>
#include <unistd.h>
using namespace ref21;
namespace {
constexpr size_t source_size=1185376, output_cap=96*1024*1024;
size_t written=0;
void emit(const std::string&s){require(s.size()+1<=output_cap-written,"trace output budget");std::cout<<s<<'\n';require(bool(std::cout),"trace write failed");written+=s.size()+1;}
std::string attr(const char*k,const std::string&v){return std::string(",\"")+k+"\":"+quote(v);}
std::string integer(const char*k,int64_t v){return std::string(",\"")+k+"\":"+std::to_string(v);}
std::string flag(const char*k,bool v){return std::string(",\"")+k+"\":"+(v?"true":"false");}
std::string array(const char*k,const std::string&v){return std::string(",\"")+k+"\":"+v;}
std::string event(const char*k){return "{\"event\":"+quote(k);}
std::string op(const ggml_tensor*t){switch(t->op){case GGML_OP_MUL_MAT:return"MATMUL";case GGML_OP_ADD:return"ADD";case GGML_OP_MUL:return"MUL";case GGML_OP_ROPE:return"ROPE";case GGML_OP_RMS_NORM:return"RMS";case GGML_OP_SOFT_MAX:return"SOFTMAX";case GGML_OP_GLU:return"GLU";case GGML_OP_CONT:return"CONT";case GGML_OP_UNARY:return ggml_get_unary_op(t)==GGML_UNARY_OP_SILU?"SILU":"UNARY";default:return ggml_op_name(t->op);}}
// A distinct ggml CPU graph measures the upstream standalone SiLU kernel on saved raw gate
// bytes. It never mutates the model graph and is not labeled an observed fused intermediate.
std::vector<float> standalone_silu(const std::vector<float>& gate){
 require(gate.size()==ff,"gate shape");
 std::unique_ptr<ggml_context,decltype(&ggml_free)> ctx(ggml_init({1024*1024,nullptr,false}),ggml_free);
 require(bool(ctx),"SiLU probe context");
 auto*x=ggml_new_tensor_1d(ctx.get(),GGML_TYPE_F32,ff);require(x&&x->data,"SiLU input allocation");
 std::memcpy(x->data,gate.data(),ff*4);
 auto*y=ggml_silu(ctx.get(),x);auto*g=ggml_new_graph(ctx.get());ggml_build_forward_expand(g,y);
 require(ggml_graph_compute_with_ctx(ctx.get(),g,1)==GGML_STATUS_SUCCESS,"standalone SiLU kernel failure");
 auto*v=static_cast<const float*>(y->data);return {v,v+ff};
}
void contract_probe(){
 std::vector<float> gate(ff),up(ff);
 for(int i=0;i<ff;++i){gate[i]=float(i-86)/16;up[i]=float(i%11-5)/8;}
 auto silu=standalone_silu(gate);
 std::unique_ptr<ggml_context,decltype(&ggml_free)> ctx(ggml_init({2*1024*1024,nullptr,false}),ggml_free);require(bool(ctx),"probe context");
 auto*a=ggml_new_tensor_1d(ctx.get(),GGML_TYPE_F32,ff);auto*b=ggml_new_tensor_1d(ctx.get(),GGML_TYPE_F32,ff);
 std::memcpy(a->data,gate.data(),ff*4);std::memcpy(b->data,up.data(),ff*4);
 auto*c=ggml_swiglu_split(ctx.get(),a,b);auto*g=ggml_new_graph(ctx.get());ggml_build_forward_expand(g,c);
 auto*k=ggml_new_tensor_3d(ctx.get(),GGML_TYPE_F32,8,2,4);auto*q=ggml_new_tensor_3d(ctx.get(),GGML_TYPE_F32,8,1,8);
 auto*kd=static_cast<float*>(k->data);auto*qd=static_cast<float*>(q->data);
 for(int i=0;i<64;++i)kd[i]=1.0f+float(i+1)/1024;
 for(int i=0;i<64;++i)qd[i]=0.5f+float(i+1)/1024;
 auto*z=ggml_mul_mat(ctx.get(),k,q);ggml_prec_set_acc(z,GGML_PREC_BF16);ggml_build_forward_expand(g,z);
 require(ggml_graph_compute_with_ctx(ctx.get(),g,1)==GGML_STATUS_SUCCESS,"native probe computation failed");
 auto*f=static_cast<const float*>(c->data);validate_swiglu(silu,up,{f,f+ff});
 require(z->type==GGML_TYPE_F32&&ggml_prec_get_acc(z)==GGML_PREC_BF16,"KQ probe type/hint");
 auto*v=static_cast<const float*>(z->data);
 for(int h=0;h<8;++h)for(int row=0;row<2;++row){
  double expected=0;for(int d=0;d<8;++d)expected+=double(kd[group(h)*16+row*8+d])*qd[h*8+d];
  strict_match(expected,v[h*2+row],"F32 GQA precision sentinel mismatch");
 }
 std::cout<<"BCE21B1_MODEL_FREE_CONTRACT_PROBE_PASS / SiLU fused-product / F32 GQA BF16-hint / NOT_CERTIFIED\n";
}
struct Snapshot {
 Shape ne{};std::array<size_t,4> nb{};std::vector<float> values;
};
Snapshot snapshot(ggml_tensor*t,bool mask=false){
 require(t&&t->data&&t->buffer&&t->type==GGML_TYPE_F32&&ggml_backend_buffer_is_host(t->buffer),"unavailable/non-host/non-F32 graph tensor");
 Snapshot out;size_t count=1,span=4;
 for(int i=0;i<4;++i){require(t->ne[i]>0&&t->ne[i]<=4096&&t->nb[i]<=262144,"shape/stride bound");out.ne[i]=t->ne[i];out.nb[i]=t->nb[i];require(count<=65536/size_t(out.ne[i]),"trace element budget");count*=size_t(out.ne[i]);span+=(size_t(out.ne[i])-1)*out.nb[i];}
 require(out.nb[0]==4&&span<=262144&&span<=ggml_nbytes(t),"trace span invalid");
 std::vector<unsigned char> raw(span);ggml_backend_tensor_get(t,raw.data(),0,span);out.values.reserve(count);
 for(int64_t d=0;d<out.ne[3];++d)for(int64_t c=0;c<out.ne[2];++c)for(int64_t b=0;b<out.ne[1];++b)for(int64_t a=0;a<out.ne[0];++a){
  size_t off=a*out.nb[0]+b*out.nb[1]+c*out.nb[2]+d*out.nb[3];require(off+4<=raw.size(),"stride out of bounds");float f;std::memcpy(&f,raw.data()+off,4);
  require(mask?(f==0.0f||f==-std::numeric_limits<float>::infinity()):std::isfinite(f),"invalid activation");out.values.push_back(f);
 }return out;
}
struct Trace {
 int position=-1;bool active=false,failed=false;std::string error;std::map<std::pair<int,std::string>,int> counts;
 std::array<std::map<std::string,Snapshot>,layers> current;
 std::array<std::vector<std::vector<float>>,layers> keys,vals;
 std::vector<int> slots;int writes=0;std::array<float,layers> scale{},bias{};
 int last_layer=-1;std::string last_stage;
 static bool input(const ggml_tensor*t,const char*name){return t&&t->data&&t->buffer&&(t->flags&GGML_TENSOR_FLAG_INPUT)&&ggml_backend_buffer_is_host(t->buffer)&&std::string(ggml_get_name(t))==name;}
 static bool k_write(const ggml_tensor*t){return t->op==GGML_OP_SET_ROWS&&t->src[1]&&std::string(ggml_get_name(t->src[1]))=="attn_inp_k_idxs";}
 void slot(ggml_tensor*t){
  auto*i=t->src[1];require(input(i,"attn_inp_k_idxs")&&i->type==GGML_TYPE_I64&&ggml_nelements(i)==1&&i->nb[0]==8,"invalid KV write index input");
  require(t->src[0]&&t->src[2]&&t->src[0]->type==GGML_TYPE_F32&&t->src[2]->type==GGML_TYPE_F32&&t->src[0]->ne[0]==32&&t->src[2]->ne[0]==32&&t->src[2]->ne[1]==physical_ctx,"unexpected K cache geometry");
  int64_t index=-1;ggml_backend_tensor_get(i,&index,0,8);
  if(writes==0)append_slot(slots,position,index);else require(index==slots.back(),"K write slot disagreement");
  require(++writes<=layers,"extra K write");emit(event("kv_write")+integer("pos",position)+integer("ordinal",writes)+integer("slot",index)+"}");
 }
 void record(ggml_tensor*t,const Stage&s,const Snapshot& snap,bool mask=false){
  int ordinal=++counts[{s.layer,s.name}];
  emit(event("activation")+integer("pos",position)+integer("layer",s.layer)+attr("stage",s.name)+attr("node",ggml_get_name(t))+attr("op",op(t))+integer("ordinal",ordinal)+array("ne",numbers(snap.ne))+array("nb",numbers(snap.nb))+attr("f32le",hex(snap.values.data(),snap.values.size()*4))+attr("op_params_hex",hex(t->op_params,sizeof(t->op_params)))+flag("values_valid",true)+flag("mask_candidate",mask)+attr("capture_origin",mask?"PRE_SOFTMAX_INPUT":"SYNCHRONIZED_NODE")+"}");
 }
 void read(ggml_tensor*t,const Stage&s){
  auto snap=snapshot(t);record(t,s,snap);
  if(s.layer>=0 && s.name!="rms_unweighted"){
   require(current[s.layer].emplace(s.name,std::move(snap)).second,"duplicate mapped stage");
  }
  if(s.name=="kq"){
   require(t->src[0]&&t->src[1]&&t->src[0]->type==GGML_TYPE_F32&&t->src[1]->type==GGML_TYPE_F32&&!t->src[2]&&!t->src[3],"KQ input type/scale mismatch");
   Shape k{physical_ctx,1,q_heads,1},k_input{head_dim,physical_ctx,kv_heads,1},q_input{head_dim,1,q_heads,1};
   require(current[s.layer].at("kq").ne==k&&std::equal(k_input.begin(),k_input.end(),t->src[0]->ne)&&std::equal(q_input.begin(),q_input.end(),t->src[1]->ne),"KQ GQA geometry mismatch");
   require(ggml_prec_get_acc(t)==GGML_PREC_BF16,"upstream KQ hint differs");
   emit(event("kq_precision")+integer("pos",position)+integer("layer",s.layer)+attr("acc_hint","BF16")+attr("input_k","F32")+attr("input_q","F32")+attr("output","F32")+array("k_ne",numbers(k_input))+array("q_ne",numbers(q_input))+flag("effective_accumulator_requires_independent_review",true)+"}");
  }
  if(s.name=="ffn_swiglu")require(ggml_get_glu_op(t)==GGML_GLU_OP_SWIGLU&&t->src[0]&&t->src[1],"expected split fused SwiGLU");
  last_stage=s.name;last_layer=s.layer;
 }
 void pre_softmax(ggml_tensor*t,const Stage&s){
  // KQ callback has already synchronized its subgraph; only the direct consumer is admitted.
  // Read the named graph input BEFORE computing softmax (not from possibly recycled post-node storage).
  require(last_stage=="kq"&&last_layer==s.layer&&t->src[0]&&stage(ggml_get_name(t->src[0]),op(t->src[0])).name=="kq"&&stage(ggml_get_name(t->src[0]),op(t->src[0])).layer==s.layer,"unproved pre-softmax boundary");
  auto*m=t->src[1];require(input(m,"attn_inp_kq_mask")&&!t->src[2],"unexpected mask input/sinks");
  auto snap=snapshot(m,true);require(snap.ne==Shape{physical_ctx,1,1,1},"mask geometry");
  validate_mask(snap.values,slots);
  std::memcpy(&scale[s.layer],t->op_params,4);std::memcpy(&bias[s.layer],t->op_params+1,4);
  record(m,{"mask_candidate",s.layer},snap,true);
  require(current[s.layer].emplace("mask_candidate",std::move(snap)).second,"duplicate mask");
 }
 static bool callback(ggml_tensor*t,bool ask,void*data) noexcept {
  auto &self=*static_cast<Trace*>(data);if(!self.active)return !ask;
  try{
   if(self.failed)return ask;
   if(k_write(t)){if(ask)self.slot(t);return true;}
   const Stage s=stage(ggml_get_name(t),op(t));
   if(ask){if(s.name=="kq_soft_max")self.pre_softmax(t,s);return !s.name.empty();}
   if(!s.name.empty())self.read(t,s);
   return !self.failed;
  }catch(const std::exception&e){self.failed=true;self.error=e.what();return false;}catch(...){self.failed=true;self.error="unknown callback failure";return false;}
 }
 void begin(int p){position=p;counts.clear();for(auto&c:current)c.clear();writes=0;last_stage.clear();last_layer=-1;failed=false;error.clear();active=true;}
 const std::vector<float>& get(int l,const char*n,const Shape&ne){auto it=current[l].find(n);require(it!=current[l].end()&&it->second.ne==ne,"missing/mismatched mapped stage");return it->second.values;}
 void end(){
  active=false;require(!failed,error.c_str());require(writes==layers&&slots.size()==size_t(position+1),"incomplete KV write evidence");
  std::vector<std::string> missing;
  for(int l=0;l<layers;++l){
   for(auto n:{"attn_norm","Qcur_raw","Kcur_raw","Vcur_raw","Qcur_rope","Kcur_rope","kq","kq_soft_max","kqv","kqv_out","attn_out","ffn_inp","ffn_norm","ffn_up","ffn_gate","ffn_swiglu","ffn_down","layer_residual","mask_candidate"})if(counts[{l,n}]!=1)missing.push_back(std::to_string(l)+":"+n);
   if(counts[{l,"rms_unweighted"}]!=2)missing.push_back(std::to_string(l)+":rms_unweighted_pair");
   const auto&gate=get(l,"ffn_gate",{ff,1,1,1});const auto&up=get(l,"ffn_up",{ff,1,1,1});const auto&fused=get(l,"ffn_swiglu",{ff,1,1,1});
   auto silu=standalone_silu(gate);validate_swiglu(silu,up,fused);
   emit(event("silu_probe")+integer("pos",position)+integer("layer",l)+attr("origin","UPSTREAM_STANDALONE_CPU_KERNEL_ON_CAPTURED_GATE")+flag("observed_fused_intermediate",false)+flag("product_within_strict",true)+attr("f32le",hex(silu.data(),silu.size()*4))+"}");
   keys[l].push_back(get(l,"Kcur_rope",{head_dim,kv_heads,1,1}));vals[l].push_back(get(l,"Vcur_raw",{head_dim*kv_heads,1,1,1}));
   auto attn=validate_attention(get(l,"Qcur_rope",{head_dim,q_heads,1,1}),keys[l],vals[l],slots,get(l,"mask_candidate",{physical_ctx,1,1,1}),get(l,"kq",{physical_ctx,1,q_heads,1}),get(l,"kq_soft_max",{physical_ctx,1,q_heads,1}),get(l,"kqv",{head_dim,1,q_heads,1}),scale[l],bias[l]);
   emit(event("logical_attention")+integer("pos",position)+integer("layer",l)+array("slots",numbers(slots))+array("q_to_kv","[0,0,1,1,2,2,3,3]")+integer("logical_keys",slots.size())+attr("kq_f32le",hex(attn.logical_kq.data(),attn.logical_kq.size()*4))+attr("softmax_f32le",hex(attn.logical_softmax.data(),attn.logical_softmax.size()*4))+flag("masked_tail_zero",true)+flag("self_consistency_only",true)+"}");
  }
  for(auto n:{"result_norm","result_output","final_rms_unweighted"})if(counts[{-1,n}]!=1)missing.push_back(n);
  missing.push_back("independent_silu_equivalence_mask_gqa_precision_stage_review_required");
  std::string unresolved="[";for(const auto&s:missing){if(unresolved.size()>1)unresolved+=",";unresolved+=quote(s);}unresolved+="]";
  emit(event("trace_coverage")+integer("pos",position)+array("unresolved",unresolved)+attr("status","HOLD_REFERENCE")+"}");
 }
};
using Model=std::unique_ptr<llama_model,decltype(&llama_model_free)>;
using Context=std::unique_ptr<llama_context,decltype(&llama_free)>;
using Batch=std::unique_ptr<llama_batch_ext,decltype(&llama_batch_ext_free)>;
std::string piece(const llama_vocab*v,int id){std::vector<char>buf(1024);int n=llama_token_to_piece(v,id,buf.data(),int(buf.size()),0,false);require(n>=0&&n<=int(buf.size()),"piece bound or API failure");return std::string(buf.data(),size_t(n));}
std::vector<llama_token> tokenize(const llama_vocab*v,const std::string&s,bool special){std::vector<llama_token> ids(2048);int n=llama_tokenize(v,s.data(),int(s.size()),ids.data(),int(ids.size()),special,false);require(n>=0&&n<=int(ids.size()),"tokenizer bound or API failure");ids.resize(n);for(int id:ids)require(id>=0&&id<vocab_size,"invalid ID");return ids;}
void inventory(int fd,const std::string&path){
 ggml_context *native=nullptr;std::unique_ptr<gguf_context,decltype(&gguf_free)> gg(gguf_init_from_file(path.c_str(),{false,&native}),gguf_free);std::unique_ptr<ggml_context,decltype(&ggml_free)> ctx(native,ggml_free);require(gg&&ctx,"GGUF parse failure");require(gguf_get_version(gg.get())==3&&gguf_get_n_tensors(gg.get())==48,"wrong GGUF schema");
 auto roles=tensor_roles();size_t base=gguf_get_data_offset(gg.get()),alignment=gguf_get_alignment(gg.get()),total=0;require(base<=source_size&&alignment>0&&alignment<=4096&&base%alignment==0,"GGUF alignment");std::vector<std::pair<size_t,size_t>> intervals;
 for(int64_t i=0;i<48;++i){std::string name=gguf_get_tensor_name(gg.get(),i);auto it=roles.find(name);require(it!=roles.end(),"unknown or duplicate tensor role");auto ne=it->second;roles.erase(it);const auto*actual=gguf_get_tensor_ne(gg.get(),i);require(std::equal(ne.begin(),ne.end(),actual)&&gguf_get_tensor_type(gg.get(),i)==GGML_TYPE_F32,"tensor shape/type");size_t bytes=size_t(ne[0]*ne[1])*4,off=gguf_get_tensor_offset(gg.get(),i);require(off%alignment==0&&off<=source_size-base&&bytes<=source_size-base-off&&gguf_get_tensor_size(gg.get(),i)==bytes,"tensor range");intervals.push_back({base+off,base+off+bytes});auto *t=ggml_get_tensor(ctx.get(),name.c_str());require(t&&t->data&&t->type==GGML_TYPE_F32&&ggml_is_contiguous(t)&&ggml_nbytes(t)==bytes,"native F32 tensor invalid");
 std::vector<unsigned char> raw(bytes);require(pread(fd,raw.data(),bytes,off_t(base+off))==ssize_t(bytes),"short payload read");require(std::memcmp(raw.data(),t->data,bytes)==0,"native tensor differs from raw bytes");const auto *f=static_cast<const float*>(t->data);for(size_t j=0;j<bytes/4;++j)require(std::isfinite(f[j]),"nonfinite payload");total+=bytes;
 emit(event("tensor")+attr("role",name)+array("ne",numbers(ne))+integer("offset",base+off)+integer("size",bytes)+attr("f32le",hex(raw.data(),bytes))+flag("native_raw_equal",true)+"}");
 // Independent row-dot diagnostic, deterministic nonsymmetric input, not a graph-activation substitute.
 for(int64_t row:std::set<int64_t>{0,ne[1]/2,ne[1]-1}){double dot=0;for(int64_t col=0;col<ne[0];++col)dot+=double(f[row*ne[0]+col])*double((col%7)-3)/8.0;float rounded=float(dot);require(std::isfinite(rounded),"nonfinite independent row dot");emit(event("row_dot")+attr("role",name)+integer("row",row)+attr("input_formula","(col%7-3)/8")+attr("f32le",hex(&rounded,4))+"}");}}
 std::sort(intervals.begin(),intervals.end());for(size_t i=1;i<intervals.size();++i)require(intervals[i-1].second<=intervals[i].first,"overlapping tensors");require(roles.empty()&&total==1171200,"tensor inventory incomplete");emit(event("inventory_complete")+integer("count",48)+integer("payload_bytes",total)+"}");
}
Model model(const std::string&path,bool vocab_only){if(vocab_only)tokenizer_metadata(path);auto p=llama_model_default_params();p.n_gpu_layers=0;p.check_tensors=true;p.use_extra_bufts=false;p.load_mtp=false;p.kv_overrides=nullptr;p.tensor_buft_overrides=nullptr;p.vocab_only=vocab_only;p.no_alloc=false;Model m(llama_model_load_from_file(path.c_str(),p),llama_model_free);require(bool(m),"model load failed");const auto*v=llama_model_get_vocab(m.get());require(v&&llama_vocab_n_tokens(v)==512&&llama_vocab_bos(v)==1&&llama_vocab_eos(v)==2&&llama_vocab_get_add_bos(v)&&!llama_vocab_get_add_eos(v),"vocab profile mismatch");if(!vocab_only)require(llama_model_n_layer(m.get())==5&&llama_model_n_embd(m.get())==64&&llama_model_n_ctx_train(m.get())==128&&llama_model_n_head(m.get())==8&&llama_model_n_head_kv(m.get())==4,"model geometry mismatch");return m;}
Context context(llama_model*m,Trace*trace){auto p=llama_context_default_params();p.n_ctx=p.n_batch=p.n_ubatch=128;p.n_seq_max=1;p.n_threads=p.n_threads_batch=1;p.type_k=p.type_v=GGML_TYPE_F32;p.flash_attn_type=LLAMA_FLASH_ATTN_TYPE_DISABLED;p.attention_type=LLAMA_ATTENTION_TYPE_CAUSAL;p.ctx_type=LLAMA_CONTEXT_TYPE_DEFAULT;p.offload_kqv=p.op_offload=p.embeddings=false;p.rope_freq_base=p.rope_freq_scale=0;p.samplers=nullptr;p.n_samplers=0;if(trace){p.cb_eval=Trace::callback;p.cb_eval_user_data=trace;}
 Context c(llama_init_from_model(m,p),llama_free);require(bool(c),"context creation failed");auto n=llama_n_ctx(c.get()),seq=llama_n_ctx_seq(c.get());emit(event("context")+integer("requested",ctx_limit)+integer("logical_limit",ctx_limit)+integer("actual",n)+integer("actual_seq",seq)+integer("batch",llama_n_batch(c.get()))+integer("ubatch",llama_n_ubatch(c.get()))+integer("threads",llama_n_threads(c.get()))+integer("batch_threads",llama_n_threads_batch(c.get()))+attr("kv_requested","F32/F32")+flag("actual_kv_and_rope_require_host_log_review",true)+"}");
 // Contract addendum: upstream physical padding only; launch requires independent acceptance.
 require(admitted_context(n,seq)&&llama_n_batch(c.get())==128&&llama_n_ubatch(c.get())==128&&llama_n_seq_max(c.get())==1&&llama_n_threads(c.get())==1&&llama_n_threads_batch(c.get())==1,"HOLD_REFERENCE_CONTEXT_EFFECTIVE_MISMATCH");require(llama_memory_seq_pos_max(llama_get_memory(c.get()),0)==-1,"stale KV on context creation");return c;}
std::vector<float> decode(llama_context*c,const std::vector<llama_token>&ids,int start,Trace*trace){require(logical_range(start,ids.size()),"logical context horizon");Batch b(llama_batch_ext_init(c),llama_batch_ext_free);require(bool(b),"batch init failure");for(size_t j=0;j<ids.size();++j){int idx=llama_batch_ext_add_token(b.get(),0,ids[j]);llama_pos pos=start+int(j);require(idx==int(j)&&llama_batch_ext_set_pos(b.get(),idx,&pos)&&llama_batch_ext_set_output_logits(b.get(),idx,true),"batch explicit position/output failure");}if(trace){require(ids.size()==1,"trace expects single token");trace->begin(start);}int rc=llama_process(c,LLAMA_PROCESS_TYPE_DECODE,b.get());llama_synchronize(c);require(rc==0,"decode failed");if(trace)trace->end();int kv=llama_memory_seq_pos_max(llama_get_memory(c),0);require(kv==start+int(ids.size())-1&&llama_memory_seq_pos_min(llama_get_memory(c),0)==0,"KV position mismatch");std::vector<float> last;
 for(size_t j=0;j<ids.size();++j){const float*p=llama_get_logits_ith(c,int(j));require(p,"logits unavailable");last.assign(p,p+vocab_size);auto top=top3(last);emit(event("logits")+integer("pos",start+j)+integer("token",ids[j])+integer("kv_max_after_batch",kv)+array("top3",numbers(top))+attr("f32le",hex(last.data(),512*4))+"}");}return last;}
std::vector<llama_token> parse_ids(std::string s){std::vector<llama_token> v;std::istringstream in(s);int id;while(in>>id){require(id>=0&&id<512&&v.size()<128,"teacher ID limit");v.push_back(id);}require(in.eof()&&!v.empty(),"teacher schedule invalid");return v;}
std::string line(){std::string s;char c;while(std::cin.get(c)){if(c=='\n')return s;require(s.size()<2048,"oversized request line");s+=c;}throw std::runtime_error("missing request line");}
int numeral(const std::string&s,int lo,int hi){size_t i=0;int x=std::stoi(s,&i);require(i==s.size()&&x>=lo&&x<=hi,"invalid integer request");return x;}
void execute(int fd){struct stat st{};require(fstat(fd,&st)==0&&S_ISREG(st.st_mode)&&size_t(st.st_size)==source_size,"source descriptor/size mismatch");uint32_t one=1;require(*reinterpret_cast<unsigned char*>(&one)==1&&sizeof(float)==4&&std::numeric_limits<float>::is_iec559,"requires little-endian IEEE F32");std::string path="/proc/self/fd/"+std::to_string(fd);std::string mode=line();emit(event("header")+attr("schema","BCE21B1_CAPTURE_CANDIDATE_V2")+attr("mode",mode)+attr("status","NOT_CERTIFIED")+"}");if(mode=="inventory"){inventory(fd,path);return;}
 require(mode=="tokenizer"||mode=="trace"||mode=="trace-off"||mode=="prefix"||mode=="generate","unsupported capture mode");llama_backend_init();struct Backend{~Backend(){llama_backend_free();}} backend;require(!llama_supports_gpu_offload()&&!llama_supports_rpc(),"non-CPU backend detected");auto m=model(path,mode=="tokenizer");const auto*v=llama_model_get_vocab(m.get());
 if(mode=="tokenizer"){auto input=unhex(line());emit(event("tokenize")+attr("input_hex",hex(input.data(),input.size()))+array("with_special",numbers(tokenize(v,input,true)))+array("without_special",numbers(tokenize(v,input,false)))+flag("eligible_product_prompt",ascii_prompt(input))+"}");int nbyte=0;std::set<unsigned char> seen;for(int id=0;id<512;++id){auto p=piece(v,id);auto a=llama_vocab_get_attr(v,id);if(a&LLAMA_TOKEN_ATTR_BYTE){require(p.size()==1&&seen.insert(static_cast<unsigned char>(p[0])).second,"wrong byte piece map");++nbyte;}emit(event("piece")+integer("id",id)+integer("attr",a)+attr("raw_hex",hex(p.data(),p.size()))+flag("eog",llama_vocab_is_eog(v,id))+"}");}require(nbyte==256,"byte fallback inventory incomplete");return;}
 if(mode=="trace"||mode=="trace-off"||mode=="prefix"){auto ids=parse_ids(line());Trace t;if(mode=="prefix"){for(size_t i=1;i<=ids.size();++i){auto c=context(m.get(),nullptr);emit(event("prefix")+integer("length",i)+"}");decode(c.get(),std::vector<llama_token>(ids.begin(),ids.begin()+i),0,nullptr);}}else{auto c=context(m.get(),mode=="trace"?&t:nullptr);for(size_t i=0;i<ids.size();++i)decode(c.get(),{ids[i]},int(i),mode=="trace"?&t:nullptr);}return;}
 auto input=unhex(line());int cap=numeral(line(),1,8),cancel_at=numeral(line(),-1,136);if(!ascii_prompt(input)){emit(event("refusal")+attr("reason","UNSUPPORTED_PROMPT")+"}");return;}auto ids=tokenize(v,input,true);require(!ids.empty()&&ids[0]==1&&std::count(ids.begin(),ids.end(),1)==1&&std::count(ids.begin(),ids.end(),2)==0&&ids.size()<=128,"prompt profile mismatch");ByteState state;int evaluated=0;std::vector<float> logits;std::string end;Context c(nullptr,llama_free);auto cancelled=[&](){return cancel_at>=0&&evaluated+int(state.selected.size())>=cancel_at;};if(cancelled())end="CANCELLED";else if(ids.size()==128)end="CONTEXT_LIMIT";else{c=context(m.get(),nullptr);for(auto id:ids){if(cancelled()){end="CANCELLED";break;}logits=decode(c.get(),{id},evaluated,nullptr);++evaluated;}}
 while(end.empty()&&state.reason.empty()){if(cancelled()){end="CANCELLED";break;}if(int(state.selected.size())>=cap){end="TOKEN_LIMIT";break;}if(ids.size()+state.selected.size()>=128){end="CONTEXT_LIMIT";break;}int id=top3(logits)[0];auto p=piece(v,id);auto a=llama_vocab_get_attr(v,id);size_t prev=state.bytes.size();state.select(id,p,(a&LLAMA_TOKEN_ATTR_BYTE)!=0,id==llama_vocab_eos(v),(a&LLAMA_TOKEN_ATTR_NORMAL)!=0);std::string newly=state.bytes.substr(prev);emit(event("selection")+integer("index",state.selected.size()-1)+integer("id",id)+attr("raw_hex",hex(p.data(),p.size()))+attr("emitted_hex",hex(newly.data(),newly.size()))+"}");if(!state.reason.empty())break;if(cancelled()){end="CANCELLED";break;}if(int(state.selected.size())>=cap){end="TOKEN_LIMIT";break;}if(ids.size()+state.selected.size()>=128){end="CONTEXT_LIMIT";break;}logits=decode(c.get(),{id},evaluated,nullptr);++evaluated;}
 state.finish(end.empty()?"TOKEN_LIMIT":end);emit(event("generation")+array("prompt_ids",numbers(ids))+array("selected_ids",numbers(state.selected))+array("emitted_ids",numbers(state.emitted))+attr("emitted_hex",hex(state.bytes.data(),state.bytes.size()))+attr("stop_reason",state.reason)+integer("evaluated",evaluated)+integer("kv_positions",c?llama_memory_seq_pos_max(llama_get_memory(c.get()),0)+1:0)+integer("unemitted_byte_count",state.pending.size())+integer("terminal_selection_count",state.terminal)+"}");
}
}
int main(int argc,char**argv){try{if(argc==2&&std::string(argv[1])=="--describe"){std::cout<<"BCE21B1_CAPTURE_CANDIDATE_V2 / NOT_CERTIFIED / no model executed\n";return 0;}if(argc==2&&std::string(argv[1])=="--contract-probe"){contract_probe();return 0;}require(argc==3&&std::string(argv[1])=="--evaluator-fd","use evaluator-controlled launcher; no automatic execution");int fd=numeral(argv[2],3,1024);execute(fd);emit(event("end")+attr("status","CAPTURE_ONLY_HOLD_REFERENCE")+"}");return 0;}catch(const std::exception&e){try{emit(event("error")+attr("status","HOLD_REFERENCE")+attr("reason",e.what())+"}");}catch(...){}return 2;}}
