#!/usr/bin/env node
'use strict';

/**
 * pdf2latex-skill — install and drive the `pdf2latex` Claude Code skill.
 *
 * Commands:
 *   install     Copy the skill into a Claude skills directory (default).
 *   uninstall   Remove an installed copy.
 *   status      Show where the skill is installed.
 *   doctor      Check the local toolchain (Node, TeX, Python, PyMuPDF).
 *   init        Scaffold a reconstruction workspace from a PDF.
 */

const fs = require('fs');
const os = require('os');
const path = require('path');
const { spawnSync } = require('child_process');

const pkg = require(path.join(__dirname, '..', 'package.json'));
const SOURCE = path.join(__dirname, '..', 'skill');
const SKILL_NAME = 'pdf2latex';
const MARKER = '.pdf2latex-skill.json';

const useColor = process.stdout.isTTY && !process.env.NO_COLOR;
const c = (code, s) => (useColor ? `\x1b[${code}m${s}\x1b[0m` : s);
const ok = (s) => c('32', s);
const warn = (s) => c('33', s);
const err = (s) => c('31', s);
const dim = (s) => c('2', s);

function fail(message) {
  console.error(err('error: ') + message);
  process.exit(1);
}

function parseArgs(argv) {
  const out = { _: [], flags: {} };
  for (let i = 0; i < argv.length; i++) {
    const a = argv[i];
    if (a === '--') { out._ = out._.concat(argv.slice(i + 1)); break; }
    if (a.startsWith('--')) {
      const [key, inline] = a.slice(2).split('=');
      const takesValue = ['scope', 'target', 'out'].includes(key);
      if (takesValue && inline !== undefined) out.flags[key] = inline;
      else if (takesValue) out.flags[key] = argv[++i];
      else out.flags[key] = true;
    } else if (a === '-h') out.flags.help = true;
    else if (a === '-v' || a === '-V') out.flags.version = true;
    else out._.push(a);
  }
  return out;
}

function skillsRoot(flags) {
  if (flags.target) return path.resolve(flags.target);
  const scope = flags.scope || 'user';
  if (scope === 'project') return path.join(process.cwd(), '.claude', 'skills');
  if (scope === 'user') return path.join(os.homedir(), '.claude', 'skills');
  fail(`unknown --scope "${scope}" (expected user|project)`);
}

function targetDir(flags) {
  return path.join(skillsRoot(flags), SKILL_NAME);
}

function copyDir(src, dst, force) {
  if (fs.existsSync(dst)) {
    if (!force) {
      fail(`${dst} already exists.\n       Re-run with --force to replace it, or use --target to pick another directory.`);
    }
    fs.rmSync(dst, { recursive: true, force: true });
  }
  fs.mkdirSync(dst, { recursive: true });
  for (const entry of fs.readdirSync(src, { withFileTypes: true })) {
    const from = path.join(src, entry.name);
    const to = path.join(dst, entry.name);
    if (entry.isDirectory()) copyDir(from, to, true);
    else if (entry.isFile()) {
      fs.copyFileSync(from, to);
      const executable = /\.(sh|py)$/.test(entry.name) || entry.name === 'cli.js';
      fs.chmodSync(to, executable ? 0o755 : 0o644);
    }
  }
}

function linkDir(src, dst, force) {
  if (fs.existsSync(dst) || isSymlink(dst)) {
    if (!force) fail(`${dst} already exists; re-run with --force to relink.`);
    fs.rmSync(dst, { recursive: true, force: true });
  }
  fs.mkdirSync(path.dirname(dst), { recursive: true });
  fs.symlinkSync(src, dst, process.platform === 'win32' ? 'junction' : 'dir');
}

function isSymlink(p) {
  try { return fs.lstatSync(p).isSymbolicLink(); } catch { return false; }
}

function writeMarker(dir, extra = {}) {
  const data = {
    name: SKILL_NAME,
    version: pkg.version,
    installedAt: new Date().toISOString(),
    source: SOURCE,
    ...extra,
  };
  fs.writeFileSync(path.join(dir, MARKER), JSON.stringify(data, null, 2) + '\n');
}

function readMarker(dir) {
  try {
    return JSON.parse(fs.readFileSync(path.join(dir, MARKER), 'utf8'));
  } catch {
    return null;
  }
}

