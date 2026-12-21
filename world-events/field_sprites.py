"""Build native-palette road sprites from the local game and Rework battle art."""
from PIL import Image, ImageDraw
from archive import ROOT, SRC, entries, decode
from interface_skin import PAL, font, frames

SIZE = 56, 40
BOSSES = ('eclipse-tkkf', 'raid0-tkhf', 'raid1-pkhf', 'raid2-tkkf')
RAID_SIZE = 96, 72


def raid_field_pose(index):
    from legend_combat_art import raid_pose
    flying = index == 2
    image = raid_pose(index, 'f', 'std', (94, 62 if flying else 70))
    origin = RAID_SIZE[0]//2 - image.width//2, (62 if flying else 71) - image.height
    return image, origin, (22, 65 if flying else 61, 73, 71)


def raid_sprites():
    from prepare_boss_facing_art import rle
    import struct
    for index in range(len(BOSSES)):
        image, origin, shadow = raid_field_pose(index)
        unit = sprite(b'_RLE' + struct.pack('<II', 1, 4) + rle(image))
        out = Image.new('L', RAID_SIZE)
        ImageDraw.Draw(out).ellipse(shadow, fill=254)
        out.paste(unit, origin, unit.point(lambda p: 255 if p else 0))
        yield out


def raid_header():
    # Omit transparent row margins. Paint and hit testing read the same ink.
    data, offsets = bytearray(), [0]
    w, h = RAID_SIZE
    for img in raid_sprites():
        for y in range(h):
            row = img.crop((0, y, w, y+1)).tobytes()
            data.append(w - len(row.lstrip(b'\0')))
            data.extend(row.strip(b'\0'))
            offsets.append(len(data))
    assert len(data) < 65536
    return f"""
#define RAID_W {w}
#define RAID_H {h}
static const unsigned short raid_offsets[] = {{{','.join(map(str, offsets))}}};
static const unsigned char raid_pixels[] = {{{','.join(map(str, data))}}};
static unsigned char raid_ink(int model,int y,int x){{
    int i=model*RAID_H+y,start=raid_offsets[i],at=x-raid_pixels[start]+start+1;
    return at>start&&at<raid_offsets[i+1]?raid_pixels[at]:0;
}}
"""


def sprite(data, frame=0):
    data = data[data.index(b'_RLE'):]
    size, runs = list(frames(data))[frame]
    pixels = bytearray(size[0] * size[1])
    for pos, x, length in runs:
        # Only uncovered pixels are transparent. Keep black painted areas dark.
        pixels[x:x+length] = data[pos:pos+length].replace(b'\0', b'\xfe')
    return Image.frombytes('L', size, bytes(pixels))


def stock(archive, names, motion=False):
    from unit_remaster import remaster
    data = (SRC / archive).read_bytes()
    result = {}
    for name, packed, start, length, _ in entries(data):
        if name[:-4] in names and name.endswith('.nr2'):
            chunk = data[start:start+length]
            block = remaster(name, bytes(decode(chunk)) if packed else chunk)
            if motion:
                count = len(list(frames(block[block.index(b'_RLE'):])))
                result[name[:-4]] = [sprite(block,i % count) for i in range(4)]
            else:
                result[name[:-4]] = sprite(block)
    return result


def place(out, img, center=28, bottom=40):
    x, y = center - img.width // 2, bottom - img.height
    assert x >= 0 and y >= 0 and x + img.width <= out.width and bottom <= out.height
    out.paste(img, (x, y), img.point(lambda p: 255 if p else 0))


def field(img, flying=False, shadow=False):
    out = Image.new('L', SIZE)
    img = img.copy()
    img.thumbnail((56, 32 if flying else 40), Image.Resampling.NEAREST)
    if shadow:
        ImageDraw.Draw(out).ellipse((11, 34, 44, 39), fill=254)
    place(out, img, bottom=32 if flying else 40)
    return out


