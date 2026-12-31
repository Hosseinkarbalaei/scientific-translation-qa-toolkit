// Lightweight JS execution with minimal DOM doubles. This is NOT a browser layout test.
import fs from 'node:fs';
import vm from 'node:vm';
import assert from 'node:assert/strict';
const html=fs.readFileSync(process.argv[2]||'examples/review.html','utf8');
const raw=html.match(/<script type="application\/json" id="data">([\s\S]*?)<\/script>/)?.[1];
const script=html.match(/<\/script><script>([\s\S]*?)<\/script>/)?.[1];
assert.ok(raw&&script);
class Element {
  constructor(tag='div'){this.tag=tag;this.children=[];this.value='';this.textContent='';this.listeners={};}
  append(...nodes){this.children.push(...nodes);}
  replaceChildren(...nodes){this.children=nodes;}
  addEventListener(type,fn){this.listeners[type]=fn;}
}
let ids={};for(const id of ['data','metrics','filter','search','findings','documents','disclaimer','glossary-filter','glossary-search','glossary-results'])ids[id]=new Element();
ids.data.textContent=raw;
const document={getElementById:id=>ids[id],createElement:tag=>new Element(tag)};
vm.runInNewContext(script,{document,console,JSON,Set,Number,String,Array});
const count=()=>ids.findings.children.filter(x=>x.tag==='article').length;
assert.equal(count(),7);assert.equal(ids.metrics.children.length,6);
ids.filter.value='equation_token';ids.filter.listeners.change();assert.equal(count(),1);
ids.filter.value='';ids.filter.listeners.change();ids.search.value='unmatched numeric_unit';ids.search.listeners.input();assert.equal(count(),6);
ids.search.value='nonexistent';ids.search.listeners.input();assert.equal(count(),0);
const g=JSON.parse(raw).glossary;assert.ok(g&&g.advisories.length>0);
const gc=()=>ids["glossary-results"].children.filter(x=>x.tag==="article").length;
assert.equal(gc(),g.advisories.length);ids["glossary-search"].value="__no_terms__";ids["glossary-search"].listeners.input();assert.equal(gc(),0);
console.log('Synthetic dashboard JS DOM-double smoke test passed: initial 7, category 1, search 6, empty 0');
