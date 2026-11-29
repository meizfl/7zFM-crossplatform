#!/usr/bin/env python3
"""Property-sheet tabs must not accumulate extra window height."""
import argparse,os,re,subprocess,tempfile
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--bin-dir',type=Path,required=True);a=p.parse_args()
with tempfile.TemporaryDirectory(prefix='7zip-sheet-geometry-') as tmp:
    root=Path(tmp);script=root/'input'
    script.write_text('WINDOW Options\nDUMP initial\nCLICK 175 15\nDUMP editor\nCLICK 240 15\nDUMP settings\nCLICK 175 15\nDUMP editor-again\n')
    env={k:v for k,v in os.environ.items() if not k.startswith(('Z7_TEST_','WINBOX_'))}
    env.update(SDL_VIDEO_DRIVER='dummy',SDL_PREFERRED_LOCALES='en_US',Z7_PROFILE=str(root/'profile'),Z7_TEST_COMMAND='900',Z7_TEST_DIALOG_MS='1300',Z7_TEST_SDL_SCRIPT=str(script))
    result=subprocess.run([str(a.bin_dir.resolve()/'7zFM'),str(root),'--smoke-ms','1800'],env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=10);log=result.stdout.decode(errors='replace');assert result.returncode==0,log
    geometry=re.findall(r'INPUT-GEOMETRY (-?\d+) (-?\d+) (\d+) (\d+)',log)
    assert len(geometry)==4,log
    assert len(set(geometry))==1,'Tab switching moved/resized the options window\n'+log
    print('PASS: actual SDL tab clicks preserve property-sheet position and size')
