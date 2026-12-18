// Windows native one-case guardian. External authority verified by the operator adapter.
// No authority is created here; same-user administrator/OS trust and offline isolation are external.
#include "operational_source.hpp"
#include <sddl.h>
#include <filesystem>
#include <iostream>
namespace fs=std::filesystem;
using namespace operational;
constexpr uint64_t memory=512ull*1024*1024;
static std::string ascii(const wchar_t*s){std::string r;for(;*s;++s){require(*s>=32&&*s<=126,"ASCII argument");r+=char(*s);}return r;}
static std::vector<BYTE> user(HANDLE token){
 DWORD n=0;GetTokenInformation(token,TokenUser,nullptr,0,&n);require(n>0,"token size");std::vector<BYTE>b(n);
 require(GetTokenInformation(token,TokenUser,b.data(),n,&n),"token user");return b;
}
static void private_acl(HANDLE h,PSID expected){
 PSID owner=nullptr;PACL dacl=nullptr;PSECURITY_DESCRIPTOR sd=nullptr;
 require(GetSecurityInfo(h,SE_FILE_OBJECT,OWNER_SECURITY_INFORMATION|DACL_SECURITY_INFORMATION,&owner,nullptr,&dacl,nullptr,&sd)==ERROR_SUCCESS,"ACL read");
 struct Local{PSECURITY_DESCRIPTOR p;~Local(){LocalFree(p);}} cleanup{sd};
 SECURITY_DESCRIPTOR_CONTROL control{};DWORD rev=0;
 require(owner&&EqualSid(owner,expected)&&dacl&&GetSecurityDescriptorControl(sd,&control,&rev)&&(control&SE_DACL_PROTECTED)&&dacl->AceCount==1,"private protected owner ACL");
 void*a=nullptr;require(GetAce(dacl,0,&a)&&static_cast<ACE_HEADER*>(a)->AceType==ACCESS_ALLOWED_ACE_TYPE,"ACL allow");
 auto*ace=static_cast<ACCESS_ALLOWED_ACE*>(a);
 require(EqualSid(&ace->SidStart,expected)&&!(ace->Header.AceFlags&(INHERITED_ACE|INHERIT_ONLY_ACE))&&(ace->Mask&FILE_ALL_ACCESS)==FILE_ALL_ACCESS,"owner-only ACE");
}
static std::unique_ptr<Handle> locked(const fs::path&p,bool dir,PSID owner=nullptr){
 auto h=std::make_unique<Handle>(CreateFileW(p.c_str(),(dir?FILE_READ_ATTRIBUTES:GENERIC_READ)|READ_CONTROL,dir?(FILE_SHARE_READ|FILE_SHARE_WRITE):FILE_SHARE_READ,nullptr,OPEN_EXISTING,FILE_FLAG_OPEN_REPARSE_POINT|(dir?FILE_FLAG_BACKUP_SEMANTICS:0),nullptr));
 require(valid(h->h),"open locked path");BY_HANDLE_FILE_INFORMATION i{};
 require(GetFileInformationByHandle(h->h,&i)&&!(i.dwFileAttributes&FILE_ATTRIBUTE_REPARSE_POINT)&&bool(i.dwFileAttributes&FILE_ATTRIBUTE_DIRECTORY)==dir&&(dir||i.nNumberOfLinks==1),"identity/reparse/link");
 require(final_path(h->h)==lower(p.wstring()),"path/handle mismatch");if(owner)private_acl(h->h,owner);return h;
}
static std::vector<std::unique_ptr<Handle>> lock_root(const fs::path&root,PSID owner){
 require(root.is_absolute()&&root.root_name().wstring().size()==2&&root.root_name().wstring()[1]==L':'&&root==root.lexically_normal()&&root!=root.root_path(),"absolute local root");
 require(GetDriveTypeW(root.root_path().c_str())==DRIVE_FIXED,"fixed local drive");
 std::vector<std::unique_ptr<Handle>> locks;fs::path p=root.root_path();
 for(auto&part:root.relative_path()){auto s=part.wstring();require(!s.empty()&&s!=L"."&&s!=L".."&&s.find_first_of(L":*?") == std::wstring::npos&&s.back()!=L'.'&&s.back()!=L' ',"unsafe path component");p/=part;locks.push_back(locked(p,true,p==root?owner:nullptr));}
 require(!locks.empty(),"empty private root");return locks;
}
static std::unique_ptr<Handle> duplicate(HANDLE h,DWORD rights){
 auto r=std::make_unique<Handle>(nullptr);require(DuplicateHandle(GetCurrentProcess(),h,GetCurrentProcess(),&r->h,rights,TRUE,0),"explicit inheritance");return r;
}
static std::unique_ptr<Handle> output(const fs::path&p,PSID owner){
 LPWSTR sid=nullptr;require(ConvertSidToStringSidW(owner,&sid),"SID string");std::wstring s=L"O:"+std::wstring(sid)+L"D:P(A;;FA;;;"+sid+L")";LocalFree(sid);
 PSECURITY_DESCRIPTOR sd=nullptr;require(ConvertStringSecurityDescriptorToSecurityDescriptorW(s.c_str(),SDDL_REVISION_1,&sd,nullptr),"output ACL");
 SECURITY_ATTRIBUTES a{sizeof(a),sd,FALSE};auto h=std::make_unique<Handle>(CreateFileW(p.c_str(),GENERIC_WRITE,0,&a,CREATE_NEW,FILE_ATTRIBUTE_NORMAL,nullptr));LocalFree(sd);require(valid(h->h),"exclusive output");return h;
}
struct Pipe{Handle read{nullptr},write{nullptr};Pipe(){SECURITY_ATTRIBUTES s{sizeof(s),nullptr,TRUE};require(CreatePipe(&read.h,&write.h,&s,0)&&SetHandleInformation(read.h,HANDLE_FLAG_INHERIT,0),"pipe");}void close_writer(){CloseHandle(write.h);write.h=nullptr;}};
static void drain(Pipe&p,HANDLE dest,uint64_t&total,uint64_t cap){
 DWORD available=0;if(!PeekNamedPipe(p.read.h,nullptr,0,nullptr,&available,nullptr)){require(GetLastError()==ERROR_BROKEN_PIPE,"output pipe");return;}
 if(!available)return;
 char buf[16384];DWORD n=0,w=0;require(ReadFile(p.read.h,buf,std::min<DWORD>(available,sizeof(buf)),&n,nullptr)&&n<=cap-total,"output cap");
 require(WriteFile(dest,buf,n,&w,nullptr)&&w==n,"output write");total+=n;
}
int wmain(int argc,wchar_t**argv){
 try{
  require(argc==7,"root mode exe_sha request_sha modules_sha timeout_ms");
  const auto started=GetTickCount64();auto mode=ascii(argv[2]),exe_sha=ascii(argv[3]),req_sha=ascii(argv[4]),dll_sha=ascii(argv[5]);auto timeout=ascii(argv[6]);
#ifdef BCE_SYNTHETIC_GUARDIAN
  require(mode=="fixture","synthetic-only guardian");
  constexpr auto input_sha="a3718c7940c34ff91a906d0758debb656aed43d1aa8b23b99f67cb106cdbc881";constexpr uint64_t input_size=32;
  const wchar_t* input_name=L"fixture.gguf";
#else
  require(mode=="tokenizer"||mode=="capture","operational mode");
  constexpr auto input_sha=source_sha;constexpr auto input_size=source_size;const wchar_t* input_name=L"source.gguf";
#endif
  require(hex64(exe_sha)&&hex64(req_sha)&&hex64(dll_sha),"digest syntax");
  require(!timeout.empty()&&timeout.size()<=6&&timeout.find_first_not_of("0123456789")==std::string::npos,"timeout syntax");
  auto ms=std::stoul(timeout);require(ms>0&&ms<=300000,"deadline");
  MEMORYSTATUSEX available{};available.dwLength=sizeof(available);require(GlobalMemoryStatusEx(&available)&&available.ullAvailPhys>=2*memory,"memory reserve");
  Handle tok(nullptr),restricted(nullptr);require(OpenProcessToken(GetCurrentProcess(),TOKEN_DUPLICATE|TOKEN_QUERY|TOKEN_ASSIGN_PRIMARY,&tok.h),"operator token");
  auto u=user(tok.h);PSID owner=reinterpret_cast<TOKEN_USER*>(u.data())->User.Sid;
  BYTE world[SECURITY_MAX_SID_SIZE];DWORD wn=sizeof(world);require(CreateWellKnownSid(WinWorldSid,nullptr,world,&wn),"world SID");
  SID_AND_ATTRIBUTES restrictions[]={{owner,0},{world,0}};
  require(CreateRestrictedToken(tok.h,DISABLE_MAX_PRIVILEGE,0,nullptr,0,nullptr,2,restrictions,&restricted.h)&&IsTokenRestricted(restricted.h),"restricted token");
  fs::path root(argv[1]);auto locks=lock_root(root,owner);ULARGE_INTEGER space{};require(GetDiskFreeSpaceExW(root.c_str(),&space,nullptr,nullptr)&&space.QuadPart>=200ull*1024*1024,"disk reserve");
#ifdef BCE_SYNTHETIC_GUARDIAN
  auto exe=root/L"bce-operational-fixture.exe";
#else
  auto exe=root/(mode=="tokenizer"?L"bce-operational-tokenizer.exe":L"bce-operational-capture.exe");
#endif
  auto binary=locked(exe,false,owner),source=locked(root/input_name,false,owner),req=locked(root/L"request.bin",false,owner),manifest=locked(root/L"modules.txt",false,owner);
  require(file_hash(binary->h,128ull*1024*1024)==exe_sha&&file_hash(source->h,input_size)==input_sha&&win_o2::size(win_o2::info(source->h))==input_size&&file_hash(req->h,8192)==req_sha&&file_hash(manifest->h,32768)==dll_sha,"input digest");
  auto expected=dll_manifest(manifest->h);std::vector<std::unique_ptr<Handle>> dll_locks;
  for(auto&kv:expected){fs::path path=fs::path(system_dir())/kv.first;auto d=std::make_unique<Handle>(CreateFileW(path.c_str(),GENERIC_READ,FILE_SHARE_READ,nullptr,OPEN_EXISTING,FILE_FLAG_OPEN_REPARSE_POINT,nullptr));require(valid(d->h)&&final_path(d->h)==lower(path.wstring())&&file_hash(d->h,128ull*1024*1024)==kv.second,"system DLL pin");dll_locks.push_back(std::move(d));}
  for(auto&entry:fs::directory_iterator(root)){auto n=lower(entry.path().filename().wstring());require(n.find(L".dll")==std::wstring::npos&&n.find(L".local")==std::wstring::npos&&n.find(L".manifest")==std::wstring::npos,"sidecar refused");}
  auto in=duplicate(req->h,GENERIC_READ),data=duplicate(source->h,GENERIC_READ),modules=duplicate(manifest->h,GENERIC_READ);
  LARGE_INTEGER zero{};require(SetFilePointerEx(in->h,zero,nullptr,FILE_BEGIN),"request rewind");
  auto out=output(root/L"capture.jsonl",owner),err=output(root/L"host.log",owner);
  Pipe p1,p2;Handle job(CreateJobObjectW(nullptr,nullptr));require(valid(job.h),"job");
  JOBOBJECT_EXTENDED_LIMIT_INFORMATION lim{};lim.BasicLimitInformation.LimitFlags=JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE|JOB_OBJECT_LIMIT_ACTIVE_PROCESS|JOB_OBJECT_LIMIT_PROCESS_MEMORY|JOB_OBJECT_LIMIT_JOB_MEMORY|JOB_OBJECT_LIMIT_PROCESS_TIME;
  lim.BasicLimitInformation.ActiveProcessLimit=1;lim.BasicLimitInformation.PerProcessUserTimeLimit.QuadPart=int64_t(ms)*10000;
  lim.ProcessMemoryLimit=lim.JobMemoryLimit=memory;require(SetInformationJobObject(job.h,JobObjectExtendedLimitInformation,&lim,sizeof(lim)),"job limits");
  JOBOBJECT_EXTENDED_LIMIT_INFORMATION got{};require(QueryInformationJobObject(job.h,JobObjectExtendedLimitInformation,&got,sizeof(got),nullptr)&&got.BasicLimitInformation.LimitFlags==lim.BasicLimitInformation.LimitFlags&&got.ProcessMemoryLimit==memory&&got.JobMemoryLimit==memory&&got.BasicLimitInformation.ActiveProcessLimit==1&&got.BasicLimitInformation.PerProcessUserTimeLimit.QuadPart==lim.BasicLimitInformation.PerProcessUserTimeLimit.QuadPart,"job readback");
  SIZE_T count=0;InitializeProcThreadAttributeList(nullptr,2,0,&count);require(count,"attribute size");std::vector<BYTE> attrs(count);
  STARTUPINFOEXW si{};si.StartupInfo.cb=sizeof(si);si.lpAttributeList=reinterpret_cast<LPPROC_THREAD_ATTRIBUTE_LIST>(attrs.data());require(InitializeProcThreadAttributeList(si.lpAttributeList,2,0,&count),"attribute init");
  struct Attr{LPPROC_THREAD_ATTRIBUTE_LIST p;~Attr(){DeleteProcThreadAttributeList(p);}} guard{si.lpAttributeList};
  HANDLE list[]={in->h,data->h,modules->h,p1.write.h,p2.write.h};require(UpdateProcThreadAttribute(si.lpAttributeList,0,PROC_THREAD_ATTRIBUTE_HANDLE_LIST,list,sizeof(list),nullptr,nullptr),"handle list");
  DWORD64 mitigation=PROCESS_CREATION_MITIGATION_POLICY_IMAGE_LOAD_PREFER_SYSTEM32_ALWAYS_ON|PROCESS_CREATION_MITIGATION_POLICY_IMAGE_LOAD_NO_REMOTE_ALWAYS_ON|PROCESS_CREATION_MITIGATION_POLICY_IMAGE_LOAD_NO_LOW_LABEL_ALWAYS_ON;
  require(UpdateProcThreadAttribute(si.lpAttributeList,0,PROC_THREAD_ATTRIBUTE_MITIGATION_POLICY,&mitigation,sizeof(mitigation),nullptr,nullptr),"load policy");
  si.StartupInfo.dwFlags=STARTF_USESTDHANDLES;si.StartupInfo.hStdInput=in->h;si.StartupInfo.hStdOutput=p1.write.h;si.StartupInfo.hStdError=p2.write.h;
  auto hv=[](HANDLE h){return std::to_wstring(reinterpret_cast<uintptr_t>(h));};
  std::wstring cmd=L"\""+exe.wstring()+L"\" --custodied-handle "+hv(data->h)+L" "+hv(modules->h)+L" "+std::wstring(dll_sha.begin(),dll_sha.end());
  std::wstring sys=system_dir(),env=L"PATH="+sys;env.push_back(0);env+=L"SystemRoot="+fs::path(sys).parent_path().wstring();env.push_back(0);env.push_back(0);
  require(GetTickCount64()-started<ms,"deadline before spawn");PROCESS_INFORMATION pi{};
  require(CreateProcessAsUserW(restricted.h,exe.c_str(),cmd.data(),nullptr,nullptr,TRUE,CREATE_SUSPENDED|EXTENDED_STARTUPINFO_PRESENT|CREATE_NO_WINDOW|CREATE_UNICODE_ENVIRONMENT,env.data(),sys.c_str(),&si.StartupInfo,&pi),"restricted suspended process");
  Handle proc(pi.hProcess),thread(pi.hThread);
  if(!AssignProcessToJobObject(job.h,proc.h)){TerminateProcess(proc.h,2);WaitForSingleObject(proc.h,5000);throw std::runtime_error("job assign");}
  p1.close_writer();p2.close_writer();uint64_t o=0,e=0;auto maxout=mode=="capture"?96ull*1024*1024:1024ull*1024;
  try{
   require(ResumeThread(thread.h)!=DWORD(-1),"resume");
   for(;;){
    require(GetTickCount64()-started<ms,"deadline");
    drain(p1,out->h,o,maxout);drain(p2,err->h,e,1024*1024);
    DWORD w=WaitForSingleObject(proc.h,5);require(w==WAIT_TIMEOUT||w==WAIT_OBJECT_0,"wait");
    if(w==WAIT_OBJECT_0){DWORD a=0,b=0;PeekNamedPipe(p1.read.h,nullptr,0,nullptr,&a,nullptr);PeekNamedPipe(p2.read.h,nullptr,0,nullptr,&b,nullptr);if(!a&&!b)break;}
   }
  }catch(...){TerminateJobObject(job.h,2);WaitForSingleObject(proc.h,5000);throw;}
  DWORD rc=0;require(GetExitCodeProcess(proc.h,&rc)&&rc==0&&o>0,"child refusal");
  require(GetTickCount64()-started<ms&&file_hash(binary->h,128ull*1024*1024)==exe_sha&&file_hash(source->h,input_size)==input_sha&&file_hash(req->h,8192)==req_sha&&file_hash(manifest->h,32768)==dll_sha,"post-custody");
  require(FlushFileBuffers(out->h)&&FlushFileBuffers(err->h)&&GetTickCount64()-started<ms,"output flush/deadline");
  JOBOBJECT_BASIC_ACCOUNTING_INFORMATION accounting{};JOBOBJECT_EXTENDED_LIMIT_INFORMATION usage{};
  require(QueryInformationJobObject(job.h,JobObjectBasicAccountingInformation,&accounting,sizeof(accounting),nullptr)&&QueryInformationJobObject(job.h,JobObjectExtendedLimitInformation,&usage,sizeof(usage),nullptr),"job accounting");
  auto metrics=output(root/L"guardian-metrics.json",owner);
  std::string report="{\"elapsed_ms\":"+std::to_string(GetTickCount64()-started)+",\"user_cpu_100ns\":"+std::to_string(accounting.TotalUserTime.QuadPart)+",\"kernel_cpu_100ns\":"+std::to_string(accounting.TotalKernelTime.QuadPart)+",\"peak_process_bytes\":"+std::to_string(usage.PeakProcessMemoryUsed)+",\"peak_job_bytes\":"+std::to_string(usage.PeakJobMemoryUsed)+",\"stdout_bytes\":"+std::to_string(o)+",\"stderr_bytes\":"+std::to_string(e)+"}\n";
  DWORD written=0;require(WriteFile(metrics->h,report.data(),static_cast<DWORD>(report.size()),&written,nullptr)&&written==report.size()&&FlushFileBuffers(metrics->h)&&GetTickCount64()-started<ms,"metrics publication/deadline");
  std::cout<<"CAPTURE_ONLY_HOLD_REFERENCE\n";return 0;
 }catch(const std::exception&){std::cerr<<"HOLD_REFERENCE: guardian refused\n";return 2;}
}
