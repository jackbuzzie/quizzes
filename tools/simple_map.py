"""Builds the 'Simple' train map (simple-map.js) for the Train Game.

A clean schematic in the spirit of phone transit apps: thick parallel lines,
white pills at stations, and labels that are either horizontal or at 45 degrees.
Coordinates are on a grid (1 unit = U px). Run:  python3 tools/simple_map.py
"""
import json, math, re, html

U = 44                      # px per grid unit
LW = 7                      # line width
GAP = 2.5                   # gap between parallel lines
PITCH = LW + GAP
FONT = 15                   # label size (px)

COL = {'T1': '#F99D1C', 'T2': '#0098CD', 'T3': '#F36F21', 'T4': '#005BA5', 'T5': '#C42490', 'T6': '#7C3E20',
       'T7': '#6F818E', 'T8': '#00964C', 'T9': '#D21F2F', 'M1': '#00959B', 'M2': '#9B9A9B', 'M3': '#9B9A9B'}
# left-to-right order of lines inside a bundle (looking along the bundle's direction)
RANK = ['T9', 'T1', 'T2', 'T3', 'T5', 'T6', 'T7', 'T4', 'T8', 'M1', 'M2', 'M3']

# ── Fixed points: interchanges and corners of the network ─────────────────────
A = {
    # city
    'Central': (0, 0), 'Town Hall': (0, -3), 'Wynyard': (0, -6), 'Circular Quay': (5.25, -8.5),
    'St James': (8, -4.5), 'Museum': (4.5, 0), 'Martin Place': (3, -3), 'Gadigal': (2, -2),
    'Barangaroo': (-3, -4.5), 'Hunter Street': (-4.5, 0), 'Redfern': (-3, 3),
    # north shore and north
    'Milsons Point': (-1, -7), 'North Sydney': (-2, -8), 'Waverton': (-3, -9), 'Wollstonecraft': (-4, -10),
    'St Leonards': (-5, -11), 'Artarmon': (-6, -12), 'Chatswood': (-7, -13), 'Crows Nest': (-5, -9),
    'Victoria Cross': (-4, -8), 'Gordon': (-7, -17), 'Hornsby': (-7, -23), 'Berowra': (-7, -27),
    'Epping': (-14, -15), 'Tallawong': (-23, -15), 'Cheltenham': (-12, -18),
    # east
    'Kings Cross': (10, -3), 'Edgecliff': (12, -3), 'Bondi Junction': (14, -3),
    # south
    'Waterloo': (0, 2.5), 'Sydenham': (-3, 8.5), 'Wolli Creek': (-3, 14.5), 'Green Square': (3, 4),
    'Sutherland': (-3, 27.5), 'Waterfall': (-3, 31.5), 'Cronulla': (3, 33.5), 'Bankstown': (-14, 8.5),
    # inner west and west
    'Strathfield': (-14, 3), 'North Strathfield': (-14, 0), 'Lidcombe': (-18, 3), 'Olympic Park': (-18, 0),
    'Berala': (-18, 4), 'Regents Park': (-18, 5), 'Parramatta': (-23, 3), 'Westmead': (-24, 3),
    'Harris Park': (-22, 3), 'Granville': (-21, 3), 'Blacktown': (-29, 3), 'St Marys': (-33, 3),
    'Emu Plains': (-37, 3), 'Richmond': (-29, -12), 'Bradfield': (-33, 9.5),
    'Cabramatta': (-22, 15), 'Liverpool': (-22, 18), 'Glenfield': (-22, 21.5), 'Macarthur': (-22, 27.5),
    'Leppington': (-26, 21.5), 'Chester Hill': (-20, 7), 'Carramar': (-20, 13),
}

