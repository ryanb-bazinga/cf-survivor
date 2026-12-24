"""Wall headers at 11x17 landscape: a logo sheet, then one header per tribe, then JURY.

    python3 tools/wallprints/wall11x17.py [--season NN] [--out DIR]

Tribe names and colors come from data/config.json. The list of headers can be set
per season in settings.json ("wall_headers"); the default is every tribe plus JURY.
"""
import io
from PIL import Image, ImageFilter
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.lib.utils import ImageReader

import common
from common import NAVY

S, _ = common.season_from_args('CF Survivor wall headers, 11x17.')
CAP = common.register_fonts(S, ('Extenda',))
W, H = 17 * 72, 11 * 72
SPECIAL = {'JURY': (NAVY, '#F9D002')}


def logo_img():
    lg = Image.open(S.logo).convert('RGBA')
    big = lg.resize((lg.width * 5, lg.height * 5), Image.LANCZOS)
    rgb = big.convert('RGB').filter(ImageFilter.SMOOTH_MORE).filter(ImageFilter.UnsharpMask(3, 90, 2))
    a = big.getchannel('A').filter(ImageFilter.GaussianBlur(1.5))
    rgb.putalpha(a); return rgb


def logo_page(c):
    c.setFillColor(NAVY); c.rect(0, 0, W, H, stroke=0, fill=1)
    lg = logo_img()
    lw = W - 2 * 72; lh = lw * lg.height / lg.width
    if lh > H - 2 * 72: lh = H - 2 * 72; lw = lh * lg.width / lg.height
    buf = io.BytesIO(); lg.save(buf, 'PNG'); buf.seek(0)
    c.drawImage(ImageReader(buf), (W - lw) / 2, (H - lh) / 2, lw, lh, mask='auto')
    c.showPage()


ROT = [-4, 3, -2, 4, -3, 2]; DY = [0, 10, -6, 8, -4, 6]
def header(c, name, bg, fg):
    c.setFillColor(bg); c.rect(0, 0, W, H, stroke=0, fill=1)
    track = 0.06
    maxw = W - 2 * 80; capmax = H * 0.52
    sz = capmax / CAP
    def total(s): return sum(pdfmetrics.stringWidth(ch, 'Extenda', s) for ch in name) + track * s * (len(name) - 1)
    if total(sz) > maxw: sz *= maxw / total(sz)
    x = (W - total(sz)) / 2; y = (H - sz * CAP) / 2
    c.setFillColor(fg); c.setFont('Extenda', sz)
    for i, ch in enumerate(name):
        w = pdfmetrics.stringWidth(ch, 'Extenda', sz)
        c.saveState(); c.translate(x + w / 2, y + sz * CAP / 2 + DY[i % 6]); c.rotate(ROT[i % 6])
        c.drawString(-w / 2, -sz * CAP / 2, ch); c.restoreState()
        x += w + track * sz
    c.showPage()


tribes = S.tribes
wanted = S.s.get('wall_headers') or [t for t in tribes if t != S.merge.get('tribe')] + ['JURY']
out = f'{S.out}/Survivor {S.n} Wall Headers 11x17.pdf'
c = canvas.Canvas(out, pagesize=(W, H))
c.setTitle(f'Survivor {S.n} Wall Headers 11x17'); c.setAuthor('Ryan Bicker')
logo_page(c)
for name in wanted:
    if name.upper() in SPECIAL:
        bg, fg = SPECIAL[name.upper()]
    elif name in tribes:
        bg = tribes[name]; fg = NAVY if common.light(bg) else '#FFFFFF'
    else:
        common.die(f'Wall header "{name}" is not a tribe in data/config.json for Season {S.n}.')
    header(c, name.upper(), bg, fg)
c.save()
print('wrote', out, '(' + ', '.join(n.upper() for n in wanted) + ')')
