"""Builds the 'Simple' train map (simple-map.js) for the Train Game.

A clean schematic in the style of phone transit maps: thick parallel lines, white
pills at stations, labels flat or at 45 degrees. Positions are on a grid where
1 unit = U px. Run from the repo root:  python3 tools/simple_map.py
"""
import json, math, re, html

U = 70                      # px per grid unit
LW = 10                     # line width
PITCH = 13                  # distance between parallel lines
FONT = 15

COL = {'T1': '#F99D1C', 'T2': '#0098CD', 'T3': '#F36F21', 'T4': '#005BA5', 'T5': '#C42490', 'T6': '#7C3E20',
       'T7': '#6F818E', 'T8': '#00964C', 'T9': '#D21F2F', 'M1': '#00959B', 'M2': '#9B9A9B', 'M3': '#9B9A9B'}
# Order of lines across a bundle. The first line goes on the up/left side of the bundle.
RANK = ['T9', 'T1', 'T2', 'T3', 'T5', 'T6', 'T7', 'T8', 'T4', 'M1', 'M2', 'M3']

# ── Fixed points (stations whose position is set; the rest are spaced evenly) ──
A = {
    # city
    'Town Hall': (0, 0), 'Wynyard': (0, -1.4), 'Central': (-0.7, 1.5), 'Redfern': (-1.5, 2.3),
    'Circular Quay': (2.2, -2.4), 'St James': (3.6, 0.3), 'Museum': (2.0, 1.2),
    'Martin Place': (1.3, -0.7), 'Gadigal': (1.3, 0.2), 'Barangaroo': (-0.557, -2.15),
    'Milsons Point': (-0.7, -3.3), 'Kings Cross': (4.4, -0.7), 'Edgecliff': (5.1, -0.7), 'Bondi Junction': (5.8, -0.7),
    'Waterloo': (0.5, 3.0), 'Green Square': (0, 3.1), 'Mascot': (0, 4.3),
    'Domestic Airport': (-0.6, 5.2), 'International Airport': (-1.2, 5.8),
    # north
    'Chatswood': (-4.9, -7.5), 'Gordon': (-7.02, -9.62), 'Hornsby': (-10.2, -12.8), 'Berowra': (-10.2, -15.2),
    'Epping': (-10.2, -7.6), 'Concord West': (-10.2, -1.09), 'North Strathfield': (-10.2, 0.0),
    'Cherrybrook': (-11.8, -8.05), 'Tallawong': (-17.8, -8.05), 'Macquarie University': (-9.0, -7.6), 'Macquarie Park': (-7.9, -7.6), 'North Ryde': (-6.9, -7.6),
    # south
    'Erskineville': (-2.5, 3.3), 'St Peters': (-3.1, 3.9), 'Sydenham': (-3.8, 4.6), 'Tempe': (-4.1, 5.6),
    'Wolli Creek': (-4.1, 6.8), 'Sutherland': (-4.1, 14.6), 'Waterfall': (-4.1, 17.0), 'Cronulla': (-0.5, 18.2),
    'Bankstown': (-10.4, 4.6), 'Holsworthy': (-13.6, 6.8),
    # inner west, west
    'Macdonaldtown': (-4.3, 2.5), 'Strathfield': (-10.2, 2.5), 'Lidcombe': (-12.0, 2.5),
    'Olympic Park': (-12.0, 0.0), 'Hunter Street': (-4.4, 0.0),
    'Berala': (-14.2, 3.2), 'Regents Park': (-14.2, 3.9),
    'Auburn': (-15.15, 1.9), 'Granville': (-16.55, 0.5), 'Harris Park': (-17.25, -0.2), 'Parramatta': (-17.95, -0.9),
    'Westmead': (-18.65, -1.6), 'Blacktown': (-22.15, -5.1), 'Quakers Hill': (-23.55, -6.5), 'Richmond': (-23.95, -11.7),
    'St Marys': (-25.65, -5.6), 'Emu Plains': (-28.65, -5.6), 'Bradfield': (-25.65, -2.6),
    'Cabramatta': (-19.9, 4.6), 'Liverpool': (-19.9, 6.0), 'Glenfield': (-19.9, 7.6), 'Macarthur': (-19.9, 11.2),
    'Leppington': (-21.5, 7.6),
}
CEN = A['Central']


