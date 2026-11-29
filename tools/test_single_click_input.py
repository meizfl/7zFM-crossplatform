#!/usr/bin/env python3
"""Enable original single-click setting via UI, then verify activation/restart."""
import argparse,os,subprocess,tempfile
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--bin-dir',type=Path,required=True);a=p.parse_args()
with tempfile.TemporaryDirectory(prefix='7zip-single-click-') as tmp:
    root=Path(tmp);start=root/'start';child=start/'folder';child.mkdir(parents=True)
    script=root/'events';script.write_text('WINDOW Options\nCLICK 28 139\nCLICK 199 539\nWINDOW '+str(start)+'/\nCLICK 80 125\nWAIT 100\n')
    env={k:v for k,v in os.environ.items() if not k.startswith(('Z7_TEST_','WINBOX_'))}
    env.update(SDL_VIDEO_DRIVER='dummy',SDL_PREFERRED_LOCALES='en_US',Z7_PROFILE=str(root/'profile'),Z7_TEST_SDL_SCRIPT=str(script),Z7_TEST_COMMAND='900',Z7_TEST_OPTIONS_PAGE='4',WINBOX_TEST_WINDOW_TREE='1')
    def run():
        result=subprocess.run([str(a.bin_dir.resolve()/'7zFM'),str(start),'--smoke-ms','1300'],env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=10);log=result.stdout.decode(errors='replace');assert result.returncode==0,log
        assert any('7-Zip::FM ' in line and line.endswith('title='+str(child)+'/') for line in log.splitlines()),'Single-click setting did not activate folder\n'+log
    run();print('PASS: Options single-click checkbox and OK enable folder activation')
    env.pop('Z7_TEST_COMMAND');env.pop('Z7_TEST_OPTIONS_PAGE');script.write_text('CLICK 80 125\nWAIT 100\n')
    run();print('PASS: single-click folder activation persists after restart')
