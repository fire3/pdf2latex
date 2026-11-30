# pdf2latex-skill

A **Claude Code skill** (plus a tiny CLI) — [github.com/fire3/pdf2latex](https://github.com/fire3/pdf2latex) — for reconstructing a PDF — usually an
academic paper — as a compilable LaTeX project that renders almost identically
to the original: same page count, same figures and tables on every page, same
fonts, margins, colours, equations and bibliography.

It ships the workflow, the helper scripts, and a detailed case-study recipe
produced while reconstructing a 20-page two-column AAAI-style paper
(page parity 20/20, word-level text identical, floats identical per page).

## Requirements

| Tool | Used for |
|---|---|
| Node.js ≥ 16 | the installer CLI |
| TeX Live / TinyTeX (`pdflatex` or `lualatex`) | compiling the reconstruction |
| Python 3 + [PyMuPDF](https://pypi.org/project/PyMuPDF/) | extraction, cropping, comparison scripts |

Check everything with:

```bash
npx pdf2latex-skill doctor
```

## Install the skill

```bash
# from npm (once published)
npx pdf2latex-skill install

# from this repository
npx github:fire3/pdf2latex install
npx /path/to/pdf2latex-skill install

# project-local instead of ~/.claude/skills
npx pdf2latex-skill install --scope project
```

The skill is copied to `~/.claude/skills/pdf2latex` (or
`./.claude/skills/pdf2latex`). Restart Claude Code and use `/pdf2latex`, or just
ask it to “reconstruct this PDF in LaTeX”.

Other commands:

```bash
npx pdf2latex-skill status              # where is it installed?
npx pdf2latex-skill uninstall [--force]
npx pdf2latex-skill install --force     # upgrade / reinstall
npx pdf2latex-skill install --link      # symlink this checkout (development)
```

## Scaffold a workspace

```bash
npx pdf2latex-skill init paper.pdf --out work/
```

Creates `work/{pdfs,work/project,..}`, renders page images, extracts per-column
paragraph text, and writes an `inspect.txt` typography report (fonts, sizes,
colours, margins, table rules, captions) to start the reconstruction from.

## What the skill contains

```
skill/
  SKILL.md                  workflow + decision guide (loaded by Claude Code)
  references/recipe.md      full case study: numbers, pitfalls, pagination tactics
  scripts/
    inspect_pdf.py          typography report (template forensics)
    render_pages.py         page images
    extract_text.py         per-column reading-order paragraphs
    extract_figures.py      vector figure crops (JSON spec)
    compare.py              per-page word-match + ink IoU + side-by-side
    linecmp.py              line-by-line diff of one page
    pageflow.py             first/last line per column: pagination drift finder
    build.sh                pdflatex ×3 (+ bibtex)
```

## How it works (short version)

1. **Forensics** — font names and per-line glyph scaling reveal the preamble
   (e.g. `times + mathptm + microtype`), word extents and table rules give the
   geometry, coloured spans reveal `hyperref` settings.
2. **Transcribe** — text is rebuilt section by section from extracted
   paragraphs, keeping paragraph breaks, italics and maths.
3. **Figures** — cropped from the source as vector PDFs, trimmed to content, so
   they are pixel-exact at natural size.
4. **Iterate** — compile, compare pagination (`pageflow.py`), float placement,
   side-by-side renders; repair local spacing or force breaks until every page
   carries the original's floats and nearly the same lines.

See `skill/references/recipe.md` for the detailed recipe and the full list of
gotchas (float timing, inline tables, `\centering` leaks, listing pages,
bibliography spacing, …).

## Development

```bash
npm test            # CLI smoke tests (install/uninstall in a temp dir)
npm pack --dry-run  # inspect the published tarball
node bin/cli.js --help
```

Publishing: bump `version`, then `npm publish --access public`; to cut a
release from git use `npm publish` after `git tag v0.1.0`.

## License

MIT
