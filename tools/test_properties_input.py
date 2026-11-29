#!/usr/bin/env python3
"""Actual properties mouse routes, General edits and persisted view selection."""
import argparse, os, re, subprocess, tempfile
from pathlib import Path
from png_check import png_rows
p=argparse.ArgumentParser();p.add_argument('--bin-dir',type=Path,required=True);a=p.parse_args()
with tempfile.TemporaryDirectory(prefix='7zip-properties-') as tmp:
    root=Path(tmp);data=root/'data';data.mkdir();filename='параметри 日本語.txt';payload=b'property content'*100;file=data/filename;file.write_bytes(payload);file.chmod(0o644)
    script=root/'events';shot=root/'general.png'
    base={k:v for k,v in os.environ.items() if not k.startswith(('Z7_TEST_','WINBOX_'))}
    base.pop('DISPLAY',None);base.pop('WAYLAND_DISPLAY',None)
    base.update(SDL_VIDEO_DRIVER='dummy',SDL_PREFERRED_LOCALES='en_US',Z7_PROFILE=str(root/'profile'),Z7_TEST_SDL_SCRIPT=str(script))
    def run(events,options=False):
        script.write_text(events);env=base.copy()
        if options:env.update(Z7_TEST_COMMAND='900',Z7_TEST_OPTIONS_PAGE='4')
        r=subprocess.run([str(a.bin_dir.resolve()/'7zFM'),str(data),'--smoke-ms','1700'],env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=10)
        log=r.stdout.decode(errors='replace');assert r.returncode==0,log;return log
    open_general='CLICK 80 125\nCLICK 260 44\nWINDOW Properties: '+filename+'\n'
    log=run(open_general+'DUMP general\nSNAPSHOT '+str(shot)+'\nCLICK 248 412\n')
    assert 'INPUT-GEOMETRY 100 100 376 432' in log,log
    for value in (filename,'General',str(len(payload))+' bytes','Read-only','Apply'):
        assert 'title='+value+'\n' in log,'Missing property '+value+'\n'+log
    assert 'STATIC rect=18,16,32x32 title=' in log,'File icon not loaded\n'+log
    width,height,channels,rows=png_rows(shot)
    icon_ink=sum(max(rows[y][x*channels:x*channels+3])-min(rows[y][x*channels:x*channels+3])>12 or max(rows[y][x*channels:x*channels+3])<120 for y in range(44,76) for x in range(26,58))
    assert icon_ink>30,'File icon was not painted'
    for y in (86,148,219,304):
        assert min(rows[y][30*channels:30*channels+3])<=180,'Missing etched separator'
    print('PASS: compact General page, real values, file icon and separators')
    # No selection: original filesystem Properties command does nothing.
    log=run('CLICK 260 44\nWAIT 100\nDUMP unselected\n')
    assert 'property sheet: Properties:' not in log and 'original dialog: Properties' not in log,log
    print('PASS: no property dialog without selected objects')
    log=run(open_general+'CLICK 180 64\nKEY CTRL+A\nTEXT cancelled.txt\nCLICK 248 412\n')
    assert file.read_bytes()==payload and not (data/'cancelled.txt').exists(),log
    newname='змінено 日本語.txt'
    log=run(open_general+'CLICK 180 64\nKEY CTRL+A\nTEXT '+newname+'\nCLICK 130 325\nCLICK 326 412\nDUMP applied\nCLICK 168 412\n')
    renamed=data/newname
    assert renamed.exists() and renamed.read_bytes()==payload and not file.exists(),log
    assert renamed.stat().st_mode&0o222==0,'Read-only was not applied\n'+log
    renamed.chmod(0o644);renamed.rename(file)
    print('PASS: Cancel preserves file; Apply renames Unicode file and applies read-only')
    # Settings page radio buttons use ordinary SDL clicks; restart is essential.
    run('WINDOW Options\nCLICK 28 377\nCLICK 199 539\n',options=True)
    log=run('CLICK 80 125\nCLICK 260 44\nWINDOW Properties\nDUMP detailed\nKEY Escape\n')
    assert any('INPUT-CELL ' in line and ' 1 text='+filename in line for line in log.splitlines()),'Detailed view setting did not persist\n'+log
    print('PASS: Settings selects detailed 7-Zip list and persists across restart')
    run('WINDOW Options\nCLICK 28 354\nCLICK 199 539\n',options=True)
    log=run(open_general+'DUMP restored\nCLICK 248 412\n')
    assert 'property sheet: Properties:' in log,'Windows General setting did not persist\n'+log
    print('PASS: Settings restores Windows General view across restart')
