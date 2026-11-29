#!/usr/bin/env python3
"""Up toolbar button must route WM_COMMAND through its Rebar to CPanel."""
import argparse,os,subprocess,tempfile,zipfile
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--bin-dir',type=Path,required=True);a=p.parse_args()
with tempfile.TemporaryDirectory(prefix='7zip-parent-input-') as tmp:
    root=Path(tmp);parent=root/'батьківський';child=parent/'日本語';child.mkdir(parents=True)
    script=root/'events';script.write_text('CLICK 12 85\nWAIT 100\n')
    env={k:v for k,v in os.environ.items() if not k.startswith(('Z7_TEST_','WINBOX_'))}
    env.update(SDL_VIDEO_DRIVER='dummy',SDL_PREFERRED_LOCALES='en_US',Z7_PROFILE=str(root/'profile'),Z7_TEST_SDL_SCRIPT=str(script),WINBOX_TEST_WINDOW_TREE='1')
    result=subprocess.run([str(a.bin_dir.resolve()/'7zFM'),str(child),'--smoke-ms','550'],env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=10);log=result.stdout.decode(errors='replace');assert result.returncode==0,log
    assert any('7-Zip::FM ' in line and line.endswith('title='+str(parent)+'/') for line in log.splitlines()),'Up button did not navigate to parent\n'+log
    print('PASS: actual SDL Up toolbar click navigates to Unicode parent directory')

    archive=root/'архів.zip'
    with zipfile.ZipFile(archive,'w') as z:z.writestr('folder/inside.txt','archive navigation')
    for start,expected in [(str(archive)+'/folder/',str(archive)+'/'),(str(archive)+'/',str(root)+'/')]:
        env['Z7_PROFILE']=str(root/('archive-folder-profile' if '/folder/' in start else 'archive-root-profile'))
        script.write_text('CLICK 220 85\nKEY CTRL+A\nTEXT '+start+'\nKEY Return\nWAIT 100\nDUMP before-up\nCLICK 12 85\nWAIT 100\n')
        result=subprocess.run([str(a.bin_dir.resolve()/'7zFM'),str(archive),'--smoke-ms','1050'],env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=10);log=result.stdout.decode(errors='replace');assert result.returncode==0,log
        before=log.split('INPUT-SNAPSHOT before-up\n',1)[-1].split('TREE ',1)[0]
        assert any('7-Zip::FM ' in line and line.endswith('title='+start) for line in before.splitlines()),'Archive test did not establish its starting path\n'+log
        assert any('7-Zip::FM ' in line and line.endswith('title='+expected) for line in log.splitlines()),'Up button did not leave archive level correctly\n'+log
    print('PASS: actual SDL Up navigates inside an archive and exits its root')
