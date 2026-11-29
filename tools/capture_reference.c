/* Capture one explicitly launched stock 7zFM window in an isolated Wine prefix. */
#define UNICODE
#define _UNICODE
#include <windows.h>
#include <stdio.h>
#include <wchar.h>
static DWORD wanted_pid;
static HWND wanted_window;
static HANDLE wanted_process;
static BOOL CALLBACK find_window(HWND hwnd,LPARAM unused) {
 DWORD pid=0;GetWindowThreadProcessId(hwnd,&pid);(void)unused;
 if(pid==wanted_pid && IsWindowVisible(hwnd) && !GetWindow(hwnd,GW_OWNER)){wanted_window=hwnd;return FALSE;}return TRUE;
}
static BOOL CALLBACK measure_control(HWND hwnd,LPARAM unused){
 wchar_t cls[128];GetClassNameW(hwnd,cls,128);RECT r;GetWindowRect(hwnd,&r);POINT origin={r.left,r.top};ScreenToClient(wanted_window,&origin);char name[256];WideCharToMultiByte(CP_UTF8,0,cls,-1,name,sizeof name,NULL,NULL);(void)unused;
 printf("CONTROL %s %ld %ld %ld %ld style=%llx ex=%llx\n",name,origin.x,origin.y,r.right-r.left,r.bottom-r.top,(unsigned long long)GetWindowLongPtrW(hwnd,GWL_STYLE),(unsigned long long)GetWindowLongPtrW(hwnd,GWL_EXSTYLE));
 HFONT font=(HFONT)SendMessageW(hwnd,WM_GETFONT,0,0);LOGFONTW lf;if(font && GetObjectW(font,sizeof lf,&lf)){char face[256];WideCharToMultiByte(CP_UTF8,0,lf.lfFaceName,-1,face,sizeof face,NULL,NULL);printf("FONT %s height=%ld weight=%ld quality=%u face=%s\n",name,lf.lfHeight,lf.lfWeight,lf.lfQuality,face);}
 if(!wcscmp(cls,L"ToolbarWindow32")){LRESULT size=SendMessageW(hwnd,WM_USER+58,0,0);LRESULT count=SendMessageW(hwnd,WM_USER+24,0,0);printf("TOOLBAR buttons=%lld size=%u,%u\n",(long long)count,LOWORD(size),HIWORD(size));void *remote=VirtualAllocEx(wanted_process,NULL,4096,MEM_RESERVE|MEM_COMMIT,PAGE_READWRITE);if(remote){for(int i=0;i<count;i++){RECT rect;if(SendMessageW(hwnd,WM_USER+29,i,(LPARAM)remote) && ReadProcessMemory(wanted_process,remote,&rect,sizeof rect,NULL))printf("BUTTON %d %ld %ld %ld %ld\n",i,rect.left,rect.top,rect.right-rect.left,rect.bottom-rect.top);}VirtualFreeEx(wanted_process,remote,0,MEM_RELEASE);}}
 return TRUE;
}
int wmain(int argc,wchar_t **argv) {
 if(argc!=4){fwprintf(stderr,L"capture_reference EXE DIRECTORY OUTPUT.bmp\n");return 2;}
 wchar_t command[32768];_snwprintf(command,32768,L"\"%ls\" \"%ls\"",argv[1],argv[2]);
 STARTUPINFOW startup={0};startup.cb=sizeof startup;PROCESS_INFORMATION process;
 if(!CreateProcessW(NULL,command,NULL,NULL,FALSE,0,NULL,NULL,&startup,&process)){fprintf(stderr,"CreateProcess failed: %lu\n",GetLastError());return 1;}
 wanted_process=process.hProcess;wanted_pid=process.dwProcessId;WaitForInputIdle(process.hProcess,10000);
 for(int i=0;i<200 && !wanted_window;i++){EnumWindows(find_window,0);Sleep(50);}
 if(!wanted_window){fprintf(stderr,"7zFM window not found\n");TerminateProcess(process.hProcess,1);return 1;}
 SetWindowPos(wanted_window,HWND_TOP,0,0,1099,662,SWP_SHOWWINDOW);UpdateWindow(wanted_window);Sleep(500);
 RECT rect;GetWindowRect(wanted_window,&rect);int width=rect.right-rect.left,height=rect.bottom-rect.top;
 NONCLIENTMETRICSW metrics={0};metrics.cbSize=sizeof metrics;SystemParametersInfoW(SPI_GETNONCLIENTMETRICS,sizeof metrics,&metrics,0);LOGFONTW *fonts[]={&metrics.lfMenuFont,&metrics.lfStatusFont,&metrics.lfMessageFont};for(int i=0;i<3;i++){char face[256];WideCharToMultiByte(CP_UTF8,0,fonts[i]->lfFaceName,-1,face,sizeof face,NULL,NULL);printf("SYSTEMFONT %d height=%ld weight=%ld face=%s\n",i,fonts[i]->lfHeight,fonts[i]->lfWeight,face);}
 for(int i=12;i<=17;i++){HFONT font=GetStockObject(i);LOGFONTW lf;if(GetObjectW(font,sizeof lf,&lf)){char face[256];WideCharToMultiByte(CP_UTF8,0,lf.lfFaceName,-1,face,sizeof face,NULL,NULL);HDC dc=GetDC(NULL);HGDIOBJ old=SelectObject(dc,font);SIZE size;GetTextExtentPoint32W(dc,L"Extract",7,&size);if(i==17){DWORD bytes=GetFontData(dc,0x656d616e,0,NULL,0);if(bytes!=GDI_ERROR && bytes<1000000){unsigned char *data=malloc(bytes);GetFontData(dc,0x656d616e,0,data,bytes);unsigned count=(data[2]<<8)|data[3],storage=(data[4]<<8)|data[5];for(unsigned j=0;j<count;j++){unsigned char *entry=data+6+12*j;unsigned platform=(entry[0]<<8)|entry[1],id=(entry[6]<<8)|entry[7],length=(entry[8]<<8)|entry[9],offset=(entry[10]<<8)|entry[11];if(platform==3 && (id==0 || id==5) && storage+offset+length<=bytes){wchar_t value[2048];unsigned n=length/2;if(n>2047)n=2047;for(unsigned k=0;k<n;k++)value[k]=(data[storage+offset+2*k]<<8)|data[storage+offset+2*k+1];value[n]=0;char text[8192];WideCharToMultiByte(CP_UTF8,0,value,-1,text,sizeof text,NULL,NULL);printf("PHYSICALFONT %u %s\n",id,text);}}free(data);}}printf("STOCKFONT %d height=%ld weight=%ld face=%s extract=%ld,%ld\n",i,lf.lfHeight,lf.lfWeight,face,size.cx,size.cy);SelectObject(dc,old);ReleaseDC(NULL,dc);}}
 RECT client;GetClientRect(wanted_window,&client);printf("ROOT outer=%dx%d client=%ldx%ld\n",width,height,client.right,client.bottom);EnumChildWindows(wanted_window,measure_control,0);
 HDC source=GetWindowDC(wanted_window),memory=CreateCompatibleDC(source);
 BITMAPINFO info={0};info.bmiHeader.biSize=sizeof(BITMAPINFOHEADER);info.bmiHeader.biWidth=width;info.bmiHeader.biHeight=-height;info.bmiHeader.biPlanes=1;info.bmiHeader.biBitCount=32;info.bmiHeader.biCompression=BI_RGB;
 void *pixels=NULL;HBITMAP bitmap=CreateDIBSection(source,&info,DIB_RGB_COLORS,&pixels,NULL,0);HGDIOBJ previous=SelectObject(memory,bitmap);
 if(!BitBlt(memory,0,0,width,height,source,0,0,SRCCOPY)){fprintf(stderr,"BitBlt failed\n");return 1;}
 BITMAPFILEHEADER header={0};header.bfType=0x4d42;header.bfOffBits=sizeof header+sizeof info.bmiHeader;header.bfSize=header.bfOffBits+width*height*4;
 FILE *file=_wfopen(argv[3],L"wb");if(!file){fprintf(stderr,"Output open failed\n");return 1;}
 fwrite(&header,sizeof header,1,file);fwrite(&info.bmiHeader,sizeof info.bmiHeader,1,file);fwrite(pixels,width*height*4,1,file);fclose(file);
 SelectObject(memory,previous);DeleteObject(bitmap);DeleteDC(memory);ReleaseDC(wanted_window,source);
 PostMessageW(wanted_window,WM_CLOSE,0,0);WaitForSingleObject(process.hProcess,5000);CloseHandle(process.hThread);CloseHandle(process.hProcess);return 0;
}