# ── Corridors: [lines], [points], label side ─────────────────────────────────
# Points: a station name (fixed if in A, else spaced evenly between fixed points)
# or an (x, y) corner. Label sides: r l u d ur dl ul dr.
C = [
    # city
    (['T1', 'T2', 'T3', 'T4', 'T8', 'T9'], ['Central', 'Town Hall'], 'l'),
    (['T1', 'T2', 'T3', 'T8', 'T9'], ['Town Hall', 'Wynyard'], 'l'),
    (['T2', 'T3', 'T8'], ['Wynyard', (1.5, -6), (4, -8.5), 'Circular Quay', (6.5, -8.5), (8, -7), 'St James', (8, -1), (7, 0), 'Museum', 'Central'], 'u'),
    (['T1', 'T9'], ['Wynyard', 'Milsons Point', 'North Sydney', 'Waverton', 'Wollstonecraft', 'St Leonards', 'Artarmon', 'Chatswood'], 'r'),
    (['T1', 'T2', 'T3', 'T4', 'T8', 'T9'], ['Central', 'Redfern'], 'l'),
    (['T4'], ['Town Hall', 'Martin Place', 'Kings Cross', 'Edgecliff', 'Bondi Junction'], 'ur'),
    # metro north west / city / south west
    (['M1'], ['Tallawong', 'Rouse Hill', 'Kellyville', 'Bella Vista', 'Norwest', 'Hills Showground', 'Castle Hill', 'Cherrybrook', 'Epping'], 'dl'),
    (['M1'], ['Epping', 'Macquarie University', 'Macquarie Park', 'North Ryde', (-9, -15), 'Chatswood'], 'dl'),
    (['M1'], ['Chatswood', (-7, -11), 'Crows Nest', 'Victoria Cross', (-3, -7), 'Barangaroo', (1.5, -4.5), 'Martin Place', 'Gadigal', 'Central', 'Waterloo', (0, 5.5), 'Sydenham'], 'l'),
    (['M1'], ['Sydenham', 'Marrickville', 'Dulwich Hill', 'Hurlstone Park', 'Canterbury', 'Campsie', 'Belmore', 'Lakemba', 'Wiley Park', 'Punchbowl', 'Bankstown'], 'dl'),
    # metro west (M3) and western sydney airport (M2)
    (['T1', 'T5', 'M3'], ['Parramatta', 'Westmead'], 'dl'),
    (['M3'], ['Parramatta', (-20, 0), 'Olympic Park', 'North Strathfield', 'Burwood North', 'Five Dock', 'The Bays', 'Pyrmont', 'Hunter Street'], 'ur'),
    (['M2'], ['St Marys', 'Orchard Hills', 'Luddenham', 'Airport Business Park', 'Airport Terminal', 'Bradfield'], 'r'),
    # north shore, north, northern line
    (['T1', 'T9'], ['Chatswood', 'Roseville', 'Lindfield', 'Killara', 'Gordon'], 'r'),
    (['T1', 'T9'], ['Gordon', 'Pymble', 'Turramurra', 'Warrawee', 'Wahroonga', 'Waitara', 'Hornsby'], 'r'),
    (['T1'], ['Hornsby', 'Asquith', 'Mount Colah', 'Mount Kuring-gai', 'Berowra'], 'r'),
    (['T9'], ['Hornsby', 'Normanhurst', 'Thornleigh', 'Pennant Hills', 'Beecroft', 'Cheltenham', (-14, -16), 'Epping'], 'l'),
    (['T9'], ['Epping', 'Eastwood', 'Denistone', 'West Ryde', 'Meadowbank', 'Rhodes', 'Concord West', 'North Strathfield', 'Strathfield'], 'r'),
    # inner west and main west
    (['T1', 'T2', 'T3', 'T9'], ['Redfern', 'Macdonaldtown', 'Newtown', 'Stanmore', 'Petersham', 'Lewisham', 'Summer Hill', 'Ashfield', 'Croydon', 'Burwood', 'Strathfield'], 'ur'),
    (['T1', 'T2', 'T3'], ['Strathfield', 'Homebush', 'Flemington', 'Lidcombe'], 'ur'),
    (['T1', 'T2'], ['Lidcombe', 'Auburn', 'Clyde', 'Granville', 'Harris Park'], 'ur'),
    (['T1', 'T2', 'T5'], ['Harris Park', 'Parramatta'], 'ur'),
    (['T1', 'T5'], ['Westmead', 'Wentworthville', 'Pendle Hill', 'Toongabbie', 'Seven Hills', 'Blacktown'], 'ur'),
    (['T1'], ['Blacktown', 'Doonside', 'Rooty Hill', 'Mount Druitt', 'St Marys', 'Werrington', 'Kingswood', 'Penrith', 'Emu Plains'], 'ul'),
    (['T1', 'T5'], ['Blacktown', (-29, 0), 'Marayong', 'Quakers Hill', 'Schofields', 'Riverstone', 'Vineyard', 'Mulgrave', 'Windsor', 'Clarendon', 'East Richmond', 'Richmond'], 'l'),
    (['T7'], ['Lidcombe', 'Olympic Park'], 'r'),
    # bankstown, cumberland, leppington, campbelltown
    (['T3', 'T6'], ['Lidcombe', 'Berala', 'Regents Park'], 'r'),
    (['T6'], ['Regents Park', 'Birrong', (-16, 7), 'Yagoona', (-16, 8.5), 'Bankstown'], 'dl'),
    (['T3'], ['Regents Park', 'Sefton', 'Chester Hill', 'Leightonfield', 'Villawood', 'Carramar', (-20, 14), (-21, 15), 'Cabramatta'], 'r'),
    (['T2', 'T5'], ['Harris Park', (-22, 4), 'Merrylands', 'Guildford', 'Yennora', 'Fairfield', 'Canley Vale', 'Cabramatta'], 'l'),
    (['T2', 'T3', 'T5'], ['Cabramatta', 'Warwick Farm', 'Liverpool'], 'l'),
    (['T2', 'T5'], ['Liverpool', 'Casula', 'Glenfield'], 'l'),
    (['T2', 'T5'], ['Glenfield', 'Edmondson Park', 'Leppington'], 'dl'),
    (['T8'], ['Glenfield', 'Macquarie Fields', 'Ingleburn', 'Minto', 'Leumeah', 'Campbelltown', 'Macarthur'], 'r'),
    # south: illawarra, airport, east hills
    (['T4', 'T8'], ['Redfern', (-3, 3.5), 'Erskineville', 'St Peters', 'Sydenham'], 'dl'),
    (['T4', 'T8'], ['Sydenham', 'Tempe', 'Wolli Creek'], 'r'),
    (['T8'], ['Central', (3, 3), 'Green Square', 'Mascot', 'Domestic Airport', 'International Airport', (3, 8.5), 'Wolli Creek'], 'r'),
    (['T8'], ['Wolli Creek', 'Turrella', 'Bardwell Park', 'Bexley North', 'Kingsgrove', 'Beverly Hills', 'Narwee', 'Riverwood', 'Padstow', 'Revesby', 'Panania', 'East Hills', 'Holsworthy', (-15, 14.5), 'Glenfield'], 'dl'),
    (['T4'], ['Wolli Creek', 'Arncliffe', 'Banksia', 'Rockdale', 'Kogarah', 'Carlton', 'Allawah', 'Hurstville', 'Penshurst', 'Mortdale', 'Oatley', 'Como', 'Jannali', 'Sutherland'], 'r'),
    (['T4'], ['Sutherland', 'Loftus', 'Engadine', 'Heathcote', 'Waterfall'], 'l'),
    (['T4'], ['Sutherland', 'Kirrawee', 'Gymea', 'Miranda', 'Caringbah', 'Woolooware', 'Cronulla'], 'r'),
]

