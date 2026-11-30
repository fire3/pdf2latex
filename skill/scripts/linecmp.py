#!/usr/bin/env python3
"""Compare text lines (per column, reading order) between two PDFs."""
import sys, pymupdf, difflib

def lines(pdf, pno, mid=306.0):
    d=pymupdf.open(pdf); p=d[pno]
    out={}
    for tag,(x0,x1) in {'L':(0,mid),'R':(mid,p.rect.width)}.items():
        ls=[]
        for b in p.get_text('dict', clip=pymupdf.Rect(x0,0,x1,p.rect.height))['blocks']:
            if b['type']!=0: continue
            for l in b['lines']:
                t=' '.join(''.join(s['text'] for s in l['spans']).split())
                ls.append((round(l['bbox'][1],1), t))
        ls.sort()
        out[tag]=[t for _,t in ls]
    return out

if __name__=='__main__':
    a,b,pno=sys.argv[1],sys.argv[2],int(sys.argv[3])
    la,lb=lines(a,pno),lines(b,pno)
    for tag in ('L','R'):
        A,B=la[tag],lb[tag]
        sm=difflib.SequenceMatcher(None,A,B)
        print(f'--- column {tag}: orig {len(A)} lines, new {len(B)} lines, ratio {sm.ratio()*100:.1f}%')
        for op,i1,i2,j1,j2 in sm.get_opcodes():
            if op=='equal': continue
            print(f'  [{op}] orig[{i1}:{i2}] new[{j1}:{j2}]')
            for i in range(i1,min(i2,i1+3)): print('    O:',A[i][:90])
            for j in range(j1,min(j2,j1+3)): print('    N:',B[j][:90])
