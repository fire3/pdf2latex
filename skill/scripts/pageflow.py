#!/usr/bin/env python3
"""Compare pagination/column flow between the original and the reconstruction.

For every page and column print the first and last text line of each PDF and
mark columns whose start or end differ. This is the quickest way to find where
pagination starts to drift after a change.

Usage: pageflow.py ORIG.pdf NEW.pdf [--mid X]
"""
import sys, argparse, pymupdf

def fl(page, x0, x1):
    ls = []
    for b in page.get_text('dict', clip=pymupdf.Rect(x0, 0, x1, page.rect.height))['blocks']:
        if b['type'] != 0: continue
        for l in b['lines']:
            t = ''.join(s['text'] for s in l['spans']).strip()
            if t and l['bbox'][1] > 60 and l['bbox'][3] < page.rect.height - 30:
                ls.append((l['bbox'][1], t))
    ls.sort()
    return (ls[0][1][:40], ls[-1][1][:40]) if ls else ('', '')

ap = argparse.ArgumentParser()
ap.add_argument('orig'); ap.add_argument('new')
ap.add_argument('--mid', type=float, default=None)
a = ap.parse_args()
o = pymupdf.open(a.orig); n = pymupdf.open(a.new)
mid = a.mid if a.mid else o[0].rect.width / 2
print(f'pages: orig {o.page_count}, new {n.page_count}')
for i in range(min(o.page_count, n.page_count)):
    for tag, (x0, x1) in [('L', (0, mid)), ('R', (mid, o[0].rect.width))]:
        oa = fl(o[i], x0, x1); nb = fl(n[i], x0, x1)
        ok = oa[0][:20] == nb[0][:20] and oa[1][:20] == nb[1][:20]
        print(f'p{i+1:02d}{tag} {"OK " if ok else "XX "} O:{oa[0]:42s}|{oa[1]:42s}')
        if not ok:
            print(f'        {"":6s} N:{nb[0]:42s}|{nb[1]:42s}')
