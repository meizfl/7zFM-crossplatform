#!/usr/bin/env python3
"""Reproduce the LGPL Wine stock-icon source assets from a Wine resource DLL."""
from pathlib import Path
import argparse,struct
class Resources:
 def __init__(self,path):
  self.data=Path(path).read_bytes();d=self.data;pe=struct.unpack_from('<I',d,0x3c)[0];optional=pe+24
  size=struct.unpack_from('<H',d,pe+20)[0];count=struct.unpack_from('<H',d,pe+6)[0]
  self.sections=[struct.unpack_from('<IIII',d,optional+size+40*i+8) for i in range(count)]
  rva=struct.unpack_from('<I',d,optional+(112 if struct.unpack_from('<H',d,optional)[0]==0x20b else 96)+16)[0]
  self.root=self.offset(rva)
 def offset(self,rva):
  for virtual_size,va,raw_size,raw in self.sections:
   if va<=rva<va+max(virtual_size,raw_size):return raw+rva-va
  raise ValueError('Resource RVA outside PE sections')
 def entries(self,directory):
  d=self.data;at=self.root+directory;count=sum(struct.unpack_from('<HH',d,at+12))
  return [struct.unpack_from('<II',d,at+16+8*i) for i in range(count)]
 def get(self,type_id,item_id):
  directory=0
  for key in (type_id,item_id):
   values=dict(self.entries(directory));directory=values[key]&0x7fffffff
  leaf=self.entries(directory)[0][1];rva,size=struct.unpack_from('<II',self.data,self.root+leaf);at=self.offset(rva)
  return self.data[at:at+size]
 def ico(self,group_id):
  group=self.get(14,group_id);count=struct.unpack_from('<H',group,4)[0];entries=[];images=[];offset=6+16*count
  for i in range(count):
   entry=group[6+14*i:6+14*(i+1)];icon_id=struct.unpack_from('<H',entry,12)[0];image=self.get(3,icon_id)
   entries.append(entry[:12]+struct.pack('<I',offset));images.append(image);offset+=len(image)
  return group[:6]+b''.join(entries)+b''.join(images)
if __name__=='__main__':
 parser=argparse.ArgumentParser(description=__doc__);parser.add_argument('shell32');parser.add_argument('comctl32');parser.add_argument('output',type=Path);args=parser.parse_args();args.output.mkdir(parents=True,exist_ok=True)
 shell=Resources(args.shell32)
 for name,group in [('file',1),('folder',4),('folder-open',5)]:
  (args.output/(name+'.ico')).write_bytes(shell.ico(group))
 common=Resources(args.comctl32)
 print('Common-control bitmap IDs:',[i for i,_ in common.entries(dict(common.entries(0))[2]&0x7fffffff)])
 for i in [124]:
  try:
   dib=common.get(2,i);header_size=struct.unpack_from('<I',dib)[0];bits=struct.unpack_from('<H',dib,14)[0];colors=struct.unpack_from('<I',dib,32)[0] or ((1<<bits) if bits<=8 else 0);offset=14+header_size+colors*4
   (args.output/'view-small.bmp').write_bytes(struct.pack('<HIHHI',0x4d42,14+len(dib),0,0,offset)+dib)
  except KeyError:pass