def at_central(k):  # a point on the Central pill, k units towards its south-east end
    return (CEN[0] + k * 0.7071, CEN[1] + k * 0.7071)


# ── Corridors: (lines, points, label side, options) ───────────────────────────
# Points: a station (fixed if in A, else spaced evenly between fixed points), an (x, y)
# corner, or ('@', station, (x, y)) where this corridor passes the station off its centre.
# Options: shift = lanes to move the whole bundle sideways (negative = towards up/left).
C = [
    # city
    (['T9', 'T1', 'T2', 'T3', 'T8', 'T4'], ['Central', (0, 0.8), 'Town Hall'], 'l', {}),
    (['T9', 'T1', 'T2', 'T3', 'T8'], ['Town Hall', 'Wynyard'], 'l', {}),
    (['T9', 'T1'], ['Wynyard', (0, -2.6), 'Milsons Point', 'North Sydney', 'Waverton', 'Wollstonecraft', 'St Leonards', 'Artarmon', 'Chatswood'], 'r', {'shift': -1.5}),
    (['T2', 'T3', 'T8'], ['Wynyard', (0, -2.4), 'Circular Quay', (3.6, -2.4), 'St James', (3.6, 1.2), 'Museum', (0.74, 1.2), ('@', 'Central', at_central(0.8))], 'u', {'shift': 1}),
    (['T9', 'T1', 'T2', 'T3', 'T8', 'T4'], ['Central', 'Redfern'], 'l', {}),
    (['T4'], ['Town Hall', (0.7, -0.7), 'Martin Place', 'Kings Cross', 'Edgecliff', 'Bondi Junction'], 'ur', {}),
    # metro north west, north shore, city and south west
    (['M1'], ['Tallawong', 'Rouse Hill', 'Kellyville', 'Bella Vista', 'Norwest', 'Hills Showground', 'Castle Hill', 'Cherrybrook', (-10.65, -8.05), 'Epping'], 'dl', {}),
    # Chatswood to Barangaroo: one lane outside T9, hugging the North Shore line
    (['M1'], ['Epping', 'Macquarie University', 'Macquarie Park', 'North Ryde', (-5.788, -7.6), ('@', 'Chatswood', (-5.294, -7.106)),
              'Crows Nest', 'Victoria Cross', (-0.557, -2.369), 'Barangaroo', (-0.557, -1.85), (1.3, -1.85), 'Martin Place', 'Gadigal', (1.3, 1.12),
              ('@', 'Central', at_central(1.15)), (0.5, 2.7), 'Waterloo', (0.5, 3.2), (-0.9, 4.6), 'Sydenham'], 'dl', {}),
    (['M1'], ['Sydenham', 'Marrickville', 'Dulwich Hill', 'Hurlstone Park', 'Canterbury', 'Campsie', 'Belmore', 'Lakemba', 'Wiley Park', 'Punchbowl', 'Bankstown'], 'dl', {}),
    # north shore, north, northern line
    (['T9', 'T1'], ['Chatswood', 'Roseville', 'Lindfield', 'Killara', 'Gordon'], 'r', {'shift': -1.5}),
    (['T1'], ['Gordon', 'Pymble', 'Turramurra', 'Warrawee', 'Wahroonga', 'Waitara', 'Hornsby'], 'r', {'shift': -1}),
    (['T1'], ['Hornsby', 'Asquith', 'Mount Colah', 'Mount Kuring-gai', 'Berowra'], 'r', {}),
    (['T9'], ['Hornsby', 'Normanhurst', 'Thornleigh', 'Pennant Hills', 'Beecroft', 'Cheltenham', 'Epping'], 'l', {}),
    (['T9'], ['Epping', 'Eastwood', 'Denistone', 'West Ryde', 'Meadowbank', 'Rhodes', 'Concord West', 'North Strathfield', 'Strathfield'], 'l', {}),
    # inner west and the west
    (['T9', 'T1', 'T2', 'T3'], ['Redfern', (-1.7, 2.5), 'Macdonaldtown', 'Newtown', 'Stanmore', 'Petersham', 'Lewisham', 'Summer Hill', 'Ashfield', 'Croydon', 'Burwood', 'Strathfield'], 'dl', {}),
    (['T1', 'T2', 'T3'], ['Strathfield', 'Homebush', 'Flemington', 'Lidcombe'], 'dl', {}),
    (['T1', 'T2'], ['Lidcombe', (-14.55, 2.5), 'Auburn', 'Clyde', 'Granville'], 'dl', {'shift': -1}),
    (['T1', 'T2'], ['Granville', 'Harris Park'], 'l', {}),
    (['T1', 'T2', 'T5'], ['Harris Park', 'Parramatta'], 'l', {}),
    (['T1', 'T5', 'M3'], ['Parramatta', 'Westmead'], 'l', {}),
    (['T1', 'T5'], ['Westmead', 'Wentworthville', 'Pendle Hill', 'Toongabbie', 'Seven Hills', 'Blacktown'], 'l', {}),
    (['T1', 'T5'], ['Blacktown', 'Marayong', 'Quakers Hill', (-23.95, -6.9), 'Schofields', 'Riverstone', 'Vineyard', 'Mulgrave', 'Windsor', 'Clarendon', 'East Richmond', 'Richmond'], 'r', {}),
    (['T1'], ['Blacktown', (-22.65, -5.6), 'Doonside', 'Rooty Hill', 'Mount Druitt', 'St Marys', 'Werrington', 'Kingswood', 'Penrith', 'Emu Plains'], 'ul', {'shift': -0.5}),
    (['M2'], ['St Marys', 'Orchard Hills', 'Luddenham', 'Airport Business Park', 'Airport Terminal', 'Bradfield'], 'l', {}),
    (['M3'], ['Parramatta', (-12.9, -0.9), 'Olympic Park', 'North Strathfield', 'Burwood North', 'Five Dock', 'The Bays', 'Pyrmont', 'Hunter Street'], 'ur', {}),
    (['T7'], ['Lidcombe', 'Olympic Park'], 'r', {}),
    # bankstown, cumberland, leppington, campbelltown
    (['T3', 'T6'], ['Lidcombe', (-14.2, 2.5), 'Berala', 'Regents Park', (-14.2, 4.6)], 'l', {'shift': 1}),
    (['T6'], [(-14.2, 4.6), 'Birrong', 'Yagoona', 'Bankstown'], 'dl', {}),
    (['T3'], [(-14.2, 4.6), 'Sefton', 'Chester Hill', 'Leightonfield', 'Villawood', 'Carramar', 'Cabramatta'], 'dl', {}),
    (['T2', 'T5'], ['Harris Park', 'Merrylands', 'Guildford', 'Yennora', 'Fairfield', 'Canley Vale', (-19.9, 2.45), 'Cabramatta'], 'l', {}),
    (['T2', 'T3', 'T5'], ['Cabramatta', 'Warwick Farm', 'Liverpool'], 'l', {}),
    (['T2', 'T5'], ['Liverpool', 'Casula', 'Glenfield'], 'l', {}),
    (['T2', 'T5'], ['Glenfield', 'Edmondson Park', 'Leppington'], 'dl', {}),
    (['T8'], ['Glenfield', 'Macquarie Fields', 'Ingleburn', 'Minto', 'Leumeah', 'Campbelltown', 'Macarthur'], 'r', {}),
    # south: illawarra, airport, east hills
    (['T4', 'T8'], ['Redfern', 'Erskineville', 'St Peters', 'Sydenham', (-4.1, 4.9), 'Tempe', 'Wolli Creek'], 'l', {}),
    (['T8'], [('@', 'Central', at_central(1.0)), (0, 2.4), 'Green Square', 'Mascot', (0, 4.6), 'Domestic Airport', 'International Airport', (-2.2, 6.8), 'Wolli Creek'], 'r', {}),
    (['T8'], ['Wolli Creek', 'Turrella', 'Bardwell Park', 'Bexley North', 'Kingsgrove', 'Beverly Hills', 'Narwee', 'Riverwood', 'Padstow', 'Revesby', 'Panania', 'East Hills', 'Holsworthy', (-19.1, 6.8), 'Glenfield'], 'dl', {}),
    (['T4'], ['Wolli Creek', 'Arncliffe', 'Banksia', 'Rockdale', 'Kogarah', 'Carlton', 'Allawah', 'Hurstville', 'Penshurst', 'Mortdale', 'Oatley', 'Como', 'Jannali', 'Sutherland'], 'r', {}),
    (['T4'], ['Sutherland', 'Loftus', 'Engadine', 'Heathcote', 'Waterfall'], 'l', {}),
    (['T4'], ['Sutherland', 'Kirrawee', 'Gymea', 'Miranda', 'Caringbah', 'Woolooware', 'Cronulla'], 'r', {}),
]

