#!/usr/bin/env python3
"""Actual SDL mouse/text/key route for the original address edit and Enter."""
import argparse,os,subprocess,tempfile
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--bin-dir',type=Path,required=True);args=p.parse_args();binary=args.bin_dir.resolve()/'7zFM'
with tempfile.TemporaryDirectory(prefix='7zip-address-input-') as tmp:
 root=Path(tmp);start=root/'start';start.mkdir();target=root/'каталог 日本語';target.mkdir();(target/'arrived.txt').write_text('navigation target')
 script=root/'events.txt';script.write_text('CLICK 220 85\nKEY CTRL+A\nTEXT '+str(target)+'\nKEY Return\nWAIT 150\n')
 env={k:v for k,v in os.environ.items() if not k.startswith(('Z7_TEST_','WINBOX_'))};env.update(SDL_VIDEO_DRIVER='dummy',SDL_PREFERRED_LOCALES='en_US',Z7_PROFILE=str(root/'profile'),Z7_TEST_SDL_SCRIPT=str(script),WINBOX_TEST_WINDOW_TREE='1')
 result=subprocess.run([str(binary),str(start),'--smoke-ms','650'],env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=10);log=result.stdout.decode(errors='replace')
 assert result.returncode==0,log
 expected='title='+str(target)+'/'
 assert any('7-Zip::FM ' in line and line.endswith(expected) for line in log.splitlines()),'Address did not navigate after real SDL click/text/Enter\n'+log
 print('PASS: SDL click focuses Edit, Ctrl+A and Unicode text reach it, Enter navigates via original ComboBoxEx notification')
 script.write_text('CLICK 220 85\nKEY CTRL+A\nTEXT '+str(root/'неіснуючий')+'\nDUMP typed\nKEY Escape\nWAIT 100\nDUMP escaped\n')
 env['Z7_PROFILE']=str(root/'escape-profile')
 result=subprocess.run([str(binary),str(start),'--smoke-ms','800'],env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=10);log=result.stdout.decode(errors='replace');assert result.returncode==0,log
 typed=log.split('INPUT-SNAPSHOT typed\n',1)[-1].split('INPUT-SNAPSHOT escaped',1)[0]
 assert any('focus=1 EDIT ' in line and line.endswith('title='+str(root/'неіснуючий')) for line in typed.splitlines()),'typed text did not reach focused Edit\n'+log
 escaped=log.split('INPUT-SNAPSHOT escaped\n',1)[-1]
 assert any(' EDIT ' in line and line.endswith('title='+str(start)+'/') for line in escaped.splitlines()),'Escape did not restore the original address\n'+log
 assert any('7-Zip::FM ' in line and line.endswith('title='+str(start)+'/') for line in log.splitlines()),'Escape changed the current folder\n'+log
 print('PASS: actual SDL Escape restores original address without navigation')

 script.write_text('CLIPBOARD '+str(target)+'\nCLICK 220 85\nKEY CTRL+A\nKEY CTRL+V\nKEY Return\nWAIT 150\n')
 env['Z7_PROFILE']=str(root/'paste-profile')
 result=subprocess.run([str(binary),str(start),'--smoke-ms','800'],env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=10);log=result.stdout.decode(errors='replace');assert result.returncode==0,log
 assert any('7-Zip::FM ' in line and line.endswith('title='+str(target)+'/') for line in log.splitlines()),'Ctrl+V did not paste and navigate through actual SDL input\n'+log
 print('PASS: actual SDL Ctrl+V pastes Unicode path and Enter navigates')
 script.write_text('CLIPBOARD not-the-path\nCLICK 220 85\nKEY CTRL+A\nTEXT '+str(target)+'\nKEY CTRL+A\nKEY CTRL+C\nKEY CTRL+X\nDUMP cut\nKEY CTRL+V\nKEY Return\nWAIT 150\n')
 env['Z7_PROFILE']=str(root/'copy-cut-profile')
 result=subprocess.run([str(binary),str(start),'--smoke-ms','1100'],env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=10);log=result.stdout.decode(errors='replace');assert result.returncode==0,log
 cut=log.split('INPUT-SNAPSHOT cut\n',1)[-1]
 assert any('focus=1 EDIT ' in line and line.endswith('title=') for line in cut.splitlines()),'Ctrl+X did not remove the selected address\n'+log
 assert any('7-Zip::FM ' in line and line.endswith('title='+str(target)+'/') for line in log.splitlines()),'Copy/cut/paste did not restore the Unicode path\n'+log
 print('PASS: actual SDL Ctrl+C/Ctrl+X/Ctrl+V preserve selected Unicode text')

 script.write_text('CLICK 220 85\nKEY CTRL+A\nTEXT '+str(target)+'\nKEY CTRL+A\nKEY Delete\nDUMP deleted\n')
 env['Z7_PROFILE']=str(root/'delete-profile')
 result=subprocess.run([str(binary),str(start),'--smoke-ms','750'],env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=10);log=result.stdout.decode(errors='replace');assert result.returncode==0,log
 deleted=log.split('INPUT-SNAPSHOT deleted\n',1)[-1]
 assert any('focus=1 EDIT ' in line and line.endswith('title=') for line in deleted.splitlines()),'Delete did not remove the selected Unicode address\n'+log
 print('PASS: actual SDL Delete removes the selected Unicode address')

 script.write_text('CLICK 220 85\nKEY CTRL+A\nTEXT '+str(target)+'\nKEY SHIFT+Home\nKEY Delete\nDUMP shift-deleted\n')
 env['Z7_PROFILE']=str(root/'shift-profile')
 result=subprocess.run([str(binary),str(start),'--smoke-ms','750'],env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=10);log=result.stdout.decode(errors='replace');assert result.returncode==0,log
 deleted=log.split('INPUT-SNAPSHOT shift-deleted\n',1)[-1]
 assert any('focus=1 EDIT ' in line and line.endswith('title=') for line in deleted.splitlines()),'Shift+Home did not select the Unicode address\n'+log
 print('PASS: actual SDL Shift+Home selects the Unicode address')

 script.write_text('CLICK 220 85\nKEY CTRL+A\nTEXT '+str(target)+'\nKEY SHIFT+Left\nKEY SHIFT+Left\nKEY SHIFT+Left\nKEY Delete\nTEXT 日本語\nKEY Return\nWAIT 100\n')
 env['Z7_PROFILE']=str(root/'shift-unicode-profile')
 result=subprocess.run([str(binary),str(start),'--smoke-ms','1100'],env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=10);log=result.stdout.decode(errors='replace');assert result.returncode==0,log
 assert any('7-Zip::FM ' in line and line.endswith('title='+str(target)+'/') for line in log.splitlines()),'Shift+Left did not preserve Unicode character boundaries\n'+log
 print('PASS: actual SDL Shift+Left selects complete Unicode characters for replacement')

 from png_check import png_rows
 script.write_text('CLICK 220 85\nKEY CTRL+A\n')
 env['Z7_PROFILE']=str(root/'selection-paint-profile');shot=root/'selection.png'
 result=subprocess.run([str(binary),str(start),'--smoke-ms','450','--screenshot',str(shot)],env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=10);assert result.returncode==0,result.stdout
 width,height,channels,rows=png_rows(shot)
 assert tuple(rows[79][60*channels:60*channels+3])==(0,120,215),'Focused Edit selection is not painted'
 print('PASS: focused Edit selection is painted using system selection colors')
