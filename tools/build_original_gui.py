#!/usr/bin/env python3
"""Compile the original Win32 GUI to native ELF through LLVM IR.

MinGW headers preserve Windows structure layouts (LLP64, UTF-16). LLVM's
Linux backend generates ELF and the host calling convention. No PE loader,
Wine, machine-code translator or replacement file-manager code is involved.
This is a compile/audit target until the native Win32 runtime is complete.
"""
import argparse
import hashlib
import os
import platform
import shlex
from concurrent.futures import ThreadPoolExecutor, as_completed
import json
from pathlib import Path
import re
import shutil
import subprocess
import sys
from build_date import write_header

ROOT = Path(__file__).resolve().parents[1]
DIRS = {
    'COMMON_OBJS': 'CPP/Common', 'WIN_OBJS': 'CPP/Windows',
    'WIN_CTRL_OBJS': 'CPP/Windows/Control', '7ZIP_COMMON_OBJS': 'CPP/7zip/Common',
    'UI_COMMON_OBJS': 'CPP/7zip/UI/Common', 'AGENT_OBJS': 'CPP/7zip/UI/Agent',
    'FM_OBJS': 'CPP/7zip/UI/FileManager', 'GUI_OBJS': 'CPP/7zip/UI/GUI',
    'EXPLORER_OBJS': 'CPP/7zip/UI/Explorer', 'COMPRESS_OBJS': 'CPP/7zip/Compress',
    'AR_COMMON_OBJS': 'CPP/7zip/Archive/Common', 'C_OBJS': 'C',
    'AR_OBJS':'CPP/7zip/Archive','CRYPTO_OBJS':'CPP/7zip/Crypto',
    **{k+'_OBJS':'CPP/7zip/Archive/'+v for k,v in {'7Z':'7z','CAB':'Cab','CHM':'Chm','COM':'Com','ISO':'Iso','NSIS':'Nsis','RAR':'Rar','TAR':'Tar','UDF':'Udf','WIM':'Wim','ZIP':'Zip'}.items()},
}

def sources(bundle="gui"):
    result = set()
    files=['CPP/7zip/UI/FileManager/makefile', 'CPP/7zip/UI/FileManager/FM.mak', 'CPP/7zip/Sort.mak'] if bundle=='gui' else ['CPP/7zip/Bundles/Format7zF/Arc.mak','CPP/7zip/Bundles/Format7zF/makefile']+['CPP/7zip/'+n+'.mak' for n in ['Aes','Crc','Crc64','LzFindOpt','Sha1','Sha256','Sort']]
    if bundle=='worker':files=['CPP/7zip/UI/GUI/makefile','CPP/7zip/Crc.mak','CPP/7zip/Sort.mak']
    for file in files:
        group = None
        for line in (ROOT / file).read_text().splitlines():
            match = re.match(r'(\w+)\s*=', line)
            if match:
                group = match[1]
            if group not in DIRS:
                continue
            for name in re.findall(r'\$O\\([\w]+)\.obj', line):
                suffix = '.c' if group == 'C_OBJS' else '.cpp'
                source = ROOT / DIRS[group] / (name + suffix)
                if not source.exists():
                    raise RuntimeError(f'Missing original source: {source}')
                result.add(source)
    if bundle=='worker':result.add(ROOT/'C/7zCrcOpt.c')
    # Sort.mak selects assembly unless USE_C_SORT; the port uses the C body.
    result.add(ROOT / 'C/Sort.c')
    if bundle=='codecs':
        result.add(ROOT/'CPP/Windows/FileSystem.cpp')
        for n in ['AesOpt','7zCrcOpt','XzCrc64Opt','LzFindOpt','Sha1Opt','Sha256Opt']:
            result.add(ROOT/('C/'+n+'.c'))
    return sorted(result)

def run(command):
    p = subprocess.run(command, cwd=ROOT, stdout=subprocess.PIPE, stderr=subprocess.STDOUT, text=True)
    if p.returncode:
        raise RuntimeError(p.stdout)
    return p.stdout

def mingw_cxx_headers():
    """Cross C++ headers are not auto-discovered for ARM64 on macOS."""
    compiler = shutil.which('x86_64-w64-mingw32-g++')
    if not compiler:
        return []
    result = subprocess.run([compiler, '-E', '-x', 'c++', '-v', '-'], input='',
                            text=True, stdout=subprocess.PIPE, stderr=subprocess.PIPE)
    headers = []
    searching = False
    for line in result.stderr.splitlines():
        if '#include <...> search starts here:' in line:
            searching = True
            continue
        if 'End of search list.' in line:
            break
        path = Path(line.strip())
        if searching and path.is_dir() and ('c++' in str(path) or (path / 'new').is_file()):
            headers.append(path)
    return headers

