#!/usr/bin/env python3
"""Original About resource must show its logo and both working buttons."""
import argparse,json,os,re,subprocess,tempfile
from pathlib import Path
from png_check import png_rows
p=argparse.ArgumentParser();p.add_argument('--bin-dir',type=Path,required=True);p.add_argument('--expected-date');a=p.parse_args()
expected_date = a.expected_date or re.search(r'"(\d{4}-\d{2}-\d{2})"', (a.bin_dir/'native/7zBuildDate.h').read_text())[1]
with tempfile.TemporaryDirectory(prefix='7zip-about-input-') as tmp:
    root=Path(tmp);data=root/'data';data.mkdir();marker=root/'opened.json';helper=root/'opener.py'
    helper.write_text('#!/usr/bin/env python3\nimport json,sys\nfrom pathlib import Path\nPath('+repr(str(marker))+').write_text(json.dumps(sys.argv[1:]))\n');helper.chmod(0o755)
    script=root/'events';shot=root/'about.png'
    script.write_text('WINDOW About 7-Zip\nDUMP about\nSNAPSHOT '+str(shot)+'\nCLICK 72 234\nWAIT 100\nCLICK 180 234\nWINDOW '+str(data)+'/\nDUMP closed\n')
    env={k:v for k,v in os.environ.items() if not k.startswith(('Z7_TEST_','WINBOX_'))}
    env.update(SDL_VIDEO_DRIVER='dummy',SDL_PREFERRED_LOCALES='en_US',Z7_PROFILE=str(root/'profile'),Z7_TEST_SDL_SCRIPT=str(script),Z7_TEST_COMMAND='961',Z7_TEST_OPENER=str(helper))
    result=subprocess.run([str(a.bin_dir.resolve()/'7zFM'),str(data),'--smoke-ms','1300'],env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=10);log=result.stdout.decode(errors='replace');assert result.returncode==0,log
    assert re.search(r'STATIC rect=12,13,110x63 title=#100',log),'Original logo control has wrong resource size\n'+log
    assert 'title='+expected_date+'\n' in log, 'About does not show compiled build date '+expected_date+'\n'+log
    width,height,channels,rows=png_rows(shot)
    ink=sum(1 for y in range(13,76) for x in range(12,122) if max(rows[y][x*channels:x*channels+3])<100)
    assert ink>1000,'Original embedded logo was not painted'
    assert marker.exists() and len(json.loads(marker.read_text()))==1 and '7-zip.org' in json.loads(marker.read_text())[0],'Website button did not execute its original URL action\n'+log
    closed=log.split('INPUT-SNAPSHOT closed\n',1)
    assert len(closed)==2 and 'title=About 7-Zip' not in closed[1],'Actual OK click did not close About\n'+log
    print('PASS: compiled build date, original embedded logo, website mouse action and OK mouse close')
