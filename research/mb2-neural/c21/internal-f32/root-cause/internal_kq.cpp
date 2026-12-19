// Development-only public case, separate executable; no evaluator or freeze entry.
// Only fixed public diagnostic prompt; no hidden cases, no independent verdict.
#include "llama.h"
#include "ggml.h"
#include "ggml-backend.h"
#include "../../reference-capture/capture_core.hpp"
#include <iostream>
#include <memory>
#include <sys/stat.h>
#include <unistd.h>
using namespace ref21;
namespace {
constexpr int N=256;
std::string op(const ggml_tensor*t){switch(t->op){case GGML_OP_MUL_MAT:return"MATMUL";case GGML_OP_ADD:return"ADD";case GGML_OP_MUL:return"MUL";case GGML_OP_ROPE:return"ROPE";case GGML_OP_RMS_NORM:return"RMS";case GGML_OP_SOFT_MAX:return"SOFTMAX";case GGML_OP_GLU:return"GLU";case GGML_OP_CONT:return"CONT";default:return ggml_op_name(t->op);}}
float at(ggml_tensor*t,size_t a,size_t b,size_t c){
 require(t&&t->data&&t->buffer&&t->type==GGML_TYPE_F32&&ggml_backend_buffer_is_host(t->buffer)&&t->nb[0]==4,"F32 host operand");
 require(a<size_t(t->ne[0])&&b<size_t(t->ne[1])&&c<size_t(t->ne[2]),"operand coordinate");
 size_t off=a*t->nb[0]+b*t->nb[1]+c*t->nb[2];require(off+4<=ggml_nbytes(t),"operand span");
 float f;ggml_backend_tensor_get(t,&f,off,4);require(std::isfinite(f),"operand finite");return f;
}
std::vector<float> snap(ggml_tensor*t){
 require(t&&t->ne[3]==1&&ggml_nelements(t)<=2048,"stage shape bound");
 std::vector<float> a;for(int64_t c=0;c<t->ne[2];++c)for(int64_t b=0;b<t->ne[1];++b)for(int64_t d=0;d<t->ne[0];++d)a.push_back(at(t,d,b,c));return a;
}
struct Capture {
 int pos=0,writes=0;std::vector<int> slots;std::array<bool,5> seen{};bool failed=false;std::string error;
 std::map<std::pair<int,std::string>,int> counts;
 void stage_out(ggml_tensor*t,const Stage&st){
  int ord=++counts[{st.layer,st.name}];auto v=snap(t);
  std::cout<<"{\"event\":\"stage\",\"pos\":"<<pos<<",\"layer\":"<<st.layer<<",\"stage\":"<<quote(st.name)<<",\"ordinal\":"<<ord<<",\"ne\":"<<numbers(std::array<int64_t,4>{t->ne[0],t->ne[1],t->ne[2],t->ne[3]})<<",\"f32le\":"<<quote(hex(v.data(),v.size()*4))<<"}\n";
 }
 static bool cb(ggml_tensor*t,bool ask,void*data) noexcept {
  auto&c=*static_cast<Capture*>(data);
  try {
   if(c.failed)return false;
   if(t->op==GGML_OP_SET_ROWS && t->src[1] && std::string(ggml_get_name(t->src[1]))=="attn_inp_k_idxs"){
    if(ask){auto*i=t->src[1];require(i->type==GGML_TYPE_I64&&ggml_nelements(i)==1&&i->nb[0]==8&&i->data&&i->buffer&&ggml_backend_buffer_is_host(i->buffer),"slot input");int64_t slot=-1;ggml_backend_tensor_get(i,&slot,0,8);require(slot>=0&&slot<N,"slot range");
     if(c.writes==0){require(std::find(c.slots.begin(),c.slots.end(),slot)==c.slots.end(),"duplicate physical slot");c.slots.push_back(int(slot));}
     else require(c.slots.back()==slot,"layer slot disagreement");++c.writes; }
    return true;
   }
   auto name=std::string(ggml_get_name(t));auto st=stage(name,op(t));
   if(st.layer>=0&&st.layer<=1&&!st.name.empty()&&st.name!="kq"&&st.name!="kq_soft_max"){
    if(ask)return true;c.stage_out(t,st);return true;
   }
   if(t->op!=GGML_OP_MUL_MAT||name.size()!=4||name.substr(0,3)!="kq-"||name[3]<'0'||name[3]>'4')return !ask;
   if(ask)return true;
   int l=name[3]-'0';require(!c.seen[l]&&int(c.slots.size())==c.pos+1,"missing slot or duplicate kq");
   require(t->type==GGML_TYPE_F32&&t->data&&t->buffer&&ggml_backend_buffer_is_host(t->buffer)&&t->ne[0]==N&&t->ne[1]==1&&t->ne[2]==8&&t->ne[3]==1&&t->nb[0]==4,"KQ F32 geometry");
   require(t->src[0]&&t->src[1]&&t->src[0]->type==GGML_TYPE_F32&&t->src[1]->type==GGML_TYPE_F32,"KQ operand precision");
   std::vector<unsigned char> raw(ggml_nbytes(t));require(raw.size()<=262144,"KQ bound");ggml_backend_tensor_get(t,raw.data(),0,raw.size());
   std::vector<float> logical;for(int h=0;h<8;++h)for(auto slot:c.slots){size_t off=h*t->nb[2]+slot*t->nb[0];require(off+4<=raw.size(),"KQ stride");float v;std::memcpy(&v,raw.data()+off,4);require(std::isfinite(v),"nonfinite KQ");logical.push_back(v);}
   if(l==1){
    auto*k=t->src[0];auto*q=t->src[1];require(k->ne[0]==8&&k->ne[1]==N&&k->ne[2]==4&&k->ne[3]==1&&q->ne[0]==8&&q->ne[1]==1&&q->ne[2]==8&&q->ne[3]==1,"KQ actual operand shape");
    std::vector<float> kv,qv;for(int d=0;d<8;++d)qv.push_back(at(q,d,0,6));for(auto slot:c.slots)for(int d=0;d<8;++d)kv.push_back(at(k,d,slot,3));
    std::cout<<"{\"event\":\"operand\",\"pos\":"<<c.pos<<",\"layer\":1,\"head\":6,\"q\":"<<quote(hex(qv.data(),qv.size()*4))<<",\"k\":"<<quote(hex(kv.data(),kv.size()*4))<<"}\n";
   }
   c.seen[l]=true;
   std::cout<<"{\"event\":\"kq\",\"pos\":"<<c.pos<<",\"layer\":"<<l<<",\"slots\":"<<numbers(c.slots)<<",\"f32le\":"<<quote(hex(logical.data(),logical.size()*4))<<"}\n";
   return true;
  }catch(const std::exception&e){c.failed=true;c.error=e.what();return false;}catch(...){c.failed=true;c.error="callback failure";return false;}
 }
};
int exec(int fd){
 struct stat st{};require(fstat(fd,&st)==0&&S_ISREG(st.st_mode)&&st.st_size==1185376,"exact source shape");
 llama_backend_init();struct B{~B(){llama_backend_free();}} backend;require(!llama_supports_gpu_offload()&&!llama_supports_rpc(),"CPU only");
 auto mp=llama_model_default_params();mp.n_gpu_layers=0;mp.check_tensors=true;mp.use_extra_bufts=false;mp.load_mtp=false;mp.vocab_only=false;mp.no_alloc=false;mp.kv_overrides=nullptr;mp.tensor_buft_overrides=nullptr;
 std::unique_ptr<llama_model,decltype(&llama_model_free)> m(llama_model_load_from_file(("/proc/self/fd/"+std::to_string(fd)).c_str(),mp),llama_model_free);
 require(bool(m)&&llama_model_n_layer(m.get())==5&&llama_model_n_embd(m.get())==64&&llama_model_n_ctx_train(m.get())==128&&llama_model_n_head(m.get())==8&&llama_model_n_head_kv(m.get())==4,"model geometry");
 auto*v=llama_model_get_vocab(m.get());require(v&&llama_vocab_n_tokens(v)==512&&llama_vocab_bos(v)==1&&llama_vocab_eos(v)==2,"vocab");
 std::string prompt="A cat @ home";std::vector<llama_token> ids(128);int n=llama_tokenize(v,prompt.data(),int(prompt.size()),ids.data(),int(ids.size()),true,false);require(n==10,"fixed case tokens");ids.resize(n);
 Capture cap;auto p=llama_context_default_params();p.n_ctx=p.n_batch=p.n_ubatch=128;p.n_seq_max=1;p.n_threads=p.n_threads_batch=1;p.type_k=p.type_v=GGML_TYPE_F32;p.flash_attn_type=LLAMA_FLASH_ATTN_TYPE_DISABLED;p.attention_type=LLAMA_ATTENTION_TYPE_CAUSAL;p.ctx_type=LLAMA_CONTEXT_TYPE_DEFAULT;p.offload_kqv=p.op_offload=p.embeddings=false;p.rope_freq_base=p.rope_freq_scale=0;p.samplers=nullptr;p.n_samplers=0;p.cb_eval=Capture::cb;p.cb_eval_user_data=&cap;
 std::unique_ptr<llama_context,decltype(&llama_free)> c(llama_init_from_model(m.get(),p),llama_free);
 require(bool(c)&&llama_n_ctx(c.get())==N&&llama_n_ctx_seq(c.get())==N&&llama_n_threads(c.get())==1&&llama_n_threads_batch(c.get())==1,"native context profile");
 std::cout<<"{\"event\":\"header\",\"status\":\"INTERNAL_NOT_CERTIFIED\",\"ids\":"<<numbers(ids)<<",\"physical_context\":"<<N<<"}\n";
 for(int i=0;i<2;++i){
  cap.pos=i;cap.writes=0;cap.seen.fill(false);cap.counts.clear();
  std::unique_ptr<llama_batch_ext,decltype(&llama_batch_ext_free)> b(llama_batch_ext_init(c.get()),llama_batch_ext_free);require(bool(b),"batch");
  llama_pos pos=i;int idx=llama_batch_ext_add_token(b.get(),0,ids[i]);require(idx==0&&llama_batch_ext_set_pos(b.get(),idx,&pos)&&llama_batch_ext_set_output_logits(b.get(),idx,true),"batch position");
  auto rc=llama_process(c.get(),LLAMA_PROCESS_TYPE_DECODE,b.get());llama_synchronize(c.get());require(!cap.failed,cap.error.c_str());require(rc==0&&cap.writes==5&&std::all_of(cap.seen.begin(),cap.seen.end(),[](bool v){return v;}),"decode/trace incomplete");
  require(llama_memory_seq_pos_max(llama_get_memory(c.get()),0)==i&&llama_memory_seq_pos_min(llama_get_memory(c.get()),0)==0,"KV positions");
  auto*logit=llama_get_logits_ith(c.get(),0);require(logit,"logits");std::vector<float> a(logit,logit+512);auto rank=top3(a);
  std::cout<<"{\"event\":\"logits\",\"pos\":"<<i<<",\"f32le\":"<<quote(hex(a.data(),a.size()*4))<<",\"top3\":"<<numbers(rank)<<"}\n";
 }
 std::cout<<"{\"event\":\"end\",\"status\":\"INTERNAL_NOT_CERTIFIED\"}\n";return 0;
}
}
int main(int argc,char**argv){try{
 if(argc==2&&std::string(argv[1])=="--describe"){std::cout<<"BCE C21 INTERNAL KQ ROOT CAUSE / NOT_CERTIFIED\n";return 0;}
 require(argc==3&&std::string(argv[1])=="--internal-source-fd","internal public-case FD only");
 std::string s=argv[2];require(!s.empty()&&s.size()<=4&&s.find_first_not_of("0123456789")==std::string::npos,"FD argument");int fd=std::stoi(s);require(fd>=3&&fd<=1024,"FD bound");return exec(fd);
 }catch(const std::exception&e){std::cerr<<"INTERNAL_REFUSED "<<e.what()<<"\n";return 2;}}
