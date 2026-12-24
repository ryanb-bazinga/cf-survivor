"""CF Survivor wall badges for Cricut Print Then Cut.

Each badge is a 3in circle (scale down in Design Space). Run:
    python3 tools/wallprints/badges.py [--season NN] [--out DIR]
It writes one PDF and one 300 dpi transparent PNG per badge into Season NN/Badges,
plus "Badge Preview Sheet.pdf". The PNGs are what Cricut wants.
Add a new badge by writing an icon function and a line in BADGES.
"""
import math, os
from reportlab.pdfgen import canvas
from reportlab.pdfbase import pdfmetrics

import common

S = 216                     # 3 inches
C = S / 2
NAVY = '#121921'
WHITE = '#FFFFFF'
CAT = {                     # ring colour by category
    'idol': '#F9D002',      # gold
    'adv': '#ED8454',       # Survivor orange (matches the cards)
    'win': '#32B9DB',       # challenge blue
    'bad': '#D64545',       # punishment red
    'status': '#C9B37E',    # sand, neutral events
}

# ------------------------------------------------------------ icon helpers
def rrect(c, x, y, w, h, r, fill, stroke=None, lw=0):
    c.setFillColor(fill)
    if stroke:
        c.setStrokeColor(stroke); c.setLineWidth(lw)
    c.roundRect(x, y, w, h, r, stroke=1 if stroke else 0, fill=1)

def poly(c, pts, fill=None, stroke=None, lw=0, close=True):
    p = c.beginPath(); p.moveTo(*pts[0])
    for pt in pts[1:]: p.lineTo(*pt)
    if close: p.close()
    if fill: c.setFillColor(fill)
    if stroke: c.setStrokeColor(stroke); c.setLineWidth(lw)
    c.drawPath(p, fill=1 if fill else 0, stroke=1 if stroke else 0)

def line(c, x1, y1, x2, y2, col, lw, cap=1):
    c.setStrokeColor(col); c.setLineWidth(lw); c.setLineCap(cap); c.line(x1, y1, x2, y2)

def slash(c, cx, cy, r, col):
    """Circle with a diagonal bar, the universal 'no'."""
    c.setStrokeColor(col); c.setLineWidth(7); c.circle(cx, cy, r, stroke=1, fill=0)
    d = r * math.cos(math.pi / 4)
    line(c, cx - d, cy + d, cx + d, cy - d, col, 7, 0)

def idol(c, cx, cy, k=1.0, fill='#F9D002'):
    """Carved tiki idol: wide head, eyes, mouth, narrow body, feet."""
    w, h = 44 * k, 30 * k
    rrect(c, cx - w / 2, cy + 2 * k, w, h, 8 * k, fill)              # head
    rrect(c, cx - 15 * k, cy - 26 * k, 30 * k, 30 * k, 5 * k, fill)  # body
    rrect(c, cx - 15 * k, cy - 34 * k, 12 * k, 10 * k, 2 * k, fill)  # feet
    rrect(c, cx + 3 * k, cy - 34 * k, 12 * k, 10 * k, 2 * k, fill)
    rrect(c, cx - 25 * k, cy + 30 * k, 50 * k, 7 * k, 3 * k, fill)   # headdress
    c.setFillColor(NAVY)
    c.ellipse(cx - 15 * k, cy + 15 * k, cx - 5 * k, cy + 25 * k, stroke=0, fill=1)
    c.ellipse(cx + 5 * k, cy + 15 * k, cx + 15 * k, cy + 25 * k, stroke=0, fill=1)
    c.rect(cx - 11 * k, cy + 6 * k, 22 * k, 5 * k, stroke=0, fill=1)   # mouth
    for i in range(3):                                                 # body carving
        c.rect(cx - 9 * k, cy - 18 * k + i * 7 * k, 18 * k, 2.2 * k, stroke=0, fill=1)

def ballot(c, cx, cy, k=1.0):
    """Parchment vote with scribbled name lines."""
    rrect(c, cx - 24 * k, cy - 30 * k, 48 * k, 60 * k, 4 * k, WHITE)
    for i, wd in enumerate((32, 26, 30)):
        line(c, cx - 16 * k, cy + 14 * k - i * 12 * k, cx - 16 * k + wd * k, cy + 14 * k - i * 12 * k, NAVY, 3 * k)

def plus_badge(c, cx, cy, r, col, minus=False):
    c.setFillColor(col); c.circle(cx, cy, r, stroke=0, fill=1)
    line(c, cx - r * .55, cy, cx + r * .55, cy, NAVY, r * .32, 0)
    if not minus: line(c, cx, cy - r * .55, cx, cy + r * .55, NAVY, r * .32, 0)

