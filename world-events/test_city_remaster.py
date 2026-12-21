from PIL import Image, ImageDraw
from test_forum_art import verify_map, composite
from interface_skin import font, MAP_UI
from archive import ROOT
from city_remaster import maps, city


if __name__ == '__main__':
    count=changed=0
    examples=('카란토.map','블랙크로우용병단.map','언더힐.map','레이크데빌용병단.map')
    sheet=Image.new('RGB',(1296,3*346),'#0c1720')
    draw=ImageDraw.Draw(sheet)
    row=0
    for name,original in maps():
        new=city(original)
        changed+=verify_map(name,original,new)
        count+=1
        if row>=3 or name not in examples:
            continue
        for i,scene in enumerate((original,new)):
            im=composite(name,scene).convert('RGB')
            left=(im.width-640)//2
            sheet.paste(im.crop((left,55,left+640,365)), (4+i*648,32+row*346))
            draw.text((14+i*648,4+row*346),name[:-4]+('   /   리마스터' if i else '   /   원본'),font=font(16),fill='#edc977')
        row+=1
    assert count+len(MAP_UI)==83
    if row:sheet.crop((0,0,1296,row*346)).save(ROOT.parent/'checks/city-remaster.png')
    print('PASS',count,'cities',changed,'animation frames changed; all masks and gameplay records preserved')
