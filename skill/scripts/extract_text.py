#!/usr/bin/env python3
"""Extract reading-order paragraphs per column from a two-column PDF.

Usage: extract_text.py INPUT.pdf OUTDIR [--mid X]

Writes pNN.txt with blocks [y= sz= B I] text. Paragraph boundaries are
detected from vertical gaps; end-of-line hyphens are removed. Use the output
as the transcription source (re-add real hyphens such as "sentence-level").
"""
import os, argparse, re
import pymupdf

def paragraphs(lines, gap=3.0):
    par = []
    for l in lines:
        if par and l['y0'] - par[-1][-1]['y1'] < gap: par[-1].append(l)
        else: par.append([l])
    out = []
    for p in par:
        t = ''
        for l in p:
            s = l['text']
            if t.endswith('-') and len(t) > 1 and not t.endswith('--') and s[:1].islower():
                t = t[:-1] + s
            elif t: t += ' ' + s
            else: t = s
        out.append((p[0]['y0'], t, any(l['bold'] for l in p), any(l['ital'] for l in p), p[0]['size']))
    return out

def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('pdf'); ap.add_argument('outdir')
    ap.add_argument('--mid', type=float, default=None)
    a = ap.parse_args()
    os.makedirs(a.outdir, exist_ok=True)
    doc = pymupdf.open(a.pdf)
    for pno, page in enumerate(doc):
        mid = a.mid if a.mid else page.rect.width / 2
        with open(os.path.join(a.outdir, f'p{pno+1:02d}.txt'), 'w') as f:
            for tag, (x0, x1) in {'L': (0, mid), 'R': (mid, page.rect.width)}.items():
                f.write(f'\n===== COLUMN {tag} =====\n')
                lines = []
                for b in page.get_text('dict', clip=pymupdf.Rect(x0, 0, x1, page.rect.height))['blocks']:
                    if b['type'] != 0: continue
                    for l in b['lines']:
                        fonts = {s['font'] for s in l['spans']}
                        lines.append(dict(y0=l['bbox'][1], y1=l['bbox'][3], text=''.join(s['text'] for s in l['spans']),
                                          bold=any('Medi' in f or 'Bold' in f for f in fonts),
                                          ital=any('Ital' in f for f in fonts),
                                          size=max(s['size'] for s in l['spans'])))
                lines.sort(key=lambda d: (round(d['y0'], 1), d.get('x0', 0)))
                for y, t, bold, ital, size in paragraphs(lines):
                    f.write(f'[y={y:5.1f} sz={size:4.1f}{" B" if bold else ""}{" I" if ital else ""}] {t}\n')

if __name__ == '__main__':
    main()
