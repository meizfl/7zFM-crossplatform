#!/usr/bin/env python3
"""Reject a bundle containing Mach-O code newer than its advertised minimum OS."""
import argparse, plistlib, re, subprocess
from pathlib import Path

def version(text):return tuple(map(int,(text.split('.')+['0']*3)[:3]))
def minimum_versions(loads):
    targets=[]
    for command in re.split(r'Load command \d+',loads):
        if re.search(r'cmd LC_BUILD_VERSION\b',command):
            targets+=re.findall(r'^\s*minos (\d+\.\d+(?:\.\d+)?)\s*$',command,re.M)
        elif re.search(r'cmd LC_VERSION_MIN_MACOSX\b',command):
            targets+=re.findall(r'^\s*version (\d+\.\d+(?:\.\d+)?)\s*$',command,re.M)
    return targets
def check(app,minimum,architecture):
    info=plistlib.loads((app/'Contents/Info.plist').read_bytes())
    assert version(info['LSMinimumSystemVersion'])==version(minimum),info
    binaries=[app/'Contents/MacOS'/name for name in ['7zFM','7zG','7z.dylib']]
    binaries+=sorted((app/'Contents/Frameworks').glob('*.dylib'))
    for binary in binaries:
        arch=subprocess.check_output(['lipo','-archs',str(binary)],text=True).strip()
        assert arch==architecture,(binary,arch,architecture)
        loads=subprocess.check_output(['otool','-l',str(binary)],text=True)
        targets=minimum_versions(loads)
        assert targets and all(version(t)<=version(minimum) for t in targets),(binary,targets,minimum)
        dependencies=subprocess.check_output(['otool','-L',str(binary)],text=True).splitlines()[1:]
        for line in dependencies:
            dependency=line.strip().split(' (',1)[0]
            assert dependency.startswith(('/usr/lib/','/System/','@rpath/','@loader_path/','@executable_path/')),(binary,dependency)
        print('PASS: deployment',minimum,architecture,binary.name,','.join(targets))
    subprocess.run(['codesign','--verify','--deep','--strict',str(app)],check=True)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--app',type=Path,required=True);p.add_argument('--minimum',required=True);p.add_argument('--architecture',required=True);a=p.parse_args();check(a.app,a.minimum,a.architecture)
