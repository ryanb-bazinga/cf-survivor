# Survivor 51 weekly standings wall print, 11x17 portrait.
# Usage: python3 standings11x17.py <workbook.xlsx> <episode#> [out.pdf] [--blank]
# Reads the Dashboard (players, picks, per-episode points), the episode tab (immunity, boots,
# idols/advantages) and the Cast tab (tribes, IN/OUT). Movement arrows compare against the prior episode.
import sys, datetime
import openpyxl
from PIL import Image
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.pdfbase.ttfonts import TTFont
from reportlab.lib.utils import ImageReader
from reportlab.graphics.barcode.qr import QrCodeWidget
from reportlab.graphics.shapes import Drawing
from reportlab.graphics import renderPDF
from fontTools.ttLib import TTFont as FT

WB = sys.argv[1]; EP = int(sys.argv[2])
OUT = sys.argv[3] if len(sys.argv) > 3 and not sys.argv[3].startswith('--') else f'out/Survivor 51 Weekly Standings 11x17 - After E{EP}.pdf'
AIRED = {2: 'Sep 30', 3: 'Oct 7', 4: 'Oct 14', 5: 'Oct 21', 6: 'Oct 28', 7: 'Nov 4', 8: 'Nov 11',
         9: 'Nov 18', 10: 'Nov 25', 11: 'Dec 2', 12: 'Dec 9', 13: 'Dec 16'}
FIRST_SCORED = 2  # E1 is the scouting episode, does not count

G = '/usr/share/fonts/truetype/google-fonts/'
pdfmetrics.registerFont(TTFont('Extenda', 'extenda_u.ttf'))
pdfmetrics.registerFont(TTFont('PB', G + 'Poppins-Bold.ttf'))
pdfmetrics.registerFont(TTFont('PSB', G + 'Poppins-Medium.ttf'))
pdfmetrics.registerFont(TTFont('PM', G + 'Poppins-Medium.ttf'))
pdfmetrics.registerFont(TTFont('PR', G + 'Poppins-Regular.ttf'))
CAP = (lambda f: f['OS/2'].sCapHeight / f['head'].unitsPerEm)(FT('extenda_u.ttf'))
LOGO = '/mnt/user-data/uploads/Survivor/Season 51/Graphics/US_S51_logo.png'
SITE = 'https://ryanb-bazinga.github.io/cf-survivor/'
W, H = 11 * 72, 17 * 72; M = 36
NAVY = '#121921'; ORANGE = '#ED8454'; GRID = '#D9DDE2'; MUTED = '#8A94A0'; ZEBRA = '#F4F6F8'
PODIUM = ['#F9D002', '#C9CED6', '#D9A47A']
TRIBE = {'Savu': '#5D2C78', 'Toka': '#FEE137'}
UP, DOWN = '#1E8E5A', '#C0392B'

SHORT = {'Angelica "Jelly" Loblack': 'Jelly Loblack', 'An "Thien An" Nguyen': 'Thien An Nguyen',
         'Danny "Kilby" Kilby': 'Kilby'}
short = lambda n: SHORT.get(n, n)

# ---------- data ----------
wb = openpyxl.load_workbook(WB, data_only=True)
cast = {}
for r in wb['Cast'].iter_rows(min_row=4, values_only=True):
    if r[0]: cast[r[0]] = {'tribe': r[1], 'status': r[2]}

dash = wb['Dashboard']
players = []
for r in dash.iter_rows(min_row=13, max_row=46, values_only=True):
    if not r[1]: continue
    eps = [float(v or 0) for v in r[7:20]]  # H..T = E1..E13
    players.append({'name': r[1], 'picks': [r[4], r[5], r[6]], 'eps': eps})

def through(p, n): return sum(p['eps'][FIRST_SCORED - 1:n])
def ranks(n):
    tot = {p['name']: through(p, n) for p in players}
    return {k: 1 + sum(1 for v in tot.values() if v > t) for k, t in tot.items()}

rk = ranks(EP)
prev = ranks(EP - 1) if EP - 1 >= FIRST_SCORED else None
for p in players:
    p['total'] = through(p, EP); p['ep'] = p['eps'][EP - 1]; p['rank'] = rk[p['name']]
    p['move'] = (prev[p['name']] - p['rank']) if prev else 0
