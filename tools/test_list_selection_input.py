#!/usr/bin/env python3
"""Selection modifiers/focus/cancel verified by exact original Copy effects."""
import argparse,os,subprocess,tempfile
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--bin-dir',type=Path,required=True);a=p.parse_args()
cases=[('ctrl','CLICK 80 125\nMOD CTRL\nCLICK 80 159\nMOD NONE\n',{0,2}),('shift-focus','CLICK 80 125\nMOD SHIFT\nCLICK 80 159\nMOD NONE\nKEY Down\n',{3}),('cancel-marquee','CLICK 80 176\nDOWN 400 125\nMOVE 60 145\nKEY Escape\nUP 60 145\n',{3})]
with tempfile.TemporaryDirectory(prefix='7zip-list-selection-') as tmp:
    root=Path(tmp)
    for name,events,selected in cases:
        source=root/name;source.mkdir();dest=root/(name+'-out');dest.mkdir();expected={f'file-{i}.txt':(f'file {i} / Україна'*10).encode() for i in range(4)}
        for filename,data in expected.items():(source/filename).write_bytes(data)
        script=root/(name+'.events');script.write_text(events+'CLICK 140 44\nWAIT 100\n')
        env={k:v for k,v in os.environ.items() if not k.startswith(('Z7_TEST_','WINBOX_'))}
        env.update(SDL_VIDEO_DRIVER='dummy',SDL_PREFERRED_LOCALES='en_US',Z7_PROFILE=str(root/(name+'-profile')),Z7_TEST_SDL_SCRIPT=str(script),Z7_TEST_DIALOG_MS='70',Z7_TEST_DIALOG_MATCH='Copy',Z7_TEST_DIALOG_OK='1',Z7_TEST_DIALOG_TEXT=str(dest)+'/')
        result=subprocess.run([str(a.bin_dir.resolve()/'7zFM'),str(source),'--smoke-ms','1500'],env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=10);log=result.stdout.decode(errors='replace');assert result.returncode==0,log
        actual={path.name:path.read_bytes() for path in dest.iterdir() if path.is_file()}
        wanted={filename:data for i,(filename,data) in enumerate(expected.items()) if i in selected}
        assert actual==wanted,name+' did not select exactly the intended files\n'+log
        assert {path.name:path.read_bytes() for path in source.iterdir()}==expected
        print('PASS: actual SDL selection '+name+' and exact Copy bytes',flush=True)
