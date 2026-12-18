#include "capture_contract.hpp"
#include <iostream>
using namespace ref21;
int main(){
 int n=0;
 auto check=[&](bool ok){require(ok,"fixture failed");++n;};
 auto refuse=[&](auto f){try{f();}catch(const std::runtime_error&){++n;return;}throw std::runtime_error("expected refusal");};
 check(admitted_context(256,256));check(!admitted_context(128,128));check(!admitted_context(256,128));check(!admitted_context(512,512));
 check(logical_range(0,128));check(logical_range(127,1));check(!logical_range(128,1));check(!logical_range(127,2));check(!logical_range(-1,1));check(!logical_range(0,0));check(!logical_range(0,SIZE_MAX));
 for(int h=0;h<8;++h)check(group(h)==h/2);
 refuse([]{group(-1);});refuse([]{group(8);});
 std::vector<int> slots;append_slot(slots,0,17);append_slot(slots,1,3);check(slots==std::vector<int>{17,3});
 refuse([&]{append_slot(slots,2,17);});refuse([&]{append_slot(slots,2,256);});refuse([&]{append_slot(slots,3,5);});
 auto mask=std::vector<float>(256,-std::numeric_limits<float>::infinity());mask[17]=mask[3]=0;validate_mask(mask,slots);++n;
 auto bad=mask;bad[200]=0;refuse([&]{validate_mask(bad,slots);});bad=mask;bad[3]=-0.0f;refuse([&]{validate_mask(bad,slots);});bad=mask;bad[17]=1;refuse([&]{validate_mask(bad,slots);});refuse([&]{validate_mask(mask,{17,17});});
 std::vector<float> q(64,0),s(2048,0),p(2048,0),out(64,0);
 std::vector<std::vector<float>> k(2,std::vector<float>(32)),v(2,std::vector<float>(32));
 for(int h=0;h<8;++h)q[h*8]=1;
 float scale=1/std::sqrt(8.0f);
 for(int h=0;h<4;++h){k[0][h*8]=float(h+1);k[1][h*8]=float(2*h+3);v[0][h*8]=float(h+5);v[1][h*8]=float(h+9);}
 for(int h=0;h<8;++h){int g=h/2;s[h*256+17]=k[0][g*8];s[h*256+3]=k[1][g*8];float x=1/(1+std::exp((s[h*256+3]-s[h*256+17])*scale));p[h*256+17]=x;p[h*256+3]=1-x;out[h*8]=x*v[0][g*8]+(1-x)*v[1][g*8];}
 auto calculate=[&](){return validate_attention(q,k,v,slots,mask,s,p,out,scale,0);};auto r=calculate();check(r.logical_kq.size()==16&&r.logical_kq[0]==1&&r.logical_kq[1]==3&&r.logical_kq[4]==2);
 s[2*256+17]+=1;refuse(calculate);s[2*256+17]-=1;
 p[200]=0.1f;refuse(calculate);p[200]=0;
 out[16]+=1;refuse(calculate);out[16]-=1;
 p[17]+=0.01f;refuse(calculate);p[17]-=0.01f;
 scale=1;refuse(calculate);scale=1/std::sqrt(8.0f);
 std::vector<float> si(172,2),up(172,3),f(172,6);validate_swiglu(si,up,f);++n;f[171]=6.01f;refuse([&]{validate_swiglu(si,up,f);});refuse([&]{validate_swiglu({2},up,f);});
 refuse([]{strict_match(0,strict_abs,"limit");});refuse([]{strict_match(0,std::numeric_limits<double>::quiet_NaN(),"nan");});
 std::cout<<n<<" focused contract assertions PASS\n";
}