// --------------------------------------------------------------------------

function commandInstall(flags) {
  const dst = targetDir(flags);
  fs.mkdirSync(path.dirname(dst), { recursive: true });
  if (flags.link) {
    linkDir(SOURCE, dst, !!flags.force);
    console.log(`${ok('linked')} ${dst} -> ${SOURCE}`);
  } else {
    copyDir(SOURCE, dst, !!flags.force);
    writeMarker(dst);
    console.log(`${ok('installed')} ${SKILL_NAME}@${pkg.version} -> ${dst}`);
  }
  console.log(dim('Restart Claude Code (or open a new session) if the skill is not listed yet.'));
  console.log(dim('Try it with:  claude  ->  /pdf2latex'));
}

function commandUninstall(flags) {
  const dst = targetDir(flags);
  if (!fs.existsSync(dst) && !isSymlink(dst)) {
    console.log(dim(`nothing to remove at ${dst}`));
    return;
  }
  const marker = readMarker(dst);
  if (!marker && !flags.force) {
    fail(`${dst} was not installed by this CLI (no ${MARKER}); use --force to remove it anyway.`);
  }
  fs.rmSync(dst, { recursive: true, force: true });
  console.log(`${ok('removed')} ${dst}`);
}

function commandStatus(flags) {
  const roots = [
    ['user', path.join(os.homedir(), '.claude', 'skills', SKILL_NAME)],
    ['project', path.join(process.cwd(), '.claude', 'skills', SKILL_NAME)],
  ];
  for (const [label, dir] of roots) {
    const marker = readMarker(dir);
    if (marker) {
      const kind = isSymlink(dir) ? 'symlink' : 'copy';
      console.log(`${ok('found')} [${label}] ${dir}  v${marker.version} (${kind}, ${marker.installedAt})`);
    } else if (fs.existsSync(dir)) {
      console.log(`${warn('found')} [${label}] ${dir}  (no marker: not installed via this CLI)`);
    } else {
      console.log(`${dim('absent')} [${label}] ${dir}`);
    }
  }
  if (flags.target) {
    const dir = targetDir(flags);
    const marker = readMarker(dir);
    console.log(marker
      ? `${ok('found')} [target] ${dir}  v${marker.version}`
      : `${dim('absent')} [target] ${dir}`);
  }
}

function commandDoctor() {
  let bad = 0;
  const check = (label, fn, hint) => {
    const res = fn();
    if (res === true) console.log(`${ok('✓')} ${label}`);
    else {
      bad++;
      console.log(`${err('✗')} ${label}${res && res !== true ? dim(' — ' + res) : ''}`);
      if (hint) console.log(dim('    ' + hint));
    }
  };
  const has = (cmd, args = ['--version']) => {
    const r = spawnSync(cmd, args, { encoding: 'utf8' });
    return r.status === 0 ? true : 'not found';
  };

  check(`Node.js ${process.version}`, () => {
    const major = Number(process.versions.node.split('.')[0]);
    return major >= 16 ? true : 'Node >= 16 required';
  });
  check('pdflatex', () => has('pdflatex'), 'Install TeX Live / TinyTeX, or use lualatex/xelatex.');
  check('lualatex (optional)', () => has('lualatex'));
  check('python3', () => has('python3', ['--version']), 'Needed for the extraction/compare scripts (pip install pymupdf).');
  check('PyMuPDF (python package pymupdf)', () => {
    const r = spawnSync('python3', ['-I', '-c', 'import pymupdf,sys; sys.stdout.write(pymupdf.__version__)'], { encoding: 'utf8' });
    if (r.status !== 0) return 'missing';
    return r.stdout.trim() ? true : 'missing';
  }, 'pip install pymupdf');
  check('git (optional)', () => has('git'), 'Useful for versioning the reconstruction project.');

  console.log('');
  if (bad === 0) console.log(ok('All good. Run `pdf2latex-skill install` and then /pdf2latex in Claude Code.'));
  else console.log(warn(`${bad} check(s) failed. The skill still installs; fix the missing tools for the full workflow.`));
  process.exitCode = 0;
}

