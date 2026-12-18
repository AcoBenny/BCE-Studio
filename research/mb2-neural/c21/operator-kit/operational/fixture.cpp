// Synthetic native qualification child only. Fixed empty GGUF, no real model API calls.
#include "operational_source.hpp"
#include <iostream>
using namespace operational;
int main(int argc,char**argv){
 const char* phase="entry";
 auto stage=[&](const char* name){phase=name;std::cerr<<"SYNTHETIC_STAGE "<<phase<<"\n";};
 try{
  // Exercise the same token/Job queries and DLL search setting in both launch
  // contexts. Unrestricted inventory is an observation, never admission.
  bool discovery=argc==3&&std::string(argv[1])=="--synthetic-module-inventory";
  require(discovery||(argc==5&&std::string(argv[1])=="--custodied-handle"),"fixture custody");
  stage("context");
  BOOL job=FALSE;require(IsProcessInJob(GetCurrentProcess(),nullptr,&job),"fixture job query");
  Handle tok(nullptr);require(OpenProcessToken(GetCurrentProcess(),TOKEN_QUERY,&tok.h),"fixture token query");
  bool restricted=IsTokenRestricted(tok.h)!=FALSE;
  std::cerr<<"SYNTHETIC_CONTEXT job="<<bool(job)<<" restricted="<<restricted<<"\n";
  if(!discovery){
   require(job&&restricted,"fixture job/restricted token");
   stage("job-limits");
   JOBOBJECT_EXTENDED_LIMIT_INFORMATION lim{};
   require(QueryInformationJobObject(nullptr,JobObjectExtendedLimitInformation,&lim,sizeof(lim),nullptr),"fixture job limits");
   const DWORD required=JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE|JOB_OBJECT_LIMIT_ACTIVE_PROCESS|JOB_OBJECT_LIMIT_PROCESS_MEMORY|JOB_OBJECT_LIMIT_JOB_MEMORY|JOB_OBJECT_LIMIT_PROCESS_TIME;
   std::cerr<<"SYNTHETIC_JOB_FLAGS "<<lim.BasicLimitInformation.LimitFlags<<" active="<<lim.BasicLimitInformation.ActiveProcessLimit
            <<" process_bytes="<<lim.ProcessMemoryLimit<<" job_bytes="<<lim.JobMemoryLimit<<"\n";
   require((lim.BasicLimitInformation.LimitFlags&required)==required&&lim.BasicLimitInformation.ActiveProcessLimit==1&&
           lim.ProcessMemoryLimit==512ull*1024*1024&&lim.JobMemoryLimit==512ull*1024*1024&&
           lim.BasicLimitInformation.PerProcessUserTimeLimit.QuadPart>0&&lim.BasicLimitInformation.PerProcessUserTimeLimit.QuadPart<=300000LL*10000,"fixture job profile");
  }
  stage("dll-policy");require(SetDefaultDllDirectories(LOAD_LIBRARY_SEARCH_SYSTEM32),"fixture DLL search");
  if(discovery){
   stage("baseline-source");
   Handle f(CreateFileA(argv[2],GENERIC_READ,FILE_SHARE_READ,nullptr,OPEN_EXISTING,FILE_FLAG_OPEN_REPARSE_POINT,nullptr));require(valid(f.h),"fixture file");
   win_o2::fixture_probe(std::to_string(reinterpret_cast<uintptr_t>(f.h)));
   stage("baseline-modules");
   auto rows=inspect_modules(nullptr,false,&std::cerr);
   require(rows.size()<=128,"fixture module limit");
   for(auto&kv:rows)std::cout<<kv.second<<" "<<std::string(kv.first.begin(),kv.first.end())<<"\n";
   return 0;
  }
  stage("binary-streams");
  require(_setmode(_fileno(stdin),_O_BINARY)>=0&&_setmode(_fileno(stdout),_O_BINARY)>=0,"fixture binary streams");
  stage("manifest");
  auto mh=win_o2::parse_handle(argv[3]);require(hex64(argv[4])&&file_hash(mh,32768)==argv[4],"fixture DLL manifest");
  auto expected=dll_manifest(mh);
  stage("modules-entry");verify_modules(expected,false,&std::cerr);
  stage("source-handle");win_o2::fixture_probe(argv[2]);
  stage("request");
  std::string mode;require(bool(std::getline(std::cin,mode))&&!std::cin.eof()&&mode.size()<16&&std::cin.get()==EOF&&std::cin.eof()&&!std::cin.bad(),"fixture request");
  if(mode=="timeout"){stage("timeout-entered");Sleep(60000);return 9;}
  if(mode=="stdout"||mode=="stderr"){stage(mode=="stdout"?"stdout-flood-entered":"stderr-flood-entered");auto &out=mode=="stdout"?std::cout:std::cerr;for(int i=0;i<2048;++i)out<<std::string(1024,'X');out.flush();return 9;}
  require(mode=="read","fixture mode");
  stage("memory-cap");
  void* excessive=VirtualAlloc(nullptr,576ull*1024*1024,MEM_RESERVE|MEM_COMMIT,PAGE_READWRITE);
  if(excessive){VirtualFree(excessive,0,MEM_RELEASE);throw std::runtime_error("memory limit ineffective");}
  auto allocation_error=GetLastError();std::cerr<<"SYNTHETIC_MEMORY_DENIED "<<allocation_error<<"\n";
  stage("modules-exit");verify_modules(expected,true,&std::cerr);
  stage("completed");std::cout<<"FIXTURE_ONLY_HOLD_REFERENCE\n";return 0;
 }catch(const std::exception& e){std::cerr<<"SYNTHETIC_FIXTURE_REFUSED phase="<<phase<<" reason="<<e.what()<<"\n";return 2;}catch(...){std::cerr<<"SYNTHETIC_FIXTURE_REFUSED phase="<<phase<<" reason=unknown exception\n";return 2;}
}
