/* Native services outside Cairo's drawing and SDL's window/input APIs. */
#include <sys/resource.h>
#include <sys/time.h>
static int native_misc(CPU *c,const char *name,const uint64_t *a,uint64_t *result){
#define M(s) (!strcmp(name,s))
#define MR(x) do{*result=(uint64_t)(x);return 1;}while(0)
 if(M("DosDateTimeToFileTime")){unsigned date=a[0],time=a[1];struct tm tm={0};tm.tm_year=((date>>9)&127)+80;tm.tm_mon=((date>>5)&15)-1;tm.tm_mday=date&31;tm.tm_hour=(time>>11)&31;tm.tm_min=(time>>5)&63;tm.tm_sec=(time&31)*2;if(tm.tm_mon<0 || tm.tm_mon>11 || !tm.tm_mday || tm.tm_mday>31 || tm.tm_hour>23 || tm.tm_min>59 || tm.tm_sec>59){c->last_error=87;MR(0);}time_t seconds=timegm(&tm);uint64_t value=win_time(seconds,0);memcpy((void*)(uintptr_t)a[2],&value,8);MR(1);}
 if(M("LocalFileTimeToFileTime")){uint64_t value;memcpy(&value,(void*)(uintptr_t)a[0],8);time_t seconds=(int64_t)(value/10000000)-INT64_C(11644473600);struct tm tm;if(!gmtime_r(&seconds,&tm))MR(0);tm.tm_isdst=-1;seconds=mktime(&tm);uint64_t converted=win_time(seconds,(value%10000000)*100);memcpy((void*)(uintptr_t)a[1],&converted,8);MR(1);}
 if(M("GetSystemDirectoryW") || M("GetWindowsDirectoryW")){const char *path=M("GetWindowsDirectoryW")?"/":
#ifdef __APPLE__
 "/System/Library";
#else
 "/usr/lib";
#endif
 size_t n=utf16((void*)(uintptr_t)a[0],a[1],path);MR(a[1]>n?n:n+1);}
 if(M("GetProcessTimes")){if(a[0]!=UINT64_MAX){c->last_error=50;MR(0);}static uint64_t created;if(!created){struct timespec now;clock_gettime(CLOCK_REALTIME,&now);created=win_time(now.tv_sec,now.tv_nsec);}struct rusage usage;if(getrusage(RUSAGE_SELF,&usage)){c->last_error=5;MR(0);}uint64_t values[]={created,0,(uint64_t)usage.ru_stime.tv_sec*10000000+usage.ru_stime.tv_usec*10,(uint64_t)usage.ru_utime.tv_sec*10000000+usage.ru_utime.tv_usec*10};for(unsigned i=0;i<4;i++)if(a[i+1])memcpy((void*)(uintptr_t)a[i+1],&values[i],8);MR(1);}
 if(M("OpenProcess")){if(a[2]==(unsigned)getpid())MR(UINT64_MAX);c->last_error=5;MR(0);}
 if(M("SetPriorityClass")){if(a[0]!=UINT64_MAX){c->last_error=6;MR(0);}int priority=a[1]==0x40?19:a[1]==0x4000?10:a[1]==0x8000?-5:a[1]==0x80?-10:a[1]==0x100?-20:0;int ok=!setpriority(PRIO_PROCESS,0,priority);if(!ok)c->last_error=5;MR(ok);}
 if(M("SetProcessAffinityMask")){
#ifndef __APPLE__
 if(a[0]!=UINT64_MAX || !a[1]){c->last_error=87;MR(0);}cpu_set_t set;CPU_ZERO(&set);for(unsigned i=0;i<64;i++)if(a[1]&(UINT64_C(1)<<i))CPU_SET(i,&set);int ok=!sched_setaffinity(0,sizeof set,&set);if(!ok)c->last_error=87;MR(ok);
#else
 c->last_error=50;MR(0);
#endif
 }
 if(M("ReleaseStgMedium")){uint64_t medium=a[0];unsigned type=*(uint32_t*)(uintptr_t)medium;uint64_t value=*(uint64_t*)(uintptr_t)(medium+8),owner=*(uint64_t*)(uintptr_t)(medium+16);if(owner || type==4 || type==8){uint64_t object=owner?owner:value;if(object){uint64_t vtable=*(uint64_t*)(uintptr_t)object,release=*(uint64_t*)(uintptr_t)(vtable+16);callback(c,release,&object,1);}}else if(type==1 || type==2)guest_free(c,value);else if(type==16){CPU call=*c;call.r[RCX]=value;uint64_t ignored;ui_api(&call,"DeleteObject",&ignored);}memset((void*)(uintptr_t)medium,0,24);MR(0);}
 if(M("SHChangeNotify"))MR(0); /* The native file manager refreshes its own panels. */
 if(M("FindNextStreamW")){c->last_error=38;MR(0);}
 if(M("FindNextChangeNotification") || M("FindCloseChangeNotification")){c->last_error=6;MR(0);}
 /* These contracts specifically require Windows token/ACL, NT device or WNet
    facilities. Report unsupported, never success or a process abort. */
 if(M("GetFileSecurityW") || M("SetFileSecurityW") || M("LookupAccountNameW") || M("LookupPrivilegeValueW") || M("AdjustTokenPrivileges") || M("DeviceIoControl")){c->last_error=50;MR(0);}
 if(M("LsaAddAccountRights"))MR(0xc00000bb);
 if(M("LsaClose"))MR(0);
 if(M("CreateToolhelp32Snapshot")){c->last_error=50;MR(UINT64_MAX);}
 if(M("Process32FirstW") || M("Process32NextW")){c->last_error=18;MR(0);}
 if(M("WNetOpenEnumW")){if(a[4])*(uint64_t*)(uintptr_t)a[4]=0;MR(50);}
 if(M("WNetCloseEnum") || M("WNetEnumResourceW") || M("WNetAddConnection2W") || M("WNetGetResourceInformationW") || M("WNetGetResourceParentW"))MR(50);
#undef M
#undef MR
 return 0;
}
