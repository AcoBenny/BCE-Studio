#include "capture_core.hpp"
#include <iostream>
using namespace ref21;
int main(){int n=0; auto check=[&](bool ok){if(!ok)throw std::runtime_error("fixture failed");++n;};
check(hex("\0\xff",2)=="00ff"&&unhex("00ff")==std::string("\0\xff",2));
try{unhex("0g");throw 0;}catch(const std::runtime_error&){++n;}
std::vector<float>a(512,0);a[4]=2;a[3]=2;check(top3(a)==std::array<int,3>{3,4,0});a[0]=std::numeric_limits<float>::quiet_NaN();try{top3(a);throw 0;}catch(const std::runtime_error&){++n;}
check(ascii_prompt("A B")&&!ascii_prompt(" A")&&!ascii_prompt("A  B")&&!ascii_prompt("<s>")&&!ascii_prompt("a\n"));
ByteState b;b.select(1,"x",true,false,false);b.select(2,"",false,true,false);b.finish("TOKEN_LIMIT");check(b.reason=="EOS"&&b.bytes=="x"&&b.terminal==1);
ByteState c;c.select(3,"\xc2",true,false,false);c.select(4,"\xa2",true,false,false);c.finish("TOKEN_LIMIT");check(c.reason=="UNSUPPORTED_PIECE"&&c.pending.size()==2&&c.emitted.empty());
ByteState d;d.select(3,"\xc2",true,false,false);d.finish("CONTEXT_LIMIT");check(d.reason=="UNSUPPORTED_PIECE"&&d.pending.size()==1);
ByteState e;e.select(3,"\xc2",true,false,false);e.finish("CANCELLED");check(e.reason=="CANCELLED"&&e.pending.size()==1);
ByteState f;f.select(3,"\xc2",true,false,false);f.select(2,"",false,true,false);f.finish("TOKEN_LIMIT");check(f.reason=="UNSUPPORTED_PIECE"&&f.terminal==1);
ByteState g;g.select(3,"\xff",true,false,false);g.finish("TOKEN_LIMIT");check(g.reason=="UNSUPPORTED_PIECE"&&g.pending.size()==1);
check(stage("Qcur-2","MATMUL").name=="Qcur_raw"&&stage("Qcur-2","ROPE").name=="Qcur_rope"&&stage("Qcur-2","RESHAPE").name.empty());
check(stage("ffn_out-4","MATMUL").name=="ffn_down"&&stage("l_out-4","ADD").name=="layer_residual"&&stage("ffn_out-4","ADD").name=="layer_residual");
check(stage("result_output","MATMUL").layer==-1&&stage("kq-9","MATMUL").name.empty());
for(int i=0;i<256;++i){ByteState q;q.select(i,std::string(1,char(i)),true,false,false);q.finish("TOKEN_LIMIT");check(i>=32&&i<=126?q.emitted.size()==1&&q.bytes.size()==1&&q.reason=="TOKEN_LIMIT":q.pending.size()==1&&q.emitted.empty()&&q.reason=="UNSUPPORTED_PIECE");}
ByteState uv;uv.select(5,"\xe0",true,false,false);uv.select(6,"\x80",true,false,false);check(uv.reason=="UNSUPPORTED_PIECE"&&uv.pending.size()==2);
ByteState sp;sp.select(0,"",false,false,false);sp.finish("TOKEN_LIMIT");check(sp.reason=="UNSUPPORTED_SPECIAL"&&sp.terminal==1);
const auto r=tensor_roles();size_t sz=0;for(auto &x:r)sz+=x.second[0]*x.second[1]*4;check(r.size()==48&&sz==1171200);
std::cout<<n<<" model-free core assertions PASS\n";}