players.sort(key=lambda p: (p['rank'], p['name'].split()[-1], p['name']))

# episode tab: who did what
ws = wb[f'E{EP}']
hdr = {c.column_letter: c.value for c in ws[2]}
imm_team, imm_ind, out, idols = set(), [], [], []
for row in ws.iter_rows(min_row=4, max_row=ws.max_row):
    name = row[2].value
    if not name: continue
    f = {openpyxl.utils.get_column_letter(i + 1): c.value is True for i, c in enumerate(row)}
    if f.get('L'): imm_team.add(cast.get(name, {}).get('tribe') or '')
    if f.get('G'): imm_ind.append(short(name))
    if f.get('V') or f.get('T') or f.get('S'):
        why = 'quit' if f.get('T') else 'medevac' if f.get('S') else 'voted out'
        out.append((short(name), cast.get(name, {}).get('tribe'), why))
    for col, lab in (('D', 'found an idol'), ('F', 'played an idol'), ('E', 'fake idol worked'),
                     ('I', 'won an advantage'), ('J', 'Shot in the Dark')):
        if f.get(col): idols.append((short(name), lab))

# castaway season totals (E2 through this episode), from each episode tab's Points column
cpts = {}
for e in range(FIRST_SCORED, EP + 1):
    for row in wb[f'E{e}'].iter_rows(min_row=4, values_only=True):
        if row[2]: cpts[row[2]] = cpts.get(row[2], 0) + float(row[1] or 0)

top = max(p['ep'] for p in players)
tops = [p['name'] for p in players if p['ep'] == top and top > 0]

if imm_ind: imm = (', '.join(imm_ind), 'Individual immunity, +2')
elif imm_team: imm = (' & '.join(sorted(t for t in imm_team if t)), 'Tribe immunity, +0.5 each')
else: imm = ('-', '')
vo = (', '.join(n for n, _, _ in out) or 'No one', ' · '.join(dict.fromkeys(f'{t}, {w}' for _, t, w in out)))
ia = (', '.join(sorted({n for n, _ in idols})) or 'None this week', ', '.join(sorted({l for _, l in idols})))
pts = lambda v: f'{v:g}'
ts = (tops[0] if len(tops) == 1 else f'{len(tops)}-way tie', f'{pts(top)} pts this episode' if tops else '')
if len(tops) == 2: ts = (' & '.join(t.split()[0] for t in tops), f'{pts(top)} pts each')

# ---------- draw ----------
c = canvas.Canvas(OUT, pagesize=(W, H))
c.setTitle(f'Survivor 51 Weekly Standings - After Episode {EP}'); c.setAuthor('Ryan Bicker')

def fit(txt, font, size, maxw, minsize=6):
    while size > minsize and pdfmetrics.stringWidth(txt, font, size) > maxw: size -= 0.25
    return size

hb = 190; c.setFillColor(NAVY); c.rect(0, H - hb, W, hb, stroke=0, fill=1)
lg = Image.open(LOGO); lh = 150; lw = lh * lg.width / lg.height
c.drawImage(ImageReader(lg), M, H - hb + (hb - lh) / 2, lw, lh, mask='auto')
x = M + lw + 24
c.setFillColor(ORANGE); c.setFont('Extenda', 78 / CAP); c.drawString(x, H - 104, 'WEEKLY STANDINGS')
c.setFillColor('#FFFFFF'); c.setFont('PB', 17); c.drawString(x + 2, H - 140, f'AFTER EPISODE  {EP}')
c.setFont('PR', 13); c.setFillColor('#C8CFD8')
c.drawString(x + 2, H - 164, f'Aired {AIRED.get(EP, "")}, 2026       CF Survivor Fantasy Draft')

