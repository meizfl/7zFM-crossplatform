#!/usr/bin/env python3
"""Real Zenity interaction. Run ONLY inside a private headless compositor.

Build picker_x11_input.c with pkg-config x11 xtst. Set Z7_PRIVATE_DISPLAY=1
inside gamescope --backend headless after removing inherited display variables.
This test intentionally is not in default CTest: it needs private GPU/X11 access.
"""
import argparse,os,subprocess,tempfile,zipfile
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__)
p.add_argument('--bin-dir',type=Path,required=True)
p.add_argument('--input-helper',type=Path,required=True)
a=p.parse_args()
if os.environ.get('Z7_PRIVATE_DISPLAY')!='1':
    p.error('A private test compositor is required; never run against the desktop')
with tempfile.TemporaryDirectory(prefix='7zip-real-picker-') as tmp:
    root=Path(tmp);start=root/'start';start.mkdir();archive=root/'chosen.zip'
    with zipfile.ZipFile(archive,'w') as z:z.writestr('inside.txt','real chooser')
    script=root/'events';script.write_text('CLICK 15 10\nWAIT 500\n')
    base={k:v for k,v in os.environ.items() if not k.startswith(('Z7_TEST_','WINBOX_'))}
    base.update(Z7_TRACE='1',SDL_VIDEO_DRIVER='x11',SDL_FILE_DIALOG_DRIVER='zenity',SDL_PREFERRED_LOCALES='en_US',Z7_TEST_SDL_SCRIPT=str(script),WINBOX_TEST_MENU_SELECT='Open',WINBOX_TEST_MENU_METHOD='mouse',WINBOX_TEST_WINDOW_TREE='1')
    for choice,expected in [(str(archive),str(archive)+'/'),('!cancel',str(start)+'/')]:
        env=dict(base,Z7_PROFILE=str(root/('cancel-profile' if choice=='!cancel' else 'open-profile')))
        helper=subprocess.Popen([str(a.input_helper.resolve()),choice],env=env)
        try:
            result=subprocess.run([str(a.bin_dir.resolve()/'7zFM'),str(start),'--smoke-ms','4000'],env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=15)
            log=result.stdout.decode(errors='replace')
            assert helper.wait(timeout=2)==0,log
            assert result.returncode==0,log
            assert any('7-Zip::FM ' in line and line.endswith('title='+expected) for line in log.splitlines()),log
            print('PASS: real SDL/Zenity chooser '+('cancel retains directory' if choice=='!cancel' else 'opens selected archive'),flush=True)
        except subprocess.TimeoutExpired as error:
            if error.stdout:print(error.stdout.decode(errors='replace'),flush=True)
            raise
        finally:
            if helper.poll() is None:helper.kill();helper.wait()