# Per-station label overrides (side), for busy spots
LABEL = {
    'Central': 'l', 'Redfern': 'ul', 'Town Hall': 'l', 'Wynyard': 'l', 'Museum': 'd', 'St James': 'r',
    'Circular Quay': 'u', 'Martin Place': 'ur', 'Gadigal': 'r', 'Barangaroo': 'l', 'Hunter Street': 'd',
    'Waterloo': 'r', 'Macdonaldtown': 'dl', 'Newtown': 'dl',
    'Chatswood': 'r', 'Epping': 'ul', 'Hornsby': 'r', 'Strathfield': 'dr', 'Homebush': 'd', 'Flemington': 'ur',
    'Macquarie University': 'ur', 'Macquarie Park': 'ur', 'North Ryde': 'ur', 'North Strathfield': 'ul',
    'Lidcombe': 'dl', 'Auburn': 'dl', 'Parramatta': 'dl', 'Westmead': 'dl', 'Harris Park': 'ur',
    'Blacktown': 'dl', 'St Marys': 'dl', 'Sydenham': 'r', 'Wolli Creek': 'r', 'Glenfield': 'r',
    'Cabramatta': 'l', 'Liverpool': 'l', 'Regents Park': 'l', 'Berala': 'r',
    'Bankstown': 'dl', 'Birrong': 'r', 'Yagoona': 'l', 'Olympic Park': 'ul', 'Sutherland': 'r',
    'Kings Cross': 'ur', 'Milsons Point': 'r', 'Leppington': 'd', 'Emu Plains': 'ul', 'Richmond': 'u',
    'Berowra': 'u', 'Tallawong': 'l', 'Macarthur': 'd', 'Waterfall': 'd', 'Cronulla': 'd', 'Bradfield': 'd',
    'Bondi Junction': 'ur',
}


def lens(pts):
    return [math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]


def along(pts, d):
    for i, l in enumerate(lens(pts)):
        if d <= l or i == len(pts) - 2:
            t = d / l if l else 0
            return (pts[i][0] + (pts[i + 1][0] - pts[i][0]) * t, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * t), i
        d -= l


