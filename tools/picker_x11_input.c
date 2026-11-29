/* Test helper: only run within a private test compositor, never the desktop. */
#include <X11/Xlib.h>
#include <X11/Xutil.h>
#include <X11/XKBlib.h>
#include <X11/keysym.h>
#include <X11/extensions/XTest.h>
#include <stdio.h>
#include <stdlib.h>
#include <string.h>
#include <time.h>
static void pause_ms(long ms){struct timespec t={ms/1000,(ms%1000)*1000000};nanosleep(&t,NULL);}
static Window find_picker(Display *d,Window root){
 XClassHint hint={0};int match=0;
 if(XGetClassHint(d,root,&hint)){match=(hint.res_name && strstr(hint.res_name,"zenity")) || (hint.res_class && strstr(hint.res_class,"Zenity"));if(hint.res_name)XFree(hint.res_name);if(hint.res_class)XFree(hint.res_class);}
 if(match){XWindowAttributes a;if(XGetWindowAttributes(d,root,&a) && a.map_state==IsViewable)return root;}
 Window r,p,*children=NULL;unsigned n=0;Window found=0;
 if(XQueryTree(d,root,&r,&p,&children,&n)){for(unsigned i=0;i<n && !found;i++)found=find_picker(d,children[i]);if(children)XFree(children);}return found;
}
static void key(Display *d,KeySym symbol,int down){KeyCode code=XKeysymToKeycode(d,symbol);if(code)XTestFakeKeyEvent(d,code,down,CurrentTime);}
static void tap(Display *d,KeySym symbol){key(d,symbol,1);key(d,symbol,0);XFlush(d);}
int main(int argc,char **argv){
 if(argc!=2 || !getenv("Z7_PRIVATE_DISPLAY")){fprintf(stderr,"Requires a private test compositor and ASCII file path\n");return 2;}
 Display *d=XOpenDisplay(NULL);if(!d)return 3;Window picker=0;
 for(int i=0;i<200 && !picker;i++){picker=find_picker(d,DefaultRootWindow(d));if(!picker)pause_ms(50);}
 if(!picker){fprintf(stderr,"No mapped Zenity chooser found\n");XCloseDisplay(d);return 4;}
 fprintf(stderr,"Found real Zenity file chooser\n");XSetInputFocus(d,picker,RevertToParent,CurrentTime);if(!strcmp(argv[1],"!cancel")){XFlush(d);pause_ms(500);tap(d,XK_Escape);pause_ms(200);XCloseDisplay(d);return 0;}key(d,XK_Control_L,1);tap(d,XK_l);key(d,XK_Control_L,0);XFlush(d);pause_ms(250);
 for(const unsigned char *p=(unsigned char*)argv[1];*p;p++){if(*p<32 || *p>126)return 5;KeyCode code=XKeysymToKeycode(d,*p);int shift=XkbKeycodeToKeysym(d,code,0,0)!=*p && XkbKeycodeToKeysym(d,code,0,1)==*p;if(shift)key(d,XK_Shift_L,1);tap(d,*p);if(shift)key(d,XK_Shift_L,0);}
 tap(d,XK_Return);pause_ms(700);tap(d,XK_Return);pause_ms(400);XCloseDisplay(d);return 0;
}
