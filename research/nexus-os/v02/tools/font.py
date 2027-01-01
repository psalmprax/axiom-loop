"""Rasterize licensed DejaVu Sans into a small self-describing alpha atlas."""
from PIL import Image,ImageFont,ImageDraw
from pathlib import Path
import argparse,struct

def make(out,fontdir):
    data=bytearray();fonts=[('DejaVuSans.ttf',14),('DejaVuSans.ttf',16),('DejaVuSans-Bold.ttf',20),('DejaVuSans-Bold.ttf',28),('DejaVuSansMono.ttf',14)]
    meta=bytearray()
    for name,size in fonts:
        f=ImageFont.truetype(str(fontdir/name),size);ascent,descent=f.getmetrics();meta+=struct.pack('<HH',ascent,descent)
        for c in range(32,127):
            ch=chr(c);box=f.getbbox(ch,anchor='ls');x,y,r,b=box;w,h=max(0,r-x),max(0,b-y)
            if w and h:
                im=Image.new('L',(w,h));ImageDraw.Draw(im).text((-x,-y),ch,font=f,anchor='ls',fill=255);bitmap=im.tobytes()
            else:bitmap=b''
            meta+=struct.pack('<bbBBHI',x,y,w,h,round(f.getlength(ch)*64),len(data));data+=bitmap
    out.write_bytes(b'NXFONT02'+struct.pack('<I',len(meta))+meta+data)
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('out',type=Path);p.add_argument('--fontdir',type=Path,default=Path('/usr/share/fonts/truetype/dejavu'));a=p.parse_args();make(a.out,a.fontdir)