# Label side per station where it differs from its corridor's.
# le = left of the pill's upper end; rd = right, a little lower
LABEL = {
    'Central': 'le', 'Redfern': 'le', 'Town Hall': 'l', 'Wynyard': 'l', 'Barangaroo': 'l', 'Circular Quay': 'u',
    'St James': 'r', 'Museum': 'd', 'Martin Place': 'ru', 'Gadigal': 'r', 'Waterloo': 'r', 'Hunter Street': 'd',
    'Green Square': 'l', 'Mascot': 'r', 'Erskineville': 'l', 'St Peters': 'l', 'Sydenham': 'rd', 'Tempe': 'r',
    'Wolli Creek': 'ru', 'Chatswood': 'r', 'Hornsby': 'l', 'Epping': 'l', 'Strathfield': 'dl', 'Lidcombe': 'dl',
    'North Strathfield': 'dr', 'Olympic Park': 'dl', 'Berala': 'l', 'Regents Park': 'l', 'Bankstown': 'dl',
    'Blacktown': 'l', 'Quakers Hill': 'r', 'Marayong': 'r', 'St Marys': 'ul', 'Glenfield': 'r', 'Cabramatta': 'l',
    'Liverpool': 'l', 'Sutherland': 'r', 'Tallawong': 'dl', 'Richmond': 'r', 'Berowra': 'r', 'Emu Plains': 'ul',
    'Macarthur': 'r', 'Waterfall': 'l', 'Cronulla': 'r', 'Bradfield': 'l', 'Leppington': 'dl', 'Bondi Junction': 'ur',
    'Harris Park': 'l', 'Parramatta': 'l', 'Westmead': 'l', 'Granville': 'dl', 'Auburn': 'dl', 'Carramar': 'ur',
}
# Long names split over two lines
SPLIT = {'Macquarie University': 'Macquarie|University', 'Macquarie Park': 'Macquarie|Park'}

