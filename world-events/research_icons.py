"""Small original pixel-art icons for the research boards and detail cards."""
from PIL import Image, ImageDraw, ImageFont

ICON_NAMES = ("wages", "marine", "repair", "license", "network")
COLORS = {"metal": "#b2bcc0", "gold": "#e2b66a", "ink": "#1c2227", "blue": "#83a8bf"}


def icon(name, side):
    from pathlib import Path
    with Image.open(Path(__file__).with_name("research_sprite_sheet.png")) as sheet:
        index = ICON_NAMES.index(name)
        width, height = sheet.size
        left, right = width*index//5, width*(index+1)//5
        top = (height - (right-left))//2
        return sheet.crop((left,top,right,top+right-left)).convert("RGB").resize(
            (side,side), Image.Resampling.LANCZOS)

def research_cards(size,scale=1):
    cards = [(("1", "wages"), ("2", "marine"), ("3", "repair"), ("5", "network")),
             (("1", "license"), ("2", "network"))]
    cards.extend(((("", name),) for name in ICON_NAMES))
    for items in cards:
        panel = Image.new("RGB", size, "#29343a")
        draw = ImageDraw.Draw(panel)
        draw.rectangle((5, 5, size[0]-6, size[1]-6), outline="#786851")
        for i, (number, name) in enumerate(items):
            step = 2 if len(items)>1 else 3
            sprite = icon(name, 32*step)
            x = (54+(i%2)*108 if len(items)>1 else size[0]//2)-sprite.width//2
            y = (42+(i//2)*82 if len(items)==4 else size[1]//2)-sprite.height//2
            draw.rectangle((x-3,y-3,x+sprite.width+2,y+sprite.height+2),fill="#161e24",outline="#a28a63")
            panel.paste(sprite,(x,y))
            if number:
                draw.rectangle((x-2,y-2,x+12,y+13),fill="#161e24",outline="#a28a63")
                draw.text((x+2,y),number,font=ImageFont.load_default(),fill="#f9df9e")
        if scale==1:
            yield panel
            continue
        # In HD mode let the game supply the exact index labels and borders.
        texture=Image.new("RGBA",tuple(t*scale for t in size))
        for i,(number,name) in enumerate(items):
            side=64 if len(items)>1 else 96
            x=(54+(i%2)*108 if len(items)>1 else size[0]//2)-side//2
            y=(42+(i//2)*82 if len(items)==4 else size[1]//2)-side//2
            texture.paste(icon(name,side*scale),(x*scale,y*scale))
            if number:
                ImageDraw.Draw(texture).rectangle((x*scale,y*scale,(x+13)*scale-1,(y+14)*scale-1),(0,0,0,0))
        yield texture
