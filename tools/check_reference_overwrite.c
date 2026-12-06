#ifndef UNICODE
#define UNICODE
#endif
#define _UNICODE
#include <windows.h>
#include <stdio.h>
#include <wchar.h>
static DWORD pid;static HWND confirmation;
static BOOL CALLBACK find(HWND w,LPARAM unused){(void)unused;DWORD owner;GetWindowThreadProcessId(w,&owner);if(owner==pid && IsWindowVisible(w) && GetDlgItem(w,IDYES) && GetDlgItem(w,440) && GetDlgItem(w,441))confirmation=w;return TRUE;}
int wmain(int argc,wchar_t **argv){
 if(argc!=4)return 2;wchar_t command[8192];swprintf(command,8192,L"\"%ls\" x \"%ls\" \"-o%ls\"",argv[1],argv[2],argv[3]);STARTUPINFOW start={sizeof start};PROCESS_INFORMATION process;
 if(!CreateProcessW(NULL,command,NULL,NULL,FALSE,0,NULL,NULL,&start,&process))return 3;pid=process.dwProcessId;
 for(int i=0;i<200 && !confirmation && WaitForSingleObject(process.hProcess,0)==WAIT_TIMEOUT;i++){EnumWindows(find,0);Sleep(50);}
 if(!confirmation){TerminateProcess(process.hProcess,1);return 4;}
 int ids[]={IDYES,IDNO,440,441,3505,IDCANCEL};for(unsigned i=0;i<sizeof ids/sizeof *ids;i++)if(!GetDlgItem(confirmation,ids[i])){TerminateProcess(process.hProcess,1);return 5;}
 puts("REFERENCE: original overwrite dialog exposes Yes/No/All/Rename/Cancel");SendMessageW(GetDlgItem(confirmation,IDYES),BM_CLICK,0,0);
 if(WaitForSingleObject(process.hProcess,15000)!=WAIT_OBJECT_0){TerminateProcess(process.hProcess,1);return 6;}
 DWORD code;GetExitCodeProcess(process.hProcess,&code);CloseHandle(process.hThread);CloseHandle(process.hProcess);printf("REFERENCE: Yes completed with exit %lu\n",(unsigned long)code);return code?1:0;
}
