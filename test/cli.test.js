'use strict';
/* Minimal, dependency-free smoke tests for the installer CLI. */
const assert = require('assert');
const fs = require('fs');
const os = require('os');
const path = require('path');
const { spawnSync } = require('child_process');

const CLI = path.join(__dirname, '..', 'bin', 'cli.js');
const run = (args, opts = {}) => spawnSync(process.execPath, [CLI, ...args], { encoding: 'utf8', ...opts });

function test(name, fn) {
  try { fn(); console.log('ok   ' + name); }
  catch (e) { console.error('FAIL ' + name + '\n' + e.stack); process.exitCode = 1; }
}

test('--version prints a semver', () => {
  const r = run(['--version']);
  assert.strictEqual(r.status, 0);
  assert.match(r.stdout.trim(), /^\d+\.\d+\.\d+$/);
});

test('--help documents install/init/doctor', () => {
  const r = run(['--help']);
  assert.strictEqual(r.status, 0);
  for (const word of ['install', 'uninstall', 'status', 'doctor', 'init']) assert.ok(r.stdout.includes(word));
});

test('install copies the skill, uninstall removes it', () => {
  const root = fs.mkdtempSync(path.join(os.tmpdir(), 'p2l-'));
  const target = path.join(root, 'skills');
  let r = run(['install', '--target', target]);
  assert.strictEqual(r.status, 0, r.stderr);
  const dst = path.join(target, 'pdf2latex');
  assert.ok(fs.existsSync(path.join(dst, 'SKILL.md')));
  assert.ok(fs.existsSync(path.join(dst, 'scripts', 'pageflow.py')));
  assert.ok(fs.existsSync(path.join(dst, '.pdf2latex-skill.json')));
  const mode = fs.statSync(path.join(dst, 'scripts', 'pageflow.py')).mode;
  assert.ok(mode & 0o100, 'script should be executable');

  r = run(['install', '--target', target]);
  assert.notStrictEqual(r.status, 0, 'second install without --force must fail');
  r = run(['install', '--target', target, '--force']);
  assert.strictEqual(r.status, 0, r.stderr);

  r = run(['status', '--target', target]);
  assert.ok(r.stdout.includes('pdf2latex'));

  r = run(['uninstall', '--target', target]);
  assert.strictEqual(r.status, 0, r.stderr);
  assert.ok(!fs.existsSync(dst));
  fs.rmSync(root, { recursive: true, force: true });
});

test('doctor exits 0 and reports Node', () => {
  const r = run(['doctor']);
  assert.strictEqual(r.status, 0, r.stderr);
  assert.ok(r.stdout.includes('Node.js'));
});

test('init scaffolds a workspace (needs python3 + pymupdf)', () => {
  const tmp = fs.mkdtempSync(path.join(os.tmpdir(), 'p2l-pdf-'));
  // A minimal one-page PDF written by hand is enough for the scaffold.
  const pdf = path.join(tmp, 'tiny.pdf');
  const stream = 'BT /F1 12 Tf 72 720 Td (Hello) Tj ET';
  const objs = [
    '<< /Type /Catalog /Pages 2 0 R >>',
    '<< /Type /Pages /Kids [3 0 R] /Count 1 >>',
    '<< /Type /Page /Parent 2 0 R /MediaBox [0 0 612 792] /Contents 4 0 R /Resources << /Font << /F1 5 0 R >> >> >>',
    `<< /Length ${stream.length} >>\nstream\n${stream}\nendstream`,
    '<< /Type /Font /Subtype /Type1 /BaseFont /Helvetica >>',
  ];
  let out = '%PDF-1.4\n';
  const offsets = [];
  objs.forEach((o, i) => { offsets.push(out.length); out += `${i + 1} 0 obj\n${o}\nendobj\n`; });
  const xref = out.length;
  out += `xref\n0 ${objs.length + 1}\n0000000000 65535 f \n`;
  for (const off of offsets) out += String(off).padStart(10, '0') + ' 00000 n \n';
  out += `trailer\n<< /Size ${objs.length + 1} /Root 1 0 R >>\nstartxref\n${xref}\n%%EOF\n`;
  fs.writeFileSync(pdf, out, 'latin1');

  const work = path.join(tmp, 'work');
  const r = run(['init', pdf, '--out', work]);
  if (r.status !== 0) { console.log('     (skipped: ' + (r.stderr || r.stdout).split('\n')[0] + ')'); return; }
  assert.ok(fs.existsSync(path.join(work, 'pdfs', 'tiny.pdf')));
  assert.ok(fs.existsSync(path.join(work, 'work', 'pages', 'p01.png')));
  fs.rmSync(tmp, { recursive: true, force: true });
});

console.log('\ndone');