def layout():
    pos = dict(A)
    paths = []      # (lines, polyline points in grid units, [(station, index-in-polyline)], side)
    for lines, pts, side in C:
        # split into runs between fixed points; place free stations evenly along each run
        fixed = [i for i, p in enumerate(pts) if isinstance(p, tuple) or p in pos]
        assert fixed[0] == 0 and fixed[-1] == len(pts) - 1, pts
        poly, stops = [], []
        for a, b in zip(fixed, fixed[1:]):
            run = pts[a:b + 1]
            corners = [r if isinstance(r, tuple) else pos[r] for r in run if isinstance(r, tuple) or r in pos]
            free = [r for r in run[1:-1] if not isinstance(r, tuple) and r not in pos]
            seg = [pos[run[0]] if not isinstance(run[0], tuple) else run[0]] + [c for c in corners[1:]]
            total = sum(lens(seg))
            for k, name in enumerate(free):
                p, _ = along(seg, total * (k + 1) / (len(free) + 1))
                pos[name] = (round(p[0], 3), round(p[1], 3))
        # rebuild the polyline with stations in place
        for p in pts:
            q = p if isinstance(p, tuple) else pos[p]
            if not poly or math.dist(poly[-1], q) > 1e-6:
                poly.append(q)
            if not isinstance(p, tuple):
                stops.append(p)
        paths.append((lines, poly, stops, side))
    return pos, paths


def offset_poly(poly, d):
    """Offset a polyline sideways by d (grid px), with mitred corners."""
    out = []
    n = len(poly)
    for i in range(n):
        if i == 0:
            dx, dy = poly[1][0] - poly[0][0], poly[1][1] - poly[0][1]
            L = math.hypot(dx, dy); nx, ny = -dy / L, dx / L
            out.append((poly[0][0] + nx * d, poly[0][1] + ny * d))
        elif i == n - 1:
            dx, dy = poly[i][0] - poly[i - 1][0], poly[i][1] - poly[i - 1][1]
            L = math.hypot(dx, dy); nx, ny = -dy / L, dx / L
            out.append((poly[i][0] + nx * d, poly[i][1] + ny * d))
        else:
            ax, ay = poly[i][0] - poly[i - 1][0], poly[i][1] - poly[i - 1][1]
            bx, by = poly[i + 1][0] - poly[i][0], poly[i + 1][1] - poly[i][1]
            La, Lb = math.hypot(ax, ay), math.hypot(bx, by)
            n1 = (-ay / La, ax / La); n2 = (-by / Lb, bx / Lb)
            mx, my = n1[0] + n2[0], n1[1] + n2[1]
            ml = math.hypot(mx, my)
            if ml < 1e-6:
                out.append((poly[i][0] + n1[0] * d, poly[i][1] + n1[1] * d)); continue
            mx, my = mx / ml, my / ml
            cos = mx * n1[0] + my * n1[1]
            out.append((poly[i][0] + mx * d / cos, poly[i][1] + my * d / cos))
    return out


def rounded(points, r=16):
    """SVG path through points with rounded corners."""
    p = points
    s = f'M{p[0][0]:.1f} {p[0][1]:.1f}'
    for i in range(1, len(p) - 1):
        ax, ay = p[i][0] - p[i - 1][0], p[i][1] - p[i - 1][1]
        bx, by = p[i + 1][0] - p[i][0], p[i + 1][1] - p[i][1]
        La, Lb = math.hypot(ax, ay), math.hypot(bx, by)
        if La < 1e-6 or Lb < 1e-6:
            continue
        rr = min(r, La / 2, Lb / 2)
        s += f' L{p[i][0] - ax / La * rr:.1f} {p[i][1] - ay / La * rr:.1f} Q{p[i][0]:.1f} {p[i][1]:.1f} {p[i][0] + bx / Lb * rr:.1f} {p[i][1] + by / Lb * rr:.1f}'
    s += f' L{p[-1][0]:.1f} {p[-1][1]:.1f}'
    return s


