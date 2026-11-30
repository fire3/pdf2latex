---
name: pdf2latex
description: Reconstruct a PDF (typically an academic paper) as a compilable LaTeX project that renders almost identically to the original. Use when the user asks to convert, recreate, restore, or reverse-engineer a PDF in LaTeX, to reproduce a paper's source, or to iteratively improve a LaTeX reconstruction against a reference PDF.
---

# PDF → LaTeX reconstruction

Goal: a self-contained LaTeX project whose compiled PDF matches the source in
layout, pagination, figures, tables, maths, colours and citations. Fonts may
differ only where unavoidable.

Install this skill with `npx pdf2latex-skill install` (npm) or `npx github:fire3/pdf2latex install` or by copying
this directory to `~/.claude/skills/pdf2latex`. Requirements: a TeX engine and
Python 3 with PyMuPDF (`pip install pymupdf`).

Work in a scratch layout:

```
<work>/
  pdfs/            original PDF(s)
  project/         LaTeX project (main.tex, sections/, figures/, code/)
  work/            renders, crops, comparisons (throw-away)
```

Scripts live in `scripts/` next to this file:

| script | purpose |
|---|---|
| `inspect_pdf.py in.pdf` | fonts/sizes/colours, margins, rules, captions — identifies the template |
| `render_pages.py in.pdf out/ [dpi] [pages]` | page images for visual inspection |
| `extract_text.py in.pdf out/` | per-column reading-order paragraphs (transcription source) |
| `extract_figures.py in.pdf out/ --spec spec.json` | vector crops of figures, trimmed to content |
| `compare.py orig.pdf new.pdf out/` | per-page word-position match + ink IoU |
| `linecmp.py orig.pdf new.pdf PAGE` | line-by-line diff of a page |
| `pageflow.py orig.pdf new.pdf` | first/last line of every column: finds pagination drift |
| `build.sh project_dir` | pdflatex ×3 (+bibtex) |

## Workflow

1. **Identify the template** — run `inspect_pdf.py --all`. Read the font names:
   * `NimbusRomNo9L-*` with `CMR/CMSY` and `StandardSymL` ⇒ `times` + `mathptm`
     (Times letters, Symbol Greek, CM operators); `URWChanceryL` ⇒ `\mathcal`;
     `MSBM10` ⇒ `\mathbb` (amssymb).
   * identical word positions + per-line `Tm` scale 0.98–1.02 in the content
     stream ⇒ pdfTeX + `microtype` font expansion. Check whether hyphens hang
     past the margin to decide `protrusion=true/false`.
   * coloured spans ⇒ hyperref `colorlinks`; note the exact RGB values.
   * measure the text block from word extents and full-width rules (e.g. 54 bp
     left margin, 505.7 bp wide, 648 bp tall, 22.1 bp column gap).
2. **Create `main.tex`** with `article` + explicit `geometry`, matching font
   packages, `microtype`, `hyperref` colours, `natbib` if citations are numeric.
   Reproduce the front matter by measurement: `\Large\bfseries` title,
   `\large` authors, italic affiliations, centred `\large\bfseries` abstract
   heading if the source shows one. Absolute page furniture (badges/logos) via
   `\AddToHook{shipout/background}` guarded by `\ifnum\value{page}=1`.
3. **Extract figures** as vector crops before transcription. Caption bbox minus
   content bbox above it gives the clip rect; include chart labels, exclude the
   caption. Natural-size `\includegraphics` then reproduces the original size.
4. **Transcribe** section by section from `extract_text.py` output. Preserve
   paragraph breaks exactly (they change column density), italics (`et al.`,
   `e.g.`), run-in bold headings, and every equation (crop + zoom equations at
   300 dpi to read them). Re-add real hyphens that de-hyphenation removed.
5. **Citations & cross-references** — rebuild the bibliography in the printed
   order with `thebibliography` (safest for numbering); use `\cite` and
   `\ref/\eqref` so links take the original colours. Match the original's
   numeric separator (natbib prints `[1, 2]`; the source may use `[1,2]`).
6. **Iterate** — `build.sh`, then `pageflow.py`, `linecmp.py`, `compare.py`,
   and page images. Fix in this order: structure/content → font sizes and
   margins → float placement → line-level pagination.
7. **Deliver** `project/` with README, figures, source sections, `main.pdf`.

## Pagination tactics (the hard part)

* Drift almost always comes from wrong vertical increments, not from glyphs:
  compare heading/paragraph y-positions and list pitch with the original.
  Common culprits: list `\itemsep`, run-in heading spacing, caption skips,
  table row pitch (`\fontsize{8.3}{10.2}\selectfont`, `\arraystretch`),
  bibliography size/`\bibsep`, inline tables.
* A page can hold one line more/less than the original. Repair locally:
  adjust a nearby paragraph's spacing, or force the exact column break with
  `\linebreak`/`\columnbreak` (add `\noindent` to keep continuations flush).
* Floats: a `[t]` float is placed at the top of the page *after* the one on
  which it is declared. To land a figure on page N, declare it while page N−1
  is being built (move the `\begin{figure}` block earlier in the source until
  it lands correctly). Stacked full-width floats need
  `\renewcommand{\dbltopfraction}{0.8}` and `\setcounter{dbltopnumber}{3}`.
* Prefer inline `captionof{table}` (inside a `minipage`, not a bare
  `\centering` group — that leaks!) when the original table sits mid-column.
* A full-page code listing must be typeset with `\clearpage\onecolumn` and a
  tight `\fontsize{8}{7.88}` leading so all lines fit on one page; syntax
  colours come from the source spans (`keywordstyle`, `commentstyle`).

See `references/recipe.md` for a deeper, step-by-step case study with numbers.
