#!/usr/bin/env python3
"""Select files by dragging a rectangle, then copy through original operation."""
import argparse,os,subprocess,tempfile
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--bin-dir',type=Path,required=True);a=p.parse_args()
with tempfile.TemporaryDirectory(prefix='7zip-marquee-input-') as tmp:
    root=Path(tmp);source=root/'source';source.mkdir();dest=root/'out';dest.mkdir()
    expected={f'file-{i}.txt':(f'payload {i} / 日本語'*20).encode() for i in range(4)}
    for name,data in expected.items():(source/name).write_bytes(data)
    script=root/'events';script.write_text('DRAG 400 125 60 145\nWAIT 100\nCLICK 140 44\nWAIT 150\n')
    env={k:v for k,v in os.environ.items() if not k.startswith(('Z7_TEST_','WINBOX_'))}
    env.update(SDL_VIDEO_DRIVER='dummy',SDL_PREFERRED_LOCALES='en_US',Z7_PROFILE=str(root/'profile'),Z7_TEST_SDL_SCRIPT=str(script),Z7_TEST_DIALOG_MS='70',Z7_TEST_DIALOG_MATCH='Copy',Z7_TEST_DIALOG_OK='1',Z7_TEST_DIALOG_TEXT=str(dest)+'/')
    result=subprocess.run([str(a.bin_dir.resolve()/'7zFM'),str(source),'--smoke-ms','1100'],env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=10);log=result.stdout.decode(errors='replace');assert result.returncode==0,log
    actual={p.name:p.read_bytes() for p in dest.iterdir() if p.is_file()}
    selected={name:data for name,data in expected.items() if name in ('file-0.txt','file-1.txt')}
    assert actual==selected,'Mouse rectangle did not select exactly the intended two files for Copy\n'+log
    assert {p.name:p.read_bytes() for p in source.iterdir()}==expected,'Copy changed source files'
    print('PASS: actual SDL rectangle selection copies exactly the intended two of four files byte-for-byte')
