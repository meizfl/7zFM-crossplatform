#!/usr/bin/env python3
"""Inventory Win32 imports and their native dispatch handlers (not a behavioral proof)."""
import argparse,json,re
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
p=argparse.ArgumentParser(description=__doc__);p.add_argument('--build',type=Path,required=True);p.add_argument('--output',type=Path,required=True);args=p.parse_args()
bridge=(ROOT/'CPP/Windows/SDL/NativeBridge.c').read_text()
aliases=dict(re.findall(r'\{"(\w+)","(\w+)"\}',bridge))
handlers={}
for source in [*(ROOT/'CPP/Windows/SDL').rglob('*.c'),*(ROOT/'CPP/Windows/SDL').rglob('*.inc')]:
    text=source.read_text()
    names=set(re.findall(r'(?:IS|K|F|I|M)\("(\w+)"\)',text))
    names.update(re.findall(r'!?strcmp\((?:name|api),"(\w+)"\)',text))
    for name in names:handlers.setdefault(name,[]).append(str(source.relative_to(ROOT)))
imports={}
for bundle in [args.build,args.build/'worker',args.build/'codecs']:
    manifest=json.loads((bundle/'manifest.json').read_text())
    for obj in manifest['objects']:
        ir=Path(obj).with_suffix('.ll')
        declarations=set(re.findall(r'^declare\b.*?@(\w+)\(',ir.read_text(),re.M))
        for name in declarations:
            if name.startswith('llvm.'):continue
            imports.setdefault(name,set()).add(ir.name)
    thunk=(bundle/'win32-thunks.ll').read_text()
    native_names=set(re.findall(r'@name_(\w+) =',thunk))
    # Keep only imports routed through the generated native Win32 thunks.
    for name in native_names:imports.setdefault(name,set())
    if bundle==args.build:native_all=native_names
    else:native_all.update(native_names)
rows=[]
for name in sorted(native_all):
    api=name[3:] if name.startswith('z7_wcs') else name
    dispatch=aliases.get(api,api)
    paths=handlers.get(api,handlers.get(dispatch,[]))
    rows.append(dict(api=api,dispatch=dispatch,status='handler-present-unverified' if paths else 'missing-handler',handlers=paths,referenced_by=sorted(imports.get(name,[]))))
unsupported={'GetFileSecurityW','SetFileSecurityW','LookupAccountNameW','LookupPrivilegeValueW','AdjustTokenPrivileges','LsaOpenPolicy','LsaAddAccountRights','CreateToolhelp32Snapshot','Process32FirstW','Process32NextW','WNetOpenEnumW','WNetCloseEnum','WNetEnumResourceW','WNetAddConnection2W','WNetGetResourceInformationW','WNetGetResourceParentW','RegisterDragDrop','DoDragDrop','CoCreateInstance','SHGetDesktopFolder'}
for row in rows:
    if row['api'] in unsupported:row['status']='unsupported-native-feature-error-return'
    if row['api']=='DeviceIoControl':row['status']='partial-native-reparse-get-set-only'
report=dict(unsupported_native_features=sorted({r['api'] for r in rows if r['api'] in unsupported}),note='A handler name is not proof of complete Win32 semantics. Runtime, UI, platform and error-path tests remain necessary.',imports=len(rows),missing=[r['api'] for r in rows if r['status']=='missing-handler'],apis=rows)
args.output.write_text(json.dumps(report,indent=2)+'\n')
print(f"Win32 imports: {len(rows)}; without a named dispatcher: {len(report['missing'])}")
print('\n'.join(report['missing']))
