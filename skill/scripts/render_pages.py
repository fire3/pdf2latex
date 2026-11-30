#!/usr/bin/env python3
"""Render PDF pages to PNG. Usage: render_pages.py INPUT.pdf OUTDIR [dpi] [pages e.g. 1-3,7]"""
import sys, os, pymupdf

def parse(pages, n):
    if not pages: return range(n)
    out = []
    for part in pages.split(','):
        if '-' in part:
            a, b = part.split('-'); out += list(range(int(a), int(b) + 1))
        else: out.append(int(part))
    return [p - 1 for p in out]

pdf, outdir = sys.argv[1], sys.argv[2]
dpi = int(sys.argv[3]) if len(sys.argv) > 3 else 120
pages = sys.argv[4] if len(sys.argv) > 4 else None
os.makedirs(outdir, exist_ok=True)
doc = pymupdf.open(pdf)
for i in parse(pages, doc.page_count):
    doc[i].get_pixmap(dpi=dpi).save(os.path.join(outdir, f'p{i+1:02d}.png'))
print('rendered to', outdir)
