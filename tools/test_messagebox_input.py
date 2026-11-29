#!/usr/bin/env python3
"""Deletion confirmation uses Cairo controls and preserves cancel/Trash effects."""
import argparse, configparser, os, re, subprocess, tempfile
from pathlib import Path
from urllib.parse import unquote
from png_check import png_rows
p=argparse.ArgumentParser();p.add_argument('--bin-dir',type=Path,required=True);a=p.parse_args()
with tempfile.TemporaryDirectory(prefix='7zip-messagebox-') as tmp:
    root=Path(tmp);data=root/'data';folder=data/'folder';folder.mkdir(parents=True);payload=b'confirm delete data\0';(folder/'file').write_bytes(payload);script=root/'events';shot=root/'confirm.png';trash=root/'trash'
    env={k:v for k,v in os.environ.items() if not k.startswith(('Z7_TEST_','WINBOX_'))};env.pop('DISPLAY',None);env.pop('WAYLAND_DISPLAY',None)
    env.update(SDL_VIDEO_DRIVER='dummy',SDL_PREFERRED_LOCALES='en_US',Z7_PROFILE=str(root/'profile'),Z7_TEST_SDL_SCRIPT=str(script),XDG_DATA_HOME=str(trash))
    def run(tail,locale='en_US'):
        title='Confirm Folder Delete' if locale=='en_US' else 'Підтвердіть видалення папки'
        script.write_text('CLICK 80 125\nKEY Delete\nWINDOW '+title+'\nDUMP confirmation\nSNAPSHOT '+str(shot)+'\n'+tail)
        settings=env.copy();settings.update(SDL_PREFERRED_LOCALES=locale,Z7_PROFILE=str(root/('profile-'+locale)))
        r=subprocess.run([str(a.bin_dir.resolve()/'7zFM'),str(data),'--smoke-ms','1400'],env=settings,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=10);log=r.stdout.decode(errors='replace');assert r.returncode==0,log
        assert 'Cairo message box: '+title in log,log
        return log
    log=run('KEY Escape\n')
    assert (folder/'file').read_bytes()==payload
    for label in ('Yes','No','Cancel'):assert 'title='+label+'\n' in log,log
    w,h,c,rows=png_rows(shot);assert w<600 and h<250
    assert all(abs(v-226)<2 for v in rows[0][:3]),'Confirmation did not use shared classic background'
    print('PASS: Cairo confirmation, classic controls, Escape cancels without data changes')
    run('KEY Tab\nKEY Return\n')
    assert (folder/'file').read_bytes()==payload,'Tab/Return did not choose No'
    print('PASS: keyboard Tab/Return chooses No')
    log=run('KEY Escape\n','uk_UA')
    for label in ('&Так','&Ні','Скасувати'):assert 'title='+label+'\n' in log,log
    assert (folder/'file').read_bytes()==payload
    print('PASS: Ukrainian confirmation and all three localized button captions')
    log=run('CLICK 248 88\n')
    assert not folder.exists(),'Actual Yes mouse click did not delete folder\n'+log
    metadata=list((trash/'Trash/info').glob('*.trashinfo'));assert len(metadata)==1
    parser=configparser.ConfigParser(interpolation=None);parser.read(metadata[0]);assert unquote(parser['Trash Info']['Path'])==str(folder)
    restored=trash/'Trash/files'/metadata[0].name.removesuffix('.trashinfo')/'file';assert restored.read_bytes()==payload
    print('PASS: actual Yes mouse click moves exact folder bytes and restoration metadata to Trash')
