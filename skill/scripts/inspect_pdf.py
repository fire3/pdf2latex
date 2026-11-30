#!/usr/bin/env python3
"""Report everything needed to reproduce a PDF's typography.

Usage: inspect_pdf.py INPUT.pdf [--page N]

Prints page size, body text extents, the most common (font, size, colour)
combinations, images, horizontal rules (table rules), and caption locations.
The output usually reveals the source template (e.g. Times + mathptm,
microtype expansion, hyperref colourlinks, AAAI/ACL geometry).
"""
import sys, argparse, collections, re
import pymupdf

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('pdf')
    ap.add_argument('--page', type=int, default=0, help='1-based page for details (default 1)')
    ap.add_argument('--all', action='store_true', help='scan all pages for fonts/colours')
    a = ap.parse_args()
    doc = pymupdf.open(a.pdf)
    print(f'pages: {doc.page_count}  size: {doc[0].rect.width} x {doc[0].rect.height} bp')
    print('metadata:', doc.metadata)
    pages = range(doc.page_count) if a.all else [a.page - 1]
    fonts = collections.Counter(); colours = collections.Counter()
    for pno in pages:
        for b in doc[pno].get_text('dict')['blocks']:
            if b['type'] != 0: continue
            for l in b['lines']:
                for s in l['spans']:
                    if s['text'].strip():
                        fonts[(s['font'], round(s['size'], 2), s['flags'])] += len(s['text'])
                        colours[hex(s['color'])] += 1
    print('\ntop fonts (font, size, flags) -> chars:')
    for k, v in fonts.most_common(18): print(' ', k, v)
    print('\ntext colours (hex) counts:', dict(colours.most_common(8)))
    p = doc[a.page - 1]
    words = p.get_text('words')
    if words:
        print(f'\npage {a.page} text extents: x {min(w[0] for w in words):.1f}..{max(w[2] for w in words):.1f}'
              f'   y {min(w[1] for w in words):.1f}..{max(w[3] for w in words):.1f}')
    print('\nimages on page:', [(im[0], im[2], im[3]) for im in p.get_images(full=True)][:20])
    rules = [(round(d['rect'].y0, 1), round(d['rect'].x0, 1), round(d['rect'].width, 1),
              round(d.get('width') or 0, 2)) for d in p.get_drawings()
             if d['rect'].height < 1.5 and d['rect'].width > 30]
    print('\nhorizontal rules (y, x, width, linewidth):')
    for r in rules[:40]: print(' ', r)
    print('\ncaptions:')
    for b in p.get_text('dict')['blocks']:
        if b['type'] != 0: continue
        for l in b['lines']:
            t = ''.join(s['text'] for s in l['spans'])
            if re.match(r'\s*(Figure|Table|Algorithm)\s+\d+', t):
                print(' ', [round(v, 1) for v in l['bbox']], t[:80])

if __name__ == '__main__':
    main()
