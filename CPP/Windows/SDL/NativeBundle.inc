/* A distributed static ELF carries its separate worker and data internally.
   Extraction is into an owner-only, content-addressed application cache. */
#include <fcntl.h>
extern const unsigned char z7_payload_start[],z7_payload_end[];
static char z7_bundle_program[PATH_MAX];
const char *z7_bundle_executable(void){return z7_bundle_program;}
static int bundle_directory(const char *path){
 struct stat st;if(mkdir(path,0700) && errno!=EEXIST)return 0;
 return !lstat(path,&st) && S_ISDIR(st.st_mode) && st.st_uid==getuid() && !(st.st_mode&077);
}
static int bundle_parents(char *path){
 for(char *p=path+1;*p;p++)if(*p=='/'){*p=0;struct stat st;int ok=!stat(path,&st) && S_ISDIR(st.st_mode);if(!ok)ok=bundle_directory(path);*p='/';if(!ok)return 0;}return 1;
}
static uint32_t bundle_u32(const unsigned char *p){return (uint32_t)p[0]|(uint32_t)p[1]<<8|(uint32_t)p[2]<<16|(uint32_t)p[3]<<24;}
static int bundle_file(const char *path,const unsigned char *data,size_t size,unsigned mode){
 int fd=open(path,O_RDONLY|O_CLOEXEC|O_NOFOLLOW);int equal=fd>=0;
 if(fd>=0){struct stat st;if(fstat(fd,&st) || !S_ISREG(st.st_mode) || st.st_uid!=getuid() || st.st_size!=(off_t)size || (st.st_mode&0777)!=mode)equal=0;
  unsigned char block[8192];size_t offset=0;while(equal && offset<size){size_t count=size-offset;if(count>sizeof block)count=sizeof block;ssize_t got=read(fd,block,count);if(got<0 && errno==EINTR)continue;if(got<=0 || memcmp(block,data+offset,(size_t)got)){equal=0;break;}offset+=(size_t)got;}close(fd);if(equal)return 1;
 }
 char temp[PATH_MAX];if(snprintf(temp,sizeof temp,"%s.new.%ld",path,(long)getpid())>=(int)sizeof temp)return 0;
 fd=open(temp,O_WRONLY|O_CREAT|O_EXCL|O_CLOEXEC|O_NOFOLLOW,0600);if(fd<0)return 0;size_t offset=0;int ok=1;
 while(offset<size){ssize_t count=write(fd,data+offset,size-offset);if(count<0 && errno==EINTR)continue;if(count<=0){ok=0;break;}offset+=(size_t)count;}
 if(ok && fchmod(fd,mode))ok=0;if(close(fd))ok=0;if(ok && rename(temp,path))ok=0;if(!ok)unlink(temp);return ok;
}
static int z7_bundle_prepare(void){
 char root[PATH_MAX],self[PATH_MAX];const char *profile=getenv("Z7_PROFILE"),*cache=getenv("XDG_CACHE_HOME"),*home=getenv("HOME");
 int length=profile && *profile?snprintf(root,sizeof root,"%s/bundles",profile):cache && *cache?snprintf(root,sizeof root,"%s/7zFM/bundles",cache):home && *home?snprintf(root,sizeof root,"%s/.cache/7zFM/bundles",home):-1;
 if(length<0 || length>=(int)sizeof root || !bundle_parents(root) || !bundle_directory(root))return 0;
 char base[PATH_MAX];if(snprintf(base,sizeof base,"%s/%s",root,Z7_BUNDLE_ID)>=(int)sizeof base || !bundle_directory(base))return 0;
 const unsigned char *p=z7_payload_start,*end=z7_payload_end;if(end-p<8 || memcmp(p,"Z7PK1\0\0\0",8))return 0;p+=8;
 while(end-p>=16){uint32_t path_size=bundle_u32(p),mode=bundle_u32(p+4);uint64_t size=(uint64_t)bundle_u32(p+8)|(uint64_t)bundle_u32(p+12)<<32;p+=16;if(!path_size)break;
  if(path_size>=PATH_MAX || size>SIZE_MAX || size>(uint64_t)(end-p) || path_size>(uint64_t)(end-p)-size)return 0;char relative[PATH_MAX];memcpy(relative,p,path_size);relative[path_size]=0;p+=path_size;
  if(relative[0]=='/' || strstr(relative,"../") || strstr(relative,"/..") || strlen(relative)!=path_size)return 0;
  char path[PATH_MAX];if(snprintf(path,sizeof path,"%s/%s",base,relative)>=(int)sizeof path || !bundle_parents(path) || !bundle_file(path,p,(size_t)size,mode&0700))return 0;p+=(size_t)size;
 }
 ssize_t size=readlink("/proc/self/exe",self,sizeof self-1);if(size<0)return 0;self[size]=0;
 if(snprintf(z7_bundle_program,sizeof z7_bundle_program,"%s/7zFM",base)>=(int)sizeof z7_bundle_program)return 0;
 char target[PATH_MAX];ssize_t n=readlink(z7_bundle_program,target,sizeof target-1);if(n>=0){target[n]=0;if(!strcmp(target,self))return 1;}
 char linkpath[PATH_MAX];if(snprintf(linkpath,sizeof linkpath,"%s/7zFM.link.%ld",base,(long)getpid())>=(int)sizeof linkpath)return 0;
 if(symlink(self,linkpath))return 0;if(rename(linkpath,z7_bundle_program)){unlink(linkpath);return 0;}return 1;
}
