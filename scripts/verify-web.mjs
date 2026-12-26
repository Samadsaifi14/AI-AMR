import fs from 'node:fs';
import path from 'node:path';
import assert from 'node:assert/strict';
import {fileURLToPath} from 'node:url';
import {execFileSync} from 'node:child_process';
import {unzipSync, strFromU8} from 'fflate';

const root = fileURLToPath(new URL('../',import.meta.url));
const dist = path.join(root,'dist');
const html = fs.readFileSync(path.join(dist,'index.html'),'utf8');
const ids = [...html.matchAll(/\bid="([^"]+)"/g)].map(m=>m[1]);
assert.equal(ids.length,new Set(ids).size,'Duplicate element IDs');
for (const match of html.matchAll(/\b(?:src|href)="([^"]+)"/g)) {
  const ref=match[1];
  if (!ref.startsWith('#') && !/^[a-z]+:/i.test(ref)) {
    assert(fs.existsSync(path.join(dist,ref.split('#')[0])), 'Missing local asset: '+ref);
  }
}
const app=fs.readFileSync(path.join(dist,'app.js'),'utf8');
for(const m of app.matchAll(/\$\(['"]([a-z][a-z0-9-]*)['"]\)/g))assert(ids.includes(m[1]),'Missing UI control: '+m[1]);
assert(html.includes('framework-mode')&&app.includes('framework_browser.json'),'Framework preset inaccessible');
const sources=JSON.parse(fs.readFileSync(path.join(dist,'python-sources.json'),'utf8'));
const archive=unzipSync(fs.readFileSync(path.join(dist,'AMR_Discovery_Source.zip')));
for(const [name,content] of Object.entries(sources)) {
  assert.equal(content,fs.readFileSync(path.join(root,name),'utf8'),'Stale Python source: '+name);
  assert.equal(strFromU8(archive[name]),content,'Stale source download: '+name);
}
assert(archive['results/public_pilot/audit.json'],'Source download missing materialization hash');
for(const page of ['guide.html','resources.html']){const document=fs.readFileSync(path.join(dist,page),'utf8');for(const m of document.matchAll(/\b(?:src|href)="([^"]+)"/g)){const ref=m[1];if(!ref.startsWith('#')&&!/^[a-z]+:/i.test(ref))assert(fs.existsSync(path.join(dist,ref.split('#')[0])),'Missing guide asset: '+ref);}}
for (const name of ['app.js','worker.js','onboarding.js','learning-ui.js','guided-ui.js','tour.js']) {
  execFileSync(process.execPath,['--check',path.join(dist,name)]);
}
assert(!html.includes('src="fflate.js"'),'Excel library must stay lazy-loaded, not in initial page scripts');
assert(fs.readFileSync(path.join(dist,'ast-import.js'),'utf8').includes("script.src='fflate.js'"),'Excel library lazy loader missing');
assert(app.includes('assetCache'),'Bundled dataset/config memoisation missing');
assert(app.includes('loading="lazy"'),'Result curves image must lazy-load');
const vercel=JSON.parse(fs.readFileSync(path.join(root,'vercel.json'),'utf8'));
assert(JSON.stringify(vercel.headers).includes('stale-while-revalidate'),'Cache headers missing');
// Design-polish guards (clarity only): share preview meta, favicon, no sideways
// page scroll, svh rail, focus ring, slashed-zero mono, one-line buttons.
for (const page of ['index.html','guide.html','resources.html']) {
  const doc = fs.readFileSync(path.join(dist,page),'utf8');
  for (const needle of ['name="description"','property="og:title"','property="og:description"','name="twitter:card"','name="theme-color"','rel="icon" href="favicon.svg"','rel="canonical"']) {
    assert(doc.includes(needle), page+' missing '+needle);
  }
}
assert(fs.existsSync(path.join(dist,'favicon.svg')),'favicon.svg missing from build');
const css = fs.readFileSync(path.join(dist,'style.css'),'utf8');
for (const needle of ['overflow-x:clip','100svh',':focus-visible','slashed-zero','button{white-space:nowrap','::selection','hanging-punctuation']) {
  assert(css.includes(needle),'style.css missing '+needle);
}
assert(!css.includes('transition:top'),'tour highlight must move by transform, not layout properties');
assert(fs.readFileSync(path.join(dist,'tour.js'),'utf8').includes('requestAnimationFrame'),'tour highlight must be rAF-throttled');
assert(app.includes("aria-current"),'run stages must state current step in words/ARIA, not colour alone');
console.log('PASS: generated modules, asset links, unique IDs and JavaScript syntax.');
