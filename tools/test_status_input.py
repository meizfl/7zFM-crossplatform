#!/usr/bin/env python3
"""Selection must fill all original status panes, including byte counts/date."""
import argparse,os,re,subprocess,tempfile
from pathlib import Path
from png_check import png_rows
p=argparse.ArgumentParser();p.add_argument('--bin-dir',type=Path,required=True);a=p.parse_args()
with tempfile.TemporaryDirectory(prefix='7zip-status-input-') as tmp:
    root=Path(tmp);data=root/'data';data.mkdir();file=data/'selected.bin';file.write_bytes(b'x'*12345);os.utime(file,(1767323045,1767323045))
    script=root/'events';shot=root/'status.png';script.write_text('CLICK 80 125\nWAIT 100\nDUMP selected\nSNAPSHOT '+str(shot)+'\n')
    env={k:v for k,v in os.environ.items() if not k.startswith(('Z7_TEST_','WINBOX_'))}
    env.update(SDL_VIDEO_DRIVER='dummy',SDL_PREFERRED_LOCALES='en_US',Z7_PROFILE=str(root/'profile'),Z7_TEST_SDL_SCRIPT=str(script))
    result=subprocess.run([str(a.bin_dir.resolve()/'7zFM'),str(data),'--smoke-ms','750'],env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=10);log=result.stdout.decode(errors='replace');assert result.returncode==0,log
    width,height,channels,rows=png_rows(shot)
    for left,right in [(224,319),(324,419),(424,650)]:
        ink=sum(1 for y in range(height-22,height-5) for x in range(left,right) if max(rows[y][x*channels:x*channels+3])<100)
        assert ink>8,('Status pane is visually empty',left,right,ink)
    parts={int(index):text for index,text in re.findall(r'INPUT-STATUS \w+ (\d+) text=(.*)',log)}
    assert parts[1].replace(' ','')=='12345' and parts[2].replace(' ','')=='12345',log
    assert '2026' in parts[3],log
    print('PASS: actual file selection renders selected size, focused size and timestamp in all status panes')
