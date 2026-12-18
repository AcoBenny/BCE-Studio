// Hard tree watchdog. No model APIs, permissions or evaluation authority.
#include "custody.hpp"
#include <iostream>
static std::wstring quote(const std::wstring&s){
 std::wstring r=L"\"";size_t slashes=0;
 for(auto ch:s){if(ch==L'\\'){++slashes;continue;}if(ch==L'"')r.append(slashes*2+1,L'\\');else r.append(slashes,L'\\');slashes=0;r+=ch;}
 r.append(slashes*2,L'\\');return r+L"\"";
}
int wmain(int argc,wchar_t**argv){
 try{
  require(argc>=9&&std::wstring(argv[7])==L"--","root executable sha ms mode output-prefix -- arguments");
  auto started=GetTickCount64();auto raw=ascii(argv[4]);require(!raw.empty()&&raw.size()<=7&&raw.find_first_not_of("0123456789")==std::string::npos,"deadline");
  auto ms=std::stoul(raw);auto mode=ascii(argv[5]);require((mode=="campaign"&&ms<=1800000)||(mode=="stage"&&ms<=300000)||(mode=="fixture"&&ms<=30000),"watchdog mode/deadline");require(ms>0,"positive deadline");
  auto prefix=ascii(argv[6]);require(prefix.size()<=64&&!prefix.empty()&&prefix.find_first_not_of("abcdefghijklmnopqrstuvwxyz0123456789-")==std::string::npos,"output prefix");
  Handle tok(nullptr);require(OpenProcessToken(GetCurrentProcess(),TOKEN_QUERY,&tok.h),"token");auto u=user(tok.h);auto owner=reinterpret_cast<TOKEN_USER*>(u.data())->User.Sid;
  fs::path root(argv[1]),exe(argv[2]);auto dirs=lock_root(root,owner);
  require(exe.is_absolute()&&exe==exe.lexically_normal(),"absolute executable");
  auto exe_lock=locked(exe,false);auto sha=ascii(argv[3]);require(hex64(sha)&&file_hash(exe_lock->h,128ull*1024*1024)==sha,"executable identity");
  // For a real campaign, Brain is never passed through a pathname open without the
  // parent holding a verified read-only share lock for its whole lifetime.
  std::unique_ptr<Handle> brain;
  if(mode=="campaign"){brain=locked(root/L"brain.bin",false,owner);require(file_hash(brain->h,1192523)=="2d11b4f9070fd2ab0093015424e5c745b3988a066e5143ae214509c1d1ac0875"&&win_o2::size(win_o2::info(brain->h))==1192523,"brain identity");}
  auto out=output(root/fs::path(prefix+".stdout"),owner),err=output(root/fs::path(prefix+".stderr"),owner);
  Pipe p1,p2;std::wstring jobname=L"Local\\BCE-Watchdog-"+std::to_wstring(GetCurrentProcessId())+L"-"+std::to_wstring(started);
  Handle job(CreateJobObjectW(nullptr,jobname.c_str()));require(valid(job.h)&&GetLastError()!=ERROR_ALREADY_EXISTS,"watchdog job");
  JOBOBJECT_EXTENDED_LIMIT_INFORMATION lim{};lim.BasicLimitInformation.LimitFlags=JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE|JOB_OBJECT_LIMIT_ACTIVE_PROCESS|JOB_OBJECT_LIMIT_JOB_MEMORY|JOB_OBJECT_LIMIT_PROCESS_MEMORY;
  lim.BasicLimitInformation.ActiveProcessLimit=mode=="campaign"?8:mode=="fixture"?4:3;
  lim.ProcessMemoryLimit=512ull*1024*1024;lim.JobMemoryLimit=mode=="campaign"?2ull*1024*1024*1024:1024ull*1024*1024;
  require(SetInformationJobObject(job.h,JobObjectExtendedLimitInformation,&lim,sizeof(lim)),"watchdog limits");
  JOBOBJECT_EXTENDED_LIMIT_INFORMATION got{};require(QueryInformationJobObject(job.h,JobObjectExtendedLimitInformation,&got,sizeof(got),nullptr)&&got.BasicLimitInformation.LimitFlags==lim.BasicLimitInformation.LimitFlags&&got.BasicLimitInformation.ActiveProcessLimit==lim.BasicLimitInformation.ActiveProcessLimit&&got.ProcessMemoryLimit==lim.ProcessMemoryLimit&&got.JobMemoryLimit==lim.JobMemoryLimit,"watchdog limit readback");
  Handle nullin(CreateFileW(L"NUL",GENERIC_READ,FILE_SHARE_READ|FILE_SHARE_WRITE,nullptr,OPEN_EXISTING,0,nullptr));require(valid(nullin.h),"stdin");auto input=duplicate(nullin.h,GENERIC_READ);
  SIZE_T n=0;InitializeProcThreadAttributeList(nullptr,1,0,&n);require(n,"attributes");std::vector<BYTE> attrs(n);
  STARTUPINFOEXW si{};si.StartupInfo.cb=sizeof(si);si.lpAttributeList=reinterpret_cast<LPPROC_THREAD_ATTRIBUTE_LIST>(attrs.data());require(InitializeProcThreadAttributeList(si.lpAttributeList,1,0,&n),"attribute init");
  struct Attr{LPPROC_THREAD_ATTRIBUTE_LIST p;~Attr(){DeleteProcThreadAttributeList(p);}} cleanup{si.lpAttributeList};
  HANDLE list[]={input->h,p1.write.h,p2.write.h};require(UpdateProcThreadAttribute(si.lpAttributeList,0,PROC_THREAD_ATTRIBUTE_HANDLE_LIST,list,sizeof(list),nullptr,nullptr),"explicit handles");
  si.StartupInfo.dwFlags=STARTF_USESTDHANDLES;si.StartupInfo.hStdInput=input->h;si.StartupInfo.hStdOutput=p1.write.h;si.StartupInfo.hStdError=p2.write.h;
  std::wstring cmd=quote(exe.wstring());for(int i=8;i<argc;++i)cmd+=L" "+quote(argv[i]);require(cmd.size()<32767,"command bound");
  require(GetTickCount64()-started<ms,"deadline before spawn");PROCESS_INFORMATION pi{};
  require(SetEnvironmentVariableW(L"BCE_WATCHDOG_JOB",jobname.c_str()),"watchdog environment");
  require(CreateProcessW(exe.c_str(),cmd.data(),nullptr,nullptr,TRUE,CREATE_SUSPENDED|EXTENDED_STARTUPINFO_PRESENT|CREATE_NO_WINDOW,nullptr,root.c_str(),&si.StartupInfo,&pi),"watchdog create");
  Handle proc(pi.hProcess),thread(pi.hThread);
  if(!AssignProcessToJobObject(job.h,proc.h)){require(TerminateProcess(proc.h,2)&&WaitForSingleObject(proc.h,5000)==WAIT_OBJECT_0,"unassigned suspended termination unconfirmed");throw std::runtime_error("watchdog assign");}
  p1.close_writer();p2.close_writer();uint64_t o=0,e=0;
  try{
   require(ResumeThread(thread.h)!=DWORD(-1),"watchdog resume");
   for(;;){require(GetTickCount64()-started<ms,"hard deadline");drain(p1,out->h,o,1024*1024);drain(p2,err->h,e,1024*1024);
    DWORD w=WaitForSingleObject(proc.h,5);require(w==WAIT_TIMEOUT||w==WAIT_OBJECT_0,"wait");
    if(w==WAIT_OBJECT_0){DWORD a=0,b=0;PeekNamedPipe(p1.read.h,nullptr,0,nullptr,&a,nullptr);PeekNamedPipe(p2.read.h,nullptr,0,nullptr,&b,nullptr);if(!a&&!b)break;}
   }
  }catch(...){terminate_confirmed(job.h,proc.h);throw;}
  DWORD rc=0;require(GetExitCodeProcess(proc.h,&rc)&&rc==0,"child refusal");
  JOBOBJECT_BASIC_ACCOUNTING_INFORMATION usage{};require(QueryInformationJobObject(job.h,JobObjectBasicAccountingInformation,&usage,sizeof(usage),nullptr)&&usage.ActiveProcesses==0,"lingering child");
  require(file_hash(exe_lock->h,128ull*1024*1024)==sha&&(!brain||file_hash(brain->h,1192523)=="2d11b4f9070fd2ab0093015424e5c745b3988a066e5143ae214509c1d1ac0875"),"post custody");
  require(GetTickCount64()-started<ms&&FlushFileBuffers(out->h)&&FlushFileBuffers(err->h)&&GetTickCount64()-started<ms,"watchdog deadline/flush");
  std::cout<<"WATCHDOG_COMPLETE_HOLD_REFERENCE\n";return 0;
  }catch(const std::exception&e){
  // Only fixed public diagnostic; never copy paths or private exception text.
  if(argc>=6&&std::wstring(argv[5])==L"fixture"&&std::string(e.what())=="hard deadline")std::cerr<<"HOLD_REFERENCE: watchdog hard deadline; job terminated\n";
  else std::cerr<<"HOLD_REFERENCE: watchdog refused\n";
  return 2;
 }catch(...){std::cerr<<"HOLD_REFERENCE: watchdog refused\n";return 2;}
}
