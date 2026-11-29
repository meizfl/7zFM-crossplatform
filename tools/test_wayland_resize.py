#!/usr/bin/env python3
"""Native Wayland presentation invariant; only in a private test compositor."""
import argparse,os,re,subprocess,tempfile
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--bin-dir',type=Path,required=True);a=p.parse_args()
if os.environ.get('Z7_PRIVATE_DISPLAY')!='1':p.error('private headless compositor required')
with tempfile.TemporaryDirectory(prefix='7zip-wayland-resize-') as tmp:
    root=Path(tmp)
    for options in [False,True]:
        env={k:v for k,v in os.environ.items() if not k.startswith(('Z7_TEST_','WINBOX_'))}
        env.update(SDL_VIDEO_DRIVER='wayland',SDL_PREFERRED_LOCALES='en_US',Z7_PROFILE=str(root/('options-profile' if options else 'main-profile')),WINBOX_TEST_PIXEL_GEOMETRY='1',WINBOX_TRACE_FRAMES='1',Z7_TEST_RESIZE_SEQUENCE='900x650,1000x700,800x600,1100x750')
        if options:env.update(Z7_TEST_COMMAND='900',Z7_TEST_RESIZE_WINDOW='Options',Z7_TEST_DIALOG_MS='1500')
        result=subprocess.run([str(a.bin_dir.resolve()/'7zFM'),str(root),'--smoke-ms','1900'],env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=12);log=result.stdout.decode(errors='replace');assert result.returncode==0,log
        geometry=re.findall(r'buffer=(\d+)x(\d+) frame=(\d+)x(\d+)',log)
        assert geometry and all((w,h)==(fw,fh) for w,h,fw,fh in geometry),'Stale-sized frame committed during native Wayland resize\n'+log
        assert len(set((w,h) for w,h,_,_ in geometry))>=4,'Resize sequence did not exercise native window\n'+log
        print('PASS: native Wayland '+('Options' if options else 'main')+' commits only matching-size frames through grow/shrink/grow',flush=True)
