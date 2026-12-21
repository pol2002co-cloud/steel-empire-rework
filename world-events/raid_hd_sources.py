"""Native palette match and 3x RGBA artwork for each raid pose."""
from PIL import Image, ImageDraw, ImageOps

from field_sprites import raid_field_pose, raid_sprites, sprite
from interface_skin import PAL
from legend_combat_art import RAID_FRAMES, combat_sprite, raid_pose


def triple(size):
    return tuple(3*n for n in size)


def sprites():
    for filename, (index, facing, action) in RAID_FRAMES.items():
        native = sprite(combat_sprite(filename))
        native.putpalette(PAL)
        yield native, raid_pose(index, facing, action, triple(native.size), exact=True)
    for index, native in enumerate(raid_sprites()):
        native.putpalette(PAL)
        unit, origin, shadow = raid_field_pose(index)
        hd = Image.new('RGBA', triple(native.size))
        ImageDraw.Draw(hd).ellipse(triple(shadow), fill=(19, 17, 22, 186))
        hd.alpha_composite(raid_pose(index, 'f', 'std', triple(unit.size), exact=True), triple(origin))
        yield native, hd
        yield ImageOps.mirror(native), ImageOps.mirror(hd)