def compile_source(source, out, overlay, clang, sdk, builtin_codecs=False, cxx_headers=()):
    name = str(source.relative_to(ROOT)).replace('/', '__')
    ir = out / (name + '.ll')
    obj = out / (name + '.o')
    dep = out / (name + '.d')
    # No Z7_SDL: these are the original Win32 classes, not the prototype wrappers.
    triple='aarch64-w64-windows-gnu' if platform.machine().lower() in ('arm64','aarch64') else 'x86_64-w64-windows-gnu'
    flags = ['--target='+triple, '-I' + str(overlay), '-isystem', str(sdk),
             '-DUNICODE', '-D_UNICODE', '-DZ7_LANG', '-DZ7_EXTERNAL_CODECS', '-DZ7_NATIVE_POSIX',
             '-DZ7_DEVICE_FILE', '-O1', '-Wno-nonportable-include-path',
             '-Wno-pragma-pack', '-S', '-emit-llvm', '-MMD', '-MF', str(dep)]
    if builtin_codecs:
        flags.remove('-DZ7_EXTERNAL_CODECS')
    if source.name == 'AboutDialog.cpp':
        flags += ['-I' + str(out)]
    if source.suffix == '.cpp':
        flags += ['-std=c++17']
        for header in cxx_headers:
            flags += ['-isystem', str(header)]
    stamp=out/(name+'.recipe')
    native_flags=['-mmacosx-version-min='+os.environ['MACOSX_DEPLOYMENT_TARGET']] if platform.system()=='Darwin' and os.environ.get('MACOSX_DEPLOYMENT_TARGET') else []
    recipe=hashlib.sha256((repr(flags)+repr(native_flags)+str(Path(__file__).stat().st_mtime_ns)).encode()).hexdigest()
    if obj.exists() and dep.exists() and stamp.exists() and stamp.read_text()==recipe:
        deps=shlex.split(dep.read_text().replace('\\\n',' ').split(':',1)[1])
        if all(Path(p).exists() and Path(p).stat().st_mtime_ns<=obj.stat().st_mtime_ns for p in deps):
            return str(obj)
    run([clang, *flags, str(source), '-o', str(ir)])
    body = ir.read_text()
    # Use the same Itanium C++ exception model with the Linux unwinder.
    body = body.replace('__gxx_personality_seh0', '__gxx_personality_v0')
    if platform.system() == 'Darwin':
        # Mach-O coalesces linkonce/weak symbols without COFF COMDAT groups.
        body = re.sub(r'^\$[^\n]+ = comdat [^\n]+\n', '', body, flags=re.M)
        body = re.sub(r'(?:,[ \t]*)?\bcomdat(?:\([^\n)]*\))?[ \t]*', '', body)
        body = re.sub(r'\b(?:dllimport|dllexport)\s+', '', body)
    for name in ['wcslen','wcscmp','wcsstr']:
        body=body.replace('@'+name+'(', '@z7_'+name+'(')
    ir.write_text(body)
    run([clang, '-c', '-x', 'ir', str(ir), '-o', str(obj), '-Wno-override-module','-fPIC',*native_flags])
    stamp.write_text(recipe)
    return str(obj)

def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--bundle',choices=['gui','worker','codecs'],default='gui')
    parser.add_argument('--output', type=Path, default=ROOT / 'build/original-gui')
    parser.add_argument('--sdk', type=Path, default=Path('/usr/x86_64-w64-mingw32/include'))
    parser.add_argument('--prepare-sdk',action='store_true')
    parser.add_argument('--manifest-only',action='store_true')
    parser.add_argument('--cmake-manifest',type=Path)
    parser.add_argument('--jobs', type=int, default=4)
    args = parser.parse_args()
    if args.cmake_manifest:
        args.cmake_manifest.write_text('set(Z7_ORIGINAL_SOURCES\n'+''.join('  "'+p.as_posix()+'"\n' for p in sources(args.bundle))+')\n')
        return 0
    if args.manifest_only:
        print(json.dumps([str(p.relative_to(ROOT)) for p in sources(args.bundle)],indent=2));return 0
    clang = shutil.which('clang')
    if (not clang and not args.prepare_sdk) or not (args.sdk / 'windows.h').exists():
        parser.error('Clang and the MinGW x86-64 headers are required')
    out = args.output.resolve()
    out.mkdir(parents=True, exist_ok=True)
    overlay = out / 'sdk-case'
    overlay.mkdir(exist_ok=True)
    # Windows SDK includes are case-insensitive; Linux paths are not.
    for file in (ROOT / 'CPP').rglob('*'):
        if file.suffix not in ('.h', '.cpp', '.rc'):
            continue
        for name in re.findall(r'#\s*include\s*<([^>]+)>', file.read_text(errors='replace')):
            target = args.sdk / name.lower()
            dest = overlay / name
            if target.is_file() and not dest.exists():
                dest.parent.mkdir(parents=True, exist_ok=True)
                dest.symlink_to(target.resolve())
    if args.prepare_sdk:
        return 0
    write_header(out / "7zBuildDate.h")
    selected = sources(args.bundle)
    cxx_headers = mingw_cxx_headers() if platform.system() == 'Darwin' else []
    builtin_codecs = os.environ.get('Z7_BUILTIN_CODECS') == '1'
    manifest = {'builtin_codecs': builtin_codecs, 'sources': [str(p.relative_to(ROOT)) for p in selected], 'objects': [], 'failures': {}}
    with ThreadPoolExecutor(max_workers=args.jobs) as pool:
        futures = {pool.submit(compile_source, p, out, overlay, clang, args.sdk, builtin_codecs, cxx_headers): p for p in selected}
        for count, future in enumerate(as_completed(futures), 1):
            source = str(futures[future].relative_to(ROOT))
            try:
                manifest['objects'].append(future.result())
            except Exception as error:
                manifest['failures'][source] = str(error)
                print(f'FAIL {source}: {error}', file=sys.stderr)
            if count % 20 == 0 or count == len(selected):
                print(f'{count}/{len(selected)} original translation units processed', flush=True)
    (out / 'manifest.json').write_text(json.dumps(manifest, indent=2))
    if manifest['objects']:
        symbols = run([shutil.which('llvm-nm') or shutil.which('nm'), '--undefined-only', *manifest['objects']])
        (out / 'undefined-symbols.txt').write_text(symbols)
    print(f"ELF objects: {len(manifest['objects'])}; failures: {len(manifest['failures'])}")
    return bool(manifest['failures'])

if __name__ == '__main__':
    sys.exit(main())