# ------------------------------------------------------------ icons
def i_idol_found(c, x, y, col):  idol(c, x, y + 4)
def i_idol_played(c, x, y, col):
    idol(c, x - 6, y + 4)
    c.setFillColor('#3CB371'); c.circle(x + 26, y - 22, 14, stroke=0, fill=1)
    poly(c, [(x + 18, y - 22), (x + 24, y - 29), (x + 35, y - 15)], stroke=WHITE, lw=4, close=False)
def i_fake_idol(c, x, y, col):
    idol(c, x - 6, y + 4, fill='#9AA0A6')
    c.setFillColor(col); c.circle(x + 26, y - 22, 14, stroke=0, fill=1)
    c.setFillColor(NAVY); c.setFont('Helvetica-Bold', 22); c.drawCentredString(x + 26, y - 30, '?')
def i_nullifier(c, x, y, col):
    idol(c, x, y + 4, k=.85)
    slash(c, x, y + 4, 38, col)
def i_advantage(c, x, y, col):
    rrect(c, x - 22, y - 26, 44, 56, 2, WHITE)                          # scroll sheet
    rrect(c, x - 28, y + 24, 56, 12, 6, '#E8D9B5')                      # top roll
    rrect(c, x - 28, y - 32, 56, 12, 6, '#E8D9B5')                      # bottom roll
    for i in range(3):
        line(c, x - 14, y + 12 - i * 11, x + 14, y + 12 - i * 11, NAVY, 3)
def i_extra_vote(c, x, y, col):
    ballot(c, x - 6, y + 2); plus_badge(c, x + 22, y - 20, 14, col)
def i_steal_vote(c, x, y, col):
    ballot(c, x - 8, y + 2)
    poly(c, [(x + 6, y + 4), (x + 30, y + 4), (x + 30, y + 14), (x + 44, y - 2), (x + 30, y - 18), (x + 30, y - 8), (x + 6, y - 8)], fill=col)
def i_block_vote(c, x, y, col):
    ballot(c, x, y + 2, k=.8); slash(c, x, y + 2, 36, col)
def i_lost_vote(c, x, y, col):
    ballot(c, x, y + 2)
    line(c, x - 26, y + 30, x + 26, y - 26, col, 8, 1); line(c, x + 26, y + 30, x - 26, y - 26, col, 8, 1)
def i_knowledge(c, x, y, col):
    p = c.beginPath(); p.moveTo(x - 40, y + 2)
    p.curveTo(x - 20, y + 30, x + 20, y + 30, x + 40, y + 2)
    p.curveTo(x + 20, y - 26, x - 20, y - 26, x - 40, y + 2); p.close()
    c.setFillColor(WHITE); c.drawPath(p, fill=1, stroke=0)
    c.setFillColor(col); c.circle(x, y + 2, 15, stroke=0, fill=1)
    c.setFillColor(NAVY); c.circle(x, y + 2, 7, stroke=0, fill=1)
def i_safety(c, x, y, col):
    rrect(c, x - 30, y - 30, 34, 62, 3, WHITE)                          # door
    c.setFillColor(NAVY); c.circle(x - 4, y, 3, stroke=0, fill=1)
    poly(c, [(x + 4, y + 4), (x + 24, y + 4), (x + 24, y + 16), (x + 42, y - 2), (x + 24, y - 20), (x + 24, y - 8), (x + 4, y - 8)], fill=col)
def i_immunity(c, x, y, col):
    c.setFillColor('#E8D9B5')
    for i in range(15):                                                 # bead strand
        a = math.radians(195 + i * (150 / 14))
        c.circle(x + 44 * math.cos(a), y + 40 + 44 * math.sin(a), 5.5, stroke=0, fill=1)
    rrect(c, x - 15, y - 34, 30, 44, 8, WHITE)                          # carved pendant
    c.setFillColor(col); c.circle(x, y - 12, 8, stroke=0, fill=1)
    c.setFillColor(NAVY); c.rect(x - 9, y + 2, 18, 3, stroke=0, fill=1)
def i_reward(c, x, y, col):
    rrect(c, x - 30, y - 30, 60, 42, 3, WHITE)                          # box
    rrect(c, x - 34, y + 10, 68, 14, 3, WHITE)                          # lid
    c.setFillColor(col); c.rect(x - 6, y - 30, 12, 54, stroke=0, fill=1)  # ribbon
    c.ellipse(x - 26, y + 22, x - 2, y + 38, stroke=0, fill=1)
    c.ellipse(x + 2, y + 22, x + 26, y + 38, stroke=0, fill=1)