DIRS = {'r': (1, 0), 'l': (-1, 0), 'u': (0, -1), 'd': (0, 1),
        'ur': (0.7071, -0.7071), 'dl': (-0.7071, 0.7071), 'ul': (-0.7071, -0.7071), 'dr': (0.7071, 0.7071),
        'le': (-1, 0), 'rd': (1, 0), 'ru': (1, 0)}


def lens(pts):
    return [math.dist(pts[i], pts[i + 1]) for i in range(len(pts) - 1)]


def along(pts, d):
    for i, l in enumerate(lens(pts)):
        if d <= l or i == len(pts) - 2:
            t = d / l if l else 0
            return (pts[i][0] + (pts[i + 1][0] - pts[i][0]) * t, pts[i][1] + (pts[i + 1][1] - pts[i][1]) * t)
        d -= l


def is_at(p):
    return isinstance(p, tuple) and len(p) == 3 and p[0] == '@'


def layout():
    pos = dict(A)
    paths = []
    for lines, pts, side, opt in C:
        def fixed(p):
            return isinstance(p, tuple) or p in pos

        def xy(p):
            if is_at(p):
                return p[2]
            return p if isinstance(p, tuple) else pos[p]
        idx = [i for i, p in enumerate(pts) if fixed(p)]
        assert idx[0] == 0 and idx[-1] == len(pts) - 1, pts
        for a, b in zip(idx, idx[1:]):
            run = pts[a:b + 1]
            free = run[1:-1]
            seg = [xy(run[0]), xy(run[-1])]
            total = math.dist(*seg)
            for k, name in enumerate(free):
                p = along(seg, total * (k + 1) / (len(free) + 1))
                pos[name] = (round(p[0], 3), round(p[1], 3))
        poly, stops = [], []
        for p in pts:
            q = xy(p)
            if not poly or math.dist(poly[-1], q) > 1e-6:
                poly.append(q)
            if is_at(p):
                stops.append((p[1], q))
            elif not isinstance(p, tuple):
                stops.append((p, None))
        paths.append((lines, poly, stops, side, opt))
    return pos, paths


