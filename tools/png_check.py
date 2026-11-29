"""Minimal PNG reader for RGB/RGBA screenshot regressions (stdlib only)."""
import struct,zlib

def png_rows(path):
    data=path.read_bytes();assert data[:8]==b'\x89PNG\r\n\x1a\n';cursor=8;compressed=b''
    while cursor<len(data):
        size=struct.unpack_from('>I',data,cursor)[0];kind=data[cursor+4:cursor+8];body=data[cursor+8:cursor+8+size];cursor+=size+12
        if kind==b'IHDR':width,height,depth,color,_,_,interlace=struct.unpack('>IIBBBBB',body);assert depth==8 and color in (2,6) and not interlace
        if kind==b'IDAT':compressed+=body
    channels=4 if color==6 else 3;stride=width*channels;raw=zlib.decompress(compressed);previous=bytearray(stride);rows=[]
    for y in range(height):
        kind=raw[y*(stride+1)];row=bytearray(raw[y*(stride+1)+1:(y+1)*(stride+1)])
        for x in range(stride):
            left=row[x-channels] if x>=channels else 0;up=previous[x];ul=previous[x-channels] if x>=channels else 0
            if kind==1:prediction=left
            elif kind==2:prediction=up
            elif kind==3:prediction=(left+up)//2
            elif kind==4:
                estimate=left+up-ul;dl,du,dul=abs(estimate-left),abs(estimate-up),abs(estimate-ul);prediction=left if dl<=du and dl<=dul else up if du<=dul else ul
            else:assert kind==0;prediction=0
            row[x]=(row[x]+prediction)&255
        rows.append(row);previous=row
    return width,height,channels,rows

