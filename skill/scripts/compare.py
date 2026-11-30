#!/usr/bin/env python3
"""Compare a reconstructed PDF against the original page-by-page.

Metrics:
  * word-match: fraction of original words found (same text) within tol points
  * ink-IoU: overlap of dark pixels at 150 dpi
Writes side-by-side PNGs and a diff strip for the worst pages.
"""
import sys, os, argparse, re
import pymupdf

def words(page):
    out=[]
    for w in page.get_text('words'):
        x0,y0,x1,y1,t = w[:5]
        out.append((x0,y0,x1,y1,re.sub(r'\s+','',t)))
    return out

def render(page, dpi):
    pix=page.get_pixmap(dpi=dpi, colorspace=pymupdf.csGRAY, alpha=False)
    return pix

def ink_mask(pix, thresh=200):
    import numpy as np
    a=np.frombuffer(pix.samples,dtype=np.uint8).reshape(pix.height,pix.width)
    return a < thresh

def compare(orig, new, outdir, tol=4.0, dpi=150):
    import numpy as np
    os.makedirs(outdir, exist_ok=True)
    do=pymupdf.open(orig); dn=pymupdf.open(new)
    rows=[]
    for i in range(max(do.page_count, dn.page_count)):
        po = do[i] if i < do.page_count else None
        pn = dn[i] if i < dn.page_count else None
        if po is None or pn is None:
            rows.append((i+1, 0.0, 0.0, 'MISSING'))
            continue
        wo, wn = words(po), words(pn)
        # grid index of new words
        cells={}
        for w in wn:
            k=(w[4], int(w[0]//tol), int(w[1]//tol))
            cells.setdefault(k,[]).append(w)
        matched=0
        for w in wo:
            found=False
            for dx in (-2,-1,0,1,2):
                for dy in (-2,-1,0,1,2):
                    for q in cells.get((w[4], int(w[0]//tol)+dx, int(w[1]//tol)+dy),[]):
                        if abs(q[0]-w[0])<=tol and abs(q[1]-w[1])<=tol:
                            found=True;break
                    if found:break
                if found:break
            matched += found
        frac = matched/len(wo) if wo else 1.0
        mo=ink_mask(render(po,dpi)); mn=ink_mask(render(pn,dpi))
        if mo.shape==mn.shape:
            inter=(mo&mn).sum(); union=(mo|mn).sum()
            iou=inter/union if union else 1.0
        else:
            iou=0.0
        rows.append((i+1, frac, iou, ''))
    return rows

def write_report(rows, outdir):
    with open(os.path.join(outdir,'report.txt'),'w') as f:
        for p,wm,iou,note in rows:
            f.write(f'p{p:02d} word={wm*100:6.2f}%  iou={iou*100:6.2f}%  {note}\n')
    print(open(os.path.join(outdir,'report.txt')).read())

def sbs(orig, new, outdir, pages, dpi=100):
    """Write side-by-side PNGs (original left, reconstruction right)."""
    import numpy as np
    do=pymupdf.open(orig); dn=pymupdf.open(new)
    os.makedirs(outdir, exist_ok=True)
    for p in pages:
        if p>do.page_count or p>dn.page_count: continue
        a=do[p-1].get_pixmap(dpi=dpi, colorspace=pymupdf.csRGB)
        b=dn[p-1].get_pixmap(dpi=dpi, colorspace=pymupdf.csRGB)
        A=np.frombuffer(a.samples,dtype=np.uint8).reshape(a.height,a.width,a.n)
        B=np.frombuffer(b.samples,dtype=np.uint8).reshape(b.height,b.width,b.n)
        h=max(A.shape[0],B.shape[0]); w=A.shape[1]+20+B.shape[1]
        C=np.full((h,w,3),255,dtype=np.uint8)
        C[:A.shape[0],:A.shape[1]]=A[:,:,:3]
        C[:B.shape[0],A.shape[1]+20:A.shape[1]+20+B.shape[1]]=B[:,:,:3]
        pix=pymupdf.Pixmap(pymupdf.csRGB, pymupdf.IRect(0,0,w,h), False)
        pix.samples=C.tobytes()
        pix.save(os.path.join(outdir, f'sbs_p{p:02d}.png'))

if __name__=='__main__':
    ap=argparse.ArgumentParser()
    ap.add_argument('orig'); ap.add_argument('new'); ap.add_argument('outdir')
    ap.add_argument('--sbs', type=str, default='')
    a=ap.parse_args()
    rows=compare(a.orig, a.new, a.outdir)
    import io, contextlib
    write_report(rows, a.outdir)
    if a.sbs:
        pages=[int(x) for x in a.sbs.split(',')]
        sbs(a.orig, a.new, a.outdir, pages)
