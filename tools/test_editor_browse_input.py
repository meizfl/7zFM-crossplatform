#!/usr/bin/env python3
"""Each original Editor browse button must update and persist its setting."""
import argparse,os,subprocess,tempfile
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--bin-dir',type=Path,required=True);a=p.parse_args()
with tempfile.TemporaryDirectory(prefix='7zip-editor-browse-') as tmp:
    root=Path(tmp);selected=root/'переглядач 日本語';selected.write_text('selection fixture')
    for index,y in enumerate([70,122,174]):
        script=root/f'events-{index}';script.write_text(f'WINDOW Options\nCLICK 455 {y}\nDUMP selected\nCLICK 199 539\n')
        env={k:v for k,v in os.environ.items() if not k.startswith(('Z7_TEST_','WINBOX_'))}
        env.update(SDL_VIDEO_DRIVER='dummy',SDL_PREFERRED_LOCALES='en_US',Z7_PROFILE=str(root/f'profile-{index}'),Z7_TEST_SDL_SCRIPT=str(script),Z7_TEST_COMMAND='900',Z7_TEST_OPTIONS_PAGE='3',WINBOX_TEST_DIALOG_FILES=str(selected))
        def run(ms):
            result=subprocess.run([str(a.bin_dir.resolve()/'7zFM'),str(root),'--smoke-ms',str(ms)],env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=10);log=result.stdout.decode(errors='replace');assert result.returncode==0,log;return log
        log=run(850)
        assert any(' EDIT ' in line and line.endswith('title='+str(selected)) for line in log.splitlines()),f'Browse button {index} did not set its edit field\n'+log
        script.write_text('WINDOW Options\nDUMP restored\n');env['Z7_TEST_DIALOG_MS']='400';env.pop('WINBOX_TEST_DIALOG_FILES')
        log=run(650)
        assert any(' EDIT ' in line and line.endswith('title='+str(selected)) for line in log.splitlines()),f'Browse button {index} did not persist via original OK\n'+log
        print('PASS: Editor browse button',index,'selects Unicode path and persists via OK',flush=True)
