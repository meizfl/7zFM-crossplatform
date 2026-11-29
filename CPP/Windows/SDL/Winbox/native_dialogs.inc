/* Interpret the original RT_DIALOG templates; callbacks remain original 7-Zip code. */
static uint64_t sheet_proc(CPU *,Window *,uint32_t,uint64_t,uint64_t);
static uint64_t dialog_child(uint64_t parent,unsigned id){for(unsigned i=1;i<MAX_WINDOWS;i++){Window *w=&ui.windows[i];if(w->used && w->parent==parent && (unsigned)w->menu==id)return w->hwnd;}return 0;}
static uint64_t dialog_proc(CPU *c,void *opaque,uint32_t msg,uint64_t wp,uint64_t lp){
 Window *w=opaque;if(!w)return 0;if(w->message_box){
 if(msg==0x111 || msg==0x10){w->dialog_result=msg==0x10?w->messagebox_escape:(int)(wp&65535);w->dialog_done=1;return 1;}
 if(msg==0xf){cairo_t *cr=cairo_create(w->surface);color(cr,syscolor(15));cairo_paint(cr);unsigned icon=w->messagebox_icon;if(icon){cairo_set_source_rgb(cr,icon==0x10?.75:.05,icon==0x30?.6:.2,icon==0x30?0:.7);cairo_arc(cr,32,36,15,0,6.283185307);cairo_fill_preserve(cr);color(cr,syscolor(16));cairo_set_line_width(cr,1);cairo_stroke(cr);native_font(cr,"Tahoma",24,1);color(cr,0xffffff);cairo_move_to(cr,26,45);cairo_show_text(cr,icon==0x20?"?":icon==0x10?"×":icon==0x30?"!":"i");}cairo_destroy(cr);return 1;}
 return 0;
 }if(w->sheet)return sheet_proc(c,w,msg,wp,lp);if(msg==0x81)return 1;uint64_t result=0;
 if(w->dialog_callback){uint64_t args[]={w->hwnd,msg,wp,lp};if(callback(c,w->dialog_callback,args,4))result=c->r[RAX];}
 if(result)return result;
 if(msg==0x10){invoke(c,w,0x111,2,0);return 0;}
 if(msg==0xf){cairo_t *cr=cairo_create(w->surface);color(cr,0xe2e2e2);cairo_paint(cr);native_sheet_background(cr,w);cairo_destroy(cr);}
 return 0;
}
static uint64_t dialog_field(CPU *c,uint64_t *p){uint64_t start=*p;unsigned value=load(c,*p,16);*p+=2;if(value==0xffff){uint64_t id=load(c,*p,16);*p+=2;return id;}if(value){while(load(c,*p,16))*p+=2;*p+=2;}return start;}
static uint64_t dialog_create(CPU *c,uint64_t instance,uint64_t data,uint64_t owner,uint64_t proc,uint64_t param){
 int extended=load(c,data+2,16)==0xffff;uint64_t style=load(c,data+(extended?12:0),32),exstyle=load(c,data+(extended?8:4),32);unsigned count=load(c,data+(extended?16:8),16);uint64_t rect=data+(extended?18:10),p=data+(extended?26:18);
 int x=(int16_t)load(c,rect,16)*6/4,y=(int16_t)load(c,rect+2,16)*13/8,width=load(c,rect+4,16)*6/4,height=load(c,rect+6,16)*13/8;
 dialog_field(c,&p);dialog_field(c,&p);uint64_t title=dialog_field(c,&p);if(style&0x40){p+=extended?6:2;dialog_field(c,&p);}
 static const uint16_t cls[]={'#','3','2','7','7','0',0};Window *parent=window(owner);if(parent && !(style&0x40000000)){x=parent->x+(parent->w-width)/2;y=parent->y+(parent->h-height)/2;}
 uint64_t args[]={exstyle,(uintptr_t)cls,title,style&~UINT64_C(0x10000000),x,y,width,height,owner,0,instance,0};uint64_t handle=native_ui_call(c,"CreateWindowExW",args,12);Window *w=window(handle);if(!w)return 0;w->proc=DIALOG_PROC;w->dialog_callback=proc;
 static const uint16_t classes[][12]={{'B','U','T','T','O','N',0},{'E','D','I','T',0},{'S','T','A','T','I','C',0},{'L','I','S','T','B','O','X',0},{'S','C','R','O','L','L','B','A','R',0},{'C','O','M','B','O','B','O','X',0}};
 for(unsigned i=0;i<count && i<1024;i++){
  p=(p+3)&~UINT64_C(3);uint64_t item=p;uint64_t cs=load(c,item+(extended?8:0),32),cex=load(c,item+(extended?4:4),32);uint64_t r=item+(extended?12:8);int cx=(int16_t)load(c,r,16)*6/4,cy=(int16_t)load(c,r+2,16)*13/8,cw=load(c,r+4,16)*6/4,ch=load(c,r+6,16)*13/8;unsigned id=load(c,r+8,extended?32:16);p=item+(extended?24:18);uint64_t cl=dialog_field(c,&p),text=dialog_field(c,&p);unsigned extra=load(c,p,16);p+=2+extra;
  if(cl>=0x80 && cl<=0x85)cl=(uintptr_t)classes[cl-0x80];if(cl<65536)continue;
  char *name=wide(c,cl);if(!strcasecmp(name,"COMBOBOX"))ch=23;free(name);
  uint64_t child[]={cex,cl,text,cs|UINT64_C(0x40000000),cx,cy,cw,ch,handle,id,instance,0};native_ui_call(c,"CreateWindowExW",child,12);
 }
 invoke(c,w,0x110,0,param);if(!w->dialog_done){uint64_t show[]={handle,1};native_ui_call(c,"ShowWindow",show,2);for(unsigned i=1;i<MAX_WINDOWS;i++)if(ui.windows[i].used && ui.windows[i].parent==handle && (ui.windows[i].style&0x10000) && !(ui.windows[i].style&0x08000000)){uint64_t focus[]={ui.windows[i].hwnd};native_ui_call(c,"SetFocus",focus,1);break;}}
 fprintf(stderr,"7-Zip original dialog: %s (%u controls)\n",w->title,count);return handle;
}
#include "native_sheets.inc"
#include "native_messagebox.inc"
static int native_dialog_api(CPU *c,const char *name,uint64_t *v,uint64_t *result){
 if(IS("PropertySheetW"))RET(native_sheet(c,A(0)));
 if(IS("GetDlgItem"))RET(dialog_child(A(0),A(1)));
 if(IS("GetDlgCtrlID")){Window *w=window(A(0));RET(w?w->menu:0);}
 if(IS("EndDialog")){Window *w=window(A(0));if(!w)RET(0);w->dialog_done=1;w->dialog_result=(int64_t)A(1);RET(1);}
 if(IS("SendDlgItemMessageW") || IS("SendDlgItemMessageA"))RET(invoke(c,window(dialog_child(A(0),A(1))),A(2),A(3),A(4)));
 if(IS("SetDlgItemTextA")){Window *w=window(dialog_child(A(0),A(1)));if(!w)RET(0);free(w->title);w->title=text(c,A(2),0);enqueue(w->hwnd,0xf,0,0);RET(1);}
 if(IS("SetDlgItemTextW")){RET(invoke(c,window(dialog_child(A(0),A(1))),0xc,0,A(2)));}
 if(IS("GetDlgItemTextW")){uint64_t args[]={dialog_child(A(0),A(1)),A(2),A(3)};RET(native_ui_call(c,"GetWindowTextW",args,3));}
 if(IS("CheckDlgButton")){Window *w=window(dialog_child(A(0),A(1)));if(!w)RET(0);native_control(w)->checked=A(2);enqueue(w->hwnd,0xf,0,0);RET(1);}
 if(IS("IsDlgButtonChecked")){Window *w=window(dialog_child(A(0),A(1)));RET(w?native_control(w)->checked:0);}
 if(IS("CheckRadioButton")){for(unsigned id=A(1);id<=A(2);id++){Window *w=window(dialog_child(A(0),id));if(w){native_control(w)->checked=id==A(3);enqueue(w->hwnd,0xf,0,0);}}RET(1);}
 if(IS("MapDialogRect")){for(unsigned i=0;i<4;i++)store(c,A(1)+4*i,32,(int32_t)load(c,A(1)+4*i,32)*(i%2?13:6)/(i%2?8:4));RET(1);}
 if(IS("GetNextDlgTabItem")){unsigned start=0;for(unsigned i=1;i<MAX_WINDOWS;i++)if(ui.windows[i].used && ui.windows[i].hwnd==A(1))start=i;for(unsigned j=1;j<MAX_WINDOWS;j++){unsigned i=(start+(A(2)?MAX_WINDOWS-j:j))%MAX_WINDOWS;Window *w=&ui.windows[i];if(w->used && w->parent==A(0) && w->visible && (w->style&0x10000) && !(w->style&0x08000000))RET(w->hwnd);}RET(0);}
 if(IS("IsDialogMessageW") || IS("IsDialogMessageA"))RET(0);
 int indirect=IS("DialogBoxIndirectParamW") || IS("CreateDialogIndirectParamW");int modal=IS("DialogBoxParamW") || IS("DialogBoxIndirectParamW");
 if(modal || indirect || IS("CreateDialogParamW")){
  uint64_t data=A(1);if(!indirect){CPU lookup=*c;lookup.r[RCX]=A(0);lookup.r[RDX]=A(1);lookup.r[R8]=5;uint64_t entry=0;host_api(&lookup,"FindResourceA",&entry);if(!entry)RET(UINT64_MAX);data=c->base+load(c,entry,32);}
  uint64_t previous_focus=ui.focus;Window *owner=window(A(2));int disabled=owner?!!(owner->style&0x08000000):0;if(owner && modal)owner->style|=0x08000000;
  uint64_t handle=dialog_create(c,A(0),data,A(2),A(3),A(4));Window *w=window(handle);if(!w)RET(UINT64_MAX);if(!modal)RET(handle);if(owner && w->native)SDL_SetWindowModal(w->native,true);
  uint64_t started=SDL_GetTicks();int test_done=0;
  while(window(handle) && !w->dialog_done && !ui.quit && !c->failed){pump(c,ui.head==ui.tail);if(getenv("Z7_TEST_DIALOG_MS") && (strstr(w->title,"Add to Archive") || strstr(w->title,"Extract") || (getenv("Z7_TEST_DIALOG_MATCH") && strstr(w->title,getenv("Z7_TEST_DIALOG_MATCH")))) && !test_done && SDL_GetTicks()-started>strtoul(getenv("Z7_TEST_DIALOG_MS"),NULL,10)){test_done=1;if(getenv("Z7_TEST_DIALOG_TEXT")){const char *text=getenv("Z7_TEST_DIALOG_TEXT");char *value=SDL_iconv_string("UTF-16LE","UTF-8",text,strlen(text)+1);uint64_t child=dialog_child(handle,getenv("Z7_TEST_DIALOG_FIELD")?strtoul(getenv("Z7_TEST_DIALOG_FIELD"),NULL,10):101);invoke(c,window(child),0xc,0,(uintptr_t)value);SDL_free(value);}ui.capture_screenshot=1;present(w);if(getenv("Z7_TEST_DIALOG_SCREENSHOT") && w->frame)cairo_surface_write_to_png(w->frame,getenv("Z7_TEST_DIALOG_SCREENSHOT"));enqueue(handle,0x111,getenv("Z7_TEST_DIALOG_OK")?1:2,0);}
   if(ui.head!=ui.tail){Message m=ui.messages[ui.head];ui.head=(ui.head+1)%MAX_MSG;message_input_state(&m);Window *target=window(m.hwnd);if(m.message==0x100 && target && (target==w || target->parent==handle)){if(m.wp==27 || m.wp==13){invoke(c,w,0x111,m.wp==27?2:1,0);continue;}if(m.wp==9){uint64_t args[]={handle,ui.focus,!!(m.modifiers&SDL_KMOD_SHIFT)};uint64_t next=native_ui_call(c,"GetNextDlgTabItem",args,3);uint64_t focus[]={next};native_ui_call(c,"SetFocus",focus,1);continue;}}
    native_translate_key(m.hwnd,m.message,m.wp,m.lp);if(target && m.message==0xf)target->paint_pending=0;invoke(c,target,m.message,m.wp,m.lp);if(target && m.message==0xf)request_present(target);
   }
  }
  int64_t value=w->dialog_result;destroy_window(c,w);if(owner && !disabled)owner->style&=~UINT64_C(0x08000000);uint64_t focus[]={previous_focus};native_ui_call(c,"SetFocus",focus,1);if(test_done)ui.capture_screenshot=0;RET(value);
 }
 return 0;
}
