/* Native ComboLBox, populated by the original CBN_DROPDOWN handler. */
static int native_combo_dropdown(CPU *c,Window *combo){
 uint64_t owner=combo->hwnd;NativeControl *n=native_control(combo);if(n->drop_open)return 0;n->drop_open=1;
 invoke(c,window(combo->parent),0x111,combo->menu|(7u<<16),owner);
 if(window(owner)!=combo)return 0;n=native_control(combo);if(!n->row_count){n->drop_open=0;return 0;}
 int x,y;origin(combo,&x,&y);y+=combo->h;SDL_Rect area=work_area();int row=dpi_units(16),height=(int)n->row_count*row+2;if(height>area.h/2)height=area.h/2;if(height<row+2)height=row+2;if(y+height>area.y+area.h)y-=height+combo->h;
 static const uint16_t cls[]={'C','o','m','b','o','L','B','o','x',0},title[]={'7','-','Z','i','p',' ','a','d','d','r','e','s','s',' ','d','r','o','p','d','o','w','n',0};
 uint64_t args[]={0,(uintptr_t)cls,(uintptr_t)title,0x80800000,x,y,combo->w,height,owner,0,combo->instance,0};uint64_t handle=native_ui_call(c,"CreateWindowExW",args,12);Window *popup=window(handle);if(!popup){n->drop_open=0;return 0;}
 n->drop_popup=handle;NativeControl *list=native_control(popup);list->images=n->images;list->selected=n->selected;list->pressed_button=-1;list->row_count=n->row_count;int visible=(height-2)/row;if(list->selected>=visible)list->scroll=list->selected-visible+1;list->rows=calloc(list->row_count,sizeof *list->rows);
 for(size_t i=0;i<list->row_count;i++){NativeRow *r=&list->rows[i];*r=n->rows[i];r->cells=calloc(1,sizeof *r->cells);r->count=1;r->cells[0]=strdup(n->rows[i].cells[0]);fprintf(stderr,"COMBO-ROW %zu indent=%d image=%d text=%s\n",i,r->indent,r->image,r->cells[0]);}
 uint64_t old_focus=ui.focus,focus[]={handle},show[]={handle,1};native_ui_call(c,"SetFocus",focus,1);native_ui_call(c,"ShowWindow",show,2);enqueue(handle,0xf,0,0);
 fprintf(stderr,"7-Zip address dropdown: %zu rows, %dx%d\n",list->row_count,popup->w,popup->h);
 while(window(handle) && !popup->dialog_done && !ui.quit && !c->failed){
  pump(c,ui.head==ui.tail);
  if(ui.head!=ui.tail){Message m=ui.messages[ui.head];ui.head=(ui.head+1)%MAX_MSG;message_input_state(&m);Window *target=window(m.hwnd);
   if(m.hwnd!=handle && (m.message==0x201 || m.message==0x204 || m.message==0x10)){popup->dialog_done=1;popup->dialog_result=-1;if(m.message==0x201 && m.hwnd==owner && window(owner)==combo)native_control(combo)->drop_ignore_up=1;if(m.message!=0x10)continue;}
   if(target && m.message==0xf)target->paint_pending=0;invoke(c,target,m.message,m.wp,m.lp);if(target && m.message==0xf)request_present(target);
  }
  if(window(owner)!=combo){if(window(handle)){popup->dialog_done=1;popup->dialog_result=-1;}break;}
 }
 int selected=window(handle) && popup->dialog_done?(int)popup->dialog_result:-1;
 if(window(handle))destroy_window(c,popup);
 if(window(owner)!=combo)return 0;n=native_control(combo);n->drop_open=0;n->drop_popup=0;
 uint64_t restore[]={old_focus};if(window(old_focus))native_ui_call(c,"SetFocus",restore,1);
 if(selected>=0 && (size_t)selected<n->row_count){control_proc(c,combo,0x14e,selected,0);invoke(c,window(combo->parent),0x111,combo->menu|(1u<<16),owner);if(window(owner)==combo)invoke(c,window(combo->parent),0x111,combo->menu|(9u<<16),owner);}
 else invoke(c,window(combo->parent),0x111,combo->menu|(10u<<16),owner);
 if(window(owner)==combo)invoke(c,window(combo->parent),0x111,combo->menu|(8u<<16),owner);
 return selected>=0;
}
static uint64_t native_combo_popup(CPU *c,Window *w,uint32_t msg,uint64_t wp,uint64_t lp){
 NativeControl *n=native_control(w);int row=dpi_units(16),visible=(w->h-2)/row,max=n->row_count>visible?(int)n->row_count-visible:0;
 if(msg==0x81)return 1;
 if(msg==0x20){change_cursor(c,system_cursor(c,32512));return 1;}
 if(msg==8 || msg==0x10){w->dialog_done=1;w->dialog_result=-1;return 0;}
 if(msg==0x100){int i=n->selected;if(wp==27){w->dialog_done=1;w->dialog_result=-1;}else if(wp==13 && i>=0){w->dialog_done=1;w->dialog_result=i;}else {if(wp==40)i++;if(wp==38)i--;if(wp==36)i=0;if(wp==35)i=n->row_count-1;if(wp==33)i-=visible;if(wp==34)i+=visible;if(i<0)i=0;if(i>=(int)n->row_count)i=n->row_count-1;n->selected=i;}}
 if(msg==0x20a){n->scroll-=(int16_t)(wp>>16)/120*3;if(n->scroll<0)n->scroll=0;if(n->scroll>max)n->scroll=max;}
 if(msg==0x200 || msg==0x201 || msg==0x202){int x=(int16_t)lp,y=(int16_t)(lp>>16);int i=(y-1)/row+n->scroll;if(y<1 || y>=w->h-1 || x<1 || x>=w->w-1 || i>=(int)n->row_count)i=-1;n->selected=i;if(msg==0x201)n->pressed_button=i;if(msg==0x202 && i>=0 && i==n->pressed_button){w->dialog_done=1;w->dialog_result=i;}}
 if(n->selected>=0 && msg==0x100){if(n->selected<n->scroll)n->scroll=n->selected;if(n->selected>=n->scroll+visible)n->scroll=n->selected-visible+1;}
 if(msg==0xf){cairo_t *cr=cairo_create(w->surface);color(cr,syscolor(5));cairo_paint(cr);cairo_set_line_width(cr,1);color(cr,syscolor(16));cairo_rectangle(cr,.5,.5,w->w-1,w->h-1);cairo_stroke(cr);Gdi *images=gdi(n->images);
  for(int i=n->scroll;i<(int)n->row_count && i<n->scroll+visible;i++){NativeRow *r=&n->rows[i];int top=1+(i-n->scroll)*row,indent=dpi_units(r->indent*10);if(i==n->selected){color(cr,syscolor(13));cairo_rectangle(cr,1,top,w->w-2,row);cairo_fill(cr);}int image=i==n->selected?r->selected_image:r->image;if(images && image>=0 && (unsigned)image<images->image_count && images->images[image]){cairo_set_source_surface(cr,images->images[image],3+indent,top);cairo_paint(cr);}classic_text(cr,r->cells[0],19+indent,top,w->w-22-indent,row,0x400|(i==n->selected?0x100:0));}
  if(max){color(cr,syscolor(15));cairo_rectangle(cr,w->w-15,1,14,w->h-2);cairo_fill(cr);color(cr,syscolor(16));int thumb=(w->h-2)*visible/(int)n->row_count;int y=1+(w->h-2-thumb)*n->scroll/max;cairo_rectangle(cr,w->w-14,y,12,thumb);cairo_fill(cr);}cairo_destroy(cr);return 0;}
 if(msg==0x100 || msg==0x200 || msg==0x201 || msg==0x20a){enqueue(w->hwnd,0xf,0,0);request_present(w);}return 0;
}
