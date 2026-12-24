"""Shared settings, paths, fonts and workbook reading for the wall print scripts.

Season facts (tribes and colors, merge, air dates, which episode counts first)
come from the site's data/config.json, so they are typed in one place.
Print-only settings (folders, logo, photos, final-print wording) live in
settings.json next to this file. See README.md for the weekly steps.
"""
import argparse, datetime, json, os, re, sys

HERE = os.path.dirname(os.path.abspath(__file__))
REPO = os.path.dirname(os.path.dirname(HERE))
SITE_CONFIG = os.path.join(REPO, 'data', 'config.json')
SETTINGS_FILE = os.path.join(HERE, 'settings.json')

NAVY = '#121921'; ORANGE = '#ED8454'


def die(msg):
    sys.exit(f'\nSTOPPED: {msg}\n')


def need(path, what, hint=''):
    if not os.path.exists(path):
        die(f'{what} not found:\n  {path}' + (f'\n{hint}' if hint else ''))
    return path


def load_json(path):
    with open(path) as fh:
        return json.load(fh)


class Season:
    """Everything a print script needs to know about one season."""

    def __init__(self, number=None, root=None, out=None):
        self.settings = load_json(need(SETTINGS_FILE, 'settings.json'))
        self.site = load_json(need(SITE_CONFIG, 'Site config (data/config.json)'))
        self.n = int(number or self.settings.get('season') or self.site['currentSeason'])
        self.root = os.path.expanduser(root or os.environ.get('SURVIVOR_ROOT') or self.settings['root'])
        need(self.root, 'League folder', 'Set "root" in settings.json or pass --root.')
        self.cfg = self.site.get('seasons', {}).get(str(self.n))
        if not self.cfg:
            die(f'Season {self.n} is not in data/config.json under "seasons". Add it there first '
                '(tribes, episode air dates), the same step the site needs.')
        self.s = self.settings.get('seasons', {}).get(str(self.n), {})
        self.folder = os.path.join(self.root, f'Season {self.n}')
        self.out = os.path.expanduser(out) if out else os.path.join(self.folder, self.s.get('out', ''))
        os.makedirs(self.out, exist_ok=True)
        self.site_url = self.settings['site_url']
        self.league = self.settings.get('league_name', 'CF Survivor Fantasy Draft')

    # ---- paths ----
    def path(self, key, default):
        p = self.s.get(key, default).format(n=self.n)
        return p if os.path.isabs(p) else os.path.join(self.root, p)

    @property
    def workbook(self):
        return need(self.path('workbook', 'Season {n}/Survivor Tracking Season {n}.xlsx'),
                    'Tracking workbook', 'Pass --season or set "workbook" for this season in settings.json.')

    @property
    def logo(self):
        return need(self.path('logo', 'Season {n}/Graphics/US_S{n}_logo.png'), 'Season logo',
                    'Save the logo as a PNG there, or set "logo" for this season in settings.json.')

    @property
    def photos(self):
        return self.path('photos', 'Season {n}/Graphics/Survivor Pictures')

    # ---- season facts from data/config.json ----
    @property
    def tribes(self):
        """Tribe name -> color, in config order."""
        return {t['name']: t['color'] for t in self.cfg.get('tribes', [])}

    @property
    def merge(self):
        return self.cfg.get('merge') or {}

    def episode(self, n):
        return self.cfg.get('episodes', {}).get(str(n), {})

    @property
    def first_scored(self):
        eps = self.cfg.get('episodes', {})
        for k in sorted(eps, key=int):
            if eps[k].get('counts', True):
                return int(k)
        return 1

    def aired(self, n):
        """('Dec 9', '2026') from the config air date, or ('', '') if unknown."""
        d = self.episode(n).get('airs')
        if not d:
            return '', ''
        d = datetime.date.fromisoformat(d)
        return f'{d:%b} {d.day}', str(d.year)


def season_from_args(description, extra=None):
    ap = argparse.ArgumentParser(description=description)
    ap.add_argument('--season', type=int, help='season number (default: settings.json, else the site\'s currentSeason)')
    ap.add_argument('--root', help='league folder holding Season NN (default: settings.json root)')
    ap.add_argument('--out', help='folder for the PDF (default: the Season NN folder)')
    if extra:
        extra(ap)
    args = ap.parse_args()
    return Season(args.season, args.root, args.out), args


# ---------------------------------------------------------------- fonts ---
def font_file(season, name):
    """Look in tools/wallprints/fonts first, then the Vault fonts folder."""
    vault = os.path.join(season.root, season.settings.get('fonts_dir', 'HQ/wallprints'))
    for d in (os.path.join(HERE, 'fonts'), vault):
        p = os.path.join(d, name)
        if os.path.exists(p):
            return p
    die(f'Font {name} not found in tools/wallprints/fonts or {vault}.\n'
        'Extenda and Aileron live in the Vault (Extenda is a paid font, kept out of this public repo).')


