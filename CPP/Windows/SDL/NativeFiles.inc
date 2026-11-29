#include <dirent.h>
#include <fnmatch.h>
#include <fcntl.h>
#include <sys/statvfs.h>
#include <utime.h>
typedef struct NativeFind {struct NativeFind *next;DIR *dir;char *base,*pattern;} NativeFind;
static NativeFind *finds;
static pthread_mutex_t find_mutex=PTHREAD_MUTEX_INITIALIZER;
static char *native_path(const uint16_t *wide) {
 return utf8(wide);
}
static uint64_t win_time(time_t t,long nano) {return ((uint64_t)t+UINT64_C(11644473600))*10000000+nano/100;}
static void file_data(const char *path,const char *name,uint64_t dest) {
 struct stat st;memset((void*)(uintptr_t)dest,0,592);if(lstat(path,&st))return;
 uint8_t *p=(void*)(uintptr_t)dest;*(uint32_t*)p=S_ISDIR(st.st_mode)?0x10:0x20;if(S_ISLNK(st.st_mode)){struct stat target;*(uint32_t*)p|=0x400;if(!stat(path,&target) && S_ISDIR(target.st_mode))*(uint32_t*)p|=0x10;uint32_t tag=UINT32_C(0xa000001d);memcpy(p+36,&tag,4);}if(!(st.st_mode&S_IWUSR))*(uint32_t*)p|=1;
 uint64_t times[]={win_time(Z7_STAT_CTIME(st).tv_sec,Z7_STAT_CTIME(st).tv_nsec),win_time(Z7_STAT_ATIME(st).tv_sec,Z7_STAT_ATIME(st).tv_nsec),win_time(Z7_STAT_MTIME(st).tv_sec,Z7_STAT_MTIME(st).tv_nsec)};memcpy(p+4,times,sizeof times);
 *(uint32_t*)(p+28)=(uint64_t)st.st_size>>32;*(uint32_t*)(p+32)=S_ISDIR(st.st_mode)?0:st.st_size;utf16((void*)(p+44),260,name);
}
static int next_file(NativeFind *f,uint64_t dest) {
 struct dirent *entry;
 while((entry=readdir(f->dir))) {
  if(fnmatch(f->pattern,entry->d_name,0))continue;
  size_t size=strlen(f->base)+strlen(entry->d_name)+2;char *path=malloc(size);snprintf(path,size,"%s/%s",f->base,entry->d_name);file_data(path,entry->d_name,dest);free(path);return 1;
 }
 return 0;
}
static int native_copy_file(CPU *c,const char *from,const char *to,uint64_t progress,uint64_t user,uint64_t cancel,unsigned flags){
 int source=open(from,O_RDONLY|O_CLOEXEC);if(source<0){c->last_error=errno==ENOENT?2:5;return 0;}struct stat st,dest_st;if(fstat(source,&st) || !S_ISREG(st.st_mode)){close(source);c->last_error=5;return 0;}if(!stat(to,&dest_st) && st.st_dev==dest_st.st_dev && st.st_ino==dest_st.st_ino){close(source);c->last_error=32;return 0;}
 int dest=open(to,O_WRONLY|O_CREAT|O_CLOEXEC|((flags&1)?O_EXCL:O_TRUNC),0600);if(dest<0){close(source);c->last_error=errno==EEXIST?80:errno==ENOENT?3:5;return 0;}char *buffer=malloc(1024*1024);if(!buffer){close(source);close(dest);unlink(to);c->last_error=8;return 0;}uint64_t copied=0;int ok=1,remove_partial=1,quiet=0;
 for(;;){if(cancel && *(volatile int32_t*)(uintptr_t)cancel){c->last_error=1235;ok=0;break;}ssize_t count=read(source,buffer,1024*1024);if(count<0 && errno==EINTR)continue;if(count<0){c->last_error=30;ok=0;break;}if(!count)break;size_t offset=0;while(offset<(size_t)count){ssize_t n=write(dest,buffer+offset,count-offset);if(n<0 && errno==EINTR)continue;if(n<=0){c->last_error=errno==ENOSPC?112:29;ok=0;break;}offset+=n;}if(!ok)break;copied+=count;
  if(progress && !quiet){uint64_t args[]={st.st_size,copied,st.st_size,copied,1,0,0,0,user};callback(c,progress,args,9);unsigned response=c->r[RAX];if(response==3)quiet=1;else if(response==1 || response==2){c->last_error=1235;remove_partial=response!=2;ok=0;break;}}
 }
 if(ok){struct timespec times[]={Z7_STAT_ATIME(st),Z7_STAT_MTIME(st)};fchmod(dest,st.st_mode&0777);z7_futimens(dest,times);}free(buffer);close(source);if(close(dest) && ok){c->last_error=29;ok=0;}if(!ok && remove_partial)unlink(to);return ok;
}
#include "NativeReparse.inc"
static int native_files(CPU *c,const char *name,const uint64_t *a,uint64_t *r) {
#define F(s) (!strcmp(name,s))
#define R(x) do{*r=(uint64_t)(x);return 1;}while(0)
 if(F("DeviceIoControl"))R(native_reparse_ioctl(c,a));
 if(F("FindFirstFileW")) {char *path=native_path((void*)(uintptr_t)a[0]);if(!path)R(UINT64_MAX);char *slash=strrchr(path,'/');NativeFind *f=calloc(1,sizeof *f);if(!f){SDL_free(path);R(UINT64_MAX);}f->pattern=strdup(slash?slash+1:path);if(!strcmp(f->pattern,"*.*")){free(f->pattern);f->pattern=strdup("*");}if(slash){*slash=0;f->base=strdup(*path?path:"/");}else f->base=strdup(".");SDL_free(path);f->dir=opendir(f->base);if(!f->dir || !next_file(f,a[1])){if(f->dir)closedir(f->dir);free(f->base);free(f->pattern);free(f);c->last_error=2;R(UINT64_MAX);}pthread_mutex_lock(&find_mutex);f->next=finds;finds=f;pthread_mutex_unlock(&find_mutex);R((uintptr_t)f);}
 if(F("FindNextFileW") || F("FindClose")){pthread_mutex_lock(&find_mutex);NativeFind **link=&finds;while(*link && (uintptr_t)*link!=a[0])link=&(*link)->next;if(!*link){pthread_mutex_unlock(&find_mutex);return 0;}NativeFind *f=*link;if(F("FindClose")){*link=f->next;pthread_mutex_unlock(&find_mutex);closedir(f->dir);free(f->base);free(f->pattern);free(f);R(1);}int ok=next_file(f,a[1]);pthread_mutex_unlock(&find_mutex);if(!ok)c->last_error=18;R(ok);}
 if(F("GetLogicalDriveStringsW")){static const uint16_t drives[]={'/',0,0};if(a[0]<3)R(3);memcpy((void*)(uintptr_t)a[1],drives,sizeof drives);R(2);}
 if(F("GetDriveTypeW"))R(3);
 if(F("GetVolumeInformationW")){if(a[1])utf16((void*)(uintptr_t)a[1],a[2],"Linux");if(a[3])*(uint32_t*)(uintptr_t)a[3]=0;if(a[4])*(uint32_t*)(uintptr_t)a[4]=255;if(a[5])*(uint32_t*)(uintptr_t)a[5]=3;if(a[6])utf16((void*)(uintptr_t)a[6],a[7],"POSIX");R(1);}
 if(F("GetDiskFreeSpaceExW") || F("GetDiskFreeSpaceW")){char *path=native_path((void*)(uintptr_t)a[0]);struct statvfs st;int ok=path && !statvfs(path,&st);SDL_free(path);if(!ok){c->last_error=3;R(0);}if(F("GetDiskFreeSpaceExW")){if(a[1])*(uint64_t*)(uintptr_t)a[1]=st.f_bavail*st.f_frsize;if(a[2])*(uint64_t*)(uintptr_t)a[2]=st.f_blocks*st.f_frsize;if(a[3])*(uint64_t*)(uintptr_t)a[3]=st.f_bfree*st.f_frsize;}else{if(a[1])*(uint32_t*)(uintptr_t)a[1]=1;if(a[2])*(uint32_t*)(uintptr_t)a[2]=st.f_frsize;if(a[3])*(uint32_t*)(uintptr_t)a[3]=st.f_bfree;if(a[4])*(uint32_t*)(uintptr_t)a[4]=st.f_blocks;}R(1);}
 if(F("SetCurrentDirectoryW")){char *path=native_path((void*)(uintptr_t)a[0]);int ok=path && !chdir(path);SDL_free(path);if(!ok)c->last_error=3;R(ok);}
 if(F("GetTempPathW")){const char *path="/tmp/";size_t n=utf16((void*)(uintptr_t)a[1],a[0],path);R(n<a[0]?n:n+1);}
 if(F("CreateDirectoryW") || F("DeleteFileW") || F("RemoveDirectoryW")){char *path=native_path((void*)(uintptr_t)a[0]);int rc=-1;if(path){if(F("CreateDirectoryW"))rc=mkdir(path,0777);else if(F("DeleteFileW"))rc=unlink(path);else{struct stat entry;rc=(!lstat(path,&entry) && S_ISLNK(entry.st_mode))?unlink(path):rmdir(path);}}SDL_free(path);if(rc)c->last_error=errno==EEXIST?183:errno==ENOENT?2:5;R(rc==0);}
 if(F("CopyFileExW") || F("CopyFileW")){char *from=native_path((void*)(uintptr_t)a[0]),*to=native_path((void*)(uintptr_t)a[1]);int ok=from && to && native_copy_file(c,from,to,F("CopyFileW")?0:a[2],F("CopyFileW")?0:a[3],F("CopyFileW")?0:a[4],F("CopyFileW")?!!a[2]:a[5]);SDL_free(from);SDL_free(to);R(ok);}
 if(F("MoveFileW") || F("MoveFileExW") || F("MoveFileWithProgressW")){char *from=native_path((void*)(uintptr_t)a[0]),*to=native_path((void*)(uintptr_t)a[1]);int rc=-1;if(from && to){unsigned flags=F("MoveFileW")?0:F("MoveFileExW")?a[2]:a[4];if(!(flags&1) && !access(to,F_OK))errno=EEXIST;else{rc=rename(from,to);if(rc && errno==EXDEV && (flags&2)){int ok=native_copy_file(c,from,to,F("MoveFileWithProgressW")?a[2]:0,F("MoveFileWithProgressW")?a[3]:0,0,(flags&1)?0:1);if(ok)rc=unlink(from);else{SDL_free(from);SDL_free(to);R(0);}}}}SDL_free(from);SDL_free(to);if(rc)c->last_error=errno==EEXIST?183:5;R(rc==0);}
 if(F("CompareFileTime")){uint64_t x,y;memcpy(&x,(void*)(uintptr_t)a[0],8);memcpy(&y,(void*)(uintptr_t)a[1],8);R(x<y?-1:x>y?1:0);}
 if(F("FileTimeToSystemTime")){uint64_t value;memcpy(&value,(void*)(uintptr_t)a[0],8);time_t seconds=value/10000000-UINT64_C(11644473600);struct tm tm;if(!gmtime_r(&seconds,&tm))R(0);uint16_t *p=(void*)(uintptr_t)a[1];p[0]=tm.tm_year+1900;p[1]=tm.tm_mon+1;p[2]=tm.tm_wday;p[3]=tm.tm_mday;p[4]=tm.tm_hour;p[5]=tm.tm_min;p[6]=tm.tm_sec;p[7]=(value%10000000)/10000;R(1);}
 if(F("FileTimeToLocalFileTime")){uint64_t value;memcpy(&value,(void*)(uintptr_t)a[0],8);time_t seconds=value/10000000-UINT64_C(11644473600);struct tm local;if(!localtime_r(&seconds,&local))R(0);value+=(int64_t)local.tm_gmtoff*10000000;memcpy((void*)(uintptr_t)a[1],&value,8);R(1);}
 if(F("GetFileInformationByHandle")){FILE *file=host_file(c,a[0]);struct stat st;if(!file || fstat(fileno(file),&st)){c->last_error=6;R(0);}uint8_t *p=(void*)(uintptr_t)a[1];memset(p,0,52);*(uint32_t*)p=S_ISDIR(st.st_mode)?0x10:0x20;uint64_t times[]={win_time(Z7_STAT_CTIME(st).tv_sec,Z7_STAT_CTIME(st).tv_nsec),win_time(Z7_STAT_ATIME(st).tv_sec,Z7_STAT_ATIME(st).tv_nsec),win_time(Z7_STAT_MTIME(st).tv_sec,Z7_STAT_MTIME(st).tv_nsec)};memcpy(p+4,times,24);*(uint32_t*)(p+28)=st.st_dev;*(uint32_t*)(p+32)=(uint64_t)st.st_size>>32;*(uint32_t*)(p+36)=st.st_size;*(uint32_t*)(p+40)=st.st_nlink;*(uint32_t*)(p+44)=(uint64_t)st.st_ino>>32;*(uint32_t*)(p+48)=st.st_ino;R(1);}
 if(F("SetFilePointer")){FILE *f=host_file(c,a[0]);if(!f){c->last_error=6;R(UINT32_MAX);}int64_t offset=(int32_t)a[1];if(a[2])offset=((int64_t)*(int32_t*)(uintptr_t)a[2]<<32)|(uint32_t)a[1];int whence=a[3]==0?SEEK_SET:a[3]==1?SEEK_CUR:SEEK_END;if(fseeko(f,offset,whence)){c->last_error=87;R(UINT32_MAX);}uint64_t pos=ftello(f);if(a[2])*(uint32_t*)(uintptr_t)a[2]=pos>>32;R((uint32_t)pos);}
 if(F("SetFileTime")){FILE *f=host_file(c,a[0]);if(!f){c->last_error=6;R(0);}struct timespec times[2];for(unsigned i=0;i<2;i++){uint64_t value=0;if(a[i+2])memcpy(&value,(void*)(uintptr_t)a[i+2],8);if(!a[i+2] || value==UINT64_MAX){times[i].tv_sec=0;times[i].tv_nsec=UTIME_OMIT;}else{times[i].tv_sec=(int64_t)(value/10000000)-INT64_C(11644473600);times[i].tv_nsec=(value%10000000)*100;}}unsigned flags=0;char *path=host_file_path(c,a[0],&flags);int ok=(path && (flags&0x00200000))?!z7_utimensat(AT_FDCWD,path,times,AT_SYMLINK_NOFOLLOW):!z7_futimens(fileno(f),times);free(path);if(!ok)c->last_error=native_file_error(errno);R(ok);}
 if(F("SetFileAttributesW")){char *path=native_path((void*)(uintptr_t)a[0]);struct stat st;int rc=path?lstat(path,&st):-1;if(!rc && !S_ISLNK(st.st_mode)){mode_t mode=st.st_mode;if(a[1]&0x8000){mode=(mode_t)(a[1]>>16);if(S_ISDIR(st.st_mode))mode|=S_IRUSR|S_IWUSR|S_IXUSR;mode=(mode&07777)&host_mode_mask(c);}else{if(a[1]&1)mode&=~(S_IWUSR|S_IWGRP|S_IWOTH);else mode|=S_IWUSR;}rc=chmod(path,mode);}SDL_free(path);if(rc)c->last_error=native_file_error(errno);R(rc==0);}
 if(F("SetEndOfFile")){FILE *f=host_file(c,a[0]);R(f && !fflush(f) && !ftruncate(fileno(f),ftello(f)));}
 if(F("FindFirstChangeNotificationW")){c->last_error=120;R(UINT64_MAX);}
 if(F("FindFirstStreamW")){c->last_error=38;R(UINT64_MAX);}
#undef F
#undef R
 return 0;
}
