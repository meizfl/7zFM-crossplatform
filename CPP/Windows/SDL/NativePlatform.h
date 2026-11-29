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
static int z7_executable_path(char *path,size_t size) {
 ssize_t n=readlink("/proc/self/exe",path,size-1);if(n<0)return 0;path[n]=0;return 1;
}
static int z7_memory_status(uint64_t *total,uint64_t *available) {
 struct sysinfo info;if(sysinfo(&info))return 0;*total=(uint64_t)info.totalram*info.mem_unit;*available=(uint64_t)info.freeram*info.mem_unit;return 1;
}
#endif
#endif
