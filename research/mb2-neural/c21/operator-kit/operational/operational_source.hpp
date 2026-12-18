#pragma once
#include "../windows-native/handle_source.hpp"
#include <aclapi.h>
#include <psapi.h>
#include <sstream>
#include <map>
#include <set>
#include <algorithm>
#include <cwctype>
namespace operational {
using win_o2::require;
using win_o2::Handle;
inline constexpr const char *source_sha="047bf46455a544931cff6fef14d7910154c56afbc23ab1c5e56a72e69912c04b";
inline constexpr uint64_t source_size=1185376;
inline bool valid(HANDLE h){return h && h!=INVALID_HANDLE_VALUE;}
inline bool hex64(const std::string&s){return s.size()==64&&s.find_first_not_of("0123456789abcdef")==std::string::npos;}
inline std::wstring lower(std::wstring s){for(auto &c:s)c=std::towlower(c);return s;}
inline std::wstring system_dir(){wchar_t b[32768];auto n=GetSystemDirectoryW(b,32768);require(n&&n<32768,"system path");return lower(b);}
inline std::wstring final_path(HANDLE h){wchar_t b[32768];auto n=GetFinalPathNameByHandleW(h,b,32768,FILE_NAME_NORMALIZED|VOLUME_NAME_DOS);require(n&&n<32768,"final path");std::wstring s(b,n);require(s.rfind(L"\\\\?\\",0)==0,"local path");return lower(s.substr(4));}
inline std::string file_hash(HANDLE h,uint64_t limit){
 BY_HANDLE_FILE_INFORMATION i{};require(GetFileType(h)==FILE_TYPE_DISK&&GetFileInformationByHandle(h,&i)&&!(i.dwFileAttributes&(FILE_ATTRIBUTE_DIRECTORY|FILE_ATTRIBUTE_REPARSE_POINT)),"hash regular file");
 auto size=win_o2::size(i);require(size>0&&size<=limit,"hash size");
 HANDLE copy=nullptr;require(DuplicateHandle(GetCurrentProcess(),h,GetCurrentProcess(),&copy,GENERIC_READ,FALSE,0),"hash duplicate");
 Handle guard(copy);int fd=_open_osfhandle(reinterpret_cast<intptr_t>(copy),_O_RDONLY|_O_BINARY);require(fd>=0,"hash fd");guard.h=nullptr;
 FILE*f=_fdopen(fd,"rb");if(!f){_close(fd);throw std::runtime_error("hash stream");}
 std::unique_ptr<FILE,decltype(&fclose)> stream(f,fclose);return win_o2::hash(f,size);
}
inline std::map<std::wstring,std::string> dll_manifest(HANDLE h){
 auto i=win_o2::info(h);require(win_o2::size(i)<=32768,"DLL manifest limit");
 LARGE_INTEGER z{};require(SetFilePointerEx(h,z,nullptr,FILE_BEGIN),"manifest rewind");
 std::string b(static_cast<size_t>(win_o2::size(i)),'\0');DWORD n=0;require(ReadFile(h,b.data(),static_cast<DWORD>(b.size()),&n,nullptr)&&n==b.size(),"manifest read");
 std::map<std::wstring,std::string> out;std::istringstream lines(b);std::string line;
 while(std::getline(lines,line)){std::istringstream row(line);std::string sha,name,extra;require(bool(row>>sha>>name)&&!(row>>extra)&&hex64(sha)&&name.size()>4&&name.substr(name.size()-4)==".dll"&&name.find_first_not_of("abcdefghijklmnopqrstuvwxyz0123456789-_.")==std::string::npos,"DLL manifest row");
 require(out.emplace(std::wstring(name.begin(),name.end()),sha).second,"duplicate DLL");}
 require(!out.empty()&&out.size()<=128,"DLL inventory size");return out;
}
// Same strict enumeration and hash rules for baseline discovery and verification.
using ModuleRows=std::map<std::wstring,std::string>;
inline bool module_name_valid(const std::wstring& name){
 return name.size()>4&&name.substr(name.size()-4)==L".dll"&&name.find_first_not_of(L"abcdefghijklmnopqrstuvwxyz0123456789-_.")==std::wstring::npos;
}
inline ModuleRows inspect_modules(const ModuleRows* expected,bool complete,std::ostream* trace=nullptr){
 HMODULE mods[256];DWORD bytes=0;require(EnumProcessModules(GetCurrentProcess(),mods,sizeof(mods),&bytes)&&bytes<=sizeof(mods)&&bytes%sizeof(HMODULE)==0,"module enumeration");
 auto sys=system_dir();ModuleRows found;
 for(size_t k=0;k<bytes/sizeof(HMODULE);++k){
  if(mods[k]==GetModuleHandleW(nullptr))continue;
  wchar_t p[32768];auto n=GetModuleFileNameW(mods[k],p,32768);require(n&&n<32768,"module path");
  std::wstring path=lower(p),prefix=sys+L"\\";
  require(path.rfind(prefix,0)==0&&path.find(L'\\',prefix.size())==std::wstring::npos,"non-system module");
  auto name=path.substr(prefix.size());require(module_name_valid(name),"module name");
  // Trace only safe System32 basenames; never emit actual paths.
  auto narrow=std::string(name.begin(),name.end());
  if(trace)*trace<<"MODULE_OBSERVED "<<narrow<<"\n";
  auto it=expected?expected->find(name):ModuleRows::const_iterator{};
  if(expected&&it==expected->end()){if(trace)*trace<<"MODULE_UNEXPECTED "<<narrow<<"\n";throw std::runtime_error("unknown/duplicate module");}
  require(found.find(name)==found.end(),"unknown/duplicate module");
  Handle f(CreateFileW(path.c_str(),GENERIC_READ,FILE_SHARE_READ,nullptr,OPEN_EXISTING,FILE_FLAG_OPEN_REPARSE_POINT,nullptr));
  if(!valid(f.h)){auto error=GetLastError();if(trace)*trace<<"MODULE_OPEN_ERROR "<<narrow<<" "<<error<<"\n";throw std::runtime_error("module identity/hash");}
  require(final_path(f.h)==path,"module identity/hash");
  auto actual=file_hash(f.h,128ull*1024*1024);
  if(trace)*trace<<"MODULE_HASH "<<narrow<<" "<<actual<<"\n";
  require(!expected||actual==it->second,"module identity/hash");
  found.emplace(name,actual);
 }
 if(expected&&complete&&trace)for(auto&kv:*expected)if(found.find(kv.first)==found.end())*trace<<"MODULE_MISSING "<<std::string(kv.first.begin(),kv.first.end())<<"\n";
 require(!found.empty()&&(!expected||!complete||found.size()==expected->size()),"incomplete module inventory");
 return found;
}
inline void verify_modules(const ModuleRows& expected,bool complete,std::ostream* trace=nullptr){
 (void)inspect_modules(&expected,complete,trace);
}
inline void read_at(win_o2::Source&s,uint64_t offset,void*dest,size_t bytes){
 require(offset<=source_size&&bytes<=source_size-offset,"source read bounds");
 FILE*f=s.stream();require(_fseeki64(f,offset,SEEK_SET)==0&&fread(dest,1,bytes,f)==bytes,"source short read");
}
struct Custody {
 win_o2::Source source;
 HANDLE manifest;
 std::map<std::wstring,std::string> expected;
 Custody(HANDLE h,HANDLE m,const std::string& manifest_sha):source(h,source_size,source_sha),manifest(m){
  require(hex64(manifest_sha)&&file_hash(m,32768)==manifest_sha,"DLL manifest hash");
  expected=dll_manifest(m);verify_modules(expected,false);
 }
 void verify(){source.verify();verify_modules(expected,true);}
};
inline Custody admit(int argc,char**argv){
 require(argc==5&&std::string(argv[1])=="--custodied-handle","explicit custody entry");
 BOOL job=FALSE;require(IsProcessInJob(GetCurrentProcess(),nullptr,&job)&&job,"job required");
 Handle token(nullptr);require(OpenProcessToken(GetCurrentProcess(),TOKEN_QUERY,&token.h)&&IsTokenRestricted(token.h),"restricted token required");
 require(SetDefaultDllDirectories(LOAD_LIBRARY_SEARCH_SYSTEM32),"DLL search policy");
 require(_setmode(_fileno(stdin),_O_BINARY)>=0&&_setmode(_fileno(stdout),_O_BINARY)>=0&&_setmode(_fileno(stderr),_O_BINARY)>=0,"binary streams");
 return Custody(win_o2::parse_handle(argv[2]),win_o2::parse_handle(argv[3]),argv[4]);
}
}
