"""A deliberately simple, published visual format. All PNGs use an identical visual grammar."""
from PIL import Image, ImageDraw, ImageFont

CELL = 44
PAD = 12
COLORS = {".":"#f4f0e7","#":"#344551","~":"#f2cd85","S":"#096e64","A":"#2855a0","B":"#71457c"}
FONT = ImageFont.load_default(size=26)

def render(board):
    size = len(board)*CELL+PAD*2
    im = Image.new("RGB",(size,size),"#152c34")
    draw = ImageDraw.Draw(im)
    for r,row in enumerate(board):
        for c,tile in enumerate(row):
            x,y = PAD+c*CELL,PAD+r*CELL
            draw.rectangle((x,y,x+CELL-2,y+CELL-2),fill=COLORS[tile])
            if tile == "#":
                for offset in (10,19,28):
                    draw.line((x+offset-5,y+32,x+offset+8,y+12),fill="#546673",width=2)
            elif tile == "~":
                for offset in (12,29):
                    draw.line((x+offset,y+9,x+offset,y+33),fill="#855f30",width=3)
            elif tile in "SAB":
                draw.text((x+21,y+20),tile,font=FONT,anchor="mm",fill="white")
    return im