def sprites():
    world = stock('World.pak', ('mcha3std', 'mchd3std', 'aird3std', 'mchc3std',
                                'mchi3std', 'airb3std', 'mina3wlk', 'mina4std', 'boba3std', 'mchh3std'))
    trucks = stock('Machine.pak', ('tkffstd', 'tkafstd'))
    art = [field(world[name]) for name in ('mcha3std', 'mchd3std', 'aird3std')]
    for name in BOSSES:
        from legend_combat_art import combat_sprite
        unit = sprite(combat_sprite(name + 'std.nr2'))
        art.append(field(unit, flying=name == 'raid1-pkhf', shadow=True))

    art.extend(field(trucks[name]) for name in ('tkffstd', 'tkafstd'))
    tour = Image.new('L', SIZE)
    truck = trucks['tkafstd'].resize((43, 30), Image.Resampling.NEAREST)
    place(tour, truck, 22, 34)
    place(tour, world['mina3wlk'], 44)
    stage = Image.new('L', SIZE)
    place(stage, world['mina4std'], 18, 38)
    place(stage, world['mina4std'], 38)
    draw = ImageDraw.Draw(stage)
    for dx, dy, color in ((1, 1, 95), (0, 0, 210)):
        draw.line((26+dx, 8+dy, 26+dx, 2+dy, 32+dx, dy, 32+dx, 6+dy), color)
        for x, y in ((24+dx, 8+dy), (30+dx, 6+dy)):
            draw.ellipse((x-1, y-1, x+2, y+1), color)
    art.extend((tour, stage))
    art.extend(field(world[name]) for name in ('mchc3std', 'mchi3std', 'airb3std'))
    assert len(art) == len({im.tobytes() for im in art}) == 14
    return art, (world['boba3std'], world['mchh3std'])


# Shared by the engine and the briefing cards. Match the battle army type.
COMPANY_MODELS = (0, 11, 12, 2, 1, 12, 11, 1)
COMPANY_COLOURS = (210, 126, 144, 109, 51, 136, 34, 213)


