#!/usr/bin/env python3
"""Original extraction confirmations through SDL mouse input, isolated bytes."""
import argparse,gzip,io,os,shutil,subprocess,tarfile,tempfile,zipfile
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--bin-dir',type=Path,required=True);p.add_argument('--video-driver',default='dummy');a=p.parse_args();worker=a.bin_dir.resolve()/'7zG'
if a.video_driver!='dummy' and os.environ.get('Z7_PRIVATE_DISPLAY')!='1':raise SystemExit('Real backend requires a private compositor')
with tempfile.TemporaryDirectory(prefix='7zip-overwrite-input-') as tmp:
 root=Path(tmp);names=['a 日本語.txt','b дані.txt'];archive=root/'input.zip'
 with zipfile.ZipFile(archive,'w') as f:
  for name in names:f.writestr(name,('NEW '+name).encode())
 for mode,x,y,repeat in [('yes',190,285,2),('no',190,325,2),('yes-all',300,285,1),('no-all',300,325,1),('rename',440,285,1),('cancel',470,325,1)]:
  out=root/mode;out.mkdir()
  for name in names:(out/name).write_bytes(('OLD '+name).encode())
  script=root/(mode+'.events');script.write_text('WINDOW Confirm File Replace\nDUMP overwrite-target\n'+('CLICK %d %d\nWAIT 60\n'%(x,y))*repeat)
  env={k:v for k,v in os.environ.items() if not k.startswith(('Z7_TEST_','WINBOX_'))}
  if a.video_driver=='dummy':env.pop('DISPLAY',None);env.pop('WAYLAND_DISPLAY',None)
  env.update(SDL_VIDEO_DRIVER=a.video_driver,SDL_PREFERRED_LOCALES='en_US',Z7_PROFILE=str(root/(mode+'-profile')),Z7_TEST_SDL_SCRIPT=str(script),Z7_TEST_MESSAGE_RESPONSE='1')
  try:r=subprocess.run([str(worker),'x',str(archive),'-o'+str(out)],env=env,capture_output=True,timeout=20)
  except subprocess.TimeoutExpired as failure:raise RuntimeError(mode+'\n'+(failure.stderr or b'').decode(errors='replace')) from failure
  log=(r.stdout+r.stderr).decode(errors='replace')
  assert r.returncode in ((255,) if mode=='cancel' else (0,)),(mode,r.returncode,log)
  assert 'Confirm File Replace' in log,log
  for name in names:
   assert (out/name).read_bytes()==(('NEW ' if mode in ('yes','yes-all') else 'OLD ')+name).encode(),mode
  if mode=='rename':
   assert len(list(out.iterdir()))==4,list(out.iterdir())
   assert {f.read_bytes() for f in out.iterdir()}=={(prefix+name).encode() for prefix in ['OLD ','NEW '] for name in names}
  print('PASS: overwrite '+mode+' via SDL mouse, Unicode bytes and preserved originals')

 with tarfile.open(root/'fixture.tar','w') as tar:
  for name in names:
   data=('NEW '+name).encode();info=tarfile.TarInfo(name);info.size=len(data);tar.addfile(info,io.BytesIO(data))
 (root/'fixture.tar.gz').write_bytes(gzip.compress((root/'fixture.tar').read_bytes()))
 zstd=shutil.which('zstd');assert zstd,'zstd is required for the independent tar.zst fixture'
 subprocess.run([zstd,'-q','-f',str(root/'fixture.tar'),'-o',str(root/'fixture.tar.zst')],check=True)
 for suffix in ['gz','zst']:
  layer=root/('layer-'+suffix);out=root/('tar-'+suffix);out.mkdir()
  settings=dict(env,Z7_PROFILE=str(root/('tar-profile-'+suffix)));settings.pop('Z7_TEST_SDL_SCRIPT',None)
  r=subprocess.run([str(worker),'x',str(root/('fixture.tar.'+suffix)),'-o'+str(layer),'-y'],env=settings,capture_output=True,timeout=20);assert r.returncode==0,r.stderr
  inner=list(layer.glob('*.tar'));assert len(inner)==1,inner
  for name in names:(out/name).write_bytes(('OLD '+name).encode())
  script=root/('tar-'+suffix+'.events');script.write_text('WINDOW Confirm File Replace\nCLICK 300 285\n')
  settings['Z7_TEST_SDL_SCRIPT']=str(script)
  r=subprocess.run([str(worker),'x',str(inner[0]),'-o'+str(out)],env=settings,capture_output=True,timeout=20);assert r.returncode==0,r.stderr
  assert b'Confirm File Replace' in r.stderr,r.stderr
  for name in names:assert (out/name).read_bytes()==('NEW '+name).encode()
  print('PASS: tar.'+suffix+' two-layer extraction with actual overwrite confirmation and exact Unicode bytes')
