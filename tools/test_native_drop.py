#!/usr/bin/env python3
"""Real Xdnd integration, permitted only inside a private headless compositor."""
import argparse,os,subprocess,tempfile
from pathlib import Path
if os.environ.get('Z7_PRIVATE_DISPLAY')!='1':raise SystemExit('Requires a private compositor, never the user display')
p=argparse.ArgumentParser();p.add_argument('--bin-dir',type=Path,required=True);p.add_argument('--input-helper',type=Path,required=True);a=p.parse_args();bindir=a.bin_dir.resolve()
with tempfile.TemporaryDirectory(prefix='7zip-real-drop-') as tmp:
 root=Path(tmp);source=root/'source';dest=root/'dest';source.mkdir();dest.mkdir();name='дані 日本語.txt';payload=b'real Xdnd archive integrity\0'*1000;file=source/name;file.write_bytes(payload)
 env={k:v for k,v in os.environ.items() if not k.startswith(('Z7_TEST_','WINBOX_'))};env.update(SDL_VIDEO_DRIVER='x11',SDL_PREFERRED_LOCALES='en_US',Z7_PROFILE=str(root/'profile'),Z7_TEST_DIALOG_MS='80',Z7_TEST_DIALOG_OK='1',Z7_TEST_MESSAGE_RESPONSE='1')
 log=root/'fm.log'
 with log.open('wb') as stream:
  process=subprocess.Popen([str(bindir/'7zFM'),str(dest),'--smoke-ms','6500'],env=env,stdout=stream,stderr=subprocess.STDOUT)
  try:
   helper=subprocess.run([str(a.input_helper),str(dest)+'/',str(file)],env=env,capture_output=True,timeout=12);assert helper.returncode==0,(helper.returncode,helper.stdout,helper.stderr,log.read_text(errors='replace'))
   assert process.wait(timeout=12)==0,log.read_text(errors='replace')
  finally:
   if process.poll() is None:process.kill();process.wait()
 archives=list(dest.glob('*.7z'));assert len(archives)==1,log.read_text(errors='replace')
 env['Z7_PROFILE']=str(root/'worker-profile');out=root/'out'
 result=subprocess.run([str(bindir/'7zG'),'x',str(archives[0]),'-o'+str(out),'-y'],env=env,capture_output=True,timeout=15);assert result.returncode==0,result.stderr
 assert (out/name).read_bytes()==payload and file.read_bytes()==payload
 print(helper.stdout.decode().strip());print('PASS: private SDL X11 native drop -> original archive operation -> verified Unicode bytes')