def register_fonts(season, which=('Extenda', 'Poppins')):
    """Registers fonts and returns the Extenda cap-height ratio."""
    from reportlab.pdfbase import pdfmetrics
    from reportlab.pdfbase.ttfonts import TTFont
    from fontTools.ttLib import TTFont as FT
    cap = None
    if 'Extenda' in which:
        ext = font_file(season, 'extenda_u.ttf')
        pdfmetrics.registerFont(TTFont('Extenda', ext))
        f = FT(ext); cap = f['OS/2'].sCapHeight / f['head'].unitsPerEm
    if 'Aileron' in which:
        pdfmetrics.registerFont(TTFont('Aileron', font_file(season, 'aileron_u.ttf')))
    if 'Poppins' in which:
        for alias, file in (('PB', 'Poppins-Bold.ttf'), ('PSB', 'Poppins-Medium.ttf'),
                            ('PM', 'Poppins-Medium.ttf'), ('PR', 'Poppins-Regular.ttf')):
            pdfmetrics.registerFont(TTFont(alias, font_file(season, file)))
    return cap


# ---------------------------------------------------------------- names ---
def short_name(season, name):
    """'Angelica "Jelly" Loblack' -> 'Jelly Loblack'; 'Danny "Kilby" Kilby' -> 'Kilby'."""
    override = season.s.get('short_names', {})
    if name in override:
        return override[name]
    m = re.match(r'^(.*?)"(.+?)"\s*(.*)$', name or '')
    if not m:
        return name
    nick, last = m.group(2).strip(), m.group(3).strip()
    return nick if not last or last == nick else f'{nick} {last}'


def light(hex_color):
    h = hex_color.lstrip('#'); r, g, b = (int(h[i:i + 2], 16) / 255 for i in (0, 2, 4))
    return 0.2126 * r + 0.7152 * g + 0.0722 * b > 0.6


def darker(hex_color, k=0.8):
    h = hex_color.lstrip('#')
    return '#' + ''.join(f'{int(int(h[i:i + 2], 16) * k):02X}' for i in (0, 2, 4))


# ------------------------------------------------------------- workbook ---
def read_workbook(season):
    """Reads the tracking workbook and works every score out from the checkboxes.

    Excel's saved totals are only a cross-check. A workbook saved by a script and
    never opened in Excel keeps old totals (the Season 51 handoff copy did), so the
    checkboxes are the truth. Returns a dict; prints a warning when they disagree.
    """
    import warnings
    import openpyxl
    warnings.filterwarnings('ignore', category=UserWarning, module='openpyxl')
    wb = openpyxl.load_workbook(season.workbook, data_only=True)

    ep_tabs = sorted((int(m.group(1)), name) for name in wb.sheetnames
                     for m in [re.fullmatch(r'E(\d+)', name)] if m)
    n_eps = season.s.get('episodes') or len(ep_tabs)
    episodes = {}
    for num, name in ep_tabs[:n_eps]:
        ws = wb[name]
        labels = [c.value for c in ws[2]]
        values = [c.value for c in ws[3]]
        cols = {}
        for i, (lab, val) in enumerate(zip(labels, values)):
            if i >= 3 and lab and isinstance(val, (int, float)):
                cols[lab] = (i, val)
        elim = cols.pop('ELIMINATED', None)
        rows = {}
        for r in ws.iter_rows(min_row=4, values_only=True):
            if len(r) < 3 or not r[2]:
                continue
            ticks = {lab for lab, (i, _) in cols.items() if i < len(r) and r[i] is True}
            pts = sum(cols[lab][1] for lab in ticks)
            rows[r[2]] = {'ticks': ticks, 'points': pts, 'saved': float(r[1] or 0),
                          'out': bool(elim and elim[0] < len(r) and r[elim[0]] is True)}
        episodes[num] = {'values': {lab: v for lab, (_, v) in cols.items()}, 'rows': rows,
                         'has_elim': bool(elim)}

    cast = {}
    for r in wb['Cast'].iter_rows(min_row=4, values_only=True):
        if r[0]:
            cast[r[0]] = {'tribe': r[1], 'status': r[2]}

    dash = wb['Dashboard']
    hdr = [c.value for c in dash[12]]
    ep_cols = {int(m.group(1)): i for i, v in enumerate(hdr)
               for m in [re.fullmatch(r'E(\d+)', str(v or ''))] if m}
    players = []
    for r in dash.iter_rows(min_row=13, max_row=80, values_only=True):
        if not r[1]:
            continue
        picks = [r[4], r[5], r[6]]
        eps = {e: sum(episodes[e]['rows'].get(p, {}).get('points', 0) for p in picks if p)
               for e in episodes}
        saved = {e: float(r[i] or 0) for e, i in ep_cols.items() if e in episodes}
        players.append({'name': r[1], 'picks': picks, 'eps': eps, 'saved': saved})

    stale = [(p['name'], e) for p in players for e in p['eps'] if abs(p['eps'][e] - p['saved'].get(e, 0)) > 1e-9]
    stale += [(c, e) for e, ep in episodes.items() for c, row in ep['rows'].items()
              if abs(row['points'] - row['saved']) > 1e-9]
    if stale:
        print(f'WARNING: {len(stale)} saved totals in the workbook do not match its checkboxes '
              f'(first: {stale[0][0]}, E{stale[0][1]}).\n'
              '  The print uses the checkboxes. Open the workbook in Excel and save it so the two agree.')
    return {'episodes': episodes, 'cast': cast, 'players': players, 'n_eps': n_eps}
