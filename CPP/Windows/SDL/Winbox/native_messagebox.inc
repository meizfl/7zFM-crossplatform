/* Win32 message-box semantics on the same SDL/Cairo controls as the GUI. */
static int native_messagebox(CPU *c,uint64_t owner_handle,const char *title,const char *message,unsigned flags){
 static const int ids[][4]={{1,0},{1,2,0},{3,4,5,0},{6,7,2,0},{6,7,0},{4,2,0},{2,10,11,0}};
 static const char *fallbacks[]={"","OK","Cancel","Abort","Retry","Ignore","Yes","No","","","Try Again","Continue"};
 unsigned kind=flags&15;if(kind>6)kind=0;unsigned count=0;int escape=kind==0?1:2;while(count<3 && ids[kind][count]){int id=ids[kind][count];if(id==2 || id==7 || id==3)escape=id;count++;}
 unsigned default_index=(flags>>8)&3;if(default_index>=count)default_index=0;
 const char *test=getenv("Z7_TEST_MESSAGE_RESPONSE");if(test){int response=atoi(test);for(unsigned i=0;i<count;i++)if(ids[kind][i]==response)return response;return escape;}
 Window *owner=window(owner_handle);uint64_t saved_focus=ui.focus;
 cairo_surface_t *measure=surface(1,1);cairo_t *cr=cairo_create(measure);native_font(cr,"Tahoma",dpi_units(12),0);cairo_text_extents_t extent;cairo_text_extents(cr,message,&extent);
 int width=(int)ceil(extent.x_advance)+88;if(width<360)width=360;if(width>560)width=560;
 Window body={0};body.title=(char*)message;body.style=0x80;body.w=width-88;body.h=8192;int text_height=native_static_text(cr,&body);cairo_destroy(cr);cairo_surface_destroy(measure);
 if(text_height<32)text_height=32;int height=text_height+80;
 static const uint16_t cls[]={'#','3','2','7','7','0',0},button[]={'B','U','T','T','O','N',0},label[]={'S','T','A','T','I','C',0};
 uint16_t *caption=(void*)SDL_iconv_string("UTF-16LE","UTF-8",title,strlen(title)+1);
 int x=owner?owner->x+(owner->w-width)/2:100,y=owner?owner->y+(owner->h-height)/2:100;
 uint64_t args[]={0,(uintptr_t)cls,(uintptr_t)caption,0x80c800c0,x,y,width,height,owner_handle,0,0,0};uint64_t handle=native_ui_call(c,"CreateWindowExW",args,12);SDL_free(caption);Window *root=window(handle);if(!root)return escape;
 root->proc=DIALOG_PROC;root->message_box=1;root->messagebox_default=ids[kind][default_index];root->messagebox_escape=escape;root->messagebox_icon=flags&0xf0;
 uint16_t *text=(void*)SDL_iconv_string("UTF-16LE","UTF-8",message,strlen(message)+1);uint64_t field[]={0,(uintptr_t)label,(uintptr_t)text,0x50000080,64,20,width-88,text_height,handle,100,0,0};native_ui_call(c,"CreateWindowExW",field,12);SDL_free(text);
 for(unsigned i=0;i<count;i++){
  int id=ids[kind][i];const uint16_t *translated=z7_native_lang(400+id);char *value=wide(c,(uintptr_t)translated);if(!*value){free(value);value=strdup(fallbacks[id]);}uint16_t *name=(void*)SDL_iconv_string("UTF-16LE","UTF-8",value,strlen(value)+1);free(value);
  uint64_t a[]={0,(uintptr_t)button,(uintptr_t)name,0x50010000|(i==default_index?1:0),width-12-(count-i)*82,height-36,74,24,handle,id,0,0};uint64_t child=native_ui_call(c,"CreateWindowExW",a,12);SDL_free(name);if(i==default_index)ui.focus=child;
 }
 int disabled=owner?!!(owner->style&0x08000000):0;if(owner){owner->style|=0x08000000;if(root->native)SDL_SetWindowModal(root->native,true);}
 uint64_t show[]={handle,1};native_ui_call(c,"ShowWindow",show,2);enqueue(handle,0xf,0,0);fprintf(stderr,"7-Zip Cairo message box: %s (%u buttons)\n",title,count);
 while(window(handle) && !root->dialog_done && !ui.quit && !c->failed){
  pump(c,ui.head==ui.tail);
  if(ui.head!=ui.tail){Message m=ui.messages[ui.head];ui.head=(ui.head+1)%MAX_MSG;message_input_state(&m);Window *target=window(m.hwnd);
   if(m.message==0x100 && target && (target==root || target->parent==handle)){
    if(m.wp==27){invoke(c,root,0x111,escape,0);continue;}
    if(m.wp==13){int id=target!=root?(int)target->menu:root->messagebox_default;int valid=0;for(unsigned i=0;i<count;i++)if(ids[kind][i]==id)valid=1;invoke(c,root,0x111,valid?id:root->messagebox_default,0);continue;}
    if(m.wp==9){uint64_t next=0;
      if(!next){for(unsigned i=0;i<count;i++)if(dialog_child(handle,ids[kind][i])==ui.focus){next=dialog_child(handle,ids[kind][(i+((m.modifiers&SDL_KMOD_SHIFT)?count-1:1))%count]);break;}}
      if(next){uint64_t f[]={next};native_ui_call(c,"SetFocus",f,1);}continue;}
   }
   native_translate_key(m.hwnd,m.message,m.wp,m.lp);if(target && m.message==0xf)target->paint_pending=0;invoke(c,target,m.message,m.wp,m.lp);if(target && m.message==0xf)request_present(target);
  }
 }
 int result=root->dialog_done?(int)root->dialog_result:escape;destroy_window(c,root);if(owner && !disabled)owner->style&=~UINT64_C(0x08000000);uint64_t focus[]={saved_focus};native_ui_call(c,"SetFocus",focus,1);return result;
}