def field_cards(payload):
    from interface_skin import metal, label
    from ruin_guardians import RAIDS
    art, _ = sprites()
    width, height = 218, 172
    def source(idx):
        pos = 16 + idx * width * height
        frame = Image.frombytes("P", (width, height), bytes(payload[pos:pos+width*height]))
        frame.putpalette(PAL)
        return frame
    def compose(idx, model, heading, detail, accent):
        card = source(idx)
        d = ImageDraw.Draw(card)
        metal(d, (0, 130, 217, 171), on=True)
        d.rectangle((4, 134, 213, 167), fill=95)
        d.line((66, 134, 66, 167), fill=247)
        d.line((67, 134, 67, 167), fill=242)
        d.line((73, 151, 207, 151), fill=151)
        unit = art[model].copy()
        unit.thumbnail((54, 31), Image.Resampling.NEAREST)
        card.paste(unit, (35-unit.width//2, 166-unit.height), unit.point(lambda v:255 if v else 0))
        d.rectangle((6, 136, 8, 164), fill=accent)
        label(card, 140, 142, heading, 13, 210)
        label(card, 140, 159, detail, 12, 208)
        return card.tobytes()
    for phase in range(3):
        for i, model in enumerate(COMPANY_MODELS):
            raid = RAIDS[11+i]
            assert raid.profile == 32+i and (raid.army_type == 2) == (model == 2)
            count = len(raid.machines)
            arm = f"항공 {count}기" if raid.army_type == 2 else f"전차 {count}대"
            status = (f"{arm}   보병 {len(raid.foot)}명" if raid.foot else arm,
                      "포룸 감옥  ·  수감", "주점  ·  영입 가능")[phase]
            yield compose(48+i, model, raid.title, status, COMPANY_COLOURS[i])
    for idx, model, title, detail in ((84,8,"독립 상단","교역 노선"),(85,7,"독립 수송대","수송 노선"),
                                      (86,9,"순회 공연단","공연 일정"),(86,10,"순회 공연단","현지 공연")):
        yield compose(idx, model, title, detail, 210)


def motion_frames():
    # Reuse the native tread, propeller and step cycles, one pose per 120 ms.
    # The westward views mirror the three eastward ones.
    names = [f'{unit}{face}wlk' for face in range(5)
             for unit in ('mcha','mchd','aird','mchc','mchi')]
    poses = stock('World.pak', names + ['mina3wlk','mina4wlk'], True)
    frames = [field(pose) for name in names for pose in poses[name]]
    truck = stock('Machine.pak',('tkafstd',))['tkafstd'].resize((43,30),Image.Resampling.NEAREST)
    for step in range(4):
        out=Image.new('L', SIZE)
        place(out, truck, 22, 34)
        place(out, poses['mina3wlk'][step], 44)
        frames.append(out)
    for step in range(4):
        out=Image.new('L', SIZE)
        place(out,poses['mina4wlk'][step],16,38)
        place(out,poses['mina4wlk'][(step+2)%4],40,40)
        d=ImageDraw.Draw(out)
        x,y=(26,28,30,28)[step],(4,2,1,2)[step]
        d.line((x,y+6,x,y,x+4,y,x+4,y+5),210)
        d.ellipse((x-3,y+4,x,y+7),210)
        d.ellipse((x+1,y+3,x+4,y+6),208)
        frames.append(out)
    return frames


def aura_header(art):
    # Precompute the distance to each painted hull once. Black ground shadows
    # do not emit light. The engine only looks up palette indices per redraw.
    models = sorted(set(COMPANY_MODELS))
    flares = []
    # Three spare palette codes carry the glow only in otherwise transparent
    # pixels. Keep .rework within the original patch's reserved section.
    used = set().union(*(set(im.tobytes()) for im in art))
    base = next(v for v in range(1,254) if not used.intersection((v,v+1,v+2)))
    for model in models + list(range(14,114)):
        im = art[model]
        dist = bytearray(56*40)
        for y in range(40):
            for x in range(56):
                if im.getpixel((x,y)) in (0,254):
                    continue
                for dy in range(max(-3,-y),min(4,40-y)):
                    for dx in range(max(-3,-x),min(4,56-x)):
                        r=dx*dx+dy*dy
                        if r>10:continue
                        at=(y+dy)*56+x+dx
                        dist[at]=max(dist[at],3 if r<=1 else 2 if r<=4 else 1)

        points=[]
        for x in (40,20,48):
            y=next((y for y in range(40) if im.getpixel((x,y)) not in (0,254)),20)
            points.extend((x,max(5,y-3)))
        art[model]=Image.frombytes('L',SIZE,bytes(p or (base+d-1 if d else 0)
                            for p,d in zip(im.tobytes(),dist)))
        flares.append('{'+','.join(map(str,points))+'}')
    def emit_table(name, size, rows):
        return 'static const unsigned char '+name+'[]['+str(size)+']={'+','.join(rows)+'};\n'
    index = [models.index(m) for m in COMPANY_MODELS]
    result = 'static const unsigned char field_glow_ids[]={'+','.join(map(str,index))+'};\n'
    return result+f'#define FIELD_GLOW_BASE {base}\n'+emit_table("field_flares",6,flares)


def header():
    art, _ = sprites()
    art.extend(motion_frames())
    assert len(art)==122
    # Large raid art replaces the four small map icons. Keep card IDs intact.
    art[3:7] = [Image.new('L', SIZE)] * 4
    aura=aura_header(art)
    # Wheels and propellers move independently of the hull. Share identical
    # scanlines across poses and trim the transparent margins to fit .rework.
    offsets, data, models = {}, bytearray(), []
    for im in art:
        pix = im.tobytes()
        rows = []
        for start in range(0,len(pix),56):
            row = pix[start:start+56]
            if row not in offsets:
                offsets[row] = len(data)//2
                data.extend((56-len(row.lstrip(b'\0')),len(row.rstrip(b'\0'))))
                data.extend(row.strip(b'\0'))
                if len(data)%2:data.append(0)
            rows.append(offsets[row])
        models.append('{' + ','.join(map(str,rows)) + '}')
    assert len(data) < 2*65536
    index = ('static const unsigned char field_models[]={'+','.join(map(str,COMPANY_MODELS))+'};\n' +
             'static const unsigned char field_colours[]={'+','.join(map(str,COMPANY_COLOURS))+'};\n')
    return (raid_header()+index+aura+
            'static const unsigned short field_rows[][40]={\n'+',\n'.join(models)+'\n};\n'+
            'static const unsigned char field_data[]={'+','.join(map(str,data))+'};\n')


if __name__ == '__main__':
    art, reference = sprites()
    sheet = Image.new('L', (4*68, 4*56), 22)
    for i, im in enumerate([*reference, *art]):
        place(sheet, im, 34+i%4*68, 52+i//4*56)
    sheet.putpalette(PAL)
    sheet = sheet.resize((sheet.width*3, sheet.height*3), Image.Resampling.NEAREST).convert('RGB')
    paint = ImageDraw.Draw(sheet)
    for i, label in enumerate(('원본 보병', '원본 전차', '경전차', '중전차',
                               '항공기', '일식의 파수기', '붉은 거신', '창공의 심판자',
                               '황제의 유산', '호송대', '교역단', '순회 공연단',
                               '공연 중', '중형 전차', '포격 전차', '전투기')):
        x, y = i%4*204, i//4*168
        paint.rectangle((x, y, x+203, y+29), fill='#292723' if i < 2 else '#1d2a32')
        paint.text((x+102, y+14), label, font=font(15), anchor='mm',
                   fill='#f6d584' if i < 2 else '#fff4ca')
    checks = ROOT.parent / 'checks'
    checks.mkdir(exist_ok=True)
    sheet.save(checks / 'field-sprites.png')
