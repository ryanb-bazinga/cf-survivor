"""Weekly standings wall print, 11x17 portrait.

    python3 tools/wallprints/standings11x17.py <episode#> [--season NN] [--out DIR] [--final]

Reads the season's tracking workbook (Dashboard picks, episode tabs, Cast tab tribes).
Every score is worked out from the checkboxes, so Excel's saved totals can't go stale on us.
Movement arrows compare against the prior episode. On the last episode, once someone has
Win Survivor ticked, it switches to the Final Standings layout on its own (or pass --final).
"""
from PIL import Image
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics
from reportlab.lib.utils import ImageReader
from reportlab.graphics.barcode.qr import QrCodeWidget
from reportlab.graphics.shapes import Drawing
from reportlab.graphics import renderPDF

import common
from common import NAVY, ORANGE


def extra(ap):
    ap.add_argument('episode', type=int, help='episode just aired')
    ap.add_argument('--final', action='store_true', help='force the Final Standings layout')
    ap.add_argument('--weekly', action='store_true', help='force the weekly layout on the last episode')


S, args = common.season_from_args('CF Survivor weekly standings, 11x17.', extra)
EP = args.episode
CAP = common.register_fonts(S)
D = common.read_workbook(S)
if EP not in D['episodes']:
    common.die(f'Episode {EP} has no tab in the workbook (it has E1 to E{D["n_eps"]}).')
FIRST = S.first_scored
if EP < FIRST:
    common.die(f'Episode {EP} does not count for points (scoring starts with E{FIRST}).')

GRID = '#D9DDE2'; MUTED = '#8A94A0'; ZEBRA = '#F4F6F8'
PODIUM = ['#F9D002', '#C9CED6', '#D9A47A']
UP, DOWN = '#1E8E5A', '#C0392B'
W, H = 11 * 72, 17 * 72; M = 36
TRIBE = S.tribes
MERGE_EP = S.merge.get('episode'); MERGE_TRIBE = S.merge.get('tribe')
merged = bool(MERGE_EP and EP >= MERGE_EP and MERGE_TRIBE in TRIBE)
short = lambda n: common.short_name(S, n)
pts = lambda v: f'{v:g}'

# ---------- data ----------
eps = D['episodes']; cast = D['cast']
winner = [c for c, r in eps[EP]['rows'].items() if 'Win Survivor' in r['ticks']]
FINAL = args.final or (EP == D['n_eps'] and winner and not args.weekly)
gone_by = {}  # castaway -> episode they left, from the ELIMINATED ticks
for e in sorted(eps):
    for c, r in eps[e]['rows'].items():
        if r['out'] and c not in gone_by:
            gone_by[c] = e
has_elim = any(ep['has_elim'] for ep in eps.values())
def is_out(c):
    if has_elim:
        return c in gone_by and gone_by[c] <= EP
    return cast.get(c, {}).get('status') == 'OUT'

players = D['players']
def through(p, n): return sum(v for e, v in p['eps'].items() if FIRST <= e <= n)
def ranks(n):
    tot = {p['name']: through(p, n) for p in players}
    return {k: 1 + sum(1 for v in tot.values() if v > t) for k, t in tot.items()}

rk = ranks(EP)
prev = ranks(EP - 1) if EP - 1 >= FIRST else None
for p in players:
    p['total'] = through(p, EP); p['ep'] = p['eps'].get(EP, 0); p['rank'] = rk[p['name']]
    p['move'] = (prev[p['name']] - p['rank']) if prev else 0
players.sort(key=lambda p: (p['rank'], p['name'].split()[-1], p['name']))

# episode tab: who did what (point values read from the workbook, never typed here)
vals = eps[EP]['values']; rows = eps[EP]['rows']
imm_team, imm_ind, out, idols = set(), [], [], []
for name, r in rows.items():
    t = r['ticks']
    if 'Team Immunity Win' in t: imm_team.add(cast.get(name, {}).get('tribe') or '')
    if 'Individual Immunity Win' in t: imm_ind.append(short(name))
    if r['out'] or (not has_elim and t & {'Voted Out WITH Idol', 'Quit Game', 'Med Visit EVAC'}):
        why = ('quit' if 'Quit Game' in t else 'medevac' if 'Med Visit EVAC' in t
               else 'voted out holding an idol' if 'Voted Out WITH Idol' in t else 'voted out')
        out.append((short(name), cast.get(name, {}).get('tribe'), why))
    for lab, txt in (('Immunity Idol Find', 'found an idol'), ('Effective REAL Idol', 'played an idol'),
                     ('Effective FAKE Idol', 'fake idol worked'), ('Win Advantage', 'won an advantage'),
                     ('Shot in the Dark SUCCESS', 'Shot in the Dark'), ('Voted Out WITH Idol', 'voted out with idol')):
        if lab in t: idols.append((short(name), txt))

cpts = {}  # castaway season points, first scored episode through this one
for e in range(FIRST, EP + 1):
    for c, r in eps[e]['rows'].items():
        cpts[c] = cpts.get(c, 0) + r['points']

