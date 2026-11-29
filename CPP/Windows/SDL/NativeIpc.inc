/* Named Win32 mappings/events used by stock 7zFM -> 7zG communication. */
#include <sys/mman.h>
#include <stdatomic.h>
typedef struct NativeMapping{struct NativeMapping *next;int fd,owner;size_t size;char name[160];} NativeMapping;
typedef struct NativeView{struct NativeView *next;void *address;size_t size;} NativeView;
typedef struct NativeNamedEvent{struct NativeNamedEvent *next;int fd,owner;_Atomic unsigned *state;char name[160];} NativeNamedEvent;
static NativeMapping *mappings;static NativeView *views;static NativeNamedEvent *named_events;
static int ipc_name(char *dest,const char *kind,const uint16_t *source){char *s=utf8(source);if(!s)return 0;size_t length=strlen(s);if(!length || length>100){SDL_free(s);return 0;}for(unsigned i=0;i<length;i++)if(!((s[i]>='a'&&s[i]<='z') || (s[i]>='A'&&s[i]<='Z') || (s[i]>='0'&&s[i]<='9') || s[i]=='_' || s[i]=='-')){SDL_free(s);return 0;}uint64_t hash=UINT64_C(14695981039346656037);for(unsigned i=0;i<length;i++){hash^=(unsigned char)s[i];hash*=UINT64_C(1099511628211);}snprintf(dest,160,"/7z%lx%c%016llx",(unsigned long)getuid(),kind[0],(unsigned long long)hash);SDL_free(s);return 1;}
static NativeNamedEvent *named_event(uint64_t h){for(NativeNamedEvent *e=named_events;e;e=e->next)if((uintptr_t)e==h)return e;return NULL;}
static int ipc_event_ready(uint64_t h){NativeNamedEvent *e=named_event(h);return e?!!(atomic_load(e->state)&1):-1;}
static void ipc_event_consume(uint64_t h){NativeNamedEvent *e=named_event(h);if(e && !(atomic_load(e->state)&2))atomic_fetch_and(e->state,~1u);}
static int native_ipc(CPU *c,const char *name,const uint64_t *a,uint64_t *r){
#define I(s) (!strcmp(name,s))
#define IR(x) do{*r=(uint64_t)(x);return 1;}while(0)
 if(I("CreateFileMappingW") || I("OpenFileMappingW")){
  int create=I("CreateFileMappingW");NativeMapping *m=calloc(1,sizeof *m);if(!m)IR(0);uint64_t title=create?a[5]:a[2];m->size=create?((a[3]<<32)|(uint32_t)a[4]):0;
  if(!title || !ipc_name(m->name,"map",(void*)(uintptr_t)title)){free(m);c->last_error=87;IR(0);}
  m->fd=shm_open(m->name,O_RDWR|(create?O_CREAT|O_EXCL:0),0600);m->owner=create && m->fd>=0;
  c->last_error=0;if(m->fd<0 && create && errno==EEXIST){m->fd=shm_open(m->name,O_RDWR,0600);c->last_error=183;}
  if(m->fd<0){free(m);c->last_error=2;IR(0);}fcntl(m->fd,F_SETFD,FD_CLOEXEC);
  if(m->owner && (!m->size || ftruncate(m->fd,m->size))){close(m->fd);shm_unlink(m->name);free(m);c->last_error=8;IR(0);}struct stat st;if(fstat(m->fd,&st)){close(m->fd);free(m);IR(0);}m->size=st.st_size;m->next=mappings;mappings=m;IR((uintptr_t)m);
 }
 if(I("MapViewOfFile") || I("MapViewOfFileEx")){NativeMapping *m=mappings;while(m && (uintptr_t)m!=a[0])m=m->next;if(!m){c->last_error=6;IR(0);}uint64_t offset=(a[2]<<32)|(uint32_t)a[3];size_t size=a[4]?a[4]:m->size-offset;if(offset>m->size || size>m->size-offset || !size){c->last_error=87;IR(0);}void *address=mmap(NULL,size,(a[1]&2)?PROT_READ|PROT_WRITE:PROT_READ,MAP_SHARED,m->fd,offset);if(address==MAP_FAILED){c->last_error=8;IR(0);}NativeView *v=calloc(1,sizeof *v);if(!v){munmap(address,size);IR(0);}v->address=address;v->size=size;v->next=views;views=v;IR((uintptr_t)address);}
 if(I("UnmapViewOfFile")){NativeView **link=&views;while(*link && (uintptr_t)(*link)->address!=a[0])link=&(*link)->next;if(!*link){c->last_error=487;IR(0);}NativeView *v=*link;*link=v->next;int ok=!munmap(v->address,v->size);free(v);IR(ok);}
 if((I("CreateEventW") && a[3]) || I("OpenEventW")){
  int create=I("CreateEventW");NativeNamedEvent *e=calloc(1,sizeof *e);if(!e)IR(0);if(!ipc_name(e->name,"event",(void*)(uintptr_t)(create?a[3]:a[2]))){free(e);c->last_error=87;IR(0);}e->fd=shm_open(e->name,O_RDWR|(create?O_CREAT|O_EXCL:0),0600);e->owner=create && e->fd>=0;c->last_error=0;
  if(e->fd<0 && create && errno==EEXIST){e->fd=shm_open(e->name,O_RDWR,0600);c->last_error=183;}if(e->fd<0){free(e);c->last_error=2;IR(0);}fcntl(e->fd,F_SETFD,FD_CLOEXEC);if(e->owner && ftruncate(e->fd,4)){close(e->fd);shm_unlink(e->name);free(e);IR(0);}e->state=mmap(NULL,4,PROT_READ|PROT_WRITE,MAP_SHARED,e->fd,0);if(e->state==MAP_FAILED){close(e->fd);if(e->owner)shm_unlink(e->name);free(e);IR(0);}if(e->owner)atomic_store(e->state,(a[1]?2:0)|(a[2]?1:0));e->next=named_events;named_events=e;IR((uintptr_t)e);
 }
 if((I("SetEvent") || I("ResetEvent") || I("WaitForSingleObject")) && named_event(a[0])){NativeNamedEvent *e=named_event(a[0]);if(I("SetEvent")){atomic_fetch_or(e->state,1);IR(1);}if(I("ResetEvent")){atomic_fetch_and(e->state,~1u);IR(1);}uint64_t elapsed=0;while(!ipc_event_ready(a[0])){if(a[1]!=UINT32_MAX && elapsed>=a[1])IR(258);struct timespec pause={0,1000000};nanosleep(&pause,NULL);elapsed++;}ipc_event_consume(a[0]);IR(0);}
 if(I("CloseHandle")){
  NativeMapping **ml=&mappings;while(*ml && (uintptr_t)*ml!=a[0])ml=&(*ml)->next;if(*ml){NativeMapping *m=*ml;*ml=m->next;close(m->fd);if(m->owner)shm_unlink(m->name);free(m);IR(1);}
  NativeNamedEvent **el=&named_events;while(*el && (uintptr_t)*el!=a[0])el=&(*el)->next;if(*el){NativeNamedEvent *e=*el;*el=e->next;munmap(e->state,4);close(e->fd);if(e->owner)shm_unlink(e->name);free(e);IR(1);}
 }
#undef I
#undef IR
 return 0;
}
