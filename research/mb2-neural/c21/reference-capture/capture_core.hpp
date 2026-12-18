#pragma once
// Model-free evidence primitives. No BCE code, expected tensors or hidden cases.
#include <algorithm>
#include <array>
#include <cmath>
#include <cstdint>
#include <cstring>
#include <limits>
#include <map>
#include <stdexcept>
#include <string>
#include <vector>
namespace ref21 {
constexpr int vocab_size=512, ctx_limit=128, layers=5, width=64, ff=172;
inline void require(bool p,const char *why){if(!p)throw std::runtime_error(why);}
inline std::string hex(const void *p,size_t n){ static const char digits[]="0123456789abcdef"; const auto *b=static_cast<const unsigned char*>(p); std::string out;out.reserve(n*2);for(size_t i=0;i<n;++i){out+=digits[b[i]>>4];out+=digits[b[i]&15];}return out; }
inline std::string unhex(const std::string&s){ require(s.size()%2==0&&s.size()<=2048,"bad hex length");auto v=[](char c){if(c>='0'&&c<='9')return c-'0';if(c>='a'&&c<='f')return c-'a'+10;throw std::runtime_error("bad hex digit");};std::string b;for(size_t i=0;i<s.size();i+=2)b+=char((v(s[i])<<4)|v(s[i+1]));return b; }
inline std::string quote(const std::string&s){std::string o="\"";for(unsigned char c:s){if(c=='"'||c=='\\'){o+='\\';o+=char(c);}else if(c<32||c>=127){o+="\\u00"+hex(&c,1);}else o+=char(c);}return o+'"';}
template<class T>std::string numbers(const T&a){std::string s="[";bool first=true;for(auto v:a){if(!first)s+=",";first=false;s+=std::to_string(v);}return s+"]";}
inline std::array<int,3> top3(const std::vector<float>&v){require(v.size()==vocab_size,"logits count");std::vector<int> ids(v.size());for(size_t i=0;i<v.size();++i){require(std::isfinite(v[i]),"nonfinite logits");ids[i]=int(i);}std::partial_sort(ids.begin(),ids.begin()+3,ids.end(),[&](int a,int b){return v[a]==v[b]?a<b:v[a]>v[b];});return {ids[0],ids[1],ids[2]};}
inline bool ascii_prompt(const std::string&s){if(s.empty()||s.size()>256||s.front()==' '||s.back()==' '||s.find("  ")!=std::string::npos||s.find('<')!=std::string::npos||s.find('>')!=std::string::npos)return false;return std::all_of(s.begin(),s.end(),[](unsigned char b){return b>=32&&b<=126;});}
// UTF-8 is only tracked to classify refusals; non-ASCII is never emitted.
struct ByteState {
 std::vector<int> selected,emitted,pending;std::string bytes,fragment,reason;int terminal=0,needed=0;
 void select(int id,const std::string&piece,bool byte,bool eos,bool normal){
  require(reason.empty(),"selection after stop"); selected.push_back(id);
  if(eos){++terminal;reason=pending.empty()?"EOS":"UNSUPPORTED_PIECE";return;}
  if(!byte){if(!pending.empty()){++terminal;reason="UNSUPPORTED_PIECE";return;}if(!normal){++terminal;reason="UNSUPPORTED_SPECIAL";return;}if(piece.empty()||!std::all_of(piece.begin(),piece.end(),[](unsigned char x){return x>=32&&x<=126;})){++terminal;reason="UNSUPPORTED_PIECE";return;}emitted.push_back(id);bytes+=piece;return;}
  pending.push_back(id);if(piece.size()!=1){reason="UNSUPPORTED_PIECE";return;}unsigned char x=piece[0];
  if(fragment.empty()){if(x<128){if(x<32||x>126){reason="UNSUPPORTED_PIECE";return;}emitted.push_back(id);bytes+=piece;pending.clear();return;}needed=x>=0xc2&&x<=0xdf?2:x>=0xe0&&x<=0xef?3:x>=0xf0&&x<=0xf4?4:0;if(!needed){reason="UNSUPPORTED_PIECE";return;}}
  else if(x<0x80||x>0xbf||(fragment.size()==1&&((static_cast<unsigned char>(fragment[0])==0xe0&&x<0xa0)||(static_cast<unsigned char>(fragment[0])==0xed&&x>0x9f)||(static_cast<unsigned char>(fragment[0])==0xf0&&x<0x90)||(static_cast<unsigned char>(fragment[0])==0xf4&&x>0x8f)))){reason="UNSUPPORTED_PIECE";return;}
  fragment+=piece;if(int(fragment.size())>=needed)reason="UNSUPPORTED_PIECE";
 }
 void finish(const std::string&why){if(reason.empty())reason=(!pending.empty()&&(why=="TOKEN_LIMIT"||why=="CONTEXT_LIMIT"))?"UNSUPPORTED_PIECE":why;require(selected.size()==emitted.size()+pending.size()+size_t(terminal),"selection accounting");}
};
// Proposal from pinned source names and op identity, never name-only mapping.
struct Stage { std::string name;int layer; };
inline Stage stage(const std::string&label,const std::string&op){
 auto p=label.rfind('-');std::string n=label;int l=-1;
 if(p!=std::string::npos&&p+2==label.size()&&label[p+1]>='0'&&label[p+1]<'0'+layers){l=label[p+1]-'0';n=label.substr(0,p);}
 if(l<0){if(n=="result_norm"&&op=="MUL")return{n,l};if(n=="result_output"&&op=="MATMUL")return{n,l};if(n=="norm"&&op=="RMS")return{"final_rms_unweighted",l};return{"",-1};}
 if((n=="Qcur"||n=="Kcur"||n=="Vcur")&&op=="MATMUL")return{n+"_raw",l};
 if((n=="Qcur"||n=="Kcur")&&op=="ROPE")return{n+"_rope",l};
 if(n=="norm"&&op=="RMS")return{"rms_unweighted",l};
 if((n=="attn_norm"||n=="ffn_norm")&&op=="MUL")return{n,l};
 if((n=="kq"||n=="kqv"||n=="attn_out"||n=="ffn_gate"||n=="ffn_up")&&op=="MATMUL")return{n,l};
 if(n=="kq_soft_max"&&op=="SOFTMAX")return{n,l};
 if(n=="kqv_out"&&op=="CONT")return{n,l};
 if(n=="ffn_inp"&&op=="ADD")return{n,l};
 if(n=="ffn_swiglu"&&op=="GLU")return{n,l};
 if(n=="ffn_silu"&&op=="SILU")return{n,l};
 if(n=="ffn_out"&&op=="MATMUL")return{"ffn_down",l};
 if((n=="l_out"||n=="ffn_out")&&op=="ADD")return{"layer_residual",l};
 return{"",-1};
}
using Shape=std::array<int64_t,4>;
inline std::map<std::string,Shape> tensor_roles(){std::map<std::string,Shape> r={{"token_embd.weight",{64,512,1,1}},{"output.weight",{64,512,1,1}},{"output_norm.weight",{64,1,1,1}}};for(int i=0;i<layers;++i){std::string p="blk."+std::to_string(i)+".";for(auto n:{"attn_norm.weight","ffn_norm.weight"})r[p+n]={64,1,1,1};for(auto n:{"attn_q.weight","attn_output.weight"})r[p+n]={64,64,1,1};for(auto n:{"attn_k.weight","attn_v.weight"})r[p+n]={64,32,1,1};for(auto n:{"ffn_gate.weight","ffn_up.weight"})r[p+n]={64,172,1,1};r[p+"ffn_down.weight"]={172,64,1,1};}return r;}
}
