#!/usr/bin/env python3
"""SDL mouse menu route; controlled chooser callback, no desktop dialog."""
import argparse, os, subprocess, tempfile, zipfile
from pathlib import Path
parser=argparse.ArgumentParser()
parser.add_argument('--bin-dir',type=Path,required=True)
args=parser.parse_args()
with tempfile.TemporaryDirectory(prefix='7zip-open-input-') as tmp:
    root=Path(tmp); start=root/'start';start.mkdir()
    archive=root/'архів 日本語.zip'
    with zipfile.ZipFile(archive,'w') as out: out.writestr('inside.txt','chosen archive')
    script=root/'input.txt';script.write_text('CLICK 15 10\nWAIT 150\nDUMP after-open\n')
    env={k:v for k,v in os.environ.items() if not k.startswith(('Z7_TEST_','WINBOX_'))}
    env.update(SDL_VIDEO_DRIVER='dummy',SDL_PREFERRED_LOCALES='en_US',Z7_TEST_SDL_SCRIPT=str(script),WINBOX_TEST_WINDOW_TREE='1',WINBOX_TEST_MENU_SELECT='Open',WINBOX_TEST_MENU_METHOD='mouse')
    for choice, expected in [(str(archive),str(archive)+'/'),('!cancel',str(start)+'/'),('!empty-result',str(start)+'/')]:
        env.update(WINBOX_TEST_DIALOG_FILES=choice,Z7_PROFILE=str(root/('cancel-profile' if choice.startswith('!') else 'open-profile')))
        result=subprocess.run([str(args.bin_dir.resolve()/'7zFM'),str(start),'--smoke-ms','900'],env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=10)
        log=result.stdout.decode(errors='replace')
        assert result.returncode==0,log
        assert 'WinBox smoke popup requested:' in log,'SDL menu click did not open popup\n'+log
        assert any('7-Zip::FM ' in line and line.endswith('title='+expected) for line in log.splitlines()),'Mouse File/Open result incorrect\n'+log
        print('PASS: SDL mouse File/Open '+('cancel retains directory' if choice.startswith('!') else 'opens chosen Unicode archive'))