function commandInit(flags, args) {
  const pdf = args[0];
  if (!pdf) fail('usage: pdf2latex-skill init <paper.pdf> [--out DIR]');
  const src = path.resolve(pdf);
  if (!fs.existsSync(src)) fail(`PDF not found: ${src}`);
  const out = path.resolve(flags.out || 'pdf2latex-work');
  const dirs = ['pdfs', 'work', 'project/figures', 'project/sections'];
  for (const d of dirs) fs.mkdirSync(path.join(out, d), { recursive: true });
  const pdfCopy = path.join(out, 'pdfs', path.basename(src));
  if (path.resolve(pdfCopy) !== src) fs.copyFileSync(src, pdfCopy);

  // Prefer the installed skill's scripts; fall back to a self-contained copy
  // in the workspace (npx removes its cache after the command exits).
  let scriptsDir = null;
  for (const root of [
    path.join(os.homedir(), '.claude', 'skills', SKILL_NAME, 'scripts'),
    path.join(process.cwd(), '.claude', 'skills', SKILL_NAME, 'scripts'),
  ]) {
    if (fs.existsSync(path.join(root, 'render_pages.py'))) { scriptsDir = root; break; }
  }
  if (!scriptsDir) {
    scriptsDir = path.join(out, 'work', 'scripts');
    copyDir(path.join(SOURCE, 'scripts'), scriptsDir, true);
  }

  const run = (script, scriptArgs) => {
    const r = spawnSync('python3', [path.join(scriptsDir, script), ...scriptArgs], { encoding: 'utf8' });
    if (r.status !== 0) {
      console.log(warn(`  ${script} failed: ${(r.stderr || '').trim().split('\n').pop()}`));
      return null;
    }
    return r;
  };
  console.log(dim('rendering pages and extracting text (needs PyMuPDF)...'));
  run('render_pages.py', [pdfCopy, path.join(out, 'work', 'pages'), '120']);
  run('extract_text.py', [pdfCopy, path.join(out, 'work', 'text')]);
  const info = run('inspect_pdf.py', [pdfCopy, '--all']);
  if (info) fs.writeFileSync(path.join(out, 'work', 'inspect.txt'), info.stdout);

  console.log(`${ok('scaffolded')} ${out}`);
  console.log(`
Next steps:
  1. Read ${path.join(out, 'work', 'inspect.txt')} — it reveals fonts, colours, margins.
  2. Copy ${path.join(out, 'project')} into your LaTeX project, add main.tex.
  3. Ask Claude: "reconstruct ${path.basename(pdfCopy)} as LaTeX using the pdf2latex skill"
  4. Iterate with:
       python3 ${path.join(scriptsDir, 'pageflow.py')} <orig.pdf> <new.pdf>
       python3 ${path.join(scriptsDir, 'compare.py')} <orig.pdf> <new.pdf> work/cmp`);
}

function commandHelp() {
  console.log(`pdf2latex-skill ${pkg.version}

A Claude Code skill for PDF -> LaTeX reconstruction, plus a small CLI to
install it and scaffold a workspace.

Usage:
  pdf2latex-skill [install] [options]        install the skill (default command)
  pdf2latex-skill uninstall [options]        remove an installed copy
  pdf2latex-skill status                     show installed copies
  pdf2latex-skill doctor                     check TeX / Python / PyMuPDF
  pdf2latex-skill init <paper.pdf> [--out DIR]
  pdf2latex-skill --version | --help

Install options:
  --scope user|project   user (default, ~/.claude/skills) or ./.claude/skills
  --target DIR           install directly into DIR (the skill root)
  --force                replace an existing installation
  --link                 symlink instead of copy (development)

Examples:
  npx pdf2latex-skill install
  npx pdf2latex-skill install --scope project
  npx pdf2latex-skill init paper.pdf --out work/
  npx github:you/pdf2latex-skill install   # after pushing the repo
`);
}

function main() {
  const { _, flags } = parseArgs(process.argv.slice(2));
  if (flags.version) { console.log(pkg.version); return; }
  if (flags.help) { commandHelp(); return; }
  const cmd = _[0] || 'install';
  switch (cmd) {
    case 'install': return commandInstall(flags);
    case 'uninstall': return commandUninstall(flags);
    case 'status': return commandStatus(flags);
    case 'doctor': return commandDoctor();
    case 'init': return commandInit(flags, _.slice(1));
    case 'help': return commandHelp();
    default:
      fail(`unknown command "${cmd}" — run with --help`);
  }
}

main();
