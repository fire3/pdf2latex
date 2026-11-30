#!/usr/bin/env python3
"""Crop figure regions out of the source PDF as standalone vector PDFs.

Each crop keeps the original vector/raster content (exact fidelity) and is
rewritten with a MediaBox equal to the tight content bbox, so that
\\includegraphics at natural size reproduces the original size.
"""
import sys, json, argparse
import pymupdf

def content_bbox(page, rect, dpi=300, thresh=250, pad=0.4):
    """Tight bbox of non-white content inside rect (pages coordinates)."""
    pix = page.get_pixmap(dpi=dpi, clip=rect, colorspace=pymupdf.csRGB, alpha=False)
    w, h = pix.width, pix.height
    samples = pix.samples
    n = pix.n
    minx, miny, maxx, maxy = w, h, -1, -1
    for y in range(h):
        row = samples[y*w*n:(y+1)*w*n]
        # find first/last non-white pixel in row
        lo = None
        for x in range(0, w, 2):  # scan every 2nd px for speed
            i = x*n
            if row[i] < thresh or row[i+1] < thresh or row[i+2] < thresh:
                lo = x; break
        if lo is None:
            continue
        for x in range(w-1, lo-1, -2):
            i = x*n
            if row[i] < thresh or row[i+1] < thresh or row[i+2] < thresh:
                hi = x; break
        else:
            hi = lo
        minx = min(minx, lo); maxx = max(maxx, hi)
        miny = min(miny, y); maxy = y
    if maxx < 0:
        return rect
    s = dpi/72.0
    b = pymupdf.Rect(rect.x0 + minx/s, rect.y0 + miny/s,
                     rect.x0 + maxx/s + 1/s, rect.y0 + maxy/s + 1/s)
    b = pymupdf.Rect(b.x0-pad, b.y0-pad, b.x1+pad, b.y1+pad) & rect
    return b

def crop(src, out, pno, rect, pad=0.4, trim=True):
    doc = pymupdf.open(src)
    page = doc[pno]
    r = pymupdf.Rect(rect)
    if trim:
        r = content_bbox(page, r, pad=pad)
    nd = pymupdf.open()
    np_ = nd.new_page(width=r.width, height=r.height)
    np_.show_pdf_page(np_.rect, doc, pno, clip=r)
    nd.save(out, garbage=4, deflate=True)
    return r

if __name__ == '__main__':
    ap = argparse.ArgumentParser()
    ap.add_argument('src'); ap.add_argument('outdir')
    ap.add_argument('--spec', required=True, help='JSON list of {name,page,rect}')
    args = ap.parse_args()
    import os
    os.makedirs(args.outdir, exist_ok=True)
    for item in json.load(open(args.spec)):
        r = crop(args.src, os.path.join(args.outdir, item['name']+'.pdf'),
                 item['page']-1, item['rect'], trim=item.get('trim', True))
        print(item['name'], [round(v,2) for v in r], 'w=%.2fbp h=%.2fbp' % (r.width, r.height))
