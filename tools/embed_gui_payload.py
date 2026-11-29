#!/usr/bin/env python3
"""Generate an ELF assembly payload containing the separate worker and assets."""
import hashlib, struct
from pathlib import Path
ROOT=Path(__file__).resolve().parents[1]
def generate(out):
    files=[('7zG',out/'worker/7zG',0o700)]
    for name in ('7z-ui.ttf','7z-uib.ttf'):files.append((name,ROOT/'CPP/Windows/SDL/Resources'/name,0o600))
    for folder in ('Lang','Help'):
        base=ROOT/'CPP/7zip/UI'/folder
        files += [(folder+'/'+p.relative_to(base).as_posix(),p,0o600) for p in sorted(base.rglob('*')) if p.is_file()]
    files += [('Licenses/7zip/'+p.relative_to(ROOT/'DOC').as_posix(),p,0o600) for p in sorted((ROOT/'DOC').rglob('*')) if p.is_file()]
    files += [('Licenses/Winbox-NOTICE',ROOT/'CPP/Windows/SDL/Winbox/NOTICE',0o600),('Licenses/Resources-NOTICE.txt',ROOT/'CPP/Windows/SDL/Resources/NOTICE.txt',0o600)]
    payload=out/'standalone-payload.bin'
    with payload.open('wb') as stream:
        stream.write(b'Z7PK1\0\0\0')
        for name,file,mode in files:
            path=name.encode();data=file.read_bytes();stream.write(struct.pack('<IIQ',len(path),mode,len(data)));stream.write(path);stream.write(data)
        stream.write(bytes(16))
    identifier=hashlib.sha256(payload.read_bytes()).hexdigest()
    assembly=out/'standalone-payload.S'
    assembly.write_text('.section .rodata\n.global z7_payload_start\n.global z7_payload_end\nz7_payload_start:\n.incbin "'+payload.as_posix()+'"\nz7_payload_end:\n')
    return assembly,identifier
