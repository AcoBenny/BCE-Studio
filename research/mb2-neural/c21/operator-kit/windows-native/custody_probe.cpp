#define WIN32_LEAN_AND_MEAN
#define NOMINMAX
#include <windows.h>
#include <aclapi.h>
#include <sddl.h>
#include <iostream>
#include <string>
#include <vector>
#include <stdexcept>
#include <cstdint>
static void ck(bool v,const char* s){if(!v)throw std::runtime_error(s);}
struct H{HANDLE h; explicit H(HANDLE v):h(v){} ~H(){if(h&&h!=INVALID_HANDLE_VALUE)CloseHandle(h);} H(const H&)=delete;};
static bool valid(HANDLE h){return h&&h!=INVALID_HANDLE_VALUE;}
constexpr SIZE_T mem=512ull*1024*1024;
static void check_file(HANDLE h){
 BY_HANDLE_FILE_INFORMATION i{}; ck(GetFileInformationByHandle(h,&i),"file identity");
 ck(GetFileType(h)==FILE_TYPE_DISK && !(i.dwFileAttributes&(FILE_ATTRIBUTE_REPARSE_POINT|FILE_ATTRIBUTE_DIRECTORY))&&i.nNumberOfLinks==1,"unsafe file");
}
static std::wstring sid(){
 H t(nullptr);ck(OpenProcessToken(GetCurrentProcess(),TOKEN_QUERY,&t.h),"token");
 DWORD n=0;GetTokenInformation(t.h,TokenUser,nullptr,0,&n);ck(n>0,"token size");
 std::vector<BYTE> b(n);ck(GetTokenInformation(t.h,TokenUser,b.data(),n,&n),"token user");
 LPWSTR p=nullptr;ck(ConvertSidToStringSidW(reinterpret_cast<TOKEN_USER*>(b.data())->User.Sid,&p),"SID");
 std::wstring r(p);LocalFree(p);return r;
}
static void acl_check(HANDLE h){
 PSID owner=nullptr;PACL dacl=nullptr;PSECURITY_DESCRIPTOR sd=nullptr;
 ck(GetSecurityInfo(h,SE_FILE_OBJECT,OWNER_SECURITY_INFORMATION|DACL_SECURITY_INFORMATION,&owner,nullptr,&dacl,nullptr,&sd)==ERROR_SUCCESS,"ACL read");
 SECURITY_DESCRIPTOR_CONTROL control{};DWORD rev=0;
 bool ok=dacl&&GetSecurityDescriptorControl(sd,&control,&rev)&&(control&SE_DACL_PROTECTED);
 PSID expected=nullptr;auto s=sid();ck(ConvertStringSidToSidW(s.c_str(),&expected),"SID parse");
 ok=ok&&owner&&EqualSid(owner,expected)&&dacl->AceCount==1;
 if(ok){void* a=nullptr;ok=GetAce(dacl,0,&a)&&static_cast<ACE_HEADER*>(a)->AceType==ACCESS_ALLOWED_ACE_TYPE;
 if(ok){auto* ace=static_cast<ACCESS_ALLOWED_ACE*>(a);ok=EqualSid(&ace->SidStart,expected)&&!(ace->Header.AceFlags&INHERITED_ACE);}}
 LocalFree(expected);LocalFree(sd);ck(ok,"non-private ACL");
}
static DWORD launch(const std::wstring& exe,HANDLE input,bool hang,bool probe=false){
 H job(CreateJobObjectW(nullptr,nullptr));ck(valid(job.h),"job");
 JOBOBJECT_EXTENDED_LIMIT_INFORMATION lim{};
 lim.BasicLimitInformation.LimitFlags=JOB_OBJECT_LIMIT_KILL_ON_JOB_CLOSE|JOB_OBJECT_LIMIT_ACTIVE_PROCESS|JOB_OBJECT_LIMIT_PROCESS_MEMORY|JOB_OBJECT_LIMIT_JOB_MEMORY|JOB_OBJECT_LIMIT_PROCESS_TIME;
 lim.BasicLimitInformation.ActiveProcessLimit=1;
 lim.BasicLimitInformation.PerProcessUserTimeLimit.QuadPart=300ll*10000000;
 lim.ProcessMemoryLimit=lim.JobMemoryLimit=mem;
 ck(SetInformationJobObject(job.h,JobObjectExtendedLimitInformation,&lim,sizeof(lim)),"job limits");
 JOBOBJECT_EXTENDED_LIMIT_INFORMATION got{};
 ck(QueryInformationJobObject(job.h,JobObjectExtendedLimitInformation,&got,sizeof(got),nullptr)&&got.BasicLimitInformation.LimitFlags==lim.BasicLimitInformation.LimitFlags&&got.ProcessMemoryLimit==mem&&got.JobMemoryLimit==mem&&got.BasicLimitInformation.ActiveProcessLimit==1,"job readback");
 H inherited(nullptr);ck(DuplicateHandle(GetCurrentProcess(),input,GetCurrentProcess(),&inherited.h,GENERIC_READ,TRUE,0),"duplicate read handle");
 SIZE_T size=0;InitializeProcThreadAttributeList(nullptr,1,0,&size);ck(size>0,"attribute size");
 std::vector<BYTE> attrs(size);STARTUPINFOEXW si{};si.StartupInfo.cb=sizeof(si);si.lpAttributeList=reinterpret_cast<LPPROC_THREAD_ATTRIBUTE_LIST>(attrs.data());
 ck(InitializeProcThreadAttributeList(si.lpAttributeList,1,0,&size),"attribute init");
 struct Guard{LPPROC_THREAD_ATTRIBUTE_LIST p;~Guard(){DeleteProcThreadAttributeList(p);}} guard{si.lpAttributeList};
 ck(UpdateProcThreadAttribute(si.lpAttributeList,0,PROC_THREAD_ATTRIBUTE_HANDLE_LIST,&inherited.h,sizeof(HANDLE),nullptr,nullptr),"explicit inheritance");
 std::wstring cmd=L"\""+exe+L"\""+(probe?L" --handle-probe ":L" --fixture-child ")+std::to_wstring(reinterpret_cast<uintptr_t>(inherited.h))+(probe?L"":(hang?L" hang":L" read"));
 PROCESS_INFORMATION pi{};
 ck(CreateProcessW(exe.c_str(),cmd.data(),nullptr,nullptr,TRUE,CREATE_SUSPENDED|EXTENDED_STARTUPINFO_PRESENT|CREATE_NO_WINDOW,nullptr,nullptr,&si.StartupInfo,&pi),"suspended create");
 H p(pi.hProcess),t(pi.hThread);
 if(!AssignProcessToJobObject(job.h,p.h)){TerminateProcess(p.h,1);WaitForSingleObject(p.h,5000);throw std::runtime_error("assign job");}
 ck(ResumeThread(t.h)!=DWORD(-1),"resume");
 DWORD w=WaitForSingleObject(p.h,hang?1000:10000);
 if(hang){ck(w==WAIT_TIMEOUT,"timeout not exercised");ck(TerminateJobObject(job.h,77),"terminate job");ck(WaitForSingleObject(p.h,5000)==WAIT_OBJECT_0,"child survived");}
 else ck(w==WAIT_OBJECT_0,"child failed/timeout");
 DWORD code=0;ck(GetExitCodeProcess(p.h,&code),"exit read");return code;
}
int wmain(int argc,wchar_t**argv){
 try{
 if(argc==4&&std::wstring(argv[1])==L"--fixture-child"){
  auto h=reinterpret_cast<HANDLE>(static_cast<uintptr_t>(std::stoull(argv[2])));check_file(h);
  if(std::wstring(argv[3])==L"hang"){Sleep(60000);return 9;}
  char b[4]{};DWORD n=0;LARGE_INTEGER zero{};ck(SetFilePointerEx(h,zero,nullptr,FILE_BEGIN)&&ReadFile(h,b,4,&n,nullptr)&&n==4&&std::string(b,4)=="BCE!","inherited handle read");
  ck(!WriteFile(h,"X",1,&n,nullptr),"read-only handle is writable");
  void* excess=VirtualAlloc(nullptr,mem+64*1024*1024,MEM_RESERVE|MEM_COMMIT,PAGE_READWRITE);
  if(excess){VirtualFree(excess,0,MEM_RELEASE);throw std::runtime_error("memory limit ineffective");}
  return 0;
 }
 ck(argc==4,"fixture directory and two exact candidate paths required");
 MEMORYSTATUSEX available{};available.dwLength=sizeof(available);ck(GlobalMemoryStatusEx(&available)&&available.ullAvailPhys>=2*mem,"memory headroom");
 ULARGE_INTEGER disk{};ck(GetDiskFreeSpaceExW(argv[1],&disk,nullptr,nullptr)&&disk.QuadPart>=4*1024*1024,"disk headroom");
 std::wstring root=argv[1],path=root+L"\\fixture.bin";
 H dir(CreateFileW(root.c_str(),READ_CONTROL|FILE_READ_ATTRIBUTES,FILE_SHARE_READ|FILE_SHARE_WRITE,nullptr,OPEN_EXISTING,FILE_FLAG_BACKUP_SEMANTICS|FILE_FLAG_OPEN_REPARSE_POINT,nullptr));
 ck(valid(dir.h),"root handle");BY_HANDLE_FILE_INFORMATION di{};ck(GetFileInformationByHandle(dir.h,&di)&&(di.dwFileAttributes&FILE_ATTRIBUTE_DIRECTORY)&&!(di.dwFileAttributes&FILE_ATTRIBUTE_REPARSE_POINT),"root reparse");acl_check(dir.h);
 auto s=L"O:"+sid()+L"D:P(A;;FA;;;"+sid()+L")";PSECURITY_DESCRIPTOR sd=nullptr;
 ck(ConvertStringSecurityDescriptorToSecurityDescriptorW(s.c_str(),SDDL_REVISION_1,&sd,nullptr),"fixture ACL");
 SECURITY_ATTRIBUTES sa{sizeof(sa),sd,FALSE};
 {H f(CreateFileW(path.c_str(),GENERIC_WRITE,0,&sa,CREATE_NEW,FILE_ATTRIBUTE_NORMAL,nullptr));LocalFree(sd);ck(valid(f.h),"exclusive fixture create");DWORD n;ck(WriteFile(f.h,"BCE!",4,&n,nullptr)&&n==4,"fixture write");}
 H input(CreateFileW(path.c_str(),GENERIC_READ|READ_CONTROL,FILE_SHARE_READ,nullptr,OPEN_EXISTING,FILE_FLAG_OPEN_REPARSE_POINT,nullptr));ck(valid(input.h),"read-only lock");check_file(input.h);acl_check(input.h);
 H bad(CreateFileW(path.c_str(),GENERIC_WRITE,FILE_SHARE_READ,nullptr,OPEN_EXISTING,0,nullptr));ck(!valid(bad.h)&&GetLastError()==ERROR_SHARING_VIOLATION,"write lock failure");ck(!DeleteFileW(path.c_str())&&GetLastError()==ERROR_SHARING_VIOLATION,"delete lock failure");
 wchar_t exe[32768];DWORD n=GetModuleFileNameW(nullptr,exe,32768);ck(n>0&&n<32768,"exe path");
 ck(launch(exe,input.h,false)==0,"handle child");ck(launch(exe,input.h,true)==77,"timeout child");
 std::wstring ggpath=root+L"\\fixture.gguf";
 PSECURITY_DESCRIPTOR gsd=nullptr;ck(ConvertStringSecurityDescriptorToSecurityDescriptorW(s.c_str(),SDDL_REVISION_1,&gsd,nullptr),"GGUF ACL");
 SECURITY_ATTRIBUTES gsa{sizeof(gsa),gsd,FALSE};
 unsigned char gguf[32]={'G','G','U','F',3};
 {H f(CreateFileW(ggpath.c_str(),GENERIC_WRITE,0,&gsa,CREATE_NEW,FILE_ATTRIBUTE_NORMAL,nullptr));LocalFree(gsd);ck(valid(f.h),"exclusive GGUF fixture");DWORD written;ck(WriteFile(f.h,gguf,32,&written,nullptr)&&written==32,"GGUF fixture write");}
 H gg(CreateFileW(ggpath.c_str(),GENERIC_READ|READ_CONTROL,FILE_SHARE_READ,nullptr,OPEN_EXISTING,FILE_FLAG_OPEN_REPARSE_POINT,nullptr));ck(valid(gg.h),"GGUF lock");check_file(gg.h);acl_check(gg.h);
 for(int i=2;i<4;i++){ck(launch(argv[i],input.h,false,true)==2,"bad fixture not rejected");ck(launch(argv[i],gg.h,false,true)==0,"GGUF handle stream failed");}
 std::cout<<"WIN32_FIXTURE_ACL_HANDLE_JOB_TIMEOUT_AND_BOTH_GGUF_STREAMS_PASS / HOLD_REFERENCE\n";return 0;
 }catch(const std::exception&e){std::cerr<<"HOLD_REFERENCE: "<<e.what()<<"\n";return 2;}
}
