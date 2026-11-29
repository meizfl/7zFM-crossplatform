#!/usr/bin/env python3
"""Actual right-click must show original file menu and execute Properties."""
import argparse,os,subprocess,tempfile,configparser
from urllib.parse import unquote
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--bin-dir',type=Path,required=True);a=p.parse_args()
with tempfile.TemporaryDirectory(prefix='7zip-context-input-') as tmp:
    root=Path(tmp);(root/'file.txt').write_text('context menu fixture');script=root/'events'
    script.write_text('RIGHTCLICK 80 125\nWAIT 100\n')
    # Keep input script/profile outside the listed directory so the clicked file
    # is known, regardless of sorting or hidden-file preferences.
    data=root/'data';data.mkdir();(data/'file.txt').write_text('context menu fixture')
    env={k:v for k,v in os.environ.items() if not k.startswith(('Z7_TEST_','WINBOX_'))}
    env.update(SDL_VIDEO_DRIVER='dummy',SDL_PREFERRED_LOCALES='en_US',Z7_PROFILE=str(root/'profile'),Z7_TEST_SDL_SCRIPT=str(script),WINBOX_TEST_MENU_SELECT='Properties',WINBOX_TEST_MENU_METHOD='mouse',Z7_TEST_DIALOG_MS='70',Z7_TEST_DIALOG_MATCH='Properties')
    result=subprocess.run([str(a.bin_dir.resolve()/'7zFM'),str(data),'--smoke-ms','800'],env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=10);log=result.stdout.decode(errors='replace');assert result.returncode==0,log
    assert 'WinBox smoke popup requested:' in log,'Right-click did not open a menu\n'+log
    assert 'property sheet: Properties:' in log,'Context menu did not execute original Properties\n'+log
    print('PASS: actual SDL right-click opens original context menu and Properties')
    data=root/'multiple';data.mkdir();expected={f'file-{i}.txt':f'context {i}'.encode() for i in range(4)}
    for filename,payload in expected.items():(data/filename).write_bytes(payload)
    trash=root/'trash-data';trash.mkdir()
    script.write_text('CLICK 80 125\nMOD CTRL\nCLICK 80 159\nMOD NONE\nRIGHTCLICK 80 125\nWAIT 150\n')
    env.update(Z7_PROFILE=str(root/'multiple-profile'),WINBOX_TEST_MENU_SELECT='Delete',Z7_TEST_MESSAGE_RESPONSE='6',XDG_DATA_HOME=str(trash))
    env.pop('Z7_TEST_DIALOG_MATCH')
    result=subprocess.run([str(a.bin_dir.resolve()/'7zFM'),str(data),'--smoke-ms','1000'],env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=10);log=result.stdout.decode(errors='replace');assert result.returncode==0,log
    assert {p.name:p.read_bytes() for p in data.iterdir()}=={name:payload for name,payload in expected.items() if name in ('file-1.txt','file-3.txt')},'Right-click destroyed the multiple selection\n'+log
    recovered={}
    for info in (trash/'Trash/info').glob('*.trashinfo'):
        metadata=configparser.ConfigParser(interpolation=None);metadata.read(info)
        original=Path(unquote(metadata['Trash Info']['Path']))
        recovered[str(original)]=(trash/'Trash/files'/info.name.removesuffix('.trashinfo')).read_bytes()
    assert recovered=={str(data/name):payload for name,payload in expected.items() if name in ('file-0.txt','file-2.txt')},'Context Delete did not preserve exact bytes and restore paths in Trash\n'+log
    print('PASS: right-click preserves Ctrl selection and original Delete trashes exact files')
