#pragma once
#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include <bcrypt.h>
#include <io.h>
#include <fcntl.h>
#include <cstdio>
#include <cstdint>
#include <string>
#include <vector>
#include <stdexcept>
#include <memory>
#include <limits>
#include "gguf.h"
#include "llama.h"
namespace win_o2 {
inline void require(bool v,const char* why){if(!v)throw std::runtime_error(why);}
struct Handle {HANDLE h; explicit Handle(HANDLE x):h(x){} ~Handle(){if(h&&h!=INVALID_HANDLE_VALUE)CloseHandle(h);} Handle(const Handle&)=delete;};
inline HANDLE parse_handle(const std::string&s){
 require(!s.empty()&&s.size()<=20&&s.find_first_not_of("0123456789")==std::string::npos,"bad handle syntax");
 size_t n=0; auto x=std::stoull(s,&n);require(n==s.size()&&x>0&&x<=std::numeric_limits<uintptr_t>::max(),"bad handle");
 return reinterpret_cast<HANDLE>(static_cast<uintptr_t>(x));
}
inline BY_HANDLE_FILE_INFORMATION info(HANDLE h){
 BY_HANDLE_FILE_INFORMATION i{};require(GetFileType(h)==FILE_TYPE_DISK&&GetFileInformationByHandle(h,&i),"file identity");
 require(!(i.dwFileAttributes&(FILE_ATTRIBUTE_REPARSE_POINT|FILE_ATTRIBUTE_DIRECTORY))&&i.nNumberOfLinks==1,"unsafe file");
 return i;
}
inline uint64_t size(const BY_HANDLE_FILE_INFORMATION&i){return (uint64_t(i.nFileSizeHigh)<<32)|i.nFileSizeLow;}
inline bool same(const BY_HANDLE_FILE_INFORMATION&a,const BY_HANDLE_FILE_INFORMATION&b){
 return a.dwVolumeSerialNumber==b.dwVolumeSerialNumber&&a.nFileIndexHigh==b.nFileIndexHigh&&a.nFileIndexLow==b.nFileIndexLow&&size(a)==size(b)&&a.nNumberOfLinks==b.nNumberOfLinks&&a.dwFileAttributes==b.dwFileAttributes&&CompareFileTime(&a.ftLastWriteTime,&b.ftLastWriteTime)==0;
}
inline std::string hash(FILE*f,uint64_t count){
 require(_fseeki64(f,0,SEEK_SET)==0,"rewind");
 BCRYPT_ALG_HANDLE alg=nullptr;require(BCryptOpenAlgorithmProvider(&alg,BCRYPT_SHA256_ALGORITHM,nullptr,0)==0,"hash provider");
 struct A{BCRYPT_ALG_HANDLE h;~A(){BCryptCloseAlgorithmProvider(h,0);}} ac{alg};
 DWORD len=0,n=0;require(BCryptGetProperty(alg,BCRYPT_OBJECT_LENGTH,reinterpret_cast<PUCHAR>(&len),sizeof(len),&n,0)==0&&len>0,"hash size");
 std::vector<unsigned char> obj(len),buf(65536);BCRYPT_HASH_HANDLE h=nullptr;
 require(BCryptCreateHash(alg,&h,obj.data(),len,nullptr,0,0)==0,"hash init");
 struct B{BCRYPT_HASH_HANDLE h;~B(){BCryptDestroyHash(h);}} hc{h};
 while(count){size_t want=static_cast<size_t>(count<buf.size()?count:buf.size());size_t got=fread(buf.data(),1,want,f);require(got==want,"short read");require(BCryptHashData(h,buf.data(),static_cast<ULONG>(got),0)==0,"hash update");count-=got;}
 require(fgetc(f)==EOF&&feof(f)&&!ferror(f),"file length changed");unsigned char digest[32]{};
 require(BCryptFinishHash(h,digest,32,0)==0,"hash finish");
 const char* hex="0123456789abcdef";std::string s;for(auto b:digest){s+=hex[b>>4];s+=hex[b&15];}
 clearerr(f);require(_fseeki64(f,0,SEEK_SET)==0,"rewind after hash");return s;
}
class Source {
 std::unique_ptr<FILE,decltype(&fclose)> f_{nullptr,fclose};
 BY_HANDLE_FILE_INFORMATION original_{};
 std::string expected_;
public:
 Source(HANDLE inherited,uint64_t expected_size,const std::string& expected):expected_(expected){
  original_=info(inherited);require(size(original_)==expected_size&&expected.size()==64,"source length/hash contract");
  HANDLE h=nullptr;require(DuplicateHandle(GetCurrentProcess(),inherited,GetCurrentProcess(),&h,GENERIC_READ,FALSE,0),"read-only duplicate");
  Handle guard(h);require(same(original_,info(h)),"duplicate identity");
  int fd=_open_osfhandle(reinterpret_cast<intptr_t>(h),_O_RDONLY|_O_BINARY);
  require(fd>=0,"CRT descriptor");guard.h=nullptr;
  FILE* f=_fdopen(fd,"rb");if(!f){_close(fd);throw std::runtime_error("CRT stream");}
  f_.reset(f);require(setvbuf(f,nullptr,_IONBF,0)==0,"unbuffered source");
  verify();
 }
 FILE* stream(){require(_fseeki64(f_.get(),0,SEEK_SET)==0,"source rewind");return f_.get();}
 void verify(){auto h=reinterpret_cast<HANDLE>(_get_osfhandle(_fileno(f_.get())));require(same(original_,info(h))&&hash(f_.get(),size(original_))==expected_&&same(original_,info(h)),"source identity or SHA changed");}
};
inline void fixture_probe(const std::string&arg){
 Source s(parse_handle(arg),32,"a3718c7940c34ff91a906d0758debb656aed43d1aa8b23b99f67cb106cdbc881");
 std::unique_ptr<gguf_context,decltype(&gguf_free)> g(gguf_init_from_file_ptr(s.stream(),{true,nullptr}),gguf_free);
 require(g&&gguf_get_version(g.get())==3&&gguf_get_n_tensors(g.get())==0&&gguf_get_n_kv(g.get())==0,"fixture metadata");s.verify();
}
// Production C++ route is linked but no command admits it: independent owner/evaluator
// gates must integrate and authorize it separately. The source must outlive the model.
// No pathname reopening, mmap, direct I/O, context or forward is used here.
inline llama_model* load_model(Source&s,bool vocab_only){
 s.verify();auto p=llama_model_default_params();p.n_gpu_layers=0;p.vocab_only=vocab_only;p.check_tensors=true;
 p.load_mode=LLAMA_LOAD_MODE_NONE;p.use_extra_bufts=false;p.load_mtp=false;
 p.kv_overrides=nullptr;p.tensor_buft_overrides=nullptr;
 std::unique_ptr<llama_model,decltype(&llama_model_free)> m(llama_model_load_from_file_ptr(s.stream(),p),llama_model_free);
 require(bool(m),"handle model load failed");s.verify();return m.release();
}
}
