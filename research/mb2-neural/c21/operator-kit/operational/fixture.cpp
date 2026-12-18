// Synthetic native qualification child only. Fixed empty GGUF, no real model API calls.
#include "operational_source.hpp"
#include <iostream>
using namespace operational;
int main(int argc,char**argv){
 try{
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
 }catch(...){return 2;}
}
