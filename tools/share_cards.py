"""Rebuilds the hub and Taylor Swift share cards: keeps the title text from the
existing card and swaps the row of dots for icons."""
import base64, pathlib, re
from playwright.sync_api import sync_playwright

Q = pathlib.Path('/home/claude/quizzes')
BG = '#f8f9fa'

def glyph(color, inner):
    """a bare symbol in its colour (no box)"""
    return (f'<svg xmlns="http://www.w3.org/2000/svg" viewBox="8 8 48 48">'
            f'<g fill="none" stroke="{color}" stroke-width="4.5" stroke-linecap="round" stroke-linejoin="round">{inner.replace("#fff", color)}</g></svg>')

def bare(svg):
    """an app icon without its box: white marks take the box colour"""
    color = re.search(r'<rect width="64" height="64" fill="(#[0-9a-fA-F]+)"', svg).group(1)
    svg = re.sub(r'<defs>.*?</defs><g clip-path="url\(#c\)">.*?</g>', '', svg)
    if color == '#F99D1C':  # Train Game: white T in an orange roundel, like the hub card
        return svg.replace('<path', '<circle cx="32" cy="32" r="26" fill="#F6891F"/><path', 1).replace('M17 19h30M32 19v28', 'M20 21h24M32 21v23').replace('viewBox="0 0 64 64"', 'viewBox="6 6 52 52"')
    return svg.replace('#fff', color).replace('viewBox="0 0 64 64"', 'viewBox="6 6 52 52"')

# one simple symbol per era, in that album's colour from taylor.html
ERAS = [
    ('#4a9d6b', '<circle cx="27" cy="40" r="9"/><circle cx="32" cy="29" r="6"/><path d="M36 25l11-11"/><path d="M44 12l5 5"/>'),  # guitar
    ('#c39a2e', '<path d="M32 14l5 11 12 1-9 8 3 12-11-6-11 6 3-12-9-8 12-1z"/>'),  # star
    ('#8a5fb0', '<rect x="25" y="13" width="14" height="22" rx="7"/><path d="M19 30a13 13 0 0 0 26 0M32 43v8M25 51h14"/>'),  # microphone
    ('#c8392b', '<path d="M32 48S14 37 14 25a9 9 0 0 1 18-3 9 9 0 0 1 18 3c0 12-18 23-18 23z"/>'),  # heart
    ('#3a8fc4', '<rect x="15" y="13" width="34" height="38" rx="3"/><rect x="20" y="18" width="24" height="22" rx="1"/>'),  # instant photo
    ('#4a4a52', '<ellipse cx="30" cy="47" rx="16" ry="4.5"/><path d="M18 41c2-4 9-5 14-5s9 1 10 4"/><path d="M41 40c3-5-3-9-1-15"/><path d="M36 24l4-5h3l4 5-4 3h-3z" fill="#fff"/><path d="M47 22l4-2M51 20l2-2M51 20l2 1" stroke-width="2.5"/>'),  # coiled snake
    ('#e07ba8', '<path d="M12 42a20 20 0 0 1 40 0"/><path d="M19 42a13 13 0 0 1 26 0"/><path d="M26 42a6 6 0 0 1 12 0"/>'),  # rainbow
    ('#6f7c7a', '<path d="M32 12l-10 14h6l-9 12h7l-8 10h28l-8-10h7l-9-12h6z"/><path d="M32 48v5"/>'),  # pine tree
    ('#b5651d', '<path d="M17 47C17 26 30 15 48 15c0 20-11 32-31 32z"/><path d="M17 47L37 27"/>'),  # leaf
    ('#4753a6', '<path d="M44 42A17 17 0 1 1 27 15a14 14 0 0 0 17 27z" fill="#fff"/>'),  # crescent moon
    ('#8a7f6b', '<path d="M47 14C32 16 21 28 20 44l7-1C40 38 46 27 47 14z"/><path d="M20 44l-5 7M27 33l8-8"/>'),  # quill
    ('#e08a1e', '<path d="M20 16h24l8 11-20 23-20-23z"/><path d="M12 27h40M26 16l-4 11 10 23 10-23-4-11"/>'),  # gem
]

def card(src, out, svgs, size, gap):
    img = base64.b64encode((pathlib.Path('/tmp') / src).read_bytes()).decode()
    icons = ''.join(f'<img src="data:image/svg+xml;base64,{base64.b64encode(s.encode()).decode()}">' for s in svgs)
    html = f'''<html><body style="margin:0"><div style="position:relative;width:1200px;height:630px;background:url(data:image/png;base64,{img})">
<div style="position:absolute;left:0;right:0;top:170px;height:160px;background:{BG};display:flex;align-items:center;justify-content:center;gap:{gap}px">{icons}</div>
</div><style>img{{width:{size}px;height:{size}px}}</style></body></html>'''
    with sync_playwright() as p:
        b = p.chromium.launch(); pg = b.new_page(viewport={'width': 1200, 'height': 630})
        pg.set_content(html); pg.wait_for_timeout(300)
        pg.screenshot(path=str(Q / 'previews' / out)); b.close()

hub = [bare((Q / 'icons' / f'{n}.svg').read_text()) for n in ['make10', 'train', 'mountains', 'beaches', 'taylor']]
card('quizzes_orig.png', 'quizzes.png', hub, 104, 40)
card('taylor_orig.png', 'taylor.png', [glyph(c, i) for c, i in ERAS], 70, 18)
