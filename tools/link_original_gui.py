#!/usr/bin/env python3
"""Generate typed Win32 entry thunks for the original LLVM modules and link ELF."""
import argparse,json,re,subprocess,platform,shutil,os
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
parser=argparse.ArgumentParser(description=__doc__)
parser.add_argument('--bundle',choices=['gui','worker','codecs'],default='gui')
parser.add_argument('--output',type=Path,default=ROOT/'build/original-gui')
args=parser.parse_args()
out=args.output.resolve()
native_cxx=os.environ.get('Z7_NATIVE_CXX','clang++')
manifest=json.loads((out/'manifest.json').read_text())
if manifest['failures']:
 raise SystemExit('Original source compilation has failures; refusing to link stale objects')
objects=list(manifest['objects'])
if manifest.get('builtin_codecs') and args.bundle!='codecs':
 codec_dir=(out.parent if args.bundle=='worker' else out)/'codecs'
 codec_manifest=json.loads((codec_dir/'manifest.json').read_text())
 if codec_manifest['failures']:raise SystemExit('Codec compilation failed')
 common={Path(p).name for p in objects}
 # Original static GUI owns RegisterArc/GUIDs; DLL export modules must not
 # introduce a second registry or a second copy of interface identifiers.
 dll_exports={'CPP__7zip__Archive__ArchiveExports.cpp.o','CPP__7zip__Archive__DllExports2.cpp.o','CPP__7zip__Compress__CodecExports.cpp.o'}
 objects += [p for p in codec_manifest['objects'] if Path(p).name not in common and Path(p).name not in dll_exports]
skip={'malloc','free','realloc','atexit','memcpy','memmove','memset','memcmp','strcmp','strlen','strstr','strchr','strrchr','strncmp','strncpy','memchr','srand','rand'}
provided=set()
for p in [Path(o).with_suffix('.ll') for o in objects]:
 if p.name=='win32-thunks.ll':continue
 provided.update(re.findall(r'^define\b.*?@([\w]+)\(',p.read_text(),re.M))
functions={}
for p in [Path(o).with_suffix('.ll') for o in objects]:
 if p.name=='win32-thunks.ll':continue
 for line in p.read_text().splitlines():
  m=re.match(r'declare\s+.*?\b(void|i\d+|ptr)\s+@([\w]+)\((.*?)\)',line)
  if not m:continue
  ret,name,params=m.groups()
  if name in provided or name.startswith('_Z') or name.startswith('__') or name in skip:continue
  types=[re.match(r'(ptr|i\d+)\b',x.strip()).group(1) for x in params.split(',') if x.strip()]
  functions[name]=(ret,types)
lines=['declare i64 @z7_api(ptr, i32, ptr)']
for name,(ret,types) in sorted(functions.items()):
 # Keep UTF-16 libc helpers private to the Windows source ABI.
 symbol=name
 api=name[3:] if name.startswith('z7_wcs') else name
 text=api.encode()+b'\0'
 lines+=['@name_'+name+' = private constant ['+str(len(text))+' x i8] c"'+api+'\\00"']
 lines+=['define '+ret+' @'+symbol+'('+', '.join(t+' %a'+str(i) for i,t in enumerate(types))+') {']
 lines+=['  %args = alloca ['+str(max(1,len(types)))+' x i64]']
 for i,t in enumerate(types):
  v='%a'+str(i)
  if t!='i64':
   lines+=['  %v'+str(i)+' = '+('ptrtoint' if t=='ptr' else 'zext')+' '+t+' '+v+' to i64'];v='%v'+str(i)
  lines+=['  %p'+str(i)+' = getelementptr i64, ptr %args, i64 '+str(i),'  store i64 '+v+', ptr %p'+str(i)]
 lines+=['  %r = call i64 @z7_api(ptr @name_'+name+', i32 '+str(len(types))+', ptr %args)']
 if ret=='void':lines+=['  ret void']
 elif ret=='i64':lines+=['  ret i64 %r']
 else:lines+=['  %result = '+('inttoptr' if ret=='ptr' else 'trunc')+' i64 %r to '+ret,'  ret '+ret+' %result']
 lines+=['}']
(out/'win32-thunks.ll').write_text('\n'.join(lines)+'\n')
subprocess.run(['clang','-c',str(out/'win32-thunks.ll'),'-o',str(out/'win32-thunks.o'),'-Wno-override-module'],check=True)
if args.bundle=='codecs':
 library=out/('7z.dylib' if platform.system()=='Darwin' else '7z.so')
 subprocess.run([native_cxx,'-shared','-o',str(library),*objects,str(out/'win32-thunks.o'),*(['-Wl,-undefined,dynamic_lookup'] if platform.system()=='Darwin' else ['-Wl,-Bsymbolic'])],check=True)
 print(library)
 raise SystemExit(0)
