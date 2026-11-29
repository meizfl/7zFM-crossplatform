#ifndef Z7_NATIVE_PLATFORM_H
#define Z7_NATIVE_PLATFORM_H
#include <stdint.h>
#include <stddef.h>
#include <unistd.h>
#if defined(__APPLE__)
#include <mach-o/dyld.h>
#include <sys/sysctl.h>
#include <mach/mach.h>
#define Z7_STAT_CTIME(st) ((st).st_ctimespec)
#define Z7_STAT_ATIME(st) ((st).st_atimespec)
#define Z7_STAT_MTIME(st) ((st).st_mtimespec)
/* Sierra lacks futimens/utimensat (introduced in 10.13). Keep nanosecond
 * precision on newer systems; the older native API has microsecond precision. */
#include <sys/time.h>
#include <sys/stat.h>
#include <fcntl.h>
#include <errno.h>
static int z7_legacy_times(const struct timespec input[2],const struct stat *st,struct timeval output[2]) {
 struct timeval now;if(gettimeofday(&now,NULL))return -1;
 for(unsigned i=0;i<2;i++) {
  struct timespec value=input[i];
  if(value.tv_nsec==UTIME_OMIT)value=i ? st->st_mtimespec : st->st_atimespec;
  if(value.tv_nsec==UTIME_NOW)output[i]=now;
  else {output[i].tv_sec=value.tv_sec;output[i].tv_usec=value.tv_nsec/1000;}
 }return 0;
}
static int z7_legacy_futimens(int fd,const struct timespec times[2]) {
 struct stat st;struct timeval values[2];if(fstat(fd,&st) || z7_legacy_times(times,&st,values))return -1;
 return futimes(fd,values);
}
static int z7_legacy_utimensat(int directory,const char *path,const struct timespec times[2],int flags) {
 /* The bridge calls this for absolute symlink paths, relative to AT_FDCWD. */
 if(directory!=AT_FDCWD || flags!=AT_SYMLINK_NOFOLLOW){errno=ENOTSUP;return -1;}
 struct stat st;struct timeval values[2];if(lstat(path,&st) || z7_legacy_times(times,&st,values))return -1;
 return lutimes(path,values);
}
static int z7_futimens(int fd,const struct timespec times[2]) {
 if(__builtin_available(macOS 10.13,*))return futimens(fd,times);
 return z7_legacy_futimens(fd,times);
}
static int z7_utimensat(int directory,const char *path,const struct timespec times[2],int flags) {
 if(__builtin_available(macOS 10.13,*))return utimensat(directory,path,times,flags);
 return z7_legacy_utimensat(directory,path,times,flags);
}
static int z7_executable_path(char *path,size_t size) {
 uint32_t count=(uint32_t)size;return _NSGetExecutablePath(path,&count)==0;
}
static int z7_memory_status(uint64_t *total,uint64_t *available) {
 size_t size=sizeof *total;if(sysctlbyname("hw.memsize",total,&size,NULL,0))return 0;
 vm_statistics64_data_t vm;mach_msg_type_number_t count=HOST_VM_INFO64_COUNT;vm_size_t page=0;
 if(host_page_size(mach_host_self(),&page)!=KERN_SUCCESS || host_statistics64(mach_host_self(),HOST_VM_INFO64,(host_info64_t)&vm,&count)!=KERN_SUCCESS)return 0;
 *available=(uint64_t)(vm.free_count+vm.inactive_count)*page;return 1;
}
#else
#include <sys/sysinfo.h>
#define Z7_STAT_CTIME(st) ((st).st_ctim)
#define Z7_STAT_ATIME(st) ((st).st_atim)
#define Z7_STAT_MTIME(st) ((st).st_mtim)
#define z7_futimens futimens
#define z7_utimensat utimensat
static int z7_executable_path(char *path,size_t size) {
 ssize_t n=readlink("/proc/self/exe",path,size-1);if(n<0)return 0;path[n]=0;return 1;
}
static int z7_memory_status(uint64_t *total,uint64_t *available) {
 struct sysinfo info;if(sysinfo(&info))return 0;*total=(uint64_t)info.totalram*info.mem_unit;*available=(uint64_t)info.freeram*info.mem_unit;return 1;
}
#endif
#endif
