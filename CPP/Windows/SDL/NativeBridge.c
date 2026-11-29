// Source-level Win32-to-POSIX/SDL bridge for the original GUI ELF objects.
#define _GNU_SOURCE
#include "Winbox/rt.h"
#include "Winbox/windows_command_line.h"
#include <SDL3/SDL.h>
#include <errno.h>
#include <locale.h>
#include <sys/stat.h>
#include <unistd.h>
#ifndef __APPLE__
#include <sched.h>
#endif
#include <limits.h>
#include "NativePlatform.h"
#ifdef Z7_SINGLE_BINARY
#include "NativeBundle.inc"
#endif
extern int threads_api(CPU *,const char *,uint64_t *);
extern int process_api(CPU *,const char *,uint64_t *);
extern int network_api(CPU *,const char *,uint64_t *);
static CPU state;
static _Thread_local CPU *active_cpu;
static _Thread_local uint32_t z7_last_error;
static int ready;
static uint16_t *command_line;
static SDL_SharedObject *modules[32];
extern void *z7_lookup_api(const char *);
static uint32_t rd32(const unsigned char *p) { return p[0]|p[1]<<8|p[2]<<16|(uint32_t)p[3]<<24; }
static uint16_t rd16(const unsigned char *p) {return p[0]|p[1]<<8;}
static void initialize(void) {
    if(ready) return;ready=1;
    extern const unsigned char z7_resources[];extern const size_t z7_resources_size;
    const unsigned char *file=z7_resources;size_t size=z7_resources_size;
    unsigned pe=rd32(file+0x3c),optional=pe+24,imageSize=rd32(file+optional+56);
    state.image=calloc(1,imageSize);state.image_size=imageSize;state.base=(uintptr_t)state.image;
    memcpy(state.image,file,rd32(file+optional+60));
    unsigned sections=pe+24+rd16(file+pe+20);
    for(unsigned i=0;i<rd16(file+pe+6);i++) {
      const unsigned char *s=file+sections+40*i;unsigned va=rd32(s+12),bytes=rd32(s+16),offset=rd32(s+20);
      if(offset+bytes>size || va+bytes>imageSize) abort();memcpy(state.image+va,file+offset,bytes);
    }
    if(!host_init(&state)) abort();state.pc=1;
}
int callback(CPU *c,uint64_t address,const uint64_t *a,unsigned n) {
    CPU saved=*c;uint64_t r=0;
    switch(n) {
      case 0:r=((uint64_t(*)(void))(uintptr_t)address)();break;
      case 1:r=((uint64_t(*)(uint64_t))(uintptr_t)address)(a[0]);break;
      case 2:r=((uint64_t(*)(uint64_t,uint64_t))(uintptr_t)address)(a[0],a[1]);break;
      case 3:r=((uint64_t(*)(uint64_t,uint64_t,uint64_t))(uintptr_t)address)(a[0],a[1],a[2]);break;
      case 4:r=((uint64_t(*)(uint64_t,uint64_t,uint64_t,uint64_t))(uintptr_t)address)(a[0],a[1],a[2],a[3]);break;
      case 5:r=((uint64_t(*)(uint64_t,uint64_t,uint64_t,uint64_t,uint64_t))(uintptr_t)address)(a[0],a[1],a[2],a[3],a[4]);break;
      case 9:r=((uint64_t(*)(uint64_t,uint64_t,uint64_t,uint64_t,uint64_t,uint64_t,uint64_t,uint64_t,uint64_t))(uintptr_t)address)(a[0],a[1],a[2],a[3],a[4],a[5],a[6],a[7],a[8]);break;
      default:fprintf(stderr,"unsupported callback arity %u\n",n);abort();
    }
    *c=saved;c->r[RAX]=r;return 1;
}
int run(CPU *c,uint64_t entry) {active_cpu=c;uint64_t a=c->r[RCX];int result=callback(c,entry,&a,1);active_cpu=NULL;return result;}
#include "NativeKernel.inc"
static uint64_t native_affinity(void){
#ifndef __APPLE__
 cpu_set_t set;if(!sched_getaffinity(0,sizeof set,&set)){uint64_t mask=0;for(unsigned i=0;i<64;i++)if(CPU_ISSET(i,&set))mask|=UINT64_C(1)<<i;if(mask)return mask;}
#endif
 long count=sysconf(_SC_NPROCESSORS_ONLN);return count>=64?UINT64_MAX:count>0?(UINT64_C(1)<<count)-1:1;
}
uint64_t z7_api(const char *name,unsigned count,const uint64_t *args) {
    initialize();CPU c=active_cpu?*active_cpu:state;c.last_error=z7_last_error;uint64_t stack[48]={0};c.r[RSP]=(uintptr_t)stack;c.stack_base=(uintptr_t)stack;c.stack=(uint8_t*)stack;c.stack_size=sizeof stack;
    const unsigned regs[]={RCX,RDX,R8,R9};
    for(unsigned i=0;i<count;i++) {if(i<4)c.r[regs[i]]=args[i];else stack[5+i-4]=args[i];}
    uint64_t result=0;
    if(getenv("Z7_TRACE")) fprintf(stderr,"Win32 %s [%llx %llx %llx %llx]\n",name,(unsigned long long)c.r[RCX],(unsigned long long)c.r[RDX],(unsigned long long)c.r[R8],(unsigned long long)c.r[R9]);
    if(!strcmp(name,"GetLastError")) return z7_last_error;
    if(!strcmp(name,"SetLastError")) {z7_last_error=args[0];return 0;}
    if(!strcmp(name,"lstrlenW") || !strcmp(name,"wcslen")) {const uint16_t *s=(void *)(uintptr_t)args[0];while(s[result])result++;return result;}
    if(!strcmp(name,"wcscmp")) {const uint16_t *a=(void *)(uintptr_t)args[0],*b=(void *)(uintptr_t)args[1];while(*a && *a==*b){a++;b++;}return (int)*a-(int)*b;}
    if(!strcmp(name,"wcsstr")) {const uint16_t *a=(void *)(uintptr_t)args[0],*b=(void *)(uintptr_t)args[1];for(;*a;a++){size_t i=0;while(b[i] && a[i]==b[i])i++;if(!b[i])return (uintptr_t)a;}return 0;}
    if(!strcmp(name,"InitCommonControls") || !strcmp(name,"InitCommonControlsEx")) return 1;
    if(!strcmp(name,"CoInitialize") || !strcmp(name,"OleInitialize") || !strcmp(name,"CoUninitialize") || !strcmp(name,"OleUninitialize")) return 0;
    if(!strcmp(name,"GetSystemInfo")) {uint8_t *p=(void *)(uintptr_t)args[0];memset(p,0,48);*(uint16_t*)p=9;*(uint32_t*)(p+4)=4096;*(uint64_t*)(p+8)=65536;*(uint64_t*)(p+16)=UINT64_C(0x7fffffffffff);*(uint64_t*)(p+24)=native_affinity();*(uint32_t*)(p+32)=sysconf(_SC_NPROCESSORS_ONLN);*(uint32_t*)(p+40)=65536;return 0;}
    if(!strcmp(name,"GetProcessAffinityMask")) {*(uint64_t*)(uintptr_t)args[1]=*(uint64_t*)(uintptr_t)args[2]=native_affinity();return 1;}
    if(!strcmp(name,"GetVersion")) return 0x00000106;
    if(!strcmp(name,"GetSystemDefaultLangID") || !strcmp(name,"GetUserDefaultLangID")){static const struct{const char *language;unsigned id;} languages[]={{"uk",0x422},{"ru",0x419},{"et",0x425},{"de",0x407},{"fr",0x40c},{"es",0x40a},{"it",0x410},{"pl",0x415},{"pt",0x816},{"ja",0x411},{"ko",0x412},{"zh",0x804},{"nl",0x413},{"cs",0x405},{"fi",0x40b},{"sv",0x41d},{"tr",0x41f},{"ar",0x401},{"he",0x40d},{"be",0x423},{"bg",0x402},{"ro",0x418},{"hu",0x40e},{"sk",0x41b},{"sl",0x424},{"lv",0x426},{"lt",0x427},{"el",0x408}};unsigned id=0x409;int count=0;SDL_Locale **locales=SDL_GetPreferredLocales(&count);if(locales && count)for(unsigned i=0;i<sizeof languages/sizeof *languages;i++)if(!strcmp(locales[0]->language,languages[i].language)){id=languages[i].id;break;}SDL_free(locales);return id;}
    if(!strcmp(name,"GetLargePageMinimum")) return 0;
    if(!strcmp(name,"LoadLibraryW") || !strcmp(name,"LoadLibraryExW")) {
      char *requested=utf8((void*)(uintptr_t)args[0]);const char *base=requested?strrchr(requested,'/'):NULL;base=base?base+1:requested;
      if(!base || strcmp(base,"7z.dll")){SDL_free(requested);z7_last_error=126;return 0;}
      char path[PATH_MAX];if(!z7_executable_path(path,sizeof path)){SDL_free(requested);return 0;}char *slash=strrchr(path,'/');
#ifdef __APPLE__
      strcpy(slash+1,"7z.dylib");
#else
      strcpy(slash+1,"7z.so");
#endif
      SDL_free(requested);for(unsigned i=0;i<32;i++)if(!modules[i]){modules[i]=SDL_LoadObject(path);if(!modules[i]){fprintf(stderr,"7-Zip codec load: %s\n",SDL_GetError());z7_last_error=126;}return (uintptr_t)modules[i];}z7_last_error=8;return 0;
    }
    if(!strcmp(name,"GetProcAddress")){for(unsigned i=0;i<32;i++)if(modules[i] && (uintptr_t)modules[i]==args[0])return (uintptr_t)SDL_LoadFunction(modules[i],(const char*)(uintptr_t)args[1]);if(args[0]==0x70000000 || args[0]==state.base)return (uintptr_t)z7_lookup_api((const char*)(uintptr_t)args[1]);return 0;}
    if(!strcmp(name,"FreeLibrary")){for(unsigned i=0;i<32;i++)if(modules[i] && (uintptr_t)modules[i]==args[0]){SDL_UnloadObject(modules[i]);modules[i]=NULL;return 1;}return 0;}

    if(!strcmp(name,"GetCommandLineW")) {static const uint16_t command[]={'7','z','F','M',0};return (uintptr_t)(command_line?command_line:command);}
    if(!strcmp(name,"LoadIconW")) {c.r[R8]=1;c.r[R9]=32;stack[5]=32;stack[6]=0;return ui_api(&c,"LoadImageA",&result)?result:0;}
    if(kernel(&c,name,count,args,&result)) {z7_last_error=c.last_error;return result;}
    const char *plain=name;
    static const char *const aliases[][2]={
      {"_beginthreadex","CreateThread"},{"DefWindowProcW","DefWindowProcA"},{"CallWindowProcW","CallWindowProcA"},
      {"SendMessageW","SendMessageA"},{"DispatchMessageW","DispatchMessageA"},
      {"GetMessageW","GetMessageA"},{"PostMessageW","PostMessageA"},
      {"GetWindowLongPtrW","GetWindowLongPtrA"},{"SetWindowLongPtrW","SetWindowLongPtrA"},
      {"LoadCursorW","LoadCursorA"},{"LoadIconW","LoadIconA"},{"LoadBitmapW","LoadBitmapA"},
      {"MapVirtualKeyW","MapVirtualKeyA"},{"TranslateAcceleratorW","TranslateAcceleratorA"},
    };
    for(unsigned i=0;i<sizeof aliases/sizeof *aliases;i++)if(!strcmp(name,aliases[i][0]))plain=aliases[i][1];
    if(threads_api(&c,plain,&result) || process_api(&c,plain,&result) || network_api(&c,plain,&result) || host_api(&c,plain,&result) || crt_api(&c,plain,&result) || ui_api(&c,plain,&result)) {z7_last_error=c.last_error;return result;}
    fprintf(stderr,"Unimplemented Win32 API: %s\n",name);abort();
}
// MinGW's size_t mangles as unsigned long long, Linux's as unsigned long.
#ifdef __APPLE__
#define Z7_NEW_SYMBOL "__Znwy"
#define Z7_NEW_ARRAY_SYMBOL "__Znay"
#else
#define Z7_NEW_SYMBOL "_Znwy"
#define Z7_NEW_ARRAY_SYMBOL "_Znay"
#endif
void *z7_new(size_t n) __asm__(Z7_NEW_SYMBOL);void *z7_new(size_t n) {void *p=malloc(n);if(!p)abort();return p;}
void *z7_new_array(size_t n) __asm__(Z7_NEW_ARRAY_SYMBOL);void *z7_new_array(size_t n) {return z7_new(n);}
const uint8_t GUID_NULL[16]={0};
#define GUID(name,id) const uint8_t name[16]={id&255,(id>>8)&255,0,0,0,0,0,0,0xc0,0,0,0,0,0,0,0x46}
GUID(IID_IUnknown,0);GUID(IID_IDataObject,0x10e);GUID(IID_IEnumFORMATETC,0x103);GUID(IID_IDropSource,0x121);GUID(IID_IDropTarget,0x122);
FILE *__acrt_iob_func(unsigned index){return index==0?stdin:index==1?stdout:stderr;}
extern int WinMain(void *,void *,char *,int);
int main(int argc,char **argv) {
 #ifdef Z7_SINGLE_BINARY
 if(!z7_bundle_prepare()){fprintf(stderr,"Cannot prepare embedded 7-Zip resources: %s\n",strerror(errno));return 2;}
 #endif
 setlocale(LC_ALL,"");initialize();char **forward=calloc(argc+2,sizeof *forward);int count=0;forward[count++]=argv[0];
 for(int i=1;i<argc;i++){
  if(!strcmp(argv[i],"--smoke-ms") && i+1<argc){setenv("WINBOX_SMOKE_MS",argv[++i],1);continue;}
  if(!strcmp(argv[i],"--screenshot") && i+1<argc){setenv("WINBOX_SCREENSHOT",argv[++i],1);continue;}
  forward[count++]=argv[i];
 }
#ifndef Z7_GUI_WORKER
 char cwd[PATH_MAX];if(count==1 && getcwd(cwd,sizeof cwd))forward[count++]=cwd;
#endif
 char *command=windows_quote_arguments(count,forward);free(forward);if(!command)return 2;
 command_line=(uint16_t*)SDL_iconv_string("UTF-16LE","UTF-8",command,strlen(command)+1);free(command);
 return WinMain((void *)(uintptr_t)state.base,NULL,NULL,1);
}
// WinBox's optional vector-icon recognizer is disabled for original 7-Zip resources.
const unsigned char guest_image[1]={0};
const size_t guest_image_size=0;
