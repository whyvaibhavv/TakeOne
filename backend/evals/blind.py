"""A page that shows two models' hooks side by side without saying which is which."""

import json
import random

PAGE = """<!DOCTYPE html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width">
<title>Which hooks sound like a person?</title><style>
body{font:18px/1.5 'Noto Sans Devanagari',system-ui,sans-serif;max-width:960px;margin:auto;padding:24px;color:#14183a}
.note{color:#5a6080}.pair{display:grid;grid-template-columns:1fr 1fr;gap:16px}
button{font:inherit;text-align:left;padding:16px;border:2px solid #c9cde4;border-radius:12px;background:#fff;color:inherit;cursor:pointer}
button[aria-pressed=true]{border-color:#2443d8;background:#eef1ff}.tie{margin-top:12px;padding:8px 16px}
section{margin:40px 0}p{margin:0 0 8px}#result{font-weight:700}@media(max-width:600px){.pair{grid-template-columns:1fr}}
</style><h1>Which hooks would you post?</h1>
<p>Pick the set that sounds more like the person in the note. The names appear once every note has an answer.</p>
<main></main><p id="result" role="status"></p><script>
const cases=DATA, picks={}, main=document.querySelector('main')
const el=(tag,text)=>Object.assign(document.createElement(tag),{textContent:text||''})
cases.forEach((c,i)=>{const s=el('section');s.append(el('h2',`${i+1} of ${cases.length}`),Object.assign(el('p',c.note),{className:'note'}))
const pair=Object.assign(el('div'),{className:'pair'}),all=[]
const add=(name,box)=>{all.push(box);box.setAttribute('aria-pressed',false);box.onclick=()=>{picks[i]=name;all.forEach(b=>b.setAttribute('aria-pressed',b===box));show()}}
c.sets.forEach(set=>{const b=el('button');set.hooks.forEach(h=>b.append(el('p',h)));add(set.name,b);pair.append(b)})
const tie=Object.assign(el('button',"Can't choose"),{className:'tie'});add('tie',tie);s.append(pair,tie);main.append(s)})
function show(){const n=Object.keys(picks).length,t={};Object.values(picks).forEach(p=>t[p]=(t[p]||0)+1)
document.querySelector('#result').textContent=n<cases.length?`${n} of ${cases.length} done`:Object.entries(t).map(([k,v])=>`${k}: ${v}`).join(' · ')}
show()</script></html>"""


def blind_page(notes: list[dict], hooks: dict[str, dict[str, list[str]]]) -> str:
    """`hooks` is model -> note id -> three lines. Only notes both models answered are shown.
    Sides are shuffled per note with a fixed seed, so the page can be rebuilt."""
    cases = []
    for note in notes:
        sets = [{"name": model, "hooks": by_id[note["id"]]} for model, by_id in hooks.items() if note["id"] in by_id]
        if len(sets) == 2:
            random.Random(note["id"]).shuffle(sets)
            cases.append({"note": note["note"], "sets": sets})
    # "</" would end the script early if a hook ever contained it.
    return PAGE.replace("DATA", json.dumps(cases, ensure_ascii=False).replace("</", "<\\/"))
