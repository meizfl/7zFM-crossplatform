#!/usr/bin/env python3
"""Run only on the isolated Windows CI desktop; original GUI/codec smoke tests."""
import argparse, ctypes, os, subprocess, tempfile, time, zipfile
from ctypes import wintypes
from pathlib import Path

def main():
    if os.name!='nt':raise SystemExit('This check requires a Windows runner')
    p=argparse.ArgumentParser();p.add_argument('--bin-dir',type=Path,required=True);a=p.parse_args();bindir=a.bin_dir.resolve()
    startup=subprocess.STARTUPINFO();startup.dwFlags=subprocess.STARTF_USESHOWWINDOW;startup.wShowWindow=0
    with tempfile.TemporaryDirectory(prefix='7zip-windows-') as tmp:
        root=Path(tmp);file=root/'Unicode 日本語.txt';payload=b'Windows original codec smoke\0'*1000;file.write_bytes(payload);archive=root/'sample.zip';output=root/'output'
        for args in [('a',archive,file,'-tzip','-y'),('x',archive,'-o'+str(output),'-y')]:
            subprocess.run([str(bindir/'7zG.exe'),*map(str,args)],startupinfo=startup,check=True,timeout=45)
        with zipfile.ZipFile(archive) as packed:assert packed.read(file.name)==payload
        assert (output/file.name).read_bytes()==payload
        print('PASS: native Windows 7zG ZIP creation and extraction, independent byte verification')
        user32=ctypes.WinDLL('user32',use_last_error=True);callback_type=ctypes.WINFUNCTYPE(wintypes.BOOL,wintypes.HWND,wintypes.LPARAM)
        user32.GetWindowThreadProcessId.argtypes=[wintypes.HWND,ctypes.POINTER(wintypes.DWORD)];user32.PostMessageW.argtypes=[wintypes.HWND,wintypes.UINT,wintypes.WPARAM,wintypes.LPARAM]
        process=subprocess.Popen([str(bindir/'7zFM.exe'),str(root)],startupinfo=startup)
        try:
            windows=[]
            @callback_type
            def visit(hwnd,param):
                pid=wintypes.DWORD();user32.GetWindowThreadProcessId(hwnd,ctypes.byref(pid))
                if pid.value==process.pid:windows.append(hwnd)
                return True
            for _ in range(100):
                if process.poll() is not None:raise RuntimeError('7zFM exited during startup')
                user32.EnumWindows(visit,0)
                if windows:break
                time.sleep(.1)
            assert windows,'7zFM did not create its native window'
            for hwnd in windows:user32.PostMessageW(hwnd,0x10,0,0)
            assert process.wait(timeout=10)==0
            print('PASS: Windows 7zFM starts and closes normally')
        finally:
            if process.poll() is None:process.kill();process.wait()
if __name__=='__main__':main()