def flame(c, x, y, k, fill):
    p = c.beginPath(); p.moveTo(x, y - 34 * k)
    p.curveTo(x + 30 * k, y - 34 * k, x + 34 * k, y - 4 * k, x + 18 * k, y + 14 * k)
    p.curveTo(x + 14 * k, y + 4 * k, x + 8 * k, y + 2 * k, x + 6 * k, y + 6 * k)
    p.curveTo(x + 10 * k, y + 20 * k, x + 4 * k, y + 32 * k, x - 6 * k, y + 40 * k)
    p.curveTo(x - 2 * k, y + 26 * k, x - 12 * k, y + 16 * k, x - 20 * k, y + 8 * k)
    p.curveTo(x - 34 * k, y - 8 * k, x - 30 * k, y - 34 * k, x, y - 34 * k); p.close()
    c.setFillColor(fill); c.drawPath(p, fill=1, stroke=0)
def i_fire(c, x, y, col):
    flame(c, x, y, 1.0, '#ED8454'); flame(c, x, y - 10, .55, '#F9D002')
def i_sitd(c, x, y, col):
    rrect(c, x - 30, y - 28, 58, 58, 10, WHITE)
    c.setFillColor(NAVY)
    for dx, dy in ((-16, 16), (14, 16), (-1, 1), (-16, -14), (14, -14)):
        c.circle(x + dx, y + dy, 5.5, stroke=0, fill=1)
def i_exile(c, x, y, col):
    p = c.beginPath(); p.moveTo(x - 42, y - 26); p.curveTo(x - 20, y - 6, x + 20, y - 6, x + 42, y - 26); p.close()
    c.setFillColor('#E8D9B5'); c.drawPath(p, fill=1, stroke=0)          # sand
    line(c, x + 2, y - 14, x - 4, y + 22, '#B08A5A', 5)                  # trunk
    c.setFillColor('#5FB36B')
    for ang in (150, 110, 70, 30):
        a = math.radians(ang)
        p = c.beginPath(); p.moveTo(x - 4, y + 22)
        p.curveTo(x - 4 + 14 * math.cos(a), y + 34 + 6 * math.sin(a), x - 4 + 28 * math.cos(a), y + 22 + 16 * math.sin(a) - 10,
                  x - 4 + 30 * math.cos(a), y + 22 + 12 * math.sin(a) - 16)
        p.lineTo(x - 4, y + 22); p.close(); c.drawPath(p, fill=1, stroke=0)
def i_journey(c, x, y, col):
    c.setStrokeColor(WHITE); c.setLineWidth(5); c.circle(x, y + 2, 34, stroke=1, fill=0)
    poly(c, [(x, y + 30), (x + 9, y + 2), (x, y - 26), (x - 9, y + 2)], fill=WHITE)
    poly(c, [(x, y + 30), (x + 9, y + 2), (x - 9, y + 2)], fill=col)
    c.setFillColor(NAVY); c.circle(x, y + 2, 3.5, stroke=0, fill=1)
def i_beware(c, x, y, col):
    poly(c, [(x, y + 36), (x + 38, y - 28), (x - 38, y - 28)], fill=col)
    rrect(c, x - 4, y - 8, 8, 30, 3, NAVY); c.setFillColor(NAVY); c.circle(x, y - 17, 4.5, stroke=0, fill=1)
def i_jury(c, x, y, col):
    c.saveState(); c.translate(x, y + 4); c.rotate(35)
    rrect(c, -26, 4, 52, 20, 5, WHITE)                                   # gavel head
    rrect(c, -4, -40, 8, 46, 3, '#E8D9B5')                               # handle
    c.restoreState()
    rrect(c, x - 30, y - 34, 44, 8, 3, WHITE)                            # sound block
def i_torch_out(c, x, y, col):
    poly(c, [(x - 7, y - 36), (x + 7, y - 36), (x + 11, y + 8), (x - 11, y + 8)], fill='#B08A5A')
    rrect(c, x - 14, y + 6, 28, 10, 3, '#E8D9B5')
    for i, dx in enumerate((-6, 2, -2)):                                 # smoke curls
        p = c.beginPath(); p.moveTo(x + dx, y + 18)
        p.curveTo(x + dx + 10, y + 26, x + dx - 10, y + 32, x + dx + 2, y + 42)
        c.setStrokeColor('#9AA0A6'); c.setLineWidth(3); c.drawPath(p, stroke=1, fill=0)

