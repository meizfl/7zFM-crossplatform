#!/usr/bin/env python3
"""Actual address-arrow popup, indented original rows and parent navigation."""
import argparse,os,re,subprocess,tempfile
from pathlib import Path
from png_check import png_rows
p=argparse.ArgumentParser();p.add_argument('--bin-dir',type=Path,required=True);p.add_argument('--video-driver',default='dummy');a=p.parse_args()
if a.video_driver!='dummy' and os.environ.get('Z7_PRIVATE_DISPLAY')!='1':raise SystemExit('Real backend requires an isolated private compositor')
with tempfile.TemporaryDirectory(prefix='7zip-dropdown-') as tmp:
 root=Path(tmp);parent=root/'Батько 日本語';start=parent/'Дитина';start.mkdir(parents=True);script=root/'events';shot=root/'dropdown.png'
 env={k:v for k,v in os.environ.items() if not k.startswith(('Z7_TEST_','WINBOX_'))};
 if a.video_driver=='dummy':env.pop('DISPLAY',None);env.pop('WAYLAND_DISPLAY',None)
 env.update(SDL_VIDEO_DRIVER=a.video_driver,SDL_PREFERRED_LOCALES='en_US',Z7_PROFILE=str(root/'profile'),Z7_TEST_SDL_SCRIPT=str(script))
 def run(events):
  script.write_text(events);r=subprocess.run([str(a.bin_dir.resolve()/'7zFM'),str(start),'--smoke-ms','1900'],env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=10);log=r.stdout.decode(errors='replace');assert r.returncode==0,log;return log
 open='CLICK 785 85\nWINDOW 7-Zip address dropdown\n'
 log=run(open+'DUMP dropdown\nSNAPSHOT '+str(shot)+'\nKEY Escape\nWINDOW '+str(start)+'/\nDUMP cancelled\n')
 parent_index=len(parent.parts)-1
 assert f'COMBO-ROW {parent_index} indent={parent_index} image=1 text='+parent.name in log,log
 assert 'ComboLBox rect=' in log and '763x' in log,log
 w,h,c,rows=png_rows(shot);assert w==763 and h>80
 assert list(rows[10][(w-20)*c:(w-20)*c+3])==[255,255,255],'Dropdown body must be white'
 assert 'INPUT-SNAPSHOT cancelled\n' in log,log
 print('PASS: actual arrow opens full-width indented original path panel; Escape retains path')
 log=run(open+'WINDOW '+str(start)+'/\nCLICK 785 85\nDUMP closed-again\nCLICK 785 85\nWINDOW 7-Zip address dropdown\nDUMP reopened\nKEY Escape\n')
 closed=log.split('INPUT-SNAPSHOT closed-again\n',1)[1].split('INPUT-SNAPSHOT reopened\n',1)[0]
 assert 'ComboLBox rect=' not in closed,'Second arrow click reopened dropdown\n'+log
 assert 'INPUT-SNAPSHOT reopened\n' in log,'Third arrow click did not reopen dropdown\n'+log
 print('PASS: second arrow click closes; third arrow click opens again')
 for method,action in [('mouse',f'CLICK 80 {parent_index*16+9}\n'),('keyboard','KEY Home\n'+'KEY Down\n'*parent_index+'KEY Return\n')]:
  log=run(open+action+'WINDOW '+str(parent)+'/\nDUMP parent\n')
  assert 'INPUT-SNAPSHOT parent\n' in log and any('7-Zip::FM ' in x and x.endswith('title='+str(parent)+'/') for x in log.splitlines()),'Original CBN_SELENDOK did not navigate ('+method+')\n'+log
  print('PASS: '+method+' row choice invokes original navigation to Unicode parent')