def offset_poly(poly, d):
    out, n = [], len(poly)

    def nrm(a, b):
        dx, dy = b[0] - a[0], b[1] - a[1]
        L = math.hypot(dx, dy)
        return (-dy / L, dx / L)
    for i in range(n):
        if i == 0 or i == n - 1:
            nx, ny = nrm(poly[0], poly[1]) if i == 0 else nrm(poly[-2], poly[-1])
            out.append((poly[i][0] + nx * d, poly[i][1] + ny * d))
            continue
        n1, n2 = nrm(poly[i - 1], poly[i]), nrm(poly[i], poly[i + 1])
        mx, my = n1[0] + n2[0], n1[1] + n2[1]
        ml = math.hypot(mx, my)
        if ml < 1e-6:
            out.append((poly[i][0] + n1[0] * d, poly[i][1] + n1[1] * d))
            continue
        mx, my = mx / ml, my / ml
        c = mx * n1[0] + my * n1[1]
        out.append((poly[i][0] + mx * d / c, poly[i][1] + my * d / c))
    return out


def rounded(p, r=24):
    s = f'M{p[0][0]:.1f} {p[0][1]:.1f}'
    for i in range(1, len(p) - 1):
        ax, ay = p[i][0] - p[i - 1][0], p[i][1] - p[i - 1][1]
        bx, by = p[i + 1][0] - p[i][0], p[i + 1][1] - p[i][1]
        La, Lb = math.hypot(ax, ay), math.hypot(bx, by)
        if La < 1e-6 or Lb < 1e-6:
            continue
        rr = min(r, La / 2, Lb / 2)
        s += (f' L{p[i][0] - ax / La * rr:.1f} {p[i][1] - ay / La * rr:.1f}'
              f' Q{p[i][0]:.1f} {p[i][1]:.1f} {p[i][0] + bx / Lb * rr:.1f} {p[i][1] + by / Lb * rr:.1f}')
    return s + f' L{p[-1][0]:.1f} {p[-1][1]:.1f}'


