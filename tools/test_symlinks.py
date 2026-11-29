#!/usr/bin/env python3
"""Independent Unix tar fixtures restore links, executable mode and exact bytes."""
import argparse,gzip,io,lzma,os,shutil,subprocess,tarfile,tempfile
from pathlib import Path
p=argparse.ArgumentParser();p.add_argument('--bin-dir',type=Path,required=True);a=p.parse_args()
with tempfile.TemporaryDirectory(prefix='7zip-symbolic-links-') as tmp:
    root=Path(tmp);archive=root/'fixture.tar';payload=b'archive symlink target\0'*100
    links={'app/google-chrome':'chrome','app/assets-link':'assets','app/missing-link':'absent','app/вказівник':'дані.txt'}
    with tarfile.open(archive,'w') as tar:
        for name in ['app/chrome','app/assets/data','app/дані.txt']:
            info=tarfile.TarInfo(name);info.size=len(payload);info.mode=0o755 if name.endswith('chrome') else 0o644;tar.addfile(info,io.BytesIO(payload))
        for name,target in links.items():
            info=tarfile.TarInfo(name);info.type=tarfile.SYMTYPE;info.linkname=target;info.mode=0o777;tar.addfile(info)
        info=tarfile.TarInfo('app/chrome-hard');info.type=tarfile.LNKTYPE;info.linkname='app/chrome';info.mode=0o755;tar.addfile(info)
    env={k:v for k,v in os.environ.items() if not k.startswith(('Z7_TEST_','WINBOX_'))}
    env.update(SDL_VIDEO_DRIVER='dummy',SDL_PREFERRED_LOCALES='en_US',Z7_PROFILE=str(root/'profile'))
    def extract(path,output):
        result=subprocess.run([str(a.bin_dir.resolve()/'7zG'),'x',str(path),'-o'+str(output),'-y'],env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=20);log=result.stdout.decode(errors='replace')
        assert result.returncode==0 and 'Progress Error' not in log,log
        return log
    def verify(output,log):
        for name,target in links.items():
            path=output/name;assert path.is_symlink(),f'{name} was not restored as a symbolic link\n'+log
            assert os.readlink(path)==target,f'{name} link target changed\n'+log
        for name in ['app/chrome','app/assets/data','app/дані.txt','app/chrome-hard']:assert (output/name).read_bytes()==payload
        assert (output/'app/chrome').stat().st_mode&0o111==0o111,'Executable mode lost during Unix tar extraction\n'+log
        assert os.path.samefile(output/'app/chrome',output/'app/chrome-hard'),'Hard link was restored as an unrelated copy\n'+log
    output=root/'out';verify(output,extract(archive,output))
    print('PASS: tar file/directory/dangling/Unicode symlinks, hard link, executable mode and bytes',flush=True)
    verify(output,extract(archive,output))
    print('PASS: repeated tar extraction safely replaces existing links',flush=True)
    for suffix in ['gz','xz','zst']:
        outer=root/('fixture.tar.'+suffix)
        if suffix=='gz':outer.write_bytes(gzip.compress(archive.read_bytes(),mtime=0))
        elif suffix=='xz':outer.write_bytes(lzma.compress(archive.read_bytes()))
        else:
            zstd=shutil.which('zstd');assert zstd,'zstd is required for independent fixture generation'
            subprocess.run([zstd,'-q','-f',str(archive),'-o',str(outer)],check=True)
        layer=root/('layer-'+suffix);extract(outer,layer);inner=list(layer.glob('*.tar'));assert len(inner)==1
        output=root/('out-'+suffix);verify(output,extract(inner[0],output))
        print('PASS: tar.'+suffix+' two-layer link/mode/byte integrity',flush=True)
