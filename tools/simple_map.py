"""Builds the 'Simple' train map (simple-map.js) for the Sydney Trains Quiz.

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
    'Circular Quay': (2.2, -2.75), 'St James': (3.6, -0.15), 'Museum': (2.0, 1.2),
    'Martin Place': (1.0, -0.7), 'Gadigal': (1.0, 0.2), 'Barangaroo': (-0.65, -2.1),
    'Milsons Point': (-0.7, -3.3), 'Kings Cross': (4.4, -0.7), 'Edgecliff': (5.1, -0.7), 'Bondi Junction': (5.8, -0.7),
    'Waterloo': (-0.317, 3.1), 'Green Square': (-0.503, 4.3), 'Mascot': (-0.503, 4.9),
    'Domestic Airport': (-1.003, 5.9), 'International Airport': (-1.503, 6.4),
    # north
    'Chatswood': (-4.9, -7.5), 'Gordon': (-6.58, -9.18), 'Hornsby': (-9.52, -12.62), 'Berowra': (-9.52, -15.02),
    'Epping': (-10.55, -8.05), 'Cheltenham': (-9.984, -9.27), 'Concord West': (-10.55, -1.09), 'North Strathfield': (-10.55, 0.0),
    'Cherrybrook': (-12.5, -8.55), 'Tallawong': (-17.8, -8.55), 'Macquarie University': (-9.0, -7.6), 'Macquarie Park': (-7.9, -7.6), 'North Ryde': (-6.9, -7.6),
    # south
    'Erskineville': (-1.9748, 3.3), 'St Peters': (-2.5748, 3.9), 'Sydenham': (-3.2748, 4.6), 'Tempe': (-3.6, 6.06),
    'Wolli Creek': (-3.6, 6.8), 'Turrella': (-6.8, 6.8), 'Sutherland': (-3.6, 14.6), 'Waterfall': (-3.6, 17.0), 'Cronulla': (2.3, 14.88),
    'Bankstown': (-10.4, 4.6), 'Holsworthy': (-17.3, 6.8),
    # inner west, west
    'Macdonaldtown': (-4.3, 2.5), 'Strathfield': (-10.2, 2.5), 'Lidcombe': (-12.0, 2.5),
    'Olympic Park': (-12.0, 0.0), 'Hunter Street': (-4.4, 0.0),
    'Berala': (-14.2, 3.2), 'Regents Park': (-14.2, 3.9),
    'Auburn': (-15.0, 2.05), 'Granville': (-16.3, 0.75), 'Harris Park': (-17.25, -0.2), 'Parramatta': (-17.95, -0.9),
    'Westmead': (-18.65, -1.6), 'Blacktown': (-22.15, -5.1), 'Quakers Hill': (-23.55, -6.5), 'Richmond': (-23.95, -11.7),
    'St Marys': (-25.65, -5.6), 'Emu Plains': (-28.65, -5.6), 'Bradfield': (-25.65, -2.6),
    'Cabramatta': (-19.9, 4.6), 'Liverpool': (-19.9, 6.0), 'Glenfield': (-19.9, 7.6), 'Macquarie Fields': (-19.621, 8.75), 'Macarthur': (-19.621, 12.5),
    'Leppington': (-23.6, 8.2), 'Merrylands': (-17.296, 0.796),
}
CEN = A['Central']


def at_central(k):  # a point on the Central pill, k units towards its south-east end
    return (CEN[0] + k * 0.7071, CEN[1] + k * 0.7071)


# ── Corridors: (lines, points, label side, options) ───────────────────────────
# Points: a station (fixed if in A, else spaced evenly between fixed points), an (x, y)
# corner, or ('@', station, (x, y)) where this corridor passes the station off its centre.
# Options: shift = lanes to move the whole bundle sideways (negative = towards up/left);
# wide = let a corner next to the path's first or last station use all the room up to its pill.
C = [
    # city
    (['T9', 'T1', 'T2', 'T3', 'T8', 'T4'], ['Central', (0, 0.8), 'Town Hall'], 'l', {}),
    (['T9', 'T1', 'T2', 'T3', 'T8'], ['Town Hall', 'Wynyard'], 'l', {'shift': -0.5}),
    (['T9', 'T1'], ['Wynyard', (0, -2.6), 'Milsons Point', 'North Sydney', 'Waverton', 'Wollstonecraft', 'St Leonards', 'Artarmon', 'Chatswood'], 'r', {'shift': -2}),
    (['T2', 'T3', 'T8'], ['Wynyard', (0, -2.75), 'Circular Quay', (3.6, -2.75), 'St James', (3.6, 1.2), 'Museum', (1.035, 1.2)], 'u', {'shift': 0.5}),
    # past Museum the City Circle's T2 and T3 run on west and slip under the airport line and the main lines into Central
    (['T3'], [(1.035, 1.107), (0.0, 1.107)], 'l', {'z': 1}),
    (['T2'], [(1.035, 1.293), (0.0, 1.293)], 'l', {'z': 1}),
    (['T9', 'T1', 'T2', 'T3', 'T8', 'T4'], ['Central', 'Redfern'], 'l', {}),
    (['T4'], [('@', 'Town Hall', (0.464, 0.0)), (0.464, -0.7), 'Martin Place', 'Kings Cross', 'Edgecliff', 'Bondi Junction'], 'ur', {}),
    # metro north west, north shore, city and south west
    (['M1'], ['Tallawong', 'Rouse Hill', 'Kellyville', 'Bella Vista', 'Norwest', 'Hills Showground', 'Castle Hill', 'Cherrybrook', (-10.736, -8.55), ('@', 'Epping', (-10.736, -8.05))], 'ur', {}),
    # Chatswood to Barangaroo: one lane outside T9, hugging the North Shore line
    (['M1'], [('@', 'Epping', (-10.736, -8.05)), (-10.736, -7.6), 'Macquarie University', 'Macquarie Park', 'North Ryde', (-5.919, -7.6), ('@', 'Chatswood', (-5.3596, -7.0404)),
              'Crows Nest', 'Victoria Cross', (-0.65, -2.331), 'Barangaroo', (-0.65, -1.85), (1.0, -1.85), 'Martin Place', 'Gadigal', (1.0, 0.72),
              ('@', 'Central', at_central(0.65)), (-0.317, 2.037), 'Waterloo', (-0.317, 3.55), (-1.367, 4.6), 'Sydenham'], 'dl', {}),
    (['M1'], ['Sydenham', 'Marrickville', 'Dulwich Hill', 'Hurlstone Park', 'Canterbury', 'Campsie', 'Belmore', 'Lakemba', 'Wiley Park', 'Punchbowl', 'Bankstown'], 'dl', {}),
    # north shore, north, northern line
    (['T9', 'T1'], ['Chatswood', 'Roseville', 'Lindfield', 'Killara', 'Gordon'], 'r', {'shift': -2}),
    (['T1'], ['Gordon', 'Pymble', 'Turramurra', 'Warrawee', 'Wahroonga', 'Waitara', (-9.52, -12.12), 'Hornsby', 'Asquith', 'Mount Colah', 'Mount Kuring-gai', 'Berowra'], 'r', {'shift': -1.5}),
    (['T9'], [('@', 'Hornsby', (-9.984, -12.62)), 'Normanhurst', 'Thornleigh', 'Pennant Hills', 'Beecroft', 'Cheltenham', (-9.984, -9.0), (-10.55, -8.434),
              'Epping', 'Eastwood', 'Denistone', 'West Ryde', 'Meadowbank', 'Rhodes', 'Concord West', 'North Strathfield',
              (-10.55, 2.036), ('@', 'Strathfield', (-10.2, 2.036))], 'l', {}),
    # inner west and the west
    (['T9', 'T1', 'T2', 'T3'], ['Redfern', (-1.7, 2.5), 'Macdonaldtown', 'Newtown', 'Stanmore', 'Petersham', 'Lewisham', 'Summer Hill', 'Ashfield', 'Croydon', 'Burwood', 'Strathfield'], 'dl', {'shift': -1}),
    (['T1', 'T2', 'T3'], ['Strathfield', 'Homebush', 'Flemington', 'Lidcombe'], 'dl', {'shift': -0.5}),
    (['T1', 'T2'], ['Lidcombe', (-14.55, 2.5), 'Auburn', 'Clyde', 'Granville', 'Harris Park'], 'dl', {'shift': -1}),
    (['T1', 'T2', 'T5'], ['Harris Park', 'Parramatta'], 'l', {'order': ['T5', 'T2', 'T1'], 'shift': 0.5}),
    (['T1', 'T5', 'M3'], ['Parramatta', 'Westmead'], 'l', {'order': ['T5', 'T1', 'M3'], 'shift': 0.5}),
    (['T1', 'T5'], ['Westmead', 'Wentworthville', 'Pendle Hill', 'Toongabbie', 'Seven Hills', 'Blacktown'], 'l', {'order': ['T5', 'T1']}),
    (['T1', 'T5'], ['Blacktown', 'Marayong', 'Quakers Hill', (-23.95, -6.9), 'Schofields', 'Riverstone', 'Vineyard', 'Mulgrave', 'Windsor', 'Clarendon', 'East Richmond', 'Richmond'], 'r', {'order': ['T5', 'T1']}),
    (['T1'], [('@', 'Blacktown', (-22.347, -4.903)), (-23.044, -5.6), 'Doonside', 'Rooty Hill', 'Mount Druitt', 'St Marys', 'Werrington', 'Kingswood', 'Penrith', 'Emu Plains'], 'ul', {'wide': True}),   # leaves Blacktown in its own lane, outside T5
    (['M2'], ['St Marys', 'Orchard Hills', 'Luddenham', 'Airport Business Park', 'Airport Terminal', 'Bradfield'], 'l', {}),
    (['M3'], [('@', 'Parramatta', (-17.753, -1.097)), (-13.6, -1.097), (-12.503, 0.0), 'Olympic Park', 'North Strathfield', 'Burwood North', 'Five Dock', 'The Bays', 'Pyrmont', 'Hunter Street'], 'ur', {}),
    (['T7'], ['Lidcombe', 'Olympic Park'], 'r', {}),
    # bankstown, cumberland, leppington, campbelltown
    # T3 and T6 share the track to Regents Park, then each curves away from its own lane (T6 east, T3 west)
    (['T3', 'T6'], ['Lidcombe', (-14.2, 2.5), 'Berala', 'Regents Park'], 'l', {'shift': 1}),
    (['T6'], [(-13.921, 3.9), (-13.921, 4.6), 'Birrong', 'Yagoona', 'Bankstown'], 'dl', {}),
    (['T3'], [(-14.107, 3.9), (-14.107, 4.6), 'Sefton', 'Chester Hill', 'Leightonfield', 'Villawood', 'Carramar', 'Cabramatta'], 'dl', {}),
    # past Merrylands the pair splits: T5 curves west to Harris Park, T2 curves east to Granville
    (['T5'], [('@', 'Harris Park', (-17.3157, -0.1343)), (-16.9063, 0.275), ('@', 'Merrylands', (-17.3617, 0.7303))], 'l', {'wide': True}),
    (['T2'], [('@', 'Granville', (-16.3657, 0.8157)), (-16.775, 0.4063), ('@', 'Merrylands', (-17.2303, 0.8617))], 'l', {'wide': True}),
    (['T2', 'T5'], ['Merrylands', 'Guildford', 'Yennora', 'Fairfield', 'Canley Vale', (-19.9, 3.4), 'Cabramatta'], 'l', {'order': ['T5', 'T2']}),
    (['T2', 'T3', 'T5'], ['Cabramatta', 'Warwick Farm', 'Liverpool'], 'l', {'order': ['T5', 'T2', 'T3'], 'shift': 0.5}),
    (['T2', 'T5'], ['Liverpool', 'Casula', 'Glenfield'], 'l', {'order': ['T5', 'T2']}),
    (['T2', 'T5'], ['Glenfield', (-19.9, 8.2), 'Edmondson Park', 'Leppington'], 'dl', {'order': ['T5', 'T2'], 'wide': True}),
    (['T8'], [('@', 'Glenfield', (-19.621, 7.6)), 'Macquarie Fields', 'Ingleburn', 'Minto', 'Leumeah', 'Campbelltown', 'Macarthur'], 'r', {}),
    # south: illawarra, airport, east hills
    (['T4', 'T8'], [('@', 'Redfern', (-1.2374, 2.5626)), 'Erskineville', 'St Peters', 'Sydenham'], 'l', {}),   # the bundle's last two lanes
    (['T4'], [('@', 'Sydenham', (-3.2091, 4.6657)), (-3.6, 5.0566), 'Tempe', 'Wolli Creek'], 'r', {}),
    (['T8'], [('@', 'Sydenham', (-3.3405, 4.5343)), (-5.6062, 6.8), (-5.96, 6.8)], 'l', {}),
    # City Circle T8 runs on west past Museum, over T4, and joins the T8 lane from Town Hall before Central
    (['T8'], [(1.035, 0.921), (0.273, 0.921), (-0.2, 1.394)], 'r', {}),
    # the airport line leaves Central from that T8 lane and turns south over T4
    (['T8'], [('@', 'Central', at_central(0.2786)), 'Green Square', 'Mascot', (-0.503, 5.4), 'Domestic Airport', 'International Airport', (-1.903, 6.8), 'Wolli Creek'], 'r', {}),
    (['T8'], ['Wolli Creek', 'Turrella', 'Bardwell Park', 'Bexley North', 'Kingsgrove', 'Beverly Hills', 'Narwee', 'Riverwood', 'Padstow', 'Revesby', 'Panania', 'East Hills', 'Holsworthy', (-19.621, 6.8), ('@', 'Glenfield', (-19.621, 7.6))], 'dl', {}),
    (['T4'], ['Wolli Creek', 'Arncliffe', 'Banksia', 'Rockdale', 'Kogarah', 'Carlton', 'Allawah', 'Hurstville', 'Penshurst', 'Mortdale', 'Oatley', 'Como', 'Jannali', 'Sutherland'], 'r', {}),
    (['T4'], ['Sutherland', 'Loftus', 'Engadine', 'Heathcote', 'Waterfall'], 'r', {}),
    (['T4'], ['Sutherland', (-3.6, 14.88), (-2.8, 14.88), 'Kirrawee', 'Gymea', 'Miranda', 'Caringbah', 'Woolooware', 'Cronulla'], 'ur', {}),
]

# Label side per station where it differs from its corridor's.
# le = left of the pill's upper end; rd = right, a little lower
LABEL = {
    'Central': 'le', 'Redfern': 'le', 'Town Hall': 'l', 'Wynyard': 'l', 'Barangaroo': 'l', 'Circular Quay': 'u',
    'St James': 'r', 'Museum': 'd', 'Martin Place': 'ru', 'Gadigal': 'r', 'Waterloo': 'r', 'Hunter Street': 'd',
    'Green Square': 'r', 'Mascot': 'r', 'Erskineville': 'l', 'St Peters': 'l', 'Sydenham': 'rd', 'Tempe': 'r',
    'Wolli Creek': 'ru', 'Chatswood': 'r', 'Hornsby': 'l', 'Epping': 'l', 'Strathfield': 'dl', 'Lidcombe': 'dl',
    'North Strathfield': 'dr', 'Olympic Park': 'dl', 'Berala': 'l', 'Regents Park': 'l', 'Bankstown': 'dl',
    'Blacktown': 'l', 'Quakers Hill': 'r', 'Marayong': 'r', 'St Marys': 'ul', 'Cabramatta': 'l',
    'Liverpool': 'l', 'Sutherland': 'r', 'Tallawong': 'ur', 'Richmond': 'r', 'Berowra': 'r', 'Emu Plains': 'ul',
    'Macarthur': 'r', 'Waterfall': 'r', 'Glenfield': 'l', 'Crows Nest': 'l', 'Victoria Cross': 'l', 'Cronulla': 'ur', 'Macquarie Fields': 'l', 'Ingleburn': 'l', 'Minto': 'l', 'Leumeah': 'l', 'Bradfield': 'l', 'Leppington': 'dl', 'Bondi Junction': 'ur',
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


def rounded(p, d=0, r=48, nom=None, wide=False):
    # Curves are concentric across a bundle (as on TripView): a line on the inside of a turn
    # gets a tighter curve and one on the outside a wider one, so the gaps stay even round corners.
    def room(L, seg):       # how much of a straight a corner may use: half, or on a 'wide' end piece all but the pill
        return max(L / 2, L - 14) if wide and seg in (0, len(p) - 2) else L / 2
    s = f'M{p[0][0]:.1f} {p[0][1]:.1f}'
    for i in range(1, len(p) - 1):
        ax, ay = p[i][0] - p[i - 1][0], p[i][1] - p[i - 1][1]
        bx, by = p[i + 1][0] - p[i][0], p[i + 1][1] - p[i][1]
        La, Lb = math.hypot(ax, ay), math.hypot(bx, by)
        if La < 1e-6 or Lb < 1e-6:
            continue
        turn = (-ay * bx + ax * by) / (La * Lb)      # > 0: turning towards the side positive offsets lie on
        R = r
        if nom:     # the bundle's own room at this corner limits every lane alike, so the curves stay concentric
            R = min(r, room(math.dist(nom[i - 1], nom[i]), i - 1), room(math.dist(nom[i], nom[i + 1]), i))
        # rr is how far the curve starts back from the corner; for arcs one lane apart that differs by
        # one lane x tan(half the turn) (a full lane on a right angle, less on a 45 degree bend)
        cosang = max(-1.0, min(1.0, (ax * bx + ay * by) / (La * Lb)))
        k = math.tan(math.acos(cosang) / 2)
        rr = R - d * k * (1 if turn > 0 else -1) if abs(turn) > 1e-6 else R
        rr = min(max(rr, 4), room(La, i - 1), room(Lb, i))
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

    lines_of = {s['n']: s['L'] for s in stations}
    line_svg, ends, slanted = [], {n: [] for n in names}, set()
    # Draw order sets which line passes under which where they cross (as on TripView): metro lowest,
    # then T4 (it dips under the City Circle), then the rest. Each line gets a casing in the background
    # colour, so a line drawn later leaves a small gap in the one it crosses.
    z = lambda path: path[4].get('z', 0 if any(l.startswith('M') for l in path[0]) else 1 if path[0] == ['T4'] else 2)
    for lines, poly, stops, side, opt in sorted(paths, key=z):
        ppx = [P(p) for p in poly]
        order = opt.get('order') or sorted(lines, key=RANK.index)   # 'order' overrides the usual lane order
        k = len(order)
        # first line of the bundle goes on the up/left side
        dx, dy = ppx[1][0] - ppx[0][0], ppx[1][1] - ppx[0][1]
        L = math.hypot(dx, dy)
        n = (-dy / L, dx / L)
        sgn = -1 if (n[0] * -1 + n[1] * -0.5) > 0 else 1
        casings, strokes = [], []
        for j, ln in enumerate(order):
            d = sgn * ((j - (k - 1) / 2) + opt.get('shift', 0)) * PITCH
            op = offset_poly(ppx, d)
            casings.append(f'<path d="{rounded(op, d, nom=ppx, wide=opt.get('wide'))}" class="cs"/>')
            strokes.append(f'<path d="{rounded(op, d, nom=ppx, wide=opt.get('wide'))}" stroke="{COL[ln]}"/>')
            for name, at in stops:
                if ln not in lines_of[name]:      # this line runs through without stopping
                    continue
                c = P(at) if at else P(pos[name])
                i = min(range(len(ppx)), key=lambda q: math.dist(ppx[q], c))
                ends[name].append(op[i])
                a, b = op[max(i - 1, 0)], op[min(i + 1, len(op) - 1)]
                if abs(a[0] - b[0]) > 4 and abs(a[1] - b[1]) > 4:
                    slanted.add(name)
        line_svg += casings + strokes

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
        g = max(0, max((p[0] - c[0]) * dv[0] + (p[1] - c[1]) * dv[1] for p in pts)) + 18
        # a flat label beside a slanted pill: the outer line slopes into the text, so step further out
        if sd in ('r', 'l') and len(pts) > 1:
            pa, pb = max(((p, q) for p in pts for q in pts), key=lambda t: math.dist(*t))
            if abs(pa[0] - pb[0]) > 4 and abs(pa[1] - pb[1]) > 4:
                g += 15
        elif sd in ('r', 'l') and nm in slanted:      # the same beside a single dot on a slanted line
            g += 7
        x, y = c[0] + dv[0] * g, c[1] + dv[1] * g
        if sd in ('dl', 'dr') and max(p[0] for p in pts) - min(p[0] for p in pts) < 1:
            # under an upright pill: start from its lower end, so tall and short pills' names line up
            x, y = c[0] + dv[0] * 18, max(p[1] for p in pts) + dv[1] * 18
        if sd == 'le':      # beside the upper end of a slanted pill
            e = min(pts, key=lambda p: p[0] + p[1])
            x, y = e[0] - 16, e[1] - 8 - (6 if nm == 'Redfern' else 0)     # Redfern's lines turn west right under its name
        if sd in ('rd', 'ru'):
            y += 0.3 * U * (1 if sd == 'rd' else -1)
        if nm == 'Lidcombe':     # its pill reaches a lane lower than its neighbours', so keep the same spacing
            x -= PITCH
        if nm == 'Milsons Point':     # clear of the City Circle just below
            y -= 6
        # angled names: move them off the line so their "?" boxes clear it too
        if sd in ('dl', 'dr'):
            y += 13
        if sd in ('ur', 'ul'):
            y -= 10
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
        # as on the official map: a one-line station in its line's colour, an interchange in grey
        if len(s['L']) == 1:
            h = COL[s['L'][0]].lstrip('#')
            col = f"rgba({int(h[0:2], 16)},{int(h[2:4], 16)},{int(h[4:6], 16)},0.7)"
        else:
            col = 'rgba(90,100,106,.65)'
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
