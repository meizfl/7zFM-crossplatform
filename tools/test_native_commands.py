#!/usr/bin/env python3
"""Check command effects, external-launch dispatch, local help and live resizing."""
import argparse,json,os,struct,subprocess,tempfile,zlib
from pathlib import Path
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--bin-dir',type=Path,required=True);a=p.parse_args();binary=a.bin_dir.resolve()/'7zFM'

from png_check import png_rows

with tempfile.TemporaryDirectory(prefix='7zip-command-test-') as tmp:
    root=Path(tmp);payload=b'original GUI operations\0'*1000
    def run(command,source,match='',text=None,response=None,extra=None,mouse=False):
        profile=root/('profile-'+str(command)+'-'+str(len(list(root.iterdir()))))
        env={k:v for k,v in os.environ.items() if not k.startswith(('Z7_TEST_','WINBOX_'))}
        env.update(SDL_VIDEO_DRIVER='dummy',SDL_PREFERRED_LOCALES='en_US',Z7_PROFILE=str(profile),Z7_TEST_SELECT_FIRST='1',Z7_TEST_COMMAND=str(command),Z7_TEST_DIALOG_MS='70',WINBOX_SMOKE_MS='650')
        if mouse:
            env.pop('Z7_TEST_COMMAND');env.pop('Z7_TEST_SELECT_FIRST')
            script=root/('mouse-'+str(command)+'.txt')
            script.write_text('CLICK 80 125\nCLICK '+str({546:140,547:180,548:220,551:260}[command])+' 44\nWAIT 150\n')
            env['Z7_TEST_SDL_SCRIPT']=str(script)
            env['WINBOX_SMOKE_MS']='900'
        if match:env['Z7_TEST_DIALOG_MATCH']=match
        if text is not None:env.update(Z7_TEST_DIALOG_OK='1',Z7_TEST_DIALOG_TEXT=str(text))
        if response:env['Z7_TEST_MESSAGE_RESPONSE']=str(response)
        if extra:env.update(extra)
        result=subprocess.run([str(binary),str(source)],env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=10)
        log=result.stdout.decode(errors='replace')
        assert result.returncode==0 and 'Unimplemented Win32 API' not in log and 'Progress Error' not in log,log
        return log
    for command,title in [(546,'Copy'),(547,'Move')]:
        source=root/title;source.mkdir();dest=root/(title+'-out');dest.mkdir();(source/'дані.txt').write_bytes(payload)
        log=run(command,source,title,str(dest)+'/',mouse=True);assert ('original dialog: '+title) in log
        assert (dest/'дані.txt').read_bytes()==payload,title+' did not transfer data'
        assert (source/'дані.txt').exists()==(command==546),title+' source state'
        print('PASS:',title,'including refresh of an empty source list')
    for command,title,directory in [(555,'Create Folder',True),(556,'Create File',False)]:
        source=root/str(command);source.mkdir();run(command,source,title,'новий елемент')
        target=source/'новий елемент';assert target.exists() and target.is_dir()==directory,title
        print('PASS:',title,'with a Unicode name')
    source=root/'properties';source.mkdir();(source/'info.txt').write_bytes(payload)
    assert 'property sheet: Properties:' in run(551,source,'Properties',mouse=True);print('PASS: Properties dialog')
    helper=root/'opener.py';marker=root/'opened.json'
    helper.write_text('#!/usr/bin/env python3\nimport json,sys\nfrom pathlib import Path\nPath('+repr(str(marker))+').write_text(json.dumps(sys.argv[1:]))\n');helper.chmod(0o755)
    for command in [540,542,543,544]:
        if marker.exists():marker.unlink()
        run(command,source,extra={'Z7_TEST_OPENER':str(helper),**({'WINBOX_TEST_DIALOG_FILES':str(source/'info.txt')} if command==540 else {})})
        assert marker.exists() and json.loads(marker.read_text())==[str(source/'info.txt')],f'Open/view/edit command {command} did not launch the selected file'
        print('PASS: external open/view/edit',command)
    log=run(960,source,extra={'Z7_TRACE':'1'});assert '7-Zip help: file://' in log and '/Help/' in log;print('PASS: local original help topic')
    trash=root/'desktop-data';trash.mkdir();source=root/'delete';source.mkdir();(source/'trash-me.txt').write_bytes(payload)
    run(548,source,response=6,extra={'XDG_DATA_HOME':str(trash)},mouse=True)
    assert not (source/'trash-me.txt').exists(),'Delete did not remove the source'
    contents=list((trash/'Trash/files').glob('*'));assert len(contents)==1 and contents[0].read_bytes()==payload,'Delete did not preserve data in Trash'
    print('PASS: Delete to native Trash with confirmation')
    shot=root/'resize.png';env=dict(os.environ,SDL_VIDEO_DRIVER='dummy',SDL_PREFERRED_LOCALES='en_US',Z7_PROFILE=str(root/'resize-profile'),Z7_TEST_RESIZE_SEQUENCE='1200x700,640x480,1400x800')
    result=subprocess.run([str(binary),str(source),'--smoke-ms','750','--screenshot',str(shot)],env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=10);assert result.returncode==0,result.stdout
    width,height,channels,rows=png_rows(shot);assert (width,height)==(1400,800)
    for y in [30,45,60]:
        for x in [650,900,1200,1380]:assert tuple(rows[y][x*channels:x*channels+3])==(226,226,226),(x,y,tuple(rows[y][x*channels:x*channels+3]))
    print('PASS: toolbar repaints its entire width after grow/shrink/grow')
