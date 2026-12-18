#pragma once
#include "operational_source.hpp"
#include <sddl.h>
#include <filesystem>
namespace fs=std::filesystem;
using namespace operational;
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

// A refusal must stop the entire assigned tree; do not report the original
// timeout/output refusal as proven if native cleanup cannot be observed.
static void terminate_confirmed(HANDLE job,HANDLE proc){
 require(TerminateJobObject(job,2),"job termination unconfirmed");
 require(WaitForSingleObject(proc,5000)==WAIT_OBJECT_0,"job termination unconfirmed");
 JOBOBJECT_BASIC_ACCOUNTING_INFORMATION usage{};
 auto start=GetTickCount64();
 do{
  require(QueryInformationJobObject(job,JobObjectBasicAccountingInformation,&usage,sizeof(usage),nullptr),"job termination unconfirmed");
  if(usage.ActiveProcesses==0)return;
  Sleep(10);
 }while(GetTickCount64()-start<500);
 throw std::runtime_error("job termination unconfirmed");
}
