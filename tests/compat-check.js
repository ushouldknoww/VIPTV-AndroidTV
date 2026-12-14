/* Compatibility check of the interface with old Android System WebView versions (Chromium 53).
   - JavaScript: strict ES5 syntax parse with acorn when available (npm i --no-save acorn),
     plus a deny-list of library APIs that Chromium 53 does not have.
   - CSS: deny-list of properties/values unsupported by Chromium 53.
   - Version and id: boot.js must match app/build.gradle.kts.
   Run: node tests/compat-check.js */
'use strict';
const fs = require('node:fs'), path = require('node:path');
const app = path.join(__dirname, '../app/src/main/assets');
let acorn = null;
for (const candidate of ['acorn', process.env.ACORN_PATH, '/opt/node-tools/node_modules/acorn', '/opt/npm-tools/node_modules/acorn']) {
  if (!candidate) continue;
  try { acorn = require(candidate); break; } catch (_) {}
}
function walk(dir, ext) {
  return fs.readdirSync(dir, { withFileTypes: true }).flatMap((d) => d.isDirectory() ? walk(path.join(dir, d.name), ext) : (d.name.endsWith(ext) ? [path.join(dir, d.name)] : []));
}
const problems = [];
const JS_DENY = [
  [/\bURLSearchParams\b|\.searchParams\b/, 'URLSearchParams.sort/searchParams (use manual parsing)'],
  [/\.pad(Start|End)\(/, 'String.padStart/padEnd (Chromium 57)'],
  [/Object\.(values|entries|fromEntries)\(/, 'Object.values/entries/fromEntries (Chromium 54+)'],
  [/\.finally\(/, 'Promise.prototype.finally (Chromium 63)'],
  [/\.(flat|flatMap)\(/, 'Array.flat/flatMap (Chromium 69)'],
  [/scrollIntoView\(/, 'scrollIntoView options (Chromium 61): use Core.ensureVisible'],
  [/\.(append|prepend|before|after|replaceWith)\(/, 'ChildNode/ParentNode convenience methods (Chromium 54)'],
  [/\b(IntersectionObserver|ResizeObserver|queueMicrotask|structuredClone|globalThis|BigInt)\b/, 'API newer than Chromium 53'],
  [/Promise\.(allSettled|any)\(|\.replaceAll\(|\.matchAll\(|\.at\(-?\d/, 'ES2019+ library method'],
  [/toggleAttribute\(|preventScroll|navigator\.clipboard|DecompressionStream/, 'API newer than Chromium 53'],
  [/(^|[^.\w])AbortController\b/, 'AbortController must be feature-detected (window.AbortController)']
];
const CSS_DENY = [
  [/(^|[;{\s])(row-|column-)?gap\s*:/, 'flex/grid gap (Chromium 84)'],
  [/display\s*:\s*(inline-)?grid/, 'CSS grid (Chromium 57)'],
  [/(^|[;{\s])inset\s*:/, 'inset (Chromium 87)'],
  [/place-(items|content|self)\s*:/, 'place-* (Chromium 59)'],
  [/aspect-ratio\s*:/, 'aspect-ratio (Chromium 88)'],
  [/:\s*[^;{}]*\b(clamp|min|max)\(/, 'min()/max()/clamp() (Chromium 79)'],
  [/:focus-visible|:is\(|:where\(|:has\(/, 'selector newer than Chromium 53'],
  [/position\s*:\s*sticky/, 'position: sticky (Chromium 56)'],
  [/backdrop-filter|@container|color-mix\(|\benv\(/, 'CSS newer than Chromium 53']
];

for (const file of walk(path.join(app, 'js'), '.js')) {
  const rel = path.relative(app, file), src = fs.readFileSync(file, 'utf8');
  if (acorn) {
    try { acorn.parse(src, { ecmaVersion: 5, sourceType: 'script' }); }
    catch (e) { problems.push(rel + ': not ES5 — ' + e.message); }
  } else if (/=>|`|\b(let|const|class)\s|\.\.\.[\w[]|\basync\s+function|\bawait\s/.test(src)) problems.push(rel + ': ES2015+ syntax detected');
  /* Third-party bundles (js/vendor, if any) are checked for ES5 syntax only: their newer APIs are
     feature-detected by the library itself (e.g. AbortController, ManagedMediaSource). */
  if (rel.split(path.sep)[1] === 'vendor') continue;
  const code = src.replace(/\/\*[\s\S]*?\*\//g, (c) => c.replace(/[^\n]/g, ' ')).replace(/(^|[^:'"\\])\/\/.*$/gm, '$1');
  code.split('\n').forEach((line, i) => {
    for (const [re, why] of JS_DENY) if (re.test(line)) problems.push(rel + ':' + (i + 1) + ': ' + why);
  });
  if (/\son[a-z]+\s*=\s*["']/.test(src.replace(/\/\*[\s\S]*?\*\//g, ''))) problems.push(rel + ': inline event handler attribute (blocked by CSP)');
}
for (const file of walk(path.join(app, 'css'), '.css')) {
  const rel = path.relative(app, file), src = fs.readFileSync(file, 'utf8').replace(/\/\*[\s\S]*?\*\//g, '');
  src.split('\n').forEach((line, i) => {
    const clean = line.replace(/url\([^)]*\)/g, 'url()');
    for (const [re, why] of CSS_DENY) if (re.test(clean)) problems.push(rel + ':' + (i + 1) + ': ' + why);
  });
}
/* Single version: boot.js (Boot.VERSION / Boot.APP_ID) must match the Android build. */
const gradle = fs.readFileSync(path.join(__dirname, '../app/build.gradle.kts'), 'utf8');
const gv = /versionName\s*=\s*"([^"]+)"/.exec(gradle), gid = /applicationId\s*=\s*"([^"]+)"/.exec(gradle);
const boot = fs.readFileSync(path.join(app, 'js/boot.js'), 'utf8');
const bv = /VERSION:\s*'([^']+)'/.exec(boot), bid = /APP_ID:\s*'([^']+)'/.exec(boot);
if (!bv || !gv || bv[1] !== gv[1]) problems.push('boot.js VERSION (' + (bv && bv[1]) + ') differs from versionName in build.gradle.kts (' + (gv && gv[1]) + ')');
if (!bid || !gid || bid[1] !== gid[1]) problems.push('boot.js APP_ID differs from applicationId in build.gradle.kts');
const html = fs.readFileSync(path.join(app, 'index.html'), 'utf8');
for (const m of html.matchAll(/(?:src|href)="([^"]+\.(?:js|css|svg))"/g)) if (!fs.existsSync(path.join(app, m[1]))) problems.push('index.html: missing ' + m[1]);

if (problems.length) { console.error(problems.join('\n')); console.error('FAIL ' + problems.length + ' compatibility problems'); process.exitCode = 1; }
else console.log('PASS WebView compatibility, Chromium 53 and later (' + (acorn ? 'strict ES5 parse with acorn' : 'pattern checks only; npm i --no-save acorn for a strict parse') + ')');
