"""Build or import a masked, offline assessment. Never calls a provider."""
import argparse
from hashlib import sha256
import json
from pathlib import Path
import random
import re
import secrets

BASE = Path(__file__).resolve().parents[1] / ".cache/evaluation/live"


def read(path):
    return json.loads(path.read_bytes())


def save(path, data):
    with path.open("x", encoding="utf-8") as f:
        json.dump(data, f, ensure_ascii=False, indent=2)


def build(folder, snapshot=BASE.parent/"approved.json"):
    manifest = read(folder/"run_manifest.json")
    template = read(folder/"worksheet.json")
    order = manifest["order"].copy()
    if not all((folder/"raw"/f"{key}.json").exists() for key in order):
        raise ValueError("Finish the run before creating the masked review.")
    random.SystemRandom().shuffle(order)
    questions = {q["id"]:q for q in read(snapshot)}
    if sha256(snapshot.read_bytes()).hexdigest() != manifest["dataset"]:
        raise ValueError("Incorrect approval snapshot")
    cases, mapping = [], {}
    for key in order:
        ident = secrets.token_hex(5)
        mapping[ident] = key
        record = read(folder/"raw"/f"{key}.json")
        q = questions[record["id"]]
        r = record["report"]
        names = {k:f"P{i}" for i,k in enumerate(r["included"],1)}
        passages = {names[h["chunk_id"]]:h["passage"] for h in r["retrieved"] if h["chunk_id"] in names}
        items = []
        for row in template:
            if row["key"] != key:
                continue
            item = row["item"]
            if item == "answer":
                text = "Overall answer relevance"
            elif item.startswith("song-"):
                text = row["text"]["title"]+" · Emotional suitability"
            else:
                c = row["text"]
                text = f"{c['song']} · {c['aspect']} · "+", ".join(names[k] for k in c["evidence"])+"\n"+c["text"]
            items.append(dict(item=item, label=text, choices=row["choices"], score="", notes=""))
        songs = [dict(title=s["title"], song_id=s["song_id"], artists=s["artists"],
                      language=s["language"], provenance=s["provenance"], warnings=s["warnings"],
                      references=[{k:v for k,v in ref.items() if k!="chunk_id"} for ref in s["factual_references"]])
                 for s in r["songs"]]
        cases.append(dict(id=ident, question=q["question"], filters={k:q[k] for k in
                          ("mode","language","intensity","song_id") if q[k]},
                          reference=q["reference"], rubric=q["rubric"], fields=q["fields"],
                          primary=q["relevant"], alternatives=q["alternatives"], exclusions=q["unsuitable"],
                          status=r["status"], summary=r["summary"], recordings=songs,
                          passages=passages, items=items))
    out = folder/"masked"
    out.mkdir(exist_ok=False)
    save(folder/"review-key.json",mapping)
    save(out/"questions.json",cases)
    # Escape the script terminator even for untrusted model text.
    data = json.dumps(cases,ensure_ascii=False).replace("<","\\u003c")
    (out/"review.html").write_text(HTML.replace("__DATA__",data),encoding="utf-8")


def restore(folder, ratings):
    lookup = read(folder/"review-key.json")
    template = read(folder/"worksheet.json")
    items = {(r["key"],r["item"]):r for r in template}
    seen = set()
    for result in read(ratings):
        key = (lookup[result["id"]],result["item"])
        row = items[key]
        if key in seen or result["score"] not in ["",*row["choices"]] or not isinstance(result["notes"],str):
            raise ValueError("Invalid or duplicate review")
        seen.add(key)
        row.update(score=result["score"], notes=result["notes"])
    save(folder/"owner-ratings.json",template)


