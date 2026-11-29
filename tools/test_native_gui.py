#!/usr/bin/env python3
"""Exercise original GUI code in SDL's invisible backend, including child-process IPC."""
import argparse
import hashlib
import os
from pathlib import Path
import shutil
import subprocess
import tempfile
import time

parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--bin-dir',type=Path,required=True)
parser.add_argument('--validator',default=shutil.which('7z') or shutil.which('7zz'))
args=parser.parse_args()
bin_dir=args.bin_dir.resolve()
fm=bin_dir/('7zFM' if (bin_dir/'7zFM').exists() else '7zFM-original')
worker=bin_dir/'7zG'
with tempfile.TemporaryDirectory(prefix='7zip-native-test-') as tmp:
    root=Path(tmp)
    def run(program,*arguments,ui=False,rename=None):
        profile=root/('profile-'+str(time.time_ns()))
        env=dict(os.environ,SDL_VIDEO_DRIVER='dummy',SDL_PREFERRED_LOCALES='en_US',Z7_PROFILE=str(profile))
        for key in list(env):
            if key.startswith('Z7_TEST_') or key.startswith('WINBOX_'):env.pop(key)
        env['Z7_TEST_MESSAGE_RESPONSE']='1'
        if ui:
            # Acknowledge the original worker's completion MessageBox in this
            # noninteractive test. Archive data is independently validated below.
            env['Z7_TEST_MESSAGE_RESPONSE']='1'
            env.update(Z7_TEST_DIALOG_MS='80',Z7_TEST_DIALOG_OK='1',WINBOX_SMOKE_MS='1400')
            if ui in ('mouse-add','mouse-extract','mouse-test'):
                script=root/(str(ui)+'.txt')
                x={'mouse-add':20,'mouse-extract':60,'mouse-test':100}[ui]
                script.write_text('CLICK 80 125\nCLICK '+str(x)+' 44\nWAIT 250\n')
                env['Z7_TEST_SDL_SCRIPT']=str(script)
            elif ui=='keyboard-rename':
                script=root/'rename-input.txt'
                script.write_text('CLICK 80 125\nKEY F2\nWAIT 100\nKEY CTRL+A\nTEXT '+rename+'\nKEY Return\nWAIT 100\n')
                env['Z7_TEST_SDL_SCRIPT']=str(script)
            else:env.update(Z7_TEST_SELECT_FIRST='1',Z7_TEST_COMMAND=str(arguments[0]))
            arguments=arguments[1:]
        if rename and ui!='keyboard-rename':env["Z7_TEST_RENAME"]=rename
        try:
            result=subprocess.run([str(program),*map(str,arguments)],env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=25)
        except subprocess.TimeoutExpired as error:
            raise RuntimeError('Timed out: '+str(program)+'\n'+(error.stdout or b'').decode(errors='replace')) from error
        log=result.stdout.decode(errors='replace')
        if result.returncode or 'Unimplemented Win32 API:' in log or 'Progress Error' in log:
            raise RuntimeError(f'{program.name} {arguments}: exit {result.returncode}\n{log}')
        return log
    source=root/'source';source.mkdir()
    filename='дані — 日本語.txt'
    data=('Archive integrity / Перевірка / 日本語\n'*1200).encode()+bytes(range(256))*2000
    original=source/filename;original.write_bytes(data)
    # The UI must spawn stock 7zG and transfer UTF-16 file names through its original mapping/event protocol.
    log=run(fm,1070,source,ui='mouse-add')
    assert 'native child started' in log, '7zFM did not launch a separate 7zG process'
    archives=list(source.glob('*.7z'));assert len(archives)==1,archives
    archive=archives[0]
    extract_input=root/'extract';extract_input.mkdir();shutil.copy2(archive,extract_input/archive.name)
    log=run(fm,1072,extract_input,ui='mouse-test')
    assert 'native child started' in log, 'Test toolbar did not launch 7zG'
    log=run(fm,1071,extract_input,ui='mouse-extract')
    assert 'native child started' in log, 'Extract did not launch 7zG'
    restored=list(extract_input.rglob('*.txt'));assert len(restored)==1,restored
    assert restored[0].read_bytes()==data,'GUI roundtrip changed file contents'
    print('PASS: 7zFM -> separate 7zG, Unicode names, SDL toolbar create/test/extract, byte-for-byte roundtrip')
    for suffix,password in [('zip',None),('7z','NativeTest123')]:
        target=root/('worker.'+suffix)
        switches=['-p'+password,'-mhe=on'] if password else []
        run(worker,'a',target,original,*switches)
        run(worker,'t',target,*(['-p'+password] if password else []))
        output=root/('output-'+suffix)
        run(worker,'x',target,'-o'+str(output),'-y',*(['-p'+password] if password else []))
        assert (output/filename).read_bytes()==data, suffix+' extraction mismatch'
        if args.validator:
            check=subprocess.run([args.validator,'t',str(target),*(['-p'+password] if password else [])],stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
            assert check.returncode==0,check.stdout.decode(errors='replace')
        print('PASS: native 7zG create/test/extract '+suffix+(' with encrypted headers' if password else ''))
    many=root/'many';many.mkdir();expected={}
    for index in range(40):
        name='файл-%02d.bin'%index;content=bytes([index])*120000+bytes(range(256))*37;(many/name).write_bytes(content);expected[name]=content
    multi=root/'many.zip';run(worker,'a',multi,many/'*','-mmt=4');run(worker,'t',multi)
    multi_out=root/'many-out';run(worker,'x',multi,'-o'+str(multi_out),'-y')
    actual={path.name:path.read_bytes() for path in multi_out.rglob('*.bin')};assert actual==expected,'multithread ZIP changed a file'
    print('PASS: multithread ZIP, 40 Unicode files, per-file byte comparison')
    tar=root/'payload.tar'
    run(worker,'a',tar,original)
    run(worker,'t',tar)
    for suffix in ['gz','zst']:
        outer=root/('payload.tar.'+suffix)
        if suffix=='gz':run(worker,'a',outer,tar)
        else:
            zstd=shutil.which('zstd')
            if not zstd:raise RuntimeError('zstd is required to generate the independent tar.zst test fixture')
            subprocess.run([zstd,'-q','-f',str(tar),'-o',str(outer)],check=True)
        run(worker,'t',outer)
        layer=root/('outer-'+suffix)
        run(worker,'x',outer,'-o'+str(layer),'-y')
        inner=list(layer.glob('*.tar'));assert len(inner)==1,(suffix,list(layer.iterdir()))
        assert inner[0].read_bytes()==tar.read_bytes(),suffix+' changed the tar stream'
        output=root/('tar-output-'+suffix)
        run(worker,'x',inner[0],'-o'+str(output),'-y')
        assert (output/filename).read_bytes()==data,'tar.'+suffix+' roundtrip mismatch'
        run(fm,outer,'--smoke-ms','120')
        if args.validator:
            check=subprocess.run([args.validator,'t',str(outer)],stdout=subprocess.PIPE,stderr=subprocess.STDOUT)
            assert check.returncode==0,check.stdout.decode(errors='replace')
        print('PASS: tar.'+suffix+' test, 7zFM open, two-layer extraction, byte-for-byte roundtrip'+(' (independent zstd fixture)' if suffix=='zst' else ''))
    rename_dir=root/'rename';rename_dir.mkdir();(rename_dir/'before.txt').write_bytes(data)
    run(fm,545,rename_dir,ui='keyboard-rename',rename='перейменовано.txt')
    assert (rename_dir/'перейменовано.txt').read_bytes()==data,'GUI rename failed'
    assert not (rename_dir/'before.txt').exists(),'GUI rename left the old name'
    print('PASS: original inline rename with Unicode name')
    print('SHA256:',hashlib.sha256(data).hexdigest())
