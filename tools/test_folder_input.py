#!/usr/bin/env python3
"""Original ListView mouse/keyboard activation must open the selected folder."""
import argparse,os,subprocess,tempfile
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--bin-dir',type=Path,required=True);a=p.parse_args()
with tempfile.TemporaryDirectory(prefix='7zip-folder-input-') as tmp:
    root=Path(tmp);start=root/'start';child=start/'каталог 日本語';child.mkdir(parents=True)
    script=root/'events'
    for action in ['DBLCLICK 80 125','CLICK 80 125\nKEY Return']:
        script.write_text(action+'\nWAIT 100\n')
        env={k:v for k,v in os.environ.items() if not k.startswith(('Z7_TEST_','WINBOX_'))}
        env.update(SDL_VIDEO_DRIVER='dummy',SDL_PREFERRED_LOCALES='en_US',Z7_PROFILE=str(root/('mouse-profile' if action.startswith('DBL') else 'keyboard-profile')),Z7_TEST_SDL_SCRIPT=str(script),WINBOX_TEST_WINDOW_TREE='1')
        result=subprocess.run([str(a.bin_dir.resolve()/'7zFM'),str(start),'--smoke-ms','650'],env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=10);log=result.stdout.decode(errors='replace');assert result.returncode==0,log
        assert any('7-Zip::FM ' in line and line.endswith('title='+str(child)+'/') for line in log.splitlines()),'Folder activation failed: '+action+'\n'+log
        print('PASS: actual SDL folder activation via '+action.replace('\n',' then '))