HTML = """<!DOCTYPE html><html lang="en"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<meta http-equiv="Content-Security-Policy" content="default-src 'none'; style-src 'unsafe-inline'; script-src 'unsafe-inline'">
<title>Melora · Answer review</title>
<style>
body{margin:auto;max-width:1120px;background:#faf6f1;color:#322235;font:16px/1.5 system-ui;padding:1rem}
nav,header{display:flex;gap:.6rem;align-items:center;flex-wrap:wrap}
nav{position:sticky;top:0;background:#faf6f1;padding:.8rem 0;border-bottom:1px solid #cbbac6}
button,select,textarea{font:inherit;padding:.5rem;border:1px solid #a489a2;border-radius:8px;background:white;color:inherit}
button{cursor:pointer}#save{background:#5c3756;color:white}h1,h2{font:normal 1.7rem Georgia}
main{display:grid;grid-template-columns:1fr 1fr;gap:1rem}article{background:white;padding:1rem;border:1px solid #e0d3dd;border-radius:12px;margin:.6rem 0}
p,label{white-space:pre-wrap;overflow-wrap:anywhere}label,textarea{display:block}textarea{width:100%;box-sizing:border-box;margin-top:.6rem}
small{color:#704865}summary{cursor:pointer}select{max-width:100%}
@media(max-width:740px){main{display:block}}
</style>
<header><h1>Melora · Answer review</h1><small>Experiment identities hidden</small></header>
<nav><button id="prev">Previous</button><select id="jump" aria-label="Case"></select><button id="next">Next</button>
<button id="save">Download ratings</button><button id="load">Load ratings</button><input type="file" accept=".json" hidden id="file"><span id="progress"></span></nav>
<details open><summary>Scoring guide</summary>
<p>Review each claim against its cited passages. Choose supported for a grounded reading, unsupported for an addition without evidence, contradicted for a conflict, or unverifiable when the material cannot resolve the claim. Use notes to explain uncertainty.</p>
<p>For suitability, consider language, intensity, intent and context. An unlisted recording can qualify. Explain ambiguous cases. For answer relevance, 0 means failed, 1 partial and 2 fully meets the rubric. Blank means unreviewed. A response without released claims has no rating fields.</p>
<p>Download ratings before closing. Load that JSON file to resume review. Edits stay in this page until downloaded. No responses are sent anywhere.</p></details>
<section id="request"></section><main><section id="answers"></section><section id="evidence"></section></main>
<script>
const cases=__DATA__, by=id=>document.getElementById(id);
let pos=0;
function add(parent,tag,text){const el=document.createElement(tag);el.textContent=text;parent.append(el);return el}
function entries(){return cases.flatMap(c=>c.items.map(x=>({id:c.id,item:x.item,score:x.score,notes:x.notes})))}
function progress(){let a=entries();by('progress').textContent=a.filter(x=>x.score).length+' / '+a.length+' rated'}
cases.forEach((c,i)=>add(by('jump'),'option','Case '+(i+1)+' of '+cases.length));
function show(n){
pos=Math.max(0,Math.min(n,cases.length-1));by('jump').selectedIndex=pos;
const c=cases[pos],q=by('request'),a=by('answers'),e=by('evidence');
[q,a,e].forEach(el=>el.replaceChildren());
add(q,'h2',c.question);add(q,'small',Object.values(c.filters).join(' · ')+' · '+c.status);
add(q,'p',c.reference+' '+c.rubric);if(c.fields.length)add(q,'p','Evidence fields · '+c.fields.join(', '));
add(q,'small','Primary '+(c.primary.join(', ')||'—')+' · Alternatives '+(c.alternatives.join(', ')||'—')+' · Exclusions '+(c.exclusions.join(', ')||'—'));
add(a,'h2','Response and ratings');add(e,'h2','Supplied evidence');
if(!c.recordings.length)add(a,'p',c.summary);
for(let song of c.recordings){
 add(a,'p',[song.song_id,song.title,song.artists.join(', '),song.language,song.provenance,...song.warnings].join(' · '));
 for(let ref of song.references)add(a,'small',ref.field+' · '+ref.url+' ')}
for(let [id,p] of Object.entries(c.passages)){let b=add(e,'article','');add(b,'strong',id);add(b,'p',p)}
for(let x of [...c.items].sort((a,b)=>Number(a.item==='answer')-Number(b.item==='answer'))){
let b=add(a,'article',''),l=add(b,'label',x.label);let s=add(l,'select','');add(s,'option','Unreviewed').value='';
for(let v of x.choices)add(s,'option',v);s.value=x.score;s.onchange=()=>{x.score=s.value;progress()};
let t=add(b,'textarea','');t.placeholder='Reviewer notes';t.setAttribute('aria-label','Reviewer notes');t.value=x.notes;t.oninput=()=>x.notes=t.value}
progress();scrollTo(0,0)}
by('prev').onclick=()=>show(pos-1);by('next').onclick=()=>show(pos+1);by('jump').onchange=()=>show(by('jump').selectedIndex);
by('load').onclick=()=>by('file').click();
by('file').onchange=async()=>{
try{
 const raw=JSON.parse(await by('file').files[0].text());
 const ratings=new Map(raw.map(r=>[r.id+'/'+r.item,r]));
 if(entries().length!==ratings.size||raw.length!==ratings.size)throw Error();
 for(let c of cases)for(let x of c.items){
 const r=ratings.get(c.id+'/'+x.item);
 if(!r||!['',...x.choices].includes(r.score)||typeof r.notes!=='string')throw Error()}
 if(entries().some(x=>x.score||x.notes)&&!confirm('Replace the ratings currently open?'))return;
 for(let c of cases)for(let x of c.items){
 const r=ratings.get(c.id+'/'+x.item);x.score=r.score;x.notes=r.notes}
 show(Math.max(0,cases.findIndex(c=>c.items.some(x=>!x.score))))
}catch{alert('Choose the ratings JSON downloaded from this review.')}
finally{by('file').value=''}};
by('save').onclick=()=>{const a=document.createElement('a');a.href=URL.createObjectURL(new Blob([JSON.stringify(entries())],{type:'application/json'}));a.download='melora-ratings.json';a.click()};show(0);
</script></html>"""


if __name__=="__main__":
    parser=argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--run", required=True)
    parser.add_argument("--ratings", type=Path)
    args=parser.parse_args()
    if not re.fullmatch("[a-zA-Z0-9_-]+",args.run):
        parser.error("Invalid run name")
    if args.ratings:
        restore(BASE/args.run,args.ratings)
    else:
        build(BASE/args.run)
