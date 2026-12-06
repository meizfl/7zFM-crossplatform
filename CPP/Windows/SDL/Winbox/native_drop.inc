/* Incoming SDL file batches -> original IDropTarget, including original archive
   creation/update dialogs. SDL file drops provide copy semantics, not an
   external source's OLE move/delete handshake. Outgoing drags remain separate. */
static uint32_t drop_data_addref(NativeDropData *d){return ++d->references;}
static uint32_t drop_data_release(NativeDropData *d){uint32_t refs=--d->references;if(!refs){free(d->bytes);free(d);}return refs;}
static int32_t drop_data_query(NativeDropData *d,const void *iid,void **out){
 typedef struct {uint32_t first;uint16_t second,third;unsigned char tail[8];} NativeDropGuid;
 static const unsigned char tail[8]={0xc0,0,0,0,0,0,0,0x46};const NativeDropGuid *id=iid;
 if(!out)return (int32_t)0x80004003u;*out=NULL;if(!id || (id->first!=0 && id->first!=0x10e) || id->second || id->third || memcmp(id->tail,tail,8))return (int32_t)0x80004002u;
 *out=d;drop_data_addref(d);return 0;
}
static int32_t drop_data_can_get(NativeDropData *d,const NativeDropFormat *f){(void)d;return f && f->format==15 && f->aspect==1 && f->index==-1 && (f->medium&1)?0:(int32_t)0x80040064u;}
static int32_t drop_data_get(NativeDropData *d,const NativeDropFormat *f,NativeDropMedium *medium){
 if(!medium)return (int32_t)0x80004003u;memset(medium,0,sizeof *medium);int32_t hr=drop_data_can_get(d,f);if(hr)return hr;
 uintptr_t block=guest_alloc(&d->cpu,d->size);if(!block)return (int32_t)0x8007000eu;memcpy((void*)block,d->bytes,d->size);medium->type=1;medium->value=(void*)block;return 0;
}
static int32_t drop_data_here(NativeDropData*d,const NativeDropFormat*f,NativeDropMedium*m){(void)d;(void)f;(void)m;return (int32_t)0x80004001u;}
static int32_t drop_data_canonical(NativeDropData*d,const NativeDropFormat*f,NativeDropFormat*out){(void)d;(void)f;if(out)memset(out,0,sizeof *out);return (int32_t)0x80004001u;}
static int32_t drop_data_set(NativeDropData*d,const NativeDropFormat*f,NativeDropMedium*m,int32_t release){(void)d;(void)f;(void)m;(void)release;return (int32_t)0x80004001u;}
static int32_t drop_data_enumerate(NativeDropData*d,uint32_t direction,void **out){(void)d;(void)direction;if(out)*out=NULL;return (int32_t)0x80004001u;}
static int32_t drop_data_advise(NativeDropData*d,const NativeDropFormat*f,uint32_t flags,void*sink,uint32_t*connection){(void)d;(void)f;(void)flags;(void)sink;if(connection)*connection=0;return (int32_t)0x80040003u;}
static int32_t drop_data_unadvise(NativeDropData*d,uint32_t connection){(void)d;(void)connection;return (int32_t)0x80040003u;}
static int32_t drop_data_enum_advise(NativeDropData*d,void**out){(void)d;if(out)*out=NULL;return (int32_t)0x80040003u;}
static const NativeDropDataMethods drop_data_methods={drop_data_query,drop_data_addref,drop_data_release,drop_data_get,drop_data_here,drop_data_can_get,drop_data_canonical,drop_data_set,drop_data_enumerate,drop_data_advise,drop_data_unadvise,drop_data_enum_advise};
static struct {uint64_t window;char **paths;size_t count;float x,y;} incoming_drop;
static void drop_batch_clear(void){for(size_t i=0;i<incoming_drop.count;i++)free(incoming_drop.paths[i]);free(incoming_drop.paths);memset(&incoming_drop,0,sizeof incoming_drop);}
static void native_drop_forget(Window *w){if(w->drop_target){w->drop_target->methods->release(w->drop_target);w->drop_target=NULL;}if(incoming_drop.window==w->hwnd)drop_batch_clear();}
static void native_drop_deliver(CPU *c,Window *w){
 NativeDropTarget *target=w->drop_target;if(!target || !incoming_drop.count || (w->style&0x08000000)){drop_batch_clear();return;}
 NativeDropData *data=calloc(1,sizeof *data);if(!data){drop_batch_clear();return;}data->cpu=*c;data->methods=&drop_data_methods;data->references=1;data->size=22;data->bytes=calloc(1,data->size);
 if(!data->bytes){free(data);drop_batch_clear();return;}data->bytes[0]=20;data->bytes[16]=1;
 int valid=1;for(size_t i=0;i<incoming_drop.count;i++){
  const char *path=incoming_drop.paths[i];char *wide=SDL_iconv_string("UTF-16LE","UTF-8",path,strlen(path)+1);if(!wide){valid=0;break;}
  size_t size=0;while(wide[size] || wide[size+1])size+=2;size+=2;
  if(size>SIZE_MAX-data->size){SDL_free(wide);valid=0;break;}unsigned char *next=realloc(data->bytes,data->size+size);if(!next){SDL_free(wide);valid=0;break;}
  data->bytes=next;memcpy(next+data->size-2,wide,size);memset(next+data->size-2+size,0,2);data->size+=size;SDL_free(wide);
 }
 int ox,oy;origin(w,&ox,&oy);ox-=nc_x(w);oy-=nc_y(w)+menu_height(w);NativeDropPoint point={ox+guest_pixels(w->native,incoming_drop.x),oy+guest_pixels(w->native,incoming_drop.y)};
 drop_batch_clear();ui.pointer_window=w->hwnd;ui.cursor_x=point.x;ui.cursor_y=point.y;if(valid){uint32_t effect=1;target->methods->addref(target);int32_t hr=target->methods->enter(target,data,1,point,&effect);
  if(hr>=0 && effect){effect=1;hr=target->methods->drop(target,data,0,point,&effect);}else target->methods->leave(target);
  fprintf(stderr,"7-Zip native file drop: result=%08x effect=%u\n",(unsigned)hr,effect);target->methods->release(target);
 }drop_data_release(data);
}
static int native_drop_event(CPU *c,Window *w,const SDL_Event *event){
 if(event->type<SDL_EVENT_DROP_FILE || event->type>SDL_EVENT_DROP_POSITION)return 0;
 if(event->type==SDL_EVENT_DROP_BEGIN){drop_batch_clear();incoming_drop.window=w->hwnd;}
 if(event->type==SDL_EVENT_DROP_FILE){if(incoming_drop.window!=w->hwnd){drop_batch_clear();incoming_drop.window=w->hwnd;}if(event->drop.data){char *path=strdup(event->drop.data);char **paths=realloc(incoming_drop.paths,(incoming_drop.count+1)*sizeof *paths);if(path && paths){incoming_drop.paths=paths;paths[incoming_drop.count++]=path;}else{free(path);if(paths)incoming_drop.paths=paths;drop_batch_clear();return 1;}}}
 incoming_drop.x=event->drop.x;incoming_drop.y=event->drop.y;
 if(event->type==SDL_EVENT_DROP_COMPLETE)native_drop_deliver(c,w);
 return 1;
}
