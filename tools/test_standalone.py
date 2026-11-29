#!/usr/bin/env python3
"""Run a copied, isolated static ELF; exercise its embedded 7zG without sidecars."""
import argparse,os,shutil,subprocess,tempfile
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--binary',type=Path,required=True);a=p.parse_args()
def static(path):
 for args,needle in [(('-l',),'INTERP'),(('-d',),'(NEEDED)')]:
  r=subprocess.run(['readelf',*args,str(path)],capture_output=True,text=True,check=True);assert needle not in r.stdout,'Dynamic ELF dependency in '+str(path)+'\n'+r.stdout
static(a.binary)
with tempfile.TemporaryDirectory(prefix='7zip-single-') as tmp:
 root=Path(tmp);dist=root/'distribution';dist.mkdir();binary=dist/'7zFM';shutil.copy2(a.binary,binary);binary.chmod(0o755)
 source=root/'source';source.mkdir();name='дані 日本語.txt';payload=b'standalone worker integrity\0'*1000;(source/name).write_bytes(payload);script=root/'events';profile=root/'profile'
 env={k:v for k,v in os.environ.items() if not k.startswith(('Z7_TEST_','WINBOX_'))};env.pop('DISPLAY',None);env.pop('WAYLAND_DISPLAY',None);env.pop('LD_LIBRARY_PATH',None)
 env.update(SDL_VIDEO_DRIVER='dummy',SDL_PREFERRED_LOCALES='en_US',Z7_PROFILE=str(profile),Z7_TEST_SDL_SCRIPT=str(script),Z7_TEST_DIALOG_MS='80',Z7_TEST_DIALOG_OK='1',Z7_TEST_MESSAGE_RESPONSE='1')
 def run(directory,x):
  script.write_text('CLICK 80 125\nCLICK '+str(x)+' 44\nWAIT 200\n')
  r=subprocess.run([str(binary),str(directory),'--smoke-ms','1800'],env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=15);log=r.stdout.decode(errors='replace');assert r.returncode==0 and 'native child started' in log,log
 run(source,20);archives=list(source.glob('*.7z'));assert len(archives)==1
 extracted=root/'extract';extracted.mkdir();shutil.copy2(archives[0],extracted/archives[0].name);run(extracted,60)
 files=list(extracted.rglob(name));assert len(files)==1 and files[0].read_bytes()==payload
 workers=list((profile/'bundles').glob('*/7zG'));assert len(workers)==1;static(workers[0])
 assert [x.name for x in dist.iterdir()]==['7zFM'],'Standalone binary created adjacent files'
 print('PASS: one copied static ELF, no shared-library dependencies or adjacent files, embedded separate static 7zG creates/extracts exact Unicode bytes')