def build(stations):
    names = [s['n'] for s in stations]
    pos, paths = layout()
    missing = [n for n in names if n not in pos]
    extra = [n for n in pos if n not in names]
    assert not missing and not extra, (missing, extra)

    xs = [p[0] for p in pos.values()]; ys = [p[1] for p in pos.values()]
    M = 5  # margin (grid units) for labels
    ox, oy = (-min(xs) + M) * U, (-min(ys) + M * 0.7) * U
    W, H = round((max(xs) - min(xs) + 2 * M) * U), round((max(ys) - min(ys) + M * 1.4) * U)
    P = lambda p: (p[0] * U + ox, p[1] * U + oy)

    line_svg, ends = [], {n: [] for n in names}   # ends: where each line passes each station (px)
    for lines, poly, stops, side in paths:
        ppx = [P(p) for p in poly]
        order = sorted(lines, key=RANK.index)
        k = len(order)
        for j, ln in enumerate(order):
            d = (j - (k - 1) / 2) * PITCH
            op = offset_poly(ppx, d)
            line_svg.append(f'<path d="{rounded(op)}" stroke="{COL[ln]}" class="ln"/>')
            # where this line sits at each station
            for name in stops:
                c = P(pos[name])
                # nearest vertex of the offset polyline to the station centre
                i = min(range(len(ppx)), key=lambda q: math.dist(ppx[q], c))
                ends[name].append(op[i])

    # station markers: a capsule over every line position at the station
    mark_svg = []
    extent = {}
    for n in names:
        c = P(pos[n]); pts = ends[n] or [c]
        a, b = max(((p, q) for p in pts for q in pts), key=lambda t: math.dist(*t))
        extent[n] = max(math.dist(c, p) for p in pts)
        if math.dist(a, b) < 1:
            mark_svg.append(f'<circle cx="{c[0]:.1f}" cy="{c[1]:.1f}" r="6.5" class="mk"/>')
        else:
            mark_svg.append(f'<path d="M{a[0]:.1f} {a[1]:.1f} L{b[0]:.1f} {b[1]:.1f}" class="mkb"/>'
                            f'<path d="M{a[0]:.1f} {a[1]:.1f} L{b[0]:.1f} {b[1]:.1f}" class="mkw"/>')

    # labels (placeholders the game reveals)
    side_of = {}
    for lines, poly, stops, side in paths:
        for nm in stops:
            side_of.setdefault(nm, side)
    side_of.update(LABEL)
    lab_svg = []
    for k, s in enumerate(stations):
        n = s['n']; c = P(pos[n]); sd = side_of[n]
        g = extent[n] + 11
        q = g / math.sqrt(2)
        tr, anchor = {
            'r': (f'translate({c[0] + g:.1f} {c[1] + 5:.1f})', 'start'),
            'l': (f'translate({c[0] - g:.1f} {c[1] + 5:.1f})', 'end'),
            'u': (f'translate({c[0]:.1f} {c[1] - g:.1f})', 'middle'),
            'd': (f'translate({c[0]:.1f} {c[1] + g + 11:.1f})', 'middle'),
            'ur': (f'translate({c[0] + q:.1f} {c[1] - q:.1f}) rotate(-45)', 'start'),
            'dl': (f'translate({c[0] - q:.1f} {c[1] + q:.1f}) rotate(-45)', 'end'),
            'ul': (f'translate({c[0] - q:.1f} {c[1] - q:.1f}) rotate(45)', 'end'),
            'dr': (f'translate({c[0] + q:.1f} {c[1] + q:.1f}) rotate(45)', 'start'),
        }[sd]
        if sd in ('ur', 'dl', 'ul', 'dr'):
            tr += ' translate(0 5)'
        col = COL[sorted(s['L'], key=RANK.index)[0]]
        lab_svg.append(f'<g class="st sm" data-k="{k}" transform="{tr}">'
                       f'<rect class="chip" stroke="{col}"/><text class="qmark" text-anchor="{anchor}" fill="{col}">?</text>'
                       f'<g class="gl"><text class="lbl" text-anchor="{anchor}">{html.escape(n)}</text></g></g>')

    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" class="simple">'
           f'<rect width="{W}" height="{H}" class="bgr"/>'
           f'<g fill="none" stroke-width="{LW}" stroke-linecap="round" stroke-linejoin="round">{"".join(line_svg)}</g>'
           f'<g>{"".join(mark_svg)}</g><g>{"".join(lab_svg)}</g></svg>')
    pospx = {n: [round(P(pos[n])[0], 1), round(P(pos[n])[1], 1)] for n in names}
    return W, H, svg, pospx


if __name__ == '__main__':
    src = open('train-game.html', encoding='utf-8').read()
    data = json.loads(re.search(r'^const DATA=(\{.*?\});$', src, re.M).group(1))
    W, H, svg, pos = build(data['STATIONS'])
    with open('simple-map.js', 'w', encoding='utf-8') as f:
        f.write('// The "Simple" train map. Built by tools/simple_map.py; edit that, not this.\n')
        f.write('const SIMPLE_MAP=' + json.dumps({'W': W, 'H': H, 'svg': svg, 'pos': pos}, ensure_ascii=False) + ';\n')
    print('simple-map.js', W, 'x', H, len(svg) // 1024, 'KB')
