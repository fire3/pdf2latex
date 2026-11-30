# Case study: a 20-page AAAI-style paper, reconstructed to page parity

Input: a 20-page two-column paper (`NimbusRomNo9L` text, `CMSY10`/`CMR10`
math, coloured citations). Output: `project/` whose `main.pdf` has the same
20 pages, the same floats on every page, and word positions matching within a
few lines on most pages.

## 0. Tooling

* TeX: TinyTeX (`tlmgr install times mathptm microtype natbib caption booktabs
  multirow listings newfloat pifont xcolor geometry hyperref amsmath amssymb
  zapfchan`). `mathptm` needs the `zapfchan` fonts for `\mathcal`; without them
  pdfTeX asks for `pzcmi8r` and fails.
* Python: `pip install pymupdf` (rendering, text, coordinates, vector cropping).

## 1. Template forensics

`inspect_pdf.py --all` showed:

* fonts `NimbusRomNo9L-Regu/Medi/ReguItal`, `CMSY10`, `CMR10`, `MSBM10`,
  `URWChanceryL-MediItal`, `StandardSymL`, `NimbusMonL` (listings).
  ⇒ `\usepackage[T1]{fontenc}\usepackage{times}\usepackage{mathptm}` +
  `amsmath,amssymb`. (mathptmx gives Symbol font Greek too, but its `\mathcal`
  is rsfs; mathptm's is URW Chancery scaled 1.12 — matches the source.)
* Per-line `Tm` scale 0.98–1.02 and TeX-style kern arrays ⇒ `microtype`.
  The source's hyphens did **not** hang past the margin ⇒
  `\usepackage[protrusion=false]{microtype}`.
* Word extents: left 54.0, title line ends 560.4; rules of full-width tables
  54→558. Column origins 54.0 and 317.88; column width 241.8 bp; columnsep
  22.08 bp; text top 72 bp, height 648 bp. In TeX:
  `\usepackage[left=54bp,top=72bp,textwidth=505.68bp,textheight=648bp,columnsep=22.08bp,twocolumn]{geometry}`
  with `headheight=0, headsep=0, footskip=0`.
* Body 10 bp (leading 12), section headings 12 pt bold left aligned (article's
  `\section` is 14.4 — redefined), subsubsection 10 pt bold.
* Coloured spans: citations `0xb30000` (0.7,0,0), internal links `0xcc00`
  (0,0,0.8), URLs `0x0000b3` (0,0,0.7) ⇒ hyperref `colorlinks` with
  `\definecolor` values.
* Coloured spans also revealed inline table values and listing keywords.

## 2. Front matter

* Title 14.4 pt bold = `\Large\bfseries` (not `\LARGE`, which is 17.28).
* Authors 12 pt regular = `\large`; affiliations/emails 12 pt italic.
* Abstract: centred 12 pt bold "Abstract" + 10 pt justified body (article's
  abstract is `\small` + indented — rewrite the environment).
* The badge in the corner: crop it as a PDF and place it absolutely:
  `\AddToHook{shipout/background}{\ifnum\value{page}=1\relax
   \put(514.8,-64.8){\includegraphics[width=43.2bp]{figures/badge.pdf}}\fi}`.
* Footnotes with custom marks: `\fnmark` raised `\fontsize{6}{6}` symbols in
  the author line; one `\footnotetext[1]{Equal contribution.\ \fnmark{2}Corresponding author.}`
  with `\thefootnote` redefined to print † / ∗.
* The title box height matters: the column start is the bottom of the
  `\twocolumn[...]` box; add `\vspace*{12.8bp}` at its end to place the
  abstract heading at the original's y.

## 3. Figures

`extract_figures.py` copies a region of the source page into a new PDF whose
MediaBox equals a content-trimmed rectangle. Keep text labels (they are real
text in the source); exclude the caption. Example spec:

```json
[{"name":"fig1","page":1,"rect":[300,232,612,432]},
 {"name":"fig2","page":4,"rect":[40,60,570,294]}]
```

Trim uses a 300-dpi render and a near-white threshold. Crop widths come out
equal to column or text width, so `\includegraphics{...}` at natural size is
pixel-exact. `\abovecaptionskip=6pt` reproduced the caption distance.

Float placement: declare a figure one page earlier than where it must appear.
Figure 2 needed its declaration moved to the end of the previous section;
Figure 5 needed it at the start of section 4.4 rather than after the intro
paragraph. Verify with the float-parity check below.

## 4. Transcription notes

* `extract_text.py` groups lines into paragraphs by vertical gap and removes
  end-of-line hyphens — re-add real hyphens ("sentence-level",
  "meaning-preserving", "shortest-path", "machine-generated").
* Keep every paragraph break. One missing break ("The advantages of our DMW
  framework …" starts a new paragraph) cost a whole line in a 48-line column.
* Italic `et al.`, `e.g.` and journal names; `\textit{num\_return\_sequences}`.
* Math: `\arg\min_{…}` (subscript under `min` only), `\mathcal{C}`,
  `\mathbb{H}`, `\hat{\mathbb{H}}`, `\boldsymbol{\rho}`, `\lceil\log_2 k\rceil`.
* Equations 4–6 live at the end of §3, not in §4 — missing them shifts
  everything by more than a page.

## 5. Tables

Measure the original: rule x-extents (widths 504 / 237.8 / 180.3 / 139.5 /
235.7 / 156.1 / 132.3 bp), rule y-positions (row pitch), and the font size of
cells (7.8–9.5 bp for different tables!). Reproduction:

* full-width tables: `tabular*{\textwidth}{@{\extracolsep{\fill}}...}` with
  `\fontsize{8.35}{10.2}\selectfont` and booktabs rules
  (`\aboverulesep=2.2pt` `\belowrulesep=2.2pt`);
* narrow tables: `\resizebox{W bp}{!}{\begin{tabular}...}` at normalsize,
  which yields both the original width and font size;
* bold/underline best/second-best cells as in the source; ✔/✘ with
  `\textcolor{green}{\ding{51}}` / `\textcolor{gray}{\ding{55}}` (pifont);
* captions above, `\caption` inside floats for page-top tables, but
  `\captionof{table}{…}` inside a **minipage** for tables that sit inline in a
  column. Never a bare `\centering` group: the declaration leaks and centres
  every following heading.

## 6. Bibliography

Numeric citations with a fixed order ⇒ `\begin{thebibliography}{49}` with the
entries copied in printed order (49 entries here); bibtex sorting is not worth
the risk. `\renewcommand{\bibfont}{\normalsize}` (article's default is
`\small`) and `\setlength{\bibsep}{7.5pt}` reproduced the source's entry
pitch; both values move the Appendix heading by tens of points, so tune them
against its y position. natbib's numeric separator is ", "; to print "[22,23,49]"
without spaces:

```latex
\makeatletter\AtBeginDocument{\def\NAT@sep{,}\let\NAT@space\empty
  \let\NAT@spacechar\empty}\makeatother
```
Three citations in the source kept a space (`[2, 6, 39, 47]`); they were
typeset as coloured literal text (`\citesp{2, 6, 39, 47}`).

## 7. The full-page listing

`\clearpage\onecolumn`, a 0.8 pt rule, bold "Algorithm 1 …" caption, a 0.4 pt
rule, then `\lstinputlisting` with

```latex
basicstyle=\fontsize{7.97}{7.88}\selectfont\ttfamily
numbers=left, numbersep=7pt, xleftmargin=15.9pt,
keywordstyle=\color{rgb(217,46,128)}, commentstyle=\color{rgb(64,128,128)},
columns=fullflexible, keepspaces=true, breaklines=false
```

In two-column mode the 90-character lines overflow into the other column and
the listing splits across pages — always switch to `\onecolumn` for such a
page. Leading must be ≤ 7.88 pt for 78 lines to fit.

## 8. Pagination loop

`pageflow.py` prints the first/last line of every column and flags mismatches.
Typical repairs found this way:

| symptom | cause | fix |
|---|---|---|
| right column of p2 holds 1 extra line | 5-item list pitch 31.6 vs 33.2 | local `\setlength{\itemsep}{5.6pt}` |
| headings 14 pt too tall in §5 | run-in headings set with `\paragraph` but the source uses inline bold (only *Fluency Cost/Diversity Cost* use `\paragraph`) | use `\textbf{...}` |
| figures 4 pt too low | `\abovecaptionskip` | 6 pt |
| p2→p3 drift by 1 word | marginal fit at the column bottom | `\linebreak` before the word, next column gets `\noindent` continuation |
| appendix one page too long | minipage tables split | group inline tables in minipages |
| listing split at line 75 | 8 pt leading | 7.88 pt leading |

After each change, rebuild and re-run `pageflow.py`; a local +1-line change
cascades, so re-check pages downstream.

## 9. Acceptance checks

* `pageflow.py` — all columns OK (or only line-wrapping differences).
* float parity — for every page, the multiset of `Figure N:`/`Table N:`
  captions is identical to the source.
* `compare.py` — word match ≥ ~90 % on aligned pages; low values usually mean
  a one-line vertical shift, not missing text.
* multiset word diff of the full text — remaining differences should be
  hyphenation/extraction artifacts only.
* visual pass over every page at 85 dpi.
