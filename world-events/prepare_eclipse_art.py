"""Compile newly drawn raid poses onto native timed combat frames."""
from PIL import Image,ImageOps
import struct
from archive import SRC,ROOT,entries,decode
from prepare_legend_combat_art import build_animation,ART

def main():
    sheet=Image.open(ROOT/'eclipse_raid.png').convert('RGBA')
    assert sheet.getchannel('A').getextrema()==(0,255)
    poses=[]
    for i in range(3):
        cell=sheet.crop((i*sheet.width//3,0,(i+1)*sheet.width//3,sheet.height))
        poses.append(cell.crop(cell.getchannel('A').getbbox()))
    pak=(SRC/'Machine.pak').read_bytes()
    directory={n.lower():(f,o,s) for n,f,o,s,_ in entries(pak)}
    for facing in 'fb':
        for action in ('std','sht'):
            name=f'tkk{facing}{action}.nr2'
            flag,offset,size=directory[name];stock=pak[offset:offset+size]
            if flag:stock=decode(stock)
            count=struct.unpack_from('<I',stock,4)[0];pack=52+144*count
            headers=[];images=[]
            for pose in (poses[:2] if action=='std' else poses[2:]):
                if facing=='f':pose=ImageOps.mirror(pose)
                muzzle=(pose.width*(.83 if facing=='f' else .17),pose.height*.24)
                blob,_=build_animation(stock,pose,muzzle)
                headers.append(blob[:pack+8]);images.append(blob[pack+12:])
            header=bytearray(headers[0])
            for j in range(count):
                idx=j%len(images);pos=52+144*j
                header[pos:pos+144]=headers[idx][pos:pos+144]
                struct.pack_into('<I',header,pos,idx)
            struct.pack_into('<I',header,pack+4,len(images))
            offsets=[];cursor=len(images)*4
            for data in images:offsets.append(cursor);cursor+=len(data)
            (ART/('eclipse-'+name)).write_bytes(header+struct.pack('<'+'I'*len(images),*offsets)+b''.join(images))
if __name__=='__main__':main()