top = max((p['ep'] for p in players), default=0)
tops = [p['name'] for p in players if p['ep'] == top and top > 0]
v_ind = pts(vals.get('Individual Immunity Win', 0)); v_team = pts(vals.get('Team Immunity Win', 0))
each = ' each' if len(imm_ind) > 1 else ''
if imm_ind: imm = (', '.join(imm_ind), f'Individual immunity, +{v_ind}{each}')
elif imm_team: imm = (' & '.join(sorted(t for t in imm_team if t)), f'Tribe immunity, +{v_team} each')
else: imm = ('-', '')
if merged:  # after the merge the tribe adds nothing
    vo_sub = ' · '.join(dict.fromkeys(w for _, _, w in out)); vo_sub = vo_sub[:1].upper() + vo_sub[1:]
else:
    vo_sub = ' · '.join(dict.fromkeys(f'{t}, {w}' for _, t, w in out))
vo = (', '.join(n for n, _, _ in out) or 'No one', vo_sub)
ia = (', '.join(sorted({n for n, _ in idols})) or 'None this week', ', '.join(sorted({l for _, l in idols})))
ts = (tops[0] if len(tops) == 1 else f'{len(tops)}-way tie', f'{pts(top)} pts this episode' if tops else '')
if len(tops) == 2: ts = (' & '.join(t.split()[0] for t in tops), f'{pts(top)} pts each')

# one-off wording for a week, from settings.json: "notes": {"9": {"voted_out": "Merged, lost coin flip"}}
note = S.s.get('notes', {}).get(str(EP), {})
if 'voted_out' in note: vo = (vo[0], note['voted_out'])
if 'immunity' in note: imm = (imm[0], note['immunity'])
if 'idols' in note: ia = (ia[0], note['idols'])
fs = S.s.get('final', {})
if FINAL:
    champs = [p for p in players if p['rank'] == 1]
    win_pts = pts(vals.get('Win Survivor', 0))
    boxes = [('SOLE SURVIVOR', (', '.join(short(w) for w in winner) or '-',
                                fs.get('sole_note', f'+{win_pts} to their drafters'))),
             ('LEAGUE CHAMPION', (' & '.join(p['name'] for p in champs),
                                  f'{pts(champs[0]["total"])} points' if champs else '')),
             ('FINALE IMMUNITY', imm),
             ('OUT IN THE FINALE', (vo[0], fs.get('out_note', vo[1])))]
else:
    boxes = [('IMMUNITY', imm), ('VOTED OUT', vo), ('IDOLS & ADVANTAGES', ia), ('TOP SCORER THIS WEEK', ts)]

# ---------- draw ----------
day, year = S.aired(EP)
if FINAL: name = f'Survivor {S.n} Final Standings 11x17.pdf'
else: name = f'Survivor {S.n} Weekly Standings 11x17 - After E{EP}.pdf'
OUT = f'{S.out}/{name}'
c = canvas.Canvas(OUT, pagesize=(W, H))
c.setTitle(f'Survivor {S.n} Final Standings' if FINAL else f'Survivor {S.n} Weekly Standings - After Episode {EP}')
c.setAuthor('Ryan Bicker')

def fit(txt, font, size, maxw, minsize=6):
    while size > minsize and pdfmetrics.stringWidth(txt, font, size) > maxw: size -= 0.25
    return size

hb = 190; c.setFillColor(NAVY); c.rect(0, H - hb, W, hb, stroke=0, fill=1)
lg = Image.open(S.logo); lh = 150; lw = lh * lg.width / lg.height
c.drawImage(ImageReader(lg), M, H - hb + (hb - lh) / 2, lw, lh, mask='auto')
x = M + lw + 24
c.setFillColor(ORANGE); c.setFont('Extenda', 78 / CAP)
c.drawString(x, H - 104, 'FINAL STANDINGS' if FINAL else 'WEEKLY STANDINGS')
c.setFillColor('#FFFFFF'); c.setFont('PB', 17)
c.drawString(x + 2, H - 140, f'SURVIVOR {S.n}  ·  SEASON COMPLETE' if FINAL else f'AFTER EPISODE  {EP}')
c.setFont('PR', 13); c.setFillColor('#C8CFD8')
when = f'{"Finale aired" if FINAL else "Aired"} {day}, {year}' if day else ''
c.drawString(x + 2, H - 164, f'{when}       {S.league}'.strip())

# this week strip
y = H - hb - 22; bh = 92; gap = 12; n = 4; bw = (W - 2 * M - gap * (n - 1)) / n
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
        ('FINALE' if FINAL else 'THIS EP', M + 590, 78, 'c'), ('TOTAL', M + 668, W - M - (M + 668), 'c')]
hh = 26
c.setFillColor(NAVY); c.rect(M, top_y - hh, W - 2 * M, hh, stroke=0, fill=1)
c.setFillColor('#FFFFFF'); c.setFont('PB', 10)
for label, cx, cw, al in cols:
    if al == 'c': c.drawCentredString(cx + cw / 2, top_y - hh + 9, label)
    else: c.drawString(cx + 8, top_y - hh + 9, label)
