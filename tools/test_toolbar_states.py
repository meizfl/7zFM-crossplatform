#!/usr/bin/env python3
"""Native toolbar hover/press/leave feedback and drag-out cancellation."""
import argparse,os,subprocess,tempfile
from pathlib import Path
from png_check import png_rows
p=argparse.ArgumentParser();p.add_argument('--bin-dir',type=Path,required=True);a=p.parse_args()
with tempfile.TemporaryDirectory(prefix='7zip-toolbar-states-') as tmp:
    root=Path(tmp);data=root/'data';data.mkdir();(data/'file.txt').write_text('toolbar fixture')
    paths={name:root/(name+'.png') for name in ['normal','hover','pressed','left']}
    script=root/'events';script.write_text('MOVE 600 300\nSNAPSHOT '+str(paths['normal'])+'\nMOVE 20 40\nSNAPSHOT '+str(paths['hover'])+'\nDOWN 20 40\nSNAPSHOT '+str(paths['pressed'])+'\nMOVE 600 300\nUP 600 300\nSNAPSHOT '+str(paths['left'])+'\n')
    env={k:v for k,v in os.environ.items() if not k.startswith(('Z7_TEST_','WINBOX_'))}
    env.update(SDL_VIDEO_DRIVER='dummy',SDL_PREFERRED_LOCALES='en_US',Z7_PROFILE=str(root/'profile'),Z7_TEST_SDL_SCRIPT=str(script),Z7_TEST_DIALOG_MS='70')
    result=subprocess.run([str(a.bin_dir.resolve()/'7zFM'),str(data),'--smoke-ms','1300'],env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=10);log=result.stdout.decode(errors='replace');assert result.returncode==0,log
    def pixel(name,x,y):
        w,h,c,rows=png_rows(paths[name]);return tuple(rows[y][x*c:x*c+3])
    assert pixel('normal',1,22)==(226,226,226)
    assert pixel('hover',1,22)==(255,255,255),'Toolbar hover has no raised frame'
    assert pixel('pressed',1,22)==(180,180,180),'Toolbar press has no inset frame'
    assert pixel('left',1,22)==pixel('normal',1,22),'Toolbar hover/press frame sticks after leaving'
    assert 'native child started' not in log,'Releasing outside a pressed toolbar button executed its command\n'+log
    print('PASS: toolbar hover/press/leave frames and drag-out cancellation through SDL input')