# ------------------------------------------------------------ badge list
BADGES = [
    # file stem,        label lines,                    category, icon
    ('idol-found',      ['IDOL', 'FOUND'],              'idol',   i_idol_found),
    ('idol-played',     ['IDOL', 'PLAYED'],             'idol',   i_idol_played),
    ('fake-idol',       ['FAKE', 'IDOL'],               'idol',   i_fake_idol),
    ('idol-nullifier',  ['IDOL', 'NULLIFIER'],          'adv',    i_nullifier),
    ('advantage',       ['ADVANTAGE'],                  'adv',    i_advantage),
    ('extra-vote',      ['EXTRA', 'VOTE'],              'adv',    i_extra_vote),
    ('steal-a-vote',    ['STEAL', 'A VOTE'],            'adv',    i_steal_vote),
    ('block-a-vote',    ['BLOCK', 'A VOTE'],            'adv',    i_block_vote),
    ('knowledge-is-power', ['KNOWLEDGE', 'IS POWER'],   'adv',    i_knowledge),
    ('safety-without-power', ['SAFETY WITHOUT', 'POWER'], 'adv',  i_safety),
    ('immunity',        ['IMMUNITY'],                   'win',    i_immunity),
    ('reward',          ['REWARD'],                     'win',    i_reward),
    ('fire-winner',     ['WON', 'FIRE'],                'win',    i_fire),
    ('lost-vote',       ['LOST', 'VOTE'],               'bad',    i_lost_vote),
    ('beware',          ['BEWARE'],                     'bad',    i_beware),
    ('shot-in-the-dark', ['SHOT IN', 'THE DARK'],       'status', i_sitd),
    ('exile',           ['EXILE'],                      'status', i_exile),
    ('journey',         ['JOURNEY'],                    'status', i_journey),
    ('jury',            ['JURY'],                       'status', i_jury),
]

def badge(c, label, cat, icon, ox=0, oy=0):
    col = CAT[cat]
    c.saveState(); c.translate(ox, oy)
    c.setFillColor(WHITE); c.circle(C, C, 107, stroke=0, fill=1)        # cut margin
    c.setFillColor(col);   c.circle(C, C, 101, stroke=0, fill=1)        # category ring
    c.setFillColor(NAVY);  c.circle(C, C, 86, stroke=0, fill=1)
    c.setStrokeColor(col); c.setLineWidth(1.5); c.setDash(2, 4)
    c.circle(C, C, 80, stroke=1, fill=0); c.setDash()                   # stitched inner edge
    two = len(label) == 2
    c.saveState(); c.translate(C, C + (34 if two else 26)); c.scale(.84 if two else 1, .84 if two else 1)
    icon(c, 0, 0, col); c.restoreState()
    # label: Extenda, sized to fit the lower part of the disc
    maxw = {1: 124, 2: 112}[len(label)]
    size = min(34 if len(label) == 2 else 44,
               min(maxw / (pdfmetrics.stringWidth(t, 'Extenda', 1)) for t in label))
    c.setFillColor(col if cat != 'bad' else WHITE)
    c.setFont('Extenda', size)
    if len(label) == 1:
        c.drawCentredString(C, C - 58, label[0])
    else:
        c.drawCentredString(C, C - 34, label[0])
        c.drawCentredString(C, C - 34 - size * .9, label[1])
    c.restoreState()

if __name__ == '__main__':
    SEASON, _ = common.season_from_args('CF Survivor wall badges (Cricut Print Then Cut).')
    common.register_fonts(SEASON, ('Extenda',))
    out = SEASON.out if SEASON.out != SEASON.folder else os.path.join(SEASON.folder, 'Badges')
    os.makedirs(out, exist_ok=True)
    try:
        import pypdfium2
    except ImportError:
        pypdfium2 = None
        print('pypdfium2 is not installed, so PDFs only (no PNGs). See README.md for setup.')
    for stem, label, cat, icon in BADGES:
        pdf = os.path.join(out, f'{stem}.pdf')
        c = canvas.Canvas(pdf, pagesize=(S, S))
        badge(c, label, cat, icon); c.save()
        if pypdfium2:  # transparent 300 dpi PNG for Cricut
            page = pypdfium2.PdfDocument(pdf)[0]
            img = page.render(scale=300 / 72 - 1e-6, fill_color=(0, 0, 0, 0)).to_pil()  # 900 px, not 901
            img.save(os.path.join(out, f'{stem}.png'))
    # preview sheet, 5 across on letter
    sc = .5; cols = 5
    c = canvas.Canvas(os.path.join(out, 'Badge Preview Sheet.pdf'), pagesize=(612, 792))
    for i, (stem, label, cat, icon) in enumerate(BADGES):
        c.saveState()
        c.translate(36 + (i % cols) * 110, 792 - 150 - (i // cols) * 120); c.scale(sc, sc)
        badge(c, label, cat, icon); c.restoreState()
    c.save()
    print('wrote', len(BADGES), 'badges to', out)
