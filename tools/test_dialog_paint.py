#!/usr/bin/env python3
"""Original dialog resource styles must produce visible Edit borders."""
import argparse,os,subprocess,tempfile
from pathlib import Path
from png_check import png_rows
p=argparse.ArgumentParser();p.add_argument('--bin-dir',type=Path,required=True);a=p.parse_args()
with tempfile.TemporaryDirectory(prefix='7zip-dialog-paint-') as tmp:
    root=Path(tmp);shot=root/'editor.png'
    env={k:v for k,v in os.environ.items() if not k.startswith(('Z7_TEST_','WINBOX_'))}
    env.update(SDL_VIDEO_DRIVER='dummy',SDL_PREFERRED_LOCALES='uk_UA',Z7_PROFILE=str(root/'profile'),Z7_TEST_COMMAND='900',Z7_TEST_OPTIONS_PAGE='3',Z7_TEST_DIALOG_MS='180',Z7_TEST_DIALOG_SCREENSHOT=str(shot))
    result=subprocess.run([str(a.bin_dir.resolve()/'7zFM'),str(root),'--smoke-ms','550'],env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=10);assert result.returncode==0,result.stdout
    width,height,channels,rows=png_rows(shot)
    def pixel(x,y):return tuple(rows[y][x*channels:x*channels+3])
    for top in [60,112,164]:
        assert pixel(25,top)==(180,180,180),('missing top Edit border',top,pixel(25,top))
        assert pixel(20,top+5)==(180,180,180),('missing left Edit border',top,pixel(20,top+5))
        assert pixel(25,top+5)==(255,255,255),('Edit interior is not window color',top,pixel(25,top+5))
    print('PASS: three original Editor fields have visible borders and white interiors')
    shot=root/'language.png';env.update(Z7_TEST_OPTIONS_PAGE='5',Z7_TEST_DIALOG_SCREENSHOT=str(shot),Z7_PROFILE=str(root/'lang-profile'))
    result=subprocess.run([str(a.bin_dir.resolve()/'7zFM'),str(root),'--smoke-ms','550'],env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=10);assert result.returncode==0,result.stdout
    width,height,channels,rows=png_rows(shot)
    for top in [95,110,125]:
        ink=sum(1 for y in range(top,top+12) for x in range(20,260) if max(rows[y][x*channels:x*channels+3])<100)
        assert ink>10,('multiline STATIC paragraph missing near top of control',top,ink)
    print('PASS: language information renders as multiple top-aligned lines')
    shot=root/'shell-page.png';env.update(Z7_TEST_OPTIONS_PAGE='1',Z7_TEST_DIALOG_SCREENSHOT=str(shot),Z7_PROFILE=str(root/'shell-profile'))
    result=subprocess.run([str(a.bin_dir.resolve()/'7zFM'),str(root),'--smoke-ms','550'],env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=10);assert result.returncode==0,result.stdout
    width,height,channels,rows=png_rows(shot)
    for x,y in [(20,197),(469,250),(25,495),(320,151),(469,162)]:
        assert pixel(x,y)==(180,180,180),('ListView/ComboBox border missing',x,y,pixel(x,y))
    print('PASS: 7-Zip page ListView bottom/right and ComboBox borders remain visible')