# Dynamic GetProcAddress queries for system APIs resolve to these same typed
# native thunks, never to a Windows DLL or an untyped universal trampoline.
lookup=out/'native_api_lookup.c'
lookup.write_text('#include <string.h>\n'+''.join('extern void '+name+'(void);\n' for name in sorted(functions))+'static const struct {const char *name;void *address;} entries[] = {\n'+''.join('{"'+(name[3:] if name.startswith('z7_wcs') else name)+'",(void*)&'+name+'},\n' for name in sorted(functions))+'};\nvoid *z7_lookup_api(const char *name){for(unsigned i=0;i<sizeof entries/sizeof *entries;i++)if(!strcmp(name,entries[i].name))return entries[i].address;return 0;}\n')
# Compile the original RC file, including its menus, dialogs and bitmap resources.
resource=out/'resource.o'
wrapper=out/'native-resource.rc'
wrapper.write_text('#include "'+str(ROOT/'CPP/7zip/Bundles/Fm/resource.rc')+'"\n#include "'+str(ROOT/'CPP/Windows/SDL/Resources/stock.rc')+'"\n')
subprocess.run(['x86_64-w64-mingw32-windres','-I',str(out/'sdk-case'),'-O','coff',str(wrapper),str(resource)],cwd=ROOT/'CPP/7zip/Bundles/Fm',check=True,stdout=subprocess.DEVNULL,stderr=subprocess.PIPE)
subprocess.run(['x86_64-w64-mingw32-ld','-shared','--entry','0',str(resource),'-o',str(out/'resource-image.bin')],check=True)
payload=(out/'resource-image.bin').read_bytes()
embedded=out/'embedded_resources.c'
embedded.write_text('#include <stddef.h>\nconst unsigned char z7_resources[] = {\n'+''.join(','.join(str(b) for b in payload[i:i+32])+',\n' for i in range(0,len(payload),32))+'};\nconst size_t z7_resources_size = sizeof z7_resources;\n')
static_runtime=os.environ.get('Z7_STATIC_RUNTIME')=='1'
flags=subprocess.check_output(['pkg-config',*(['--static'] if static_runtime else []),'--cflags','--libs','sdl3','cairo','cairo-ft','freetype2'],text=True).split()
if static_runtime:flags+=['-static']
if platform.system()=='Darwin':
 flags+=['-Werror=unguarded-availability-new']
 if os.environ.get('Z7_MACOS_DEPS'):flags+=['-Wl,-rpath,'+str(Path(os.environ['Z7_MACOS_DEPS'])/'lib')]
vendor=ROOT/'CPP/Windows/SDL/Winbox'
sources=[embedded,lookup,ROOT/'CPP/Windows/SDL/NativeBridge.c']+[vendor/(name+'.c') for name in ['host','ui','threads','process','network','crt','wallpaper_image']]
payload_object=None
if args.bundle=='gui' and os.environ.get('Z7_SINGLE_BINARY')=='1':
 from embed_gui_payload import generate
 assembly,identifier=generate(out)
 payload_object=out/'standalone-payload.o'
 subprocess.run(['clang','-c',str(assembly),'-o',str(payload_object)],check=True)
 flags+=['-DZ7_SINGLE_BINARY','-DZ7_BUNDLE_ID="'+identifier+'"','-Wl,-z,noexecstack']
if args.bundle=='worker':flags+=['-DZ7_GUI_WORKER']
runtime=[str(payload_object)] if payload_object else []
for source in sources:
 target=out/(source.stem+'.runtime.o')
 subprocess.run(['clang','-c','-O1','-g',str(source),'-o',str(target),*flags,'-Wno-unused-command-line-argument'],check=True)
 runtime.append(str(target))
subprocess.run([native_cxx,'-Wl,-export_dynamic' if platform.system()=='Darwin' else '-rdynamic','-o',str(out/('7zG' if args.bundle=='worker' else '7zFM-original')),*objects,str(out/'win32-thunks.o'),*runtime,*flags,'-lm','-lpthread',*(['-liconv'] if platform.system()=='Darwin' else ['-ldl'])],check=True)
for directory in ['Lang','Help']:
 shutil.copytree(ROOT/'CPP/7zip/UI'/directory,out/directory,dirs_exist_ok=True)
for name in ['7z-ui.ttf','7z-uib.ttf']:
 shutil.copyfile(ROOT/'CPP/Windows/SDL/Resources'/name,out/name)
print(out/('7zG' if args.bundle=='worker' else '7zFM-original'))
