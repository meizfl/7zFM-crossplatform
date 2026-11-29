#!/usr/bin/env python3
"""Package native GUI files with non-system shared libraries and provenance."""
import argparse, hashlib, json, os, plistlib, re, shutil, subprocess, tarfile, tempfile, zipfile
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def run(*args, **kw):
    return subprocess.check_output(list(map(str,args)),text=True,**kw)
def copy(source,target):
    target.parent.mkdir(parents=True,exist_ok=True);shutil.copy2(source,target)
def dependencies(binary,mac):
    if mac:
        return [line.strip().split(' (',1)[0] for line in run('otool','-L',binary).splitlines()[1:]]
    output=run('ldd',binary)
    if 'not found' in output:raise RuntimeError(output)
    return re.findall(r'=> (/[^\s]+)',output)
def bundle_libraries(executables,destination,mac):
    pending=list(executables);seen=set();libs={};edges={}
    while pending:
        binary=Path(pending.pop())
        if str(binary) in seen:continue
        seen.add(str(binary));edges[binary]=[]
        for item in dependencies(binary,mac):
            if mac:
                if item.startswith(('/usr/lib/','/System/')):continue
                if Path(item).name==binary.name:continue
                if item.startswith('@'):
                    prefix=Path(run('brew','--prefix').strip())
                    candidates=[binary.parent/Path(item).name]
                    if os.environ.get('Z7_MACOS_DEPS'):candidates.append(Path(os.environ['Z7_MACOS_DEPS'])/'lib'/Path(item).name)
                    candidates.append(prefix/'lib'/Path(item).name)
                    resolved=next((x for x in candidates if x.is_file()),None)
                    if resolved is None:raise RuntimeError('Cannot resolve Mach-O dependency '+item)
                else:resolved=Path(item)
                if str(Path(item).resolve())==str(binary.resolve()):continue
            elif re.match(r'lib(c|m|pthread|dl|rt|resolv|util)\.so',Path(item).name) or Path(item).name.startswith('ld-linux'):continue
            original=resolved if mac else Path(item)
            if not original.is_file():raise RuntimeError('Missing dependency '+item)
            target=destination/original.name
            if original.name in libs and libs[original.name].resolve()!=original.resolve():
                if hashlib.sha256(libs[original.name].read_bytes()).digest()!=hashlib.sha256(original.read_bytes()).digest():raise RuntimeError('Conflicting library '+original.name)
            if original.name not in libs:
                libs[original.name]=original;copy(original,target);pending.append(target)
            edges[binary].append((item,original.name))
    if mac:
        for binary,links in edges.items():
            for old,name in links:subprocess.run(['install_name_tool','-change',old,'@rpath/'+name,str(binary)],check=True)
            if binary.suffix=='.dylib':
                identity=('@rpath/' if binary.parent==destination else '@loader_path/')+binary.name
                subprocess.run(['install_name_tool','-id',identity,str(binary)],check=True)
        # Do not let the packaged smoke test accidentally load build-tree libs.
        for binary in edges:
            loads=run('otool','-l',binary)
            for command in re.split(r'Load command \d+',loads):
                if 'cmd LC_RPATH' in command:
                    match=re.search(r'\bpath (.*?) \(offset',command)
                    if match and not match.group(1).startswith('@'):
                        subprocess.run(['install_name_tool','-delete_rpath',match.group(1),str(binary)],check=True)
        for binary in executables[:2]:subprocess.run(['install_name_tool','-add_rpath','@executable_path/../Frameworks',str(binary)],check=True)
        for binary in [*destination.glob('*.dylib'),*executables]:subprocess.run(['codesign','--force','--sign','-',str(binary)],check=True)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--bin-dir',type=Path,required=True);p.add_argument('--output',type=Path,required=True);p.add_argument('--target',choices=['linux-x86_64','windows-x86_64','macos-x86_64','macos-arm64'],required=True);a=p.parse_args()
    a.bin_dir=a.bin_dir.resolve();a.output=a.output.resolve();a.output.mkdir(parents=True,exist_ok=True)
    if a.target.startswith('linux'):
        binary=a.bin_dir/'7zFM'
        for option,forbidden in [('-l','INTERP'),('-d','(NEEDED)')]:
            if forbidden in run('readelf',option,binary):raise RuntimeError('Linux release requires a genuinely static musl ELF')
        output=a.output/'7zFM-linux-x86_64';copy(binary,output);output.chmod(0o755)
        subprocess.run([os.sys.executable,str(ROOT/'tools/test_standalone.py'),'--binary',str(output)],check=True)
        (a.output/(output.name+'.sha256')).write_text(hashlib.sha256(output.read_bytes()).hexdigest()+'  '+output.name+'\n')
        print(output);return
    windows=a.target.startswith('windows');mac=a.target.startswith('macos');name='7zFM-'+a.target
    with tempfile.TemporaryDirectory(prefix='7zip-package-') as tmp:
        package=Path(tmp)/name;package.mkdir();app=package/'7-Zip.app' if mac else None
        bindir=app/'Contents/MacOS' if mac else package;bindir.mkdir(parents=True,exist_ok=True)
        filenames=['7zFM.exe','7zG.exe','7z.dll'] if windows else ['7zFM','7zG','7z.dylib' if mac else '7z.so']
        for filename in filenames:copy(a.bin_dir/filename,bindir/filename)
        for dirname in ['Lang','Help']:shutil.copytree(ROOT/'CPP/7zip/UI'/dirname,bindir/dirname)
        for filename in ['7z-ui.ttf','7z-uib.ttf']:copy(ROOT/'CPP/Windows/SDL/Resources'/filename,bindir/filename)
        for filename in ['README.md','PLATFORM_SUPPORT.md','PARITY.md']:copy(ROOT/filename,package/filename)
        shutil.copytree(ROOT/'DOC',package/'licenses/7zip')
        copy(ROOT/'CPP/Windows/SDL/Winbox/NOTICE',package/'licenses/Winbox-NOTICE')
        copy(ROOT/'CPP/Windows/SDL/Resources/NOTICE.txt',package/'licenses/Resources-NOTICE.txt')
        if not windows:
            bundle_libraries([bindir/n for n in filenames],app/'Contents/Frameworks' if mac else package/'lib',mac)
        if mac:
            shutil.copytree(package/'licenses',app/'Contents/Resources/Licenses')
            deps=os.environ.get('Z7_MACOS_DEPS')
            if deps:shutil.copytree(Path(deps)/'share/licenses',app/'Contents/Resources/Licenses/runtime')
            (app/'Contents/Resources/fonts.conf').write_text('<!DOCTYPE fontconfig SYSTEM "urn:fontconfig:fonts.dtd">\n<fontconfig><dir prefix="relative">../MacOS</dir><dir>/System/Library/Fonts</dir><dir>/Library/Fonts</dir><cachedir prefix="xdg">7zFM/fontconfig</cachedir></fontconfig>\n')
            info={'CFBundleName':'7-Zip','CFBundleDisplayName':'7-Zip File Manager','CFBundleIdentifier':'io.github.meizfl.7zfm','CFBundleExecutable':'7zFM','CFBundlePackageType':'APPL','CFBundleShortVersionString':'26.06','CFBundleVersion':'2606','NSHighResolutionCapable':True,'LSMinimumSystemVersion':os.environ.get('MACOSX_DEPLOYMENT_TARGET','10.12' if a.target=='macos-x86_64' else '11.0')}
            (app/'Contents/Info.plist').write_bytes(plistlib.dumps(info));subprocess.run(['codesign','--force','--deep','--sign','-',str(app)],check=True)
            from check_macos_target import check
            check(app,info['LSMinimumSystemVersion'],'x86_64' if a.target=='macos-x86_64' else 'arm64')
        if not mac and not windows:
            launcher=package/'7zFM.sh';launcher.write_text('#!/bin/sh\nset -eu\nbase=$(CDPATH= cd -- "$(dirname -- "$0")" && pwd)\nexport LD_LIBRARY_PATH="$base/lib${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"\nexec "$base/7zFM" "$@"\n');launcher.chmod(0o755)
        try:commit=run('git','-C',ROOT,'rev-parse','HEAD').strip()
        except subprocess.CalledProcessError:commit='local-unversioned'
        metadata={'target':a.target,'commit':commit,'source_date_epoch':os.environ.get('SOURCE_DATE_EPOCH'),'gui':'original Win32 (bootstrap)' if windows else 'SDL3/Cairo (bootstrap)','stable':False,'notarized':False if mac else None,'minimum_macos':info['LSMinimumSystemVersion'] if mac else None}
        (package/'BUILD-INFO.json').write_text(json.dumps(metadata,indent=2)+'\n')
        if windows:
            subprocess.run([os.sys.executable,str(ROOT/'tools/test_windows_package.py'),'--bin-dir',str(bindir)],check=True,timeout=120)
        if not windows:
            env={k:v for k,v in os.environ.items() if not k.startswith(('Z7_TEST_','WINBOX_'))};env.pop('DISPLAY',None);env.pop('WAYLAND_DISPLAY',None)
            env.update(SDL_VIDEO_DRIVER='dummy',Z7_PROFILE=str(Path(tmp)/'profile'))
            if not mac:env['LD_LIBRARY_PATH']=str(package/'lib')
            subprocess.run([str(bindir/'7zFM'),str(Path(tmp)),'--smoke-ms','250'],env=env,check=True,timeout=15)
        archive=a.output/(name+('.zip' if windows else '.tar.gz'))
        if windows:
            archive=a.output/(name+'.exe')
            nsis=Path(tmp)/'portable.nsi'
            native=lambda path: str(path).replace('/', '\\')
            print('Packaging Windows portable EXE:',sum(p.is_file() for p in package.rglob('*')),'files',flush=True)
            nsis.write_text('\n'.join(['Unicode true', '!include "FileFunc.nsh"', 'Name "7-Zip File Manager"', 'Icon "'+native(ROOT/'CPP/7zip/UI/FileManager/FM.ico')+'"', 'OutFile "'+native(archive)+'"', 'RequestExecutionLevel user', 'SilentInstall silent', 'AutoCloseWindow true', 'Section', 'InitPluginsDir', 'SetOutPath "$PLUGINSDIR"', 'File /r "'+native(package)+'\\*"', '${GetParameters} $R0', 'ExecWait \'"$PLUGINSDIR\\7zFM.exe" $R0\' $R1', 'SetErrorLevel $R1', 'SectionEnd', '']))
            subprocess.run(['makensis','/V2',str(nsis)],check=True)
        else:
            with tarfile.open(archive,'w:gz') as out:out.add(package,arcname=name)
        (a.output/(archive.name+'.sha256')).write_text(hashlib.sha256(archive.read_bytes()).hexdigest()+'  '+archive.name+'\n')
        print(archive)
if __name__=='__main__':main()
