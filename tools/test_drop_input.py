#!/usr/bin/env python3
"""SDL drop batches reach original 7-Zip target, dialogs, codec worker and bytes."""
import argparse,os,subprocess,tempfile,zipfile
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--bin-dir',type=Path,required=True);p.add_argument('--video-driver',default='dummy');a=p.parse_args();bindir=a.bin_dir.resolve()
if a.video_driver!='dummy' and os.environ.get('Z7_PRIVATE_DISPLAY')!='1':raise SystemExit('Real backend requires a private compositor')
with tempfile.TemporaryDirectory(prefix='7zip-drop-input-') as tmp:
 root=Path(tmp);source=root/'source';source.mkdir();files=[source/'дані 日本語.txt',source/'second.txt'];payload={f.name:('DROP '+f.name).encode() for f in files}
 for f in files:f.write_bytes(payload[f.name])
 def run(start,case,accept=True,y=220):
  events=root/(case+'.events');events.write_text(f'DROPBEGIN 40 {y}\n'+''.join('DROPFILE '+str(f)+'\n' for f in files)+f'DROPCOMPLETE 40 {y}\nWAIT 100\n')
  env={k:v for k,v in os.environ.items() if not k.startswith(('Z7_TEST_','WINBOX_'))}
  if a.video_driver=='dummy':env.pop('DISPLAY',None);env.pop('WAYLAND_DISPLAY',None)
  env.update(SDL_VIDEO_DRIVER=a.video_driver,SDL_PREFERRED_LOCALES='en_US',Z7_PROFILE=str(root/(case+'-profile')),Z7_TEST_SDL_SCRIPT=str(events),Z7_TEST_DIALOG_MS='80',Z7_TEST_MESSAGE_RESPONSE='1')
  if accept:env['Z7_TEST_DIALOG_OK']='1'
  if case=='update':env['Z7_TEST_MESSAGE_RESPONSE']='6'
  r=subprocess.run([str(bindir/'7zFM'),str(start),'--smoke-ms','2200'],env=env,capture_output=True,timeout=15);log=(r.stdout+r.stderr).decode(errors='replace');assert r.returncode==0,(case,r.returncode,log)
  assert '7-Zip native file drop: result=00000000' in log,log
  return log,env
 dest=root/'dest';dest.mkdir();log,env=run(dest,'create');archives=list(dest.glob('*.7z'));assert len(archives)==1,(list(dest.iterdir()),log)
 out=root/'restored';env.pop('Z7_TEST_SDL_SCRIPT');subprocess.run([str(bindir/'7zG'),'x',str(archives[0]),'-o'+str(out),'-y'],env=env,check=True,timeout=15,stdout=subprocess.PIPE,stderr=subprocess.PIPE)
 for name,data in payload.items():assert (out/name).read_bytes()==data
 print('PASS: SDL multi-file Unicode drop -> original Add dialog -> separate 7zG -> exact archive bytes')
 cancel=root/'cancel';cancel.mkdir();log,_=run(cancel,'cancel',False);assert not list(cancel.iterdir()),log
 for f in files:assert f.read_bytes()==payload[f.name]
 print('PASS: cancelled drop creates no archive and preserves every source')
 folder_root=root/'folder-target';folder_root.mkdir();folder=folder_root/'папка 日本語';folder.mkdir()
 log,_=run(folder_root,'subfolder',y=125);assert len(list(folder.glob('*.7z')))==1,log
 assert not list(folder_root.glob('*.7z')),log
 print('PASS: dropping on a folder row uses the actual target folder, not the panel root')
 archive=root/'existing.zip'
 with zipfile.ZipFile(archive,'w') as z:z.writestr('kept.txt',b'KEEP');z.writestr(files[0].name,b'OLD')
 log,_=run(archive,'update')
 with zipfile.ZipFile(archive) as z:
  assert z.read('kept.txt')==b'KEEP',log
  for name,data in payload.items():assert z.read(name)==data,log
 print('PASS: drop into open ZIP updates existing entry, adds new entry and preserves unrelated data')
