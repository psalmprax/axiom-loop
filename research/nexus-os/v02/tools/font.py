"""Rasterize OFL Inter and licensed DejaVu Sans Mono into native alpha atlas."""
from PIL import Image,ImageFont,ImageDraw
from pathlib import Path
import argparse,struct,base64,gzip

def make(out,interdir,monodir,compressed=False):
    data=bytearray();fonts=[(interdir/'Inter_400Regular.ttf',18),(interdir/'Inter_400Regular.ttf',22),
        (interdir/'Inter_700Bold.ttf',28),(interdir/'Inter_700Bold.ttf',44),(monodir/'DejaVuSansMono.ttf',18),
        (interdir/'Inter_700Bold.ttf',56),(interdir/'Inter_400Regular.ttf',15),(interdir/'Inter_700Bold.ttf',22)]
    meta=bytearray()
    for path,size in fonts:
        f=ImageFont.truetype(str(path),size);ascent,descent=f.getmetrics();meta+=struct.pack('<HH',ascent,descent)
        for c in range(32,127):
            ch=chr(c);box=f.getbbox(ch,anchor='ls');x,y,r,b=box;w,h=max(0,r-x),max(0,b-y)
            if w and h:
                im=Image.new('L',(w,h));ImageDraw.Draw(im).text((-x,-y),ch,font=f,anchor='ls',fill=255);bitmap=im.tobytes()
            else:bitmap=b''
            meta+=struct.pack('<bbBBHI',x,y,w,h,round(f.getlength(ch)*64),len(data));data+=bitmap
    raw=b'NXFONT02'+struct.pack('<I',len(meta))+meta+data
    out.write_bytes(base64.b64encode(gzip.compress(raw,mtime=0))+b'\n' if compressed else raw)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('out',type=Path);p.add_argument('--interdir',type=Path,default=Path('/usr/share/fonts/truetype/artifacts/inter'));p.add_argument('--monodir',type=Path,default=Path('/usr/share/fonts/truetype/dejavu'));p.add_argument('--base64-gzip',action='store_true');a=p.parse_args();make(a.out,a.interdir,a.monodir,a.base64_gzip)
