// Native handles and UTF-16 contracts needed by the original 7-Zip sources.
#include <pthread.h>

#include <time.h>
#include <wctype.h>
typedef struct NativeEvent {struct NativeEvent *next;pthread_mutex_t mutex;pthread_cond_t cond;int manual,signalled,semaphore,maximum;} NativeEvent;
static NativeEvent *events;
static pthread_mutex_t event_mutex=PTHREAD_MUTEX_INITIALIZER;
typedef struct NativeVirtual {struct NativeVirtual *next;void *address;size_t size;} NativeVirtual;
static NativeVirtual *virtuals;
static pthread_mutex_t virtual_mutex=PTHREAD_MUTEX_INITIALIZER;
static NativeEvent *event_handle(uint64_t h){pthread_mutex_lock(&event_mutex);NativeEvent *found=NULL;for(NativeEvent *p=events;p;p=p->next)if((uintptr_t)p==h){found=p;break;}pthread_mutex_unlock(&event_mutex);return found;}

static char *utf8(const uint16_t *s) {
 if(!s)return NULL;size_t n=0;while(s[n])n++;
 return SDL_iconv_string("UTF-8","UTF-16LE",(const char *)s,(n+1)*2);
}
static size_t utf16(uint16_t *dest,size_t cap,const char *s) {
 char *wide=SDL_iconv_string("UTF-16LE","UTF-8",s,strlen(s)+1);if(!wide)return 0;
 size_t n=0;while(((uint16_t*)wide)[n])n++;
 if(dest && cap){size_t copy=n<cap-1?n:cap-1;memcpy(dest,wide,copy*2);dest[copy]=0;}
 SDL_free(wide);return n;
}
extern FILE *host_file(CPU *,uint64_t);
extern char *host_file_path(CPU *,uint64_t,unsigned *);
extern unsigned host_mode_mask(CPU *);
extern size_t guest_size(CPU *,uint64_t);
#include "NativeFiles.inc"
#include "NativeRegistry.inc"
#include "NativeIpc.inc"
#include "NativeMisc.inc"
#include "NativeShell.inc"
static int kernel(CPU *c,const char *name,unsigned count,const uint64_t *a,uint64_t *r) {
 (void)count;
 if(native_files(c,name,a,r) || native_registry(c,name,a,r) || native_ipc(c,name,a,r) || native_misc(c,name,a,r) || native_shell(c,name,a,r))return 1;
#define K(s) (!strcmp(name,s))
#define R(x) do{*r=(uint64_t)(x);return 1;}while(0)
 if(K("VirtualAlloc")){size_t size=a[1];if(!size){c->last_error=87;R(0);}if(a[0]){pthread_mutex_lock(&virtual_mutex);NativeVirtual *v=virtuals;while(v && !((uintptr_t)v->address<=a[0] && a[0]-(uintptr_t)v->address<=v->size && size<=v->size-(a[0]-(uintptr_t)v->address)))v=v->next;pthread_mutex_unlock(&virtual_mutex);if(!v){c->last_error=487;R(0);}R(a[0]);}void *p=mmap(NULL,size,PROT_READ|PROT_WRITE,MAP_PRIVATE|MAP_ANON,-1,0);if(p==MAP_FAILED){c->last_error=8;R(0);}NativeVirtual *v=malloc(sizeof *v);if(!v){munmap(p,size);c->last_error=8;R(0);}v->address=p;v->size=size;pthread_mutex_lock(&virtual_mutex);v->next=virtuals;virtuals=v;pthread_mutex_unlock(&virtual_mutex);R((uintptr_t)p);}
 if(K("VirtualFree")){pthread_mutex_lock(&virtual_mutex);NativeVirtual **link=&virtuals;while(*link && (uintptr_t)(*link)->address!=a[0])link=&(*link)->next;if(!*link){pthread_mutex_unlock(&virtual_mutex);c->last_error=487;R(0);}NativeVirtual *v=*link;if(a[2]&0x8000)*link=v->next;pthread_mutex_unlock(&virtual_mutex);if(a[2]&0x8000){int ok=!munmap(v->address,v->size);free(v);R(ok);}if(a[2]&0x4000)R(!madvise(v->address,a[1]?a[1]:v->size,MADV_DONTNEED));c->last_error=87;R(0);}
 if(K("ExpandEnvironmentStringsW")){char *input=utf8((void*)(uintptr_t)a[0]);if(!input)R(0);size_t capacity=strlen(input)+1,used=0;char *out=malloc(capacity);if(!out){SDL_free(input);R(0);}for(char *p=input;*p;){const char *value=NULL;char *end=*p=='%'?strchr(p+1,'%'):NULL;char key[256];size_t take=1;if(end && (size_t)(end-p-1)<sizeof key){memcpy(key,p+1,end-p-1);key[end-p-1]=0;value=getenv(key);if(!value && !strcasecmp(key,"USERPROFILE"))value=getenv("HOME");if(value)take=end-p+1;}size_t n=value?strlen(value):1;if(used+n+1>capacity){capacity=(used+n+1)*2;char *next=realloc(out,capacity);if(!next){free(out);SDL_free(input);R(0);}out=next;}memcpy(out+used,value?value:p,n);used+=n;p+=take;}out[used]=0;size_t n=utf16((void*)(uintptr_t)a[1],a[2],out);free(out);SDL_free(input);R(n+1);}
 if(K("GlobalFree")){guest_free(c,a[0]);R(0);}
 if(K("GlobalReAlloc")){size_t old=guest_size(c,a[0]);uint64_t next=guest_alloc(c,a[1]);if(!next){c->last_error=8;R(0);}if(old)memcpy((void*)(uintptr_t)next,(void*)(uintptr_t)a[0],old<a[1]?old:a[1]);guest_free(c,a[0]);R(next);}
 if(K("GetCompressedFileSizeW")){char *path=utf8((void*)(uintptr_t)a[0]);struct stat st;int ok=path && !stat(path,&st);SDL_free(path);if(!ok){c->last_error=2;R(UINT32_MAX);}uint64_t bytes=(uint64_t)st.st_blocks*512;if(a[1])*(uint32_t*)(uintptr_t)a[1]=bytes>>32;c->last_error=0;R((uint32_t)bytes);}
 if(K("CreateHardLinkW")){char *to=utf8((void*)(uintptr_t)a[0]),*from=utf8((void*)(uintptr_t)a[1]);int ok=to && from && !link(from,to);SDL_free(to);SDL_free(from);if(!ok)c->last_error=errno==EEXIST?183:5;R(ok);}
 if(K("GetConsoleMode")){if(a[1])*(uint32_t*)(uintptr_t)a[1]=0;c->last_error=6;R(0);}
 if(K("_get_osfhandle"))R(a[0]);
 if(K("SHGetDesktopFolder")){if(a[0])*(uint64_t*)(uintptr_t)a[0]=0;R(0x80004001u);}
 if(K("ChildWindowFromPointEx")){CPU call=*c;call.r[RCX]=a[0];call.r[RDX]=5;uint64_t child=0;ui_api(&call,"GetWindow",&child);R(child?child:a[0]);}
 if(K("CharUpperW")){if(a[0]<65536)R(towupper(a[0]));uint16_t *p=(void*)(uintptr_t)a[0];for(;*p;p++)*p=towupper(*p);R(a[0]);}
 if(K("lstrcatW")){uint16_t *dest=(void*)(uintptr_t)a[0];const uint16_t *source=(void*)(uintptr_t)a[1];while(*dest)dest++;while((*dest++=*source++)){}R(a[0]);}
 if(K("MapVirtualKeyW") || K("MapVirtualKeyA")){static const unsigned char scans[256]={[8]=14,[9]=15,[13]=28,[16]=42,[17]=29,[18]=56,[19]=69,[20]=58,[27]=1,[32]=57,[33]=73,[34]=81,[35]=79,[36]=71,[37]=75,[38]=72,[39]=77,[40]=80,[45]=82,[46]=83,[48]=11,[49]=2,[50]=3,[51]=4,[52]=5,[53]=6,[54]=7,[55]=8,[56]=9,[57]=10,[65]=30,[66]=48,[67]=46,[68]=32,[69]=18,[70]=33,[71]=34,[72]=35,[73]=23,[74]=36,[75]=37,[76]=38,[77]=50,[78]=49,[79]=24,[80]=25,[81]=16,[82]=19,[83]=31,[84]=20,[85]=22,[86]=47,[87]=17,[88]=45,[89]=21,[90]=44,[91]=91,[92]=92,[93]=93,[96]=82,[97]=79,[98]=80,[99]=81,[100]=75,[101]=76,[102]=77,[103]=71,[104]=72,[105]=73,[106]=55,[107]=78,[109]=74,[110]=83,[111]=53,[112]=59,[113]=60,[114]=61,[115]=62,[116]=63,[117]=64,[118]=65,[119]=66,[120]=67,[121]=68,[122]=87,[123]=88,[144]=69,[145]=70,[160]=42,[161]=54,[162]=29,[163]=29,[164]=56,[165]=56,[186]=39,[187]=13,[188]=51,[189]=12,[190]=52,[191]=53,[192]=41,[219]=26,[220]=43,[221]=27,[222]=40};unsigned key=a[0]&255,type=a[1];if(type==0 || type==4){unsigned scan=scans[key];if(type==4 && (key==163 || key==165 || (key>=33 && key<=46) || key==111 || (key>=91 && key<=93)))scan|=0xe000;R(scan);}if(type==1 || type==3){for(unsigned i=1;i<256;i++)if(scans[i] && scans[i]==key)R(i);R(0);}if(type==2)R((key>=32 && key<=90)?key:0);R(0);}
 if(K("HtmlHelpW")){char executable[PATH_MAX];if(!z7_executable_path(executable,sizeof executable))R(0);char *slash=strrchr(executable,'/');if(slash)*slash=0;char *request=a[1]?utf8((void*)(uintptr_t)a[1]):NULL;char fallback_topic[]="start.htm";char *topic=request?strstr(request,"::/"):NULL;topic=topic?topic+3:fallback_topic;for(char *p=topic;*p && *p!='#';p++)if(*p>='A' && *p<='Z')*p+='a'-'A';if(strstr(topic,"..")){SDL_free(request);c->last_error=87;R(0);}char path[PATH_MAX];snprintf(path,sizeof path,"%s/Help/%s",executable,topic);char *fragment=strchr(path,'#');if(fragment)*fragment=0;int exists=!access(path,R_OK);if(fragment)*fragment='#';if(!exists){SDL_free(request);c->last_error=2;R(0);}char url[PATH_MAX*3+8];strcpy(url,"file://");char *out=url+7;for(unsigned char *p=(unsigned char*)path;*p;p++){if((*p>='a'&&*p<='z')||(*p>='A'&&*p<='Z')||(*p>='0'&&*p<='9')||strchr("/-._~#",*p))*out++=*p;else{sprintf(out,"%%%02X",*p);out+=3;}}*out=0;const char *driver=SDL_GetCurrentVideoDriver();int ok=driver && !strcmp(driver,"dummy")?1:SDL_OpenURL(url);if(getenv("Z7_TRACE"))fprintf(stderr,"7-Zip help: %s\n",url);SDL_free(request);R(ok);}
 if(K("CharPrevExA")){const unsigned char *start=(void*)(uintptr_t)a[1],*p=(void*)(uintptr_t)a[2];if(p>start){p--;if(a[0]==65001)while(p>start && (*p&0xc0)==0x80)p--;}R((uintptr_t)p);}
 if(K("CharNextExA")){const unsigned char *p=(void*)(uintptr_t)a[1];if(*p){p++;if(a[0]==65001)while((*p&0xc0)==0x80)p++;}R((uintptr_t)p);}
 if(K("GetOEMCP"))R(437);
 if(K("SystemFunction036")){unsigned char *dest=(void*)(uintptr_t)a[0];size_t remaining=a[1];int fd=open("/dev/urandom",O_RDONLY|O_CLOEXEC);if(fd<0)R(0);while(remaining){ssize_t n=read(fd,dest,remaining);if(n<0 && errno==EINTR)continue;if(n<=0){close(fd);R(0);}dest+=n;remaining-=n;}close(fd);R(1);}
 if(K("_fileno"))R(fileno((FILE*)(uintptr_t)a[0]));
 if(K("_isatty"))R(isatty(a[0]));
 if(K("IsProcessorFeaturePresent")){switch(a[0]){case 6:R(SDL_HasSSE());case 10:R(SDL_HasSSE2());case 17:case 39:R(SDL_HasAVX());case 40:R(SDL_HasAVX2());case 41:R(SDL_HasAVX512F());case 19:R(SDL_HasNEON());default:R(0);}}
 if(K("LsaOpenPolicy"))R(0xc00000bb);
 if(K("OpenProcessToken")){c->last_error=5;R(0);}
 if(K("GetUserNameW")){const char *user=getenv("USER");if(!user)user="user";uint32_t *cap=(void*)(uintptr_t)a[1];size_t n=utf16((void*)(uintptr_t)a[0],*cap,user);if(*cap<=n){*cap=n+1;c->last_error=122;R(0);}*cap=n+1;R(1);}
 if(K("SHGetSpecialFolderLocation")){*(uint64_t*)(uintptr_t)a[2]=0;R(0x80004001);}

 if(K("FormatMessageW")){const char *message=a[2]==2?"The system cannot find the file specified.\r\n":a[2]==5?"Access is denied.\r\n":a[2]==50?"The request is not supported.\r\n":a[2]==87?"The parameter is incorrect.\r\n":a[2]==183?"Cannot create a file when that file already exists.\r\n":"Unknown system error.\r\n";size_t n=strlen(message);uint16_t *dest=(void*)(uintptr_t)a[4];if(a[0]&0x100){dest=(void*)(uintptr_t)guest_alloc(c,(n+1)*2);*(uint16_t**)(uintptr_t)a[4]=dest;}else if(a[5]<=n){c->last_error=122;R(0);}utf16(dest,n+1,message);R(n);}
 if(K("LoadAcceleratorsW")){CPU lookup=*c;lookup.r[RCX]=a[0];lookup.r[RDX]=a[1];lookup.r[R8]=9;uint64_t entry=0;host_api(&lookup,"FindResourceA",&entry);R(entry?c->base+load(c,entry,32):0);}
 if(K("GetDialogBaseUnits"))R(6|(13<<16));
 if(K("SystemParametersInfoW")){if(a[0]==48){int32_t *p=(void*)(uintptr_t)a[2];p[0]=0;p[1]=0;p[2]=1280;p[3]=800;R(1);}c->last_error=120;R(0);}
 if(K("GetMonitorInfoA")){int32_t *p=(void*)(uintptr_t)a[1];p[1]=p[2]=0;p[3]=1280;p[4]=800;p[5]=p[6]=0;p[7]=1280;p[8]=800;p[9]=1;R(1);}
 if(K("MonitorFromWindow"))R(1);
 if(K("CreateEventW")) {NativeEvent *p=calloc(1,sizeof *p);if(!p)R(0);pthread_mutex_init(&p->mutex,NULL);pthread_cond_init(&p->cond,NULL);p->manual=a[1];p->signalled=a[2];pthread_mutex_lock(&event_mutex);p->next=events;events=p;pthread_mutex_unlock(&event_mutex);R((uintptr_t)p);}
 if(K("CreateSemaphoreW") || K("CreateSemaphoreA")){if((int32_t)a[1]<0 || (int32_t)a[2]<=0 || a[1]>a[2]){c->last_error=87;R(0);}NativeEvent *p=calloc(1,sizeof *p);if(!p){c->last_error=8;R(0);}pthread_mutex_init(&p->mutex,NULL);pthread_cond_init(&p->cond,NULL);p->semaphore=1;p->signalled=a[1];p->maximum=a[2];pthread_mutex_lock(&event_mutex);p->next=events;events=p;pthread_mutex_unlock(&event_mutex);R((uintptr_t)p);}
 if(K("ReleaseSemaphore")){NativeEvent *p=event_handle(a[0]);if(!p || !p->semaphore){c->last_error=6;R(0);}pthread_mutex_lock(&p->mutex);if((int32_t)a[1]<=0 || a[1]>(unsigned)(p->maximum-p->signalled)){pthread_mutex_unlock(&p->mutex);c->last_error=298;R(0);}if(a[2])*(int32_t*)(uintptr_t)a[2]=p->signalled;p->signalled+=a[1];pthread_cond_broadcast(&p->cond);pthread_mutex_unlock(&p->mutex);R(1);}
 if(K("SetEvent") || K("ResetEvent")) {NativeEvent *p=event_handle(a[0]);if(!p)R(0);pthread_mutex_lock(&p->mutex);p->signalled=K("SetEvent");pthread_cond_broadcast(&p->cond);pthread_mutex_unlock(&p->mutex);R(1);}
 if(K("WaitForSingleObject") && event_handle(a[0])) {NativeEvent *p=event_handle(a[0]);pthread_mutex_lock(&p->mutex);int rc=0;
  if(!p->signalled && a[1]==0) rc=ETIMEDOUT;
  else if(a[1]==UINT32_MAX)while(!p->signalled)pthread_cond_wait(&p->cond,&p->mutex);
  else if(!p->signalled){struct timespec deadline;clock_gettime(CLOCK_REALTIME,&deadline);deadline.tv_sec+=a[1]/1000;deadline.tv_nsec+=(a[1]%1000)*1000000;if(deadline.tv_nsec>=1000000000){deadline.tv_sec++;deadline.tv_nsec-=1000000000;}while(!p->signalled && !rc)rc=pthread_cond_timedwait(&p->cond,&p->mutex,&deadline);}
  if(!rc && !p->manual){if(p->semaphore)p->signalled--;else p->signalled=0;}pthread_mutex_unlock(&p->mutex);R(rc==ETIMEDOUT?258:rc?UINT32_MAX:0);}
 if(K("CloseHandle") && event_handle(a[0])) {pthread_mutex_lock(&event_mutex);NativeEvent **link=&events;while(*link && (uintptr_t)*link!=a[0])link=&(*link)->next;NativeEvent *p=*link;if(!p){pthread_mutex_unlock(&event_mutex);R(0);}*link=p->next;pthread_mutex_unlock(&event_mutex);pthread_cond_destroy(&p->cond);pthread_mutex_destroy(&p->mutex);free(p);R(1);}
 if(K("WaitForMultipleObjects")){if(a[0]>64 || !a[0]){c->last_error=87;R(UINT32_MAX);}const uint64_t *handles=(void*)(uintptr_t)a[1];uint64_t elapsed=0;for(;;){int first=-1,all=1;for(unsigned i=0;i<a[0];i++){int signalled=0;NativeEvent *e=event_handle(handles[i]);if(e){pthread_mutex_lock(&e->mutex);signalled=e->signalled;pthread_mutex_unlock(&e->mutex);}else if(ipc_event_ready(handles[i])>=0)signalled=ipc_event_ready(handles[i]);else{CPU lookup=*c;lookup.r[RCX]=handles[i];lookup.r[RDX]=0;uint64_t status=0;if(!threads_api(&lookup,"WaitForSingleObject",&status) && !process_api(&lookup,"WaitForSingleObject",&status)){c->last_error=6;R(UINT32_MAX);}signalled=status==0;}if(signalled && first<0)first=i;if(!signalled)all=0;}if((a[2]&&all)||(!a[2]&&first>=0)){for(unsigned i=0;i<a[0];i++)if(a[2]||i==(unsigned)first){ipc_event_consume(handles[i]);NativeEvent *e=event_handle(handles[i]);if(e && !e->manual){pthread_mutex_lock(&e->mutex);if(e->semaphore)e->signalled--;else e->signalled=0;pthread_mutex_unlock(&e->mutex);}}R(a[2]?0:first);}if(a[3]!=UINT32_MAX && elapsed>=a[3])R(258);struct timespec pause={0,1000000};nanosleep(&pause,NULL);elapsed++;}}
 if(K("GlobalMemoryStatusEx")) {uint64_t total=0,available=0;if(!z7_memory_status(&total,&available))R(0);uint8_t *p=(void *)(uintptr_t)a[0];memset(p,0,64);*(uint32_t*)p=64;*(uint64_t*)(p+8)=total;*(uint64_t*)(p+16)=available;*(uint64_t*)(p+24)=total;*(uint64_t*)(p+32)=available;*(uint64_t*)(p+40)=UINT64_C(0x7fffffffffff);*(uint64_t*)(p+48)=UINT64_C(0x7fffffffffff);R(1);}
 if(K("RegOpenKeyExW")) R(2); // No saved registry keys exist in a fresh native profile.
 if(K("RegCloseKey")) R(0);
 if(K("LoadStringW")) {CPU lookup=*c;lookup.r[RCX]=a[0];lookup.r[RDX]=(a[1]>>4)+1;lookup.r[R8]=6;uint64_t entry=0;host_api(&lookup,"FindResourceA",&entry);if(!entry)R(0);const uint16_t *s=(void *)(uintptr_t)(c->base+load(c,entry,32));for(unsigned i=0;i<(a[1]&15);i++)s+=1+*s;size_t n=*s++;if(a[3]){if(n>=a[3])n=a[3]-1;memcpy((void *)(uintptr_t)a[2],s,n*2);((uint16_t*)(uintptr_t)a[2])[n]=0;}else *(const uint16_t**)(uintptr_t)a[2]=s;R(n);}
 if(K("SysAllocStringByteLen")){size_t n=a[1];uint32_t *p=malloc(n+6);if(!p)R(0);*p=n;unsigned char *dest=(void*)(p+1);if(a[0])memcpy(dest,(void*)(uintptr_t)a[0],n);else memset(dest,0,n);dest[n]=dest[n+1]=0;R((uintptr_t)dest);}
 if(K("VariantCopy")){uint8_t *dest=(void*)(uintptr_t)a[0],*source=(void*)(uintptr_t)a[1];if(dest==source)R(0);if(*(uint16_t*)dest==8 && *(uintptr_t*)(dest+8))free((char*)*(uintptr_t*)(dest+8)-4);memcpy(dest,source,24);if(*(uint16_t*)source==8 && *(uintptr_t*)(source+8)){uint32_t length=*(uint32_t*)((char*)*(uintptr_t*)(source+8)-4);uint32_t *copy=malloc(length+6);if(!copy)R(0x8007000e);*copy=length;memcpy(copy+1,(void*)*(uintptr_t*)(source+8),length+2);*(uintptr_t*)(dest+8)=(uintptr_t)(copy+1);}R(0);}
 if(K("SysAllocString") || K("SysAllocStringLen")) {const uint16_t *s=(void *)(uintptr_t)a[0];size_t n=K("SysAllocStringLen")?a[1]:0;if(K("SysAllocString") && s)while(s[n])n++;uint32_t *p=malloc(4+(n+1)*2);if(!p)R(0);*p=n*2;uint16_t *data=(void *)(p+1);if(s)memcpy(data,s,n*2);else memset(data,0,n*2);data[n]=0;R((uintptr_t)data);}
 if(K("SysFreeString")){if(a[0])free((char*)(uintptr_t)a[0]-4);R(0);}
 if(K("SysStringLen") || K("SysStringByteLen"))R(a[0]?*(uint32_t*)((char*)(uintptr_t)a[0]-4)/(K("SysStringLen")?2:1):0);
 if(K("VariantClear")){uint8_t *p=(void*)(uintptr_t)a[0];if(*(uint16_t*)p==8 && *(uintptr_t*)(p+8))free((char*)*(uintptr_t*)(p+8)-4);memset(p,0,24);R(0);}
 if(K("CoTaskMemAlloc"))R((uintptr_t)malloc(a[0]));
 if(K("CoTaskMemFree")){free((void*)(uintptr_t)a[0]);R(0);}
 if(K("GetCurrentDirectoryW")){char path[PATH_MAX];if(!getcwd(path,sizeof path))R(0);size_t n=utf16((void*)(uintptr_t)a[1],a[0],path);R(n<a[0]?n:n+1);}
 if(K("GetFileAttributesW") || K("CreateFileW")){char *path=utf8((void*)(uintptr_t)a[0]);CPU narrow=*c;narrow.r[RCX]=(uintptr_t)path;int ok=host_api(&narrow,K("CreateFileW")?"CreateFileA":"GetFileAttributesA",r);SDL_free(path);c->last_error=narrow.last_error;return ok;}
#undef K
#undef R
 return 0;
}