def build(stations):
    names = [s['n'] for s in stations]
    pos, paths = layout()
    missing = [n for n in names if n not in pos]
    extra = [n for n in pos if n not in names]
    assert not missing and not extra, (missing, extra)

    xs = [p[0] for p in pos.values()]
    ys = [p[1] for p in pos.values()]
    MX, MY = 3.2, 1.6
    ox, oy = (-min(xs) + MX) * U, (-min(ys) + MY) * U
    W, H = round((max(xs) - min(xs) + 2 * MX) * U), round((max(ys) - min(ys) + 2 * MY) * U)
    P = lambda p: (p[0] * U + ox, p[1] * U + oy)

    line_svg, ends = [], {n: [] for n in names}
    for lines, poly, stops, side, opt in paths:
        ppx = [P(p) for p in poly]
        order = sorted(lines, key=RANK.index)
        k = len(order)
        # first line of the bundle goes on the up/left side
        dx, dy = ppx[1][0] - ppx[0][0], ppx[1][1] - ppx[0][1]
        L = math.hypot(dx, dy)
        n = (-dy / L, dx / L)
        sgn = -1 if (n[0] * -1 + n[1] * -0.5) > 0 else 1
        for j, ln in enumerate(order):
            d = sgn * ((j - (k - 1) / 2) + opt.get('shift', 0)) * PITCH
            op = offset_poly(ppx, d)
            line_svg.append(f'<path d="{rounded(op)}" stroke="{COL[ln]}"/>')
            for name, at in stops:
                c = P(at) if at else P(pos[name])
                i = min(range(len(ppx)), key=lambda q: math.dist(ppx[q], c))
                ends[name].append(op[i])

    mark_svg, centre = [], {}
    for nm in names:
        pts = ends[nm] or [P(pos[nm])]
        a, b = max(((p, q) for p in pts for q in pts), key=lambda t: math.dist(*t))
        c = ((a[0] + b[0]) / 2, (a[1] + b[1]) / 2)
        centre[nm] = (c, pts)
        if math.dist(a, b) < 1:
            mark_svg.append(f'<circle cx="{c[0]:.1f}" cy="{c[1]:.1f}" r="8" class="mk"/>')
        else:
            d = f'M{a[0]:.1f} {a[1]:.1f} L{b[0]:.1f} {b[1]:.1f}'
            mark_svg.append(f'<path d="{d}" class="mkb"/><path d="{d}" class="mkw"/>')

    side_of = {}
    for lines, poly, stops, side, opt in paths:
        for nm, _ in stops:
            side_of.setdefault(nm, side)
    side_of.update(LABEL)
    lab_svg = []
    for k, s in enumerate(stations):
        nm = s['n']
        c, pts = centre[nm]
        sd = side_of[nm]
        dv = DIRS[sd]
        g = max(0, max((p[0] - c[0]) * dv[0] + (p[1] - c[1]) * dv[1] for p in pts)) + 14
        # a flat label beside a slanted pill: the outer line slopes into the text, so step further out
        if sd in ('r', 'l') and len(pts) > 1:
            pa, pb = max(((p, q) for p in pts for q in pts), key=lambda t: math.dist(*t))
            if abs(pa[0] - pb[0]) > 4 and abs(pa[1] - pb[1]) > 4:
                g += 9
        x, y = c[0] + dv[0] * g, c[1] + dv[1] * g
        if sd == 'le':      # beside the upper end of a slanted pill
            e = min(pts, key=lambda p: p[0] + p[1])
            x, y = e[0] - 16, e[1] - 8
        if sd in ('rd', 'ru'):
            y += 0.3 * U * (1 if sd == 'rd' else -1)
        anchor = {'r': 'start', 'l': 'end', 'u': 'middle', 'd': 'middle', 'ur': 'start', 'dr': 'start', 'dl': 'end', 'ul': 'end', 'le': 'end', 'rd': 'start', 'ru': 'start'}[sd]
        rot = {'ur': -45, 'dl': -45, 'ul': 45, 'dr': 45}.get(sd, 0)
        parts = SPLIT.get(nm, nm).split('|')
        lh = FONT * 1.15
        base = 5 - (len(parts) - 1) * lh / 2      # centre the block on the anchor point
        if sd == 'u':
            base = -(len(parts) - 1) * lh
        if sd == 'd':
            base = 11
        tr = f'translate({x:.1f} {y:.1f})' + (f' rotate({rot})' if rot else '')
        tsp = ''.join(f'<tspan x="0" y="{base + i * lh:.1f}">{html.escape(t)}</tspan>' for i, t in enumerate(parts))
        col = COL[sorted(s['L'], key=RANK.index)[0]]
        lab_svg.append(f'<g class="st sm" data-k="{k}" transform="{tr}">'
                       f'<rect class="chip ph" stroke="{col}"/><text class="qmark ph" fill="{col}">?</text>'
                       f'<g class="gl"><text class="lbl" text-anchor="{anchor}">{tsp}</text></g></g>')

    svg = (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="0 0 {W} {H}" width="{W}" height="{H}" class="simple">'
           f'<g fill="none" stroke-width="{LW}" stroke-linecap="round" stroke-linejoin="round">{"".join(line_svg)}</g>'
           f'<g>{"".join(mark_svg)}</g><g>{"".join(lab_svg)}</g></svg>')
    pospx = {nm: [round(centre[nm][0][0], 1), round(centre[nm][0][1], 1)] for nm in names}
    return W, H, svg, pospx


if __name__ == '__main__':
    src = open('train.html', encoding='utf-8').read()
    data = json.loads(re.search(r'^const DATA=(\{.*?\});$', src, re.M).group(1))
    W, H, svg, pos = build(data['STATIONS'])
    with open('simple-map.js', 'w', encoding='utf-8') as f:
        f.write('// The "Simple" train map. Built by tools/simple_map.py; edit that, not this.\n')
        f.write('const SIMPLE_MAP=' + json.dumps({'W': W, 'H': H, 'svg': svg, 'pos': pos}, ensure_ascii=False) + ';\n')
    print('simple-map.js', W, 'x', H, len(svg) // 1024, 'KB')
