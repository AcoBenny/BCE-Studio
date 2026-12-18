// Synthetic native qualification child only. Fixed empty GGUF, no real model API calls.
#include "operational_source.hpp"
#include <iostream>
using namespace operational;
int main(int argc,char**argv){
 try{
  if(argc==3&&std::string(argv[1])=="--synthetic-module-inventory"){
   std::string path(argv[2]);Handle f(CreateFileA(path.c_str(),GENERIC_READ,FILE_SHARE_READ,nullptr,OPEN_EXISTING,FILE_FLAG_OPEN_REPARSE_POINT,nullptr));require(valid(f.h),"fixture file");
   require(SetDefaultDllDirectories(LOAD_LIBRARY_SEARCH_SYSTEM32),"fixture DLL search");
   win_o2::fixture_probe(std::to_string(reinterpret_cast<uintptr_t>(f.h)));
   HMODULE mods[256];DWORD used=0;require(EnumProcessModules(GetCurrentProcess(),mods,sizeof(mods),&used)&&used<=sizeof(mods),"modules");
   std::map<std::wstring,std::string> rows;auto prefix=system_dir()+L"\\";
   for(size_t i=0;i<used/sizeof(HMODULE);++i){if(mods[i]==GetModuleHandleW(nullptr))continue;wchar_t p[32768];auto n=GetModuleFileNameW(mods[i],p,32768);require(n&&n<32768,"module path");auto name=lower(p);require(name.rfind(prefix,0)==0&&name.find(L'\\',prefix.size())==std::wstring::npos,"system module");Handle h(CreateFileW(name.c_str(),GENERIC_READ,FILE_SHARE_READ,nullptr,OPEN_EXISTING,FILE_FLAG_OPEN_REPARSE_POINT,nullptr));require(valid(h.h),"module handle");rows.emplace(name.substr(prefix.size()),file_hash(h.h,128ull*1024*1024));}
   for(auto&kv:rows)std::cout<<kv.second<<" "<<std::string(kv.first.begin(),kv.first.end())<<"\n";return 0;
  }
  require(argc==5&&std::string(argv[1])=="--custodied-handle","fixture custody");
  BOOL job=FALSE;require(IsProcessInJob(GetCurrentProcess(),nullptr,&job)&&job,"fixture job");
  Handle tok(nullptr);require(OpenProcessToken(GetCurrentProcess(),TOKEN_QUERY,&tok.h)&&IsTokenRestricted(tok.h),"fixture restricted token");
  require(SetDefaultDllDirectories(LOAD_LIBRARY_SEARCH_SYSTEM32),"fixture DLL search");
  auto mh=win_o2::parse_handle(argv[3]);require(hex64(argv[4])&&file_hash(mh,32768)==argv[4],"fixture DLL manifest");
  auto expected=dll_manifest(mh);verify_modules(expected,false);
  win_o2::fixture_probe(argv[2]);
  std::string mode;std::getline(std::cin,mode);require(mode.size()<16&&std::cin.get()==EOF,"fixture request");
  if(mode=="timeout"){Sleep(60000);return 9;}
  if(mode=="stdout"||mode=="stderr"){auto &out=mode=="stdout"?std::cout:std::cerr;for(int i=0;i<2048;++i)out<<std::string(1024,'X');out.flush();return 9;}
  require(mode=="read","fixture mode");
  void* excessive=VirtualAlloc(nullptr,576ull*1024*1024,MEM_RESERVE|MEM_COMMIT,PAGE_READWRITE);
  if(excessive){VirtualFree(excessive,0,MEM_RELEASE);throw std::runtime_error("memory limit ineffective");}
  verify_modules(expected,true);std::cout<<"FIXTURE_ONLY_HOLD_REFERENCE\n";return 0;
 }catch(const std::exception& e){std::cerr<<"SYNTHETIC_FIXTURE_REFUSED: "<<e.what()<<"\n";return 2;}catch(...){std::cerr<<"SYNTHETIC_FIXTURE_REFUSED: unknown exception\n";return 2;}
}
