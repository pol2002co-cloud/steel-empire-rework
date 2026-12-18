"""Build native-palette road sprites from the local game and Rework battle art."""
from PIL import Image, ImageDraw
from archive import ROOT, SRC, entries, decode
from interface_skin import PAL, font, frames

SIZE = 56, 40
BOSSES = ('eclipse-tkkf', 'raid0-tkhf', 'raid1-pkhf', 'raid2-tkkf')


def sprite(data):
    data = data[data.index(b'_RLE'):]
    size, runs = next(frames(data))
    pixels = bytearray(size[0] * size[1])
    for pos, x, length in runs:
        # Only uncovered pixels are transparent. Keep black painted areas dark.
        pixels[x:x+length] = data[pos:pos+length].replace(b'\0', b'\xfe')
    return Image.frombytes('L', size, bytes(pixels))


def stock(archive, names):
    data = (SRC / archive).read_bytes()
    result = {}
    for name, packed, start, length, _ in entries(data):
        if name[:-4] in names and name.endswith('.nr2'):
            chunk = data[start:start+length]
            result[name[:-4]] = sprite(decode(chunk) if packed else chunk)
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
        unit = sprite((ROOT / 'legend-combat-art' / (name + 'std.nr2')).read_bytes())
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


def aura_header(art):
    # Precompute the distance to each painted hull once. Black ground shadows
    # do not emit light. The engine only looks up palette indices per redraw.
    models = sorted(set(COMPANY_MODELS))
    flares = []
    # Three spare palette codes carry the glow only in otherwise transparent
    # pixels. Keep .rework within the original patch's reserved section.
    used = set().union(*(set(im.tobytes()) for im in art))
    base = next(v for v in range(1,254) if not used.intersection((v,v+1,v+2)))
    for model in models:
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
    aura=aura_header(art)
    models = []
    for im in art:
        pix = im.tobytes()
        rows = ['{' + ','.join(map(str, pix[start:start+56])) + '}' for start in range(0, len(pix), 56)]
        models.append('{' + ',\n'.join(rows) + '}')
    index = ('static const unsigned char field_models[]={'+','.join(map(str,COMPANY_MODELS))+'};\n' +
             'static const unsigned char field_colours[]={'+','.join(map(str,COMPANY_COLOURS))+'};\n')
    return index+aura+'static const unsigned char field_art[14][40][56] = {\n' + ',\n'.join(models) + '\n};\n'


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