# this week strip
y = H - hb - 22; bh = 92; gap = 12; n = 4; bw = (W - 2 * M - gap * (n - 1)) / n
boxes = [('IMMUNITY', imm), ('VOTED OUT', vo), ('IDOLS & ADVANTAGES', ia), ('TOP SCORER THIS WEEK', ts)]
for i, (l, (main, sub)) in enumerate(boxes):
    bx = M + i * (bw + gap)
    c.setFillColor(ZEBRA); c.roundRect(bx, y - bh, bw, bh, 6, stroke=0, fill=1)
    c.setFillColor(ORANGE); c.rect(bx, y - 4, bw, 4, stroke=0, fill=1)
    c.setFillColor(NAVY); c.setFont('PB', 9.5); c.drawString(bx + 10, y - 22, l)
    s = fit(main, 'PB', 17, bw - 20); c.setFont('PB', s); c.drawString(bx + 10, y - 50, main)
    c.setFillColor(MUTED); s = fit(sub, 'PR', 9.5, bw - 20); c.setFont('PR', s); c.drawString(bx + 10, y - 70, sub)

# table
ROWS = max(len(players), 20)
top_y = y - bh - 26
cols = [('#', M, 34, 'c'), ('', M + 34, 26, 'c'), ('PLAYER', M + 60, 178, 'l'), ('PICKS', M + 238, 352, 'l'),
        ('THIS EP', M + 590, 78, 'c'), ('TOTAL', M + 668, W - M - (M + 668), 'c')]
hh = 26
c.setFillColor(NAVY); c.rect(M, top_y - hh, W - 2 * M, hh, stroke=0, fill=1)
c.setFillColor('#FFFFFF'); c.setFont('PB', 10)
for name, cx, cw, al in cols:
    if al == 'c': c.drawCentredString(cx + cw / 2, top_y - hh + 9, name)
    else: c.drawString(cx + 8, top_y - hh + 9, name)
foot = 104
rh = (top_y - hh - foot) / ROWS

def tri(tx, ty, up, col, s=8):
    c.setFillColor(col); p = c.beginPath()
    if up: p.moveTo(tx, ty); p.lineTo(tx + s, ty); p.lineTo(tx + s / 2, ty + s * 0.875)
    else: p.moveTo(tx, ty + s * 0.875); p.lineTo(tx + s, ty + s * 0.875); p.lineTo(tx + s / 2, ty)
    p.close(); c.drawPath(p, stroke=0, fill=1)

last = None
for r in range(ROWS):
    ry = top_y - hh - (r + 1) * rh; mid = ry + rh / 2
    p = players[r] if r < len(players) else None
    podium = p and p['rank'] <= 3 and p['total'] > 0
    if podium: c.setFillColor(PODIUM[p['rank'] - 1]); c.setFillAlpha(0.28)
    elif r % 2: c.setFillColor(ZEBRA)
    else: c.setFillColor('#FFFFFF')
    c.rect(M, ry, W - 2 * M, rh, stroke=0, fill=1); c.setFillAlpha(1)
    c.setStrokeColor(GRID); c.setLineWidth(0.5); c.line(M, ry, W - M, ry)
    c.setFillColor(NAVY); c.setFillAlpha(0.06); c.rect(M + 668, ry, W - M - (M + 668), rh, stroke=0, fill=1); c.setFillAlpha(1)
    if not p: continue
    big = podium
    # rank, shown once per tie group
    c.setFillColor(NAVY); c.setFont('PB', 13 if big else 11)
    lab = str(p['rank']) if p['rank'] != last else ''
    if lab and sum(1 for q in players if q['rank'] == p['rank']) > 1: lab = 'T' + lab
    c.drawCentredString(M + 17, mid - 4, lab); last = p['rank']
    if p['move']: tri(M + 34 + 9, mid - 3.5, p['move'] > 0, UP if p['move'] > 0 else DOWN)
    c.setFillColor(NAVY); s = fit(p['name'], 'PSB', 12.5 if big else 11.5, 166); c.setFont('PSB', s)
    c.drawString(M + 68, mid - 4, p['name'])
    pw = 352 / 3
    for k, pk in enumerate(p['picks']):
        px = M + 238 + k * pw
        if not pk: continue
        info = cast.get(pk, {}); gone = info.get('status') == 'OUT'
        c.setFillColor(TRIBE.get(info.get('tribe'), GRID)); c.setFillAlpha(0.35 if gone else 1)
        c.circle(px + 12, mid, 3.6, stroke=0, fill=1); c.setFillAlpha(1)
        if info.get('tribe') == 'Toka' and not gone:
            c.setStrokeColor('#C9AE10'); c.setLineWidth(0.5); c.circle(px + 12, mid, 3.6, stroke=1, fill=0)
        t = short(pk); num = pts(cpts.get(pk, 0)); nw = pdfmetrics.stringWidth(num, 'PB', 8)
        s = fit(t, 'PM', 10, pw - 28 - nw - 4)
        c.setFont('PM', s); c.setFillColor(MUTED if gone else NAVY); c.drawString(px + 20, mid - 3.5, t)
        tw = pdfmetrics.stringWidth(t, 'PM', s)
        if gone:
            c.setStrokeColor(MUTED); c.setLineWidth(1); c.line(px + 20, mid, px + 20 + tw, mid)
        c.setFont('PB', 8); c.setFillColor('#D9682F'); c.setFillAlpha(0.5 if gone else 1)
        c.drawString(px + 20 + tw + 3.5, mid + 0.5, num); c.setFillAlpha(1)
    c.setFillColor(NAVY if p['ep'] else MUTED); c.setFont('PM', 11.5)
    c.drawCentredString(M + 590 + 39, mid - 4, pts(p['ep']) if p['ep'] else '0')
    c.setFillColor(NAVY); c.setFont('PB', 14 if big else 12.5)
    c.drawCentredString(M + 668 + (W - M - (M + 668)) / 2, mid - 4.5, pts(p['total']))
