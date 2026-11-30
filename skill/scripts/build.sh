#!/usr/bin/env bash
# Compile a LaTeX project located in the directory given as $1 (default: .).
# Usage: build.sh [project_dir] [main_name]
set -e
dir="${1:-.}"
name="${2:-main}"
cd "$dir"
for tool in pdflatex xelatex lualatex; do
  command -v "$tool" >/dev/null 2>&1 && HAVE=1
done
if ! command -v pdflatex >/dev/null 2>&1 && ! command -v lualatex >/dev/null 2>&1; then
  echo "No TeX engine found (pdflatex/lualatex)." >&2; exit 1
fi
engine=pdflatex
command -v pdflatex >/dev/null 2>&1 || engine=lualatex
$engine -interaction=nonstopmode -halt-on-error "$name.tex" > build1.log 2>&1 || { tail -25 build1.log; exit 1; }
if [ -f "$name.aux" ] && grep -q '\\bibdata' "$name.aux"; then
  bibtex "$name" > build_bib.log 2>&1 || tail -15 build_bib.log
fi
$engine -interaction=nonstopmode -halt-on-error "$name.tex" > build2.log 2>&1 || { tail -25 build2.log; exit 1; }
$engine -interaction=nonstopmode -halt-on-error "$name.tex" > build3.log 2>&1 || { tail -25 build3.log; exit 1; }
echo "built $PWD/$name.pdf"
