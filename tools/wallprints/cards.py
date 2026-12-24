"""Full-body cast cards, letter size: one page per castaway, in color and in black and white.

    python3 tools/wallprints/cards.py [--season NN] [--out DIR]
    python3 tools/wallprints/cards.py --proof "Sharonda Cox"     (one castaway, color + BW)

This replaces the Season 51 build_all.py and the card2.py it loaded (card2.py was never
saved; its card() is the one below, from cards_fullbody.py).

Cast list: "cards" for the season in settings.json, one "HEAD|FIRST|LAST|Tribe|Photo name" line
per castaway (HEAD is the big vertical name). With no list, it builds one from the workbook's
Cast tab and prints it, so you can paste it into settings.json and fix nicknames.
Photos: the season's photo folder (default Season NN/Graphics/Survivor Pictures). For each
castaway it takes the tallest file whose name contains their name (letters only, any case).
"photo_keys" in settings.json maps a name to a different file key when CBS spells it oddly.
"""
import glob, io, os, re
from PIL import Image, ImageOps
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.lib.utils import ImageReader

import common
from common import ORANGE

NAVY = (0x12, 0x19, 0x21)
W, H = 612, 792


def card(c, first, last, tribe, photo, bw=False, head=None):
    head = head or first
    # background plate: photo full height on the right, navy fading in from the left
    S = 3
    plate = Image.new('RGB', (W * S, H * S), NAVY)
    im = Image.open(photo).convert('RGB')
    if bw: im = ImageOps.grayscale(im).convert('RGB')
    ph = H * S; pw = round(im.width * ph / im.height)
    im = im.resize((pw, ph), Image.LANCZOS); px = W * S - pw
    plate.paste(im, (px, 0))
    # gradient: solid navy to x0, clear by x1
    x0, x1 = int(90 * S), int(260 * S)
    grad = Image.new('L', (W * S, 1), 0)
    for x in range(W * S):
        a = 255 if x <= x0 else 0 if x >= x1 else int(255 * ((x1 - x) / (x1 - x0)) ** 1.6)
        grad.putpixel((x, 0), a)
    grad = grad.resize((W * S, H * S))
    plate = Image.composite(Image.new('RGB', plate.size, NAVY), plate, grad)
    buf = io.BytesIO(); plate.save(buf, 'JPEG', quality=90); buf.seek(0)
    c.drawImage(ImageReader(buf), 0, 0, W, H)
    # vertical first name, reading bottom to top
    y0, y1 = 200, 768; capmax = 150
    size = min(capmax / CAP, (y1 - y0) / (pdfmetrics.stringWidth(head, 'Extenda', 1000) / 1000))
    c.saveState(); c.translate(26 + size * CAP, y0); c.rotate(90)
    c.setFillColor('#FFFFFF' if bw else ORANGE); c.setFont('Extenda', size); c.drawString(0, 0, head); c.restoreState()
    # bottom-left block
    c.setFillColor('#FFFFFF'); c.setFont('Aileron', 17)
    c.drawString(28, 128, first); c.drawString(28, 106, last)
    # tribe tag: solid tribe colour, text in whichever of white/navy reads on it
    color = TRIBES.get(tribe.title(), '#8A94A0')
    fill = ('#FFFFFF', '#121921') if bw else (color, '#121921' if common.light(color) else '#FFFFFF')
    tag = tribe.upper()
    tw = pdfmetrics.stringWidth(tag, 'Aileron', 14)
    c.setFillColor(fill[0]); c.roundRect(28, 58, tw + 28, 28, 4, stroke=0, fill=1)
    c.setFillColor(fill[1]); c.setFont('Aileron', 14); c.drawString(42, 67, tag)
    # logo top right
    lg = Image.open(LOGO)
    if bw: lg = Image.merge('RGBA', (*[ImageOps.grayscale(lg.convert('RGB'))] * 3, lg.getchannel('A')))
    lw = 128; lh = lw * lg.height / lg.width
    c.drawImage(ImageReader(lg), W - lw - 22, H - lh - 22, lw, lh, mask='auto')
    c.showPage()


letters = lambda s: re.sub(r'[^a-z]', '', s.lower())


def photo_for(name):
    key = letters(SEASON.s.get('photo_keys', {}).get(name, name))
    hits = [p for p in glob.glob(os.path.join(SEASON.photos, '*'))
            if p.lower().endswith(('.jpg', '.jpeg', '.png', '.webp')) and key in letters(os.path.basename(p))]
    if not hits:
        return None
    return max(hits, key=lambda p: Image.open(p).height)  # the tall full-body shot


def cast_list():
    rows = SEASON.s.get('cards')
    if rows:
        return [r.split('|') for r in rows]
    D = common.read_workbook(SEASON)
    made = []
    for name, info in D['cast'].items():
        m = re.match(r'^(.*?)"(.+?)"\s*(.*)$', name)
        if m:
            first, nick, last = m.group(1).strip(), m.group(2).strip(), m.group(3).strip()
            head = nick.upper(); first = f'{first} "{nick}"'.upper()
            photo = f'{m.group(1).strip()} {nick} {last}'
        else:
            parts = name.split(); first, last = parts[0], ' '.join(parts[1:])
            head = first.upper(); first = first.upper(); photo = name
        made.append([head, first, last.upper(), info.get('tribe') or '', photo])
    print('No "cards" list in settings.json for this season, so here is one from the Cast tab.\n'
          'Paste it under seasons > "%d" > "cards" and fix any names, then run again:' % SEASON.n)
    print(',\n'.join('  "' + '|'.join(r).replace('"', '\\"') + '"' for r in made))
    return made


SEASON, args = common.season_from_args('CF Survivor full-body cast cards.',
                                       lambda ap: ap.add_argument('--proof', help='one castaway by photo name'))
CAP = common.register_fonts(SEASON, ('Extenda', 'Aileron'))
TRIBES = SEASON.tribes
LOGO = SEASON.logo
if not os.path.isdir(SEASON.photos):
    common.die(f'Photo folder not found, so no cast cards:\n  {SEASON.photos}\n'
               'Save the CBS press photos there (or set "photos" in settings.json) and run again.')

cast = cast_list()
if args.proof:
    cast = [r for r in cast if letters(r[4]) == letters(args.proof)]
    if not cast:
        common.die(f'No castaway called "{args.proof}" in the cast list.')
found = []
for row in cast:
    p = photo_for(row[4])
    if p: found.append((row, p))
    else: print(f'SKIPPED {row[4]}: no photo in the folder with "{letters(row[4])}" in its name. '
                'Add the photo or a "photo_keys" entry in settings.json.')
if not found:
    common.die('No castaway had a photo, so nothing to print.')

outs = [(False, 'Color'), (True, 'BW')]
if args.proof:
    out = os.path.join(SEASON.out, f'Survivor {SEASON.n} Card Proof - {found[0][0][4]}.pdf')
    c = canvas.Canvas(out, pagesize=(W, H))
    for bw, _ in outs:
        (head, first, last, tribe, _), p = found[0]
        card(c, first, last, tribe, p, bw=bw, head=head)
    c.save(); print('wrote', out)
else:
    for bw, label in outs:
        out = os.path.join(SEASON.out, f'Survivor {SEASON.n} Cast Photos {label}.pdf')
        c = canvas.Canvas(out, pagesize=(W, H))
        for (head, first, last, tribe, _), p in found:
            card(c, first, last, tribe, p, bw=bw, head=head)
        c.save(); print('wrote', out, f'({len(found)} cards)')