foot = 104
rh = (top_y - hh - foot) / ROWS

def tri(tx, ty, up, col, s=8):
    c.setFillColor(col); p = c.beginPath()
    if up: p.moveTo(tx, ty); p.lineTo(tx + s, ty); p.lineTo(tx + s / 2, ty + s * 0.875)
    else: p.moveTo(tx, ty + s * 0.875); p.lineTo(tx + s, ty + s * 0.875); p.lineTo(tx + s / 2, ty)
    p.close(); c.drawPath(p, stroke=0, fill=1)

def dot(cx, cy, col, faded=False, r=3.6, ring=True):
    c.setFillColor(col); c.setFillAlpha(0.35 if faded else 1)
    c.circle(cx, cy, r, stroke=0, fill=1); c.setFillAlpha(1)
    if ring and common.light(col) and not faded:
        c.setStrokeColor(common.darker(col)); c.setLineWidth(0.5); c.circle(cx, cy, r, stroke=1, fill=0)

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
        gone = is_out(pk)
        # Still in at the merge = merged color (faded once out); earlier boots keep their tribe.
        pre = pk in gone_by and MERGE_EP and gone_by[pk] < MERGE_EP
        tribe = MERGE_TRIBE if merged and not pre else cast.get(pk, {}).get('tribe')
        dot(px + 12, mid, TRIBE.get(tribe, GRID), gone)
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

# footer legend (positions match the Season 51 prints; extra tribes push the rest right)
fy = M; lx = M; ly = fy + 46
used = [t for t in TRIBE if t != MERGE_TRIBE and any(v.get('tribe') == t for v in cast.values())]
c.setFont('PM', 9.5)
if merged:
    dot(lx + 4, ly + 3, TRIBE[MERGE_TRIBE], r=4, ring=False); c.setFillColor(NAVY); c.drawString(lx + 13, ly, MERGE_TRIBE)
    for i, t in enumerate(used): dot(lx + 66 + 10 * i, ly + 3, TRIBE[t], r=4, ring=False)
    c.setFillColor(NAVY); c.drawString(lx + 66 + 10 * len(used) + 2, ly, 'Pre-merge')
    sh = 116 + 10 * (len(used) - 3)
else:
    for i, t in enumerate(used):
        dot(lx + 4 + 60 * i, ly + 3, TRIBE[t], r=4, ring=False); c.setFillColor(NAVY); c.drawString(lx + 13 + 60 * i, ly, t)
    sh = 60 * (len(used) - 2)
c.setFillColor(MUTED); c.drawString(lx + 124 + sh, ly, 'Voted out'); w = pdfmetrics.stringWidth('Voted out', 'PM', 9.5)
c.setStrokeColor(MUTED); c.setLineWidth(1); c.line(lx + 124 + sh, ly + 3.5, lx + 124 + sh + w, ly + 3.5)
tri(lx + 196 + sh, ly, True, UP); c.setFillColor(NAVY); c.drawString(lx + 208 + sh, ly, 'Moved up')
tri(lx + 274 + sh, ly, False, DOWN); c.setFillColor(NAVY); c.drawString(lx + 286 + sh, ly, 'Moved down')
c.setFont('PB', 9.5); c.setFillColor('#D9682F'); c.drawString(lx + 368 + sh, ly, '2.5')
c.setFont('PM', 9.5); c.setFillColor(NAVY); c.drawString(lx + 386 + sh, ly, 'Castaway season points')
c.setFillColor(MUTED); c.setFont('PR', 9.5)
if FINAL:
    champ_first = ' & '.join(p['name'].split()[0] for p in players if p['rank'] == 1)
    note = fs.get('footer', f'Congrats, {champ_first}. Thanks for playing, everyone. See you in Season {S.n + 1}.')
else:
    note = ('Scoring starts with Episode %d. ' % FIRST if EP == FIRST else '') + 'Full episode-by-episode breakdown on the site.'
c.drawString(M, fy + 26, note)
qs = 72; qr = QrCodeWidget(S.site_url); b = qr.getBounds()
d = Drawing(qs, qs, transform=[qs / (b[2] - b[0]), 0, 0, qs / (b[3] - b[1]), 0, 0]); d.add(qr)
renderPDF.draw(d, c, W - M - qs, fy - 6)
c.setFillColor(NAVY); c.setFont('PB', 11)
c.drawRightString(W - M - qs - 8, fy + 13.5, fs.get('qr_title', 'Scan for the final standings') if FINAL else 'Scan for live standings')
c.setFont('PR', 9); c.setFillColor(MUTED)
c.drawRightString(W - M - qs - 8, fy, fs.get('qr_sub', 'recaps, standings, Hall of Fame') if FINAL else 'recaps, cast bios, scoring')
c.showPage(); c.save()
print('wrote', OUT)
print('  ' + ' | '.join(f'{l.lower()}: {m}' for l, (m, _) in boxes))
