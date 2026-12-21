"""Compile the generated alternate combat sheet against the player's native frame data."""
import struct
from collections import Counter

from PIL import Image

from archive import SRC, decode, entries
from legend_combat_art import ART, CHASSIS
from prepare_boss_facing_art import rle

# Coordinates in the approved sheet. Muzzle guides target the weapon or nose.
ROWS = (0, 393, 712, 1025, 1448)
MUZZLES = (
    ((393, 177), (671, 113)),
    ((441, 586), (622, 497)),
    ((376, 939), (654, 851)),
    ((420, 1310), (688, 1155)),
)


def build_animation(stock, sprite, muzzle, *, fitted=False):
    count = struct.unpack_from('<I', stock, 4)[0]
    pack = 52 + count * 144
    assert stock[pack:pack+4] == b'_RLE'
    first_frame = pack + 8 + struct.unpack_from('<I', stock, pack+8)[0]
    width, height = struct.unpack_from('<II', stock, first_frame)
    scale = 1 if fitted else min(width / sprite.width, height / sprite.height)
    size = (round(sprite.width * scale), round(sprite.height * scale))
    sprite = sprite.resize(size, Image.Resampling.LANCZOS)
    art = rle(sprite)
    header = bytearray(stock[:pack+8])
    # One newly drawn sprite supplies the animation, with the engine's native
    # per-frame timing, event data and positional recoil kept from the chassis.
    struct.pack_into('<I', header, pack+4, 1)
    origin_x = (width - size[0]) // 2
    origin_y = height - size[1]
    for i in range(count):
        pos = 52 + i * 144
        _, _, _, x, y, muzzle_x, muzzle_y = struct.unpack_from('<7i', header, pos)
        x += origin_x
        y += origin_y
        struct.pack_into('<I', header, pos, 0)
        struct.pack_into('<ii', header, pos+12, x, y)
        if muzzle_x and muzzle_y and (muzzle_x, muzzle_y) != (-842150451, -842150451):
            goal = (muzzle[0]*scale, muzzle[1]*scale)
            pixels = sprite.getchannel('A')
            tip = min(((px, py) for py in range(size[1]) for px in range(size[0])
                       if pixels.getpixel((px, py)) >= 128),
                      key=lambda p: (p[0]-goal[0])**2+(p[1]-goal[1])**2)
            struct.pack_into('<ii', header, pos+20, x+tip[0], y+tip[1])
    return bytes(header) + struct.pack('<I', 4) + art, sprite


def main():
    sheet = Image.open(ART / 'sheet.png').convert('RGBA')
    assert sheet.height == ROWS[-1] and sheet.width == 1086, sheet.size
    archive = (SRC / 'Machine.pak').read_bytes()
    stock = {name.lower(): (flag, offset, length) for name, flag, offset, length, _ in entries(archive)}
    preview = Image.new('RGBA', (544, 832), '#273039')
    for i, chassis in enumerate(CHASSIS):
        for col, facing in enumerate('fb'):
            x = col * (sheet.width // 2)
            y = ROWS[i]
            crop = sheet.crop((x, y, x + sheet.width // 2, ROWS[i+1]))
            bbox = crop.getchannel('A').point(lambda a: 255 if a >= 128 else 0).getbbox()
            crop = crop.crop(bbox)
            muzzle = (MUZZLES[i][col][0] - x - bbox[0], MUZZLES[i][col][1] - y - bbox[1])
            for action in ('std', 'sht'):
                filename = f'{chassis}{facing}{action}.nr2'
                flag, offset, length = stock[filename]
                data = archive[offset:offset+length]
                converted, image = build_animation(decode(data) if flag else data, crop, muzzle)
                (ART / filename).write_bytes(converted)
                if action == 'std':
                    render = image.resize((image.width*2, image.height*2), Image.Resampling.NEAREST)
                    preview.alpha_composite(render, (col*272+(272-render.width)//2, (i+1)*208-render.height-9))
    preview.save(ART / 'preview.png')


if __name__ == '__main__':
    main()

