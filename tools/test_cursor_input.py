#!/usr/bin/env python3
"""Resize/splitter cursor must reset on moving into list/edit controls."""
import argparse,os,re,subprocess,tempfile
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--bin-dir',type=Path,required=True);a=p.parse_args()
with tempfile.TemporaryDirectory(prefix='7zip-cursor-input-') as tmp:
    root=Path(tmp);script=root/'events'
    script.write_text('MOVE 400 200\nDUMP splitter\nMOVE 50 200\nDUMP list\nMOVE 220 85\nDUMP edit\nMOVE 50 200\nDUMP list-again\n')
    env={k:v for k,v in os.environ.items() if not k.startswith(('Z7_TEST_','WINBOX_'))}
    env.update(SDL_VIDEO_DRIVER='dummy',SDL_PREFERRED_LOCALES='en_US',Z7_PROFILE=str(root/'profile'),Z7_TEST_SDL_SCRIPT=str(script),Z7_TEST_COMMAND='732')
    result=subprocess.run([str(a.bin_dir.resolve()/'7zFM'),str(root),'--smoke-ms','900'],env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=10);log=result.stdout.decode(errors='replace');assert result.returncode==0,log
    cursors=[int(value) for value in re.findall(r'INPUT-CURSOR (\d+)',log)]
    assert cursors==[32644,32512,32513,32512],'Resize cursor did not reset to list arrow/edit I-beam\n'+log
    print('PASS: SDL pointer motion restores arrow and text cursors after splitter hover')
