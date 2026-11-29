/* Exercise the actual Sierra fallback even when CI runs on newer macOS. */
#include <assert.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include "../CPP/Windows/SDL/NativePlatform.h"
int main(void) {
 char root[]="/tmp/7zip-sierra-time-XXXXXX";assert(mkdtemp(root));
 char path[1024],link[1024];snprintf(path,sizeof path,"%s/file",root);snprintf(link,sizeof link,"%s/link",root);
 int fd=open(path,O_CREAT|O_EXCL|O_RDWR,0600);assert(fd>=0);assert(!symlink("file",link));
 struct timespec times[2]={{946684800,123456789},{946684801,987654321}};
 assert(!z7_legacy_futimens(fd,times));struct stat st;assert(!fstat(fd,&st));
 assert(st.st_atimespec.tv_sec==times[0].tv_sec && st.st_atimespec.tv_nsec==123456000);
 assert(st.st_mtimespec.tv_sec==times[1].tv_sec && st.st_mtimespec.tv_nsec==987654000);
 times[0].tv_sec+=20;times[1].tv_sec+=20;
 assert(!z7_legacy_utimensat(AT_FDCWD,link,times,AT_SYMLINK_NOFOLLOW));assert(!lstat(link,&st));
 assert(st.st_mtimespec.tv_sec==times[1].tv_sec);
 assert(!fstat(fd,&st) && st.st_mtimespec.tv_sec==946684801); /* Do not follow symlink. */
 times[0].tv_nsec=UTIME_NOW;times[1].tv_nsec=UTIME_OMIT;
 assert(!z7_legacy_futimens(fd,times));assert(!fstat(fd,&st));
 assert(st.st_mtimespec.tv_sec==946684801 && st.st_mtimespec.tv_nsec==987654000);
 assert(st.st_atimespec.tv_sec>946684801);
 close(fd);assert(!unlink(link));assert(!unlink(path));assert(!rmdir(root));
 puts("PASS: Sierra timestamp fallback, microseconds, symlink isolation, OMIT and NOW");return 0;
}