c.setStrokeColor(NAVY); c.setLineWidth(1.2); c.line(M, top_y - hh - ROWS * rh, W - M, top_y - hh - ROWS * rh)

# footer
fy = M; lx = M; ly = fy + 46
c.setFont('PM', 9.5)
c.setFillColor(TRIBE['Savu']); c.circle(lx + 4, ly + 3, 4, stroke=0, fill=1); c.setFillColor(NAVY); c.drawString(lx + 13, ly, 'Savu')
c.setFillColor(TRIBE['Toka']); c.circle(lx + 64, ly + 3, 4, stroke=0, fill=1); c.setFillColor(NAVY); c.drawString(lx + 73, ly, 'Toka')
c.setFillColor(MUTED); c.drawString(lx + 124, ly, 'Voted out'); w = pdfmetrics.stringWidth('Voted out', 'PM', 9.5)
c.setStrokeColor(MUTED); c.setLineWidth(1); c.line(lx + 124, ly + 3.5, lx + 124 + w, ly + 3.5)
tri(lx + 196, ly, True, UP); c.setFillColor(NAVY); c.drawString(lx + 208, ly, 'Moved up')
tri(lx + 274, ly, False, DOWN); c.setFillColor(NAVY); c.drawString(lx + 286, ly, 'Moved down')
c.setFont('PB', 9.5); c.setFillColor('#D9682F'); c.drawString(lx + 368, ly, '2.5')
c.setFont('PM', 9.5); c.setFillColor(NAVY); c.drawString(lx + 386, ly, 'Castaway season points')
c.setFillColor(MUTED); c.setFont('PR', 9.5)
note = 'Scoring starts with Episode 2. ' if EP == FIRST_SCORED else ''
c.drawString(M, fy + 26, note + 'Full episode-by-episode breakdown on the site.')
qs = 72; qr = QrCodeWidget(SITE); b = qr.getBounds()
d = Drawing(qs, qs, transform=[qs / (b[2] - b[0]), 0, 0, qs / (b[3] - b[1]), 0, 0]); d.add(qr)
renderPDF.draw(d, c, W - M - qs, fy - 6)
c.setFillColor(NAVY); c.setFont('PB', 11); c.drawRightString(W - M - qs - 8, fy + 40, 'Scan for live standings')
c.setFont('PR', 9); c.setFillColor(MUTED); c.drawRightString(W - M - qs - 8, fy + 26, 'recaps, cast bios, scoring')
c.showPage(); c.save()
print('wrote', OUT)
print('immunity', imm, '| out', vo, '| idols', ia, '| top', ts)
