"""Build an offline voice-review page and validate reviewer-provided references."""

import argparse
import hashlib
import json
import re
from datetime import datetime

from scripts.common import ROOT

PILOT = ROOT / "datasets/voice_pilot"


def import_references(path, rows):
    payload = json.loads(path.read_text(encoding="utf-8-sig"))
    if payload["version"] != 1:
        raise ValueError("Unsupported review export version")
    available = {row["recording_id"]: row for row in rows}
    verified = {}
    for entry in payload["reviews"]:
        key = entry["id"]
        row = available.get(key)
        if not row or not row["processed_path"] or row["processed_hash"] != entry["hash"]:
            raise ValueError(f"Recording missing or changed: {key}")
        reference = entry["text"].strip()
        if entry["verified"] is not True or not reference or key in verified:
            raise ValueError(f"Invalid or duplicate verified reference: {key}")
        verified[key] = reference
    return verified


def wav_records(root, speaker):
    tags = {"ASR": "ASR", "Wake_Word_Positive": "WAKE_POS", "Wake_Word_Negative": "WAKE_NEG"}

    def recording_order(path):
        match = re.search(r"(\d{4}-\d{2}-\d{2}) at (\d{1,2}\.\d{2}\.\d{2} [AP]M)", path.stem)
        timestamp = (
            datetime.strptime(" ".join(match.groups()), "%Y-%m-%d %I.%M.%S %p")
            if match
            else datetime.max
        )
        return timestamp, path.as_posix()

    for kind, tag in tags.items():
        paths = sorted((root / speaker / kind).rglob("*.wav"), key=recording_order)
        for index, path in enumerate(paths, 1):
            with path.open("rb") as stream:
                digest = hashlib.file_digest(stream, "sha256").hexdigest()
            yield {
                "id": f"SPK{speaker.split('_')[1]}_{tag}_{index:03d}",
                "kind": kind,
                "audio": path.relative_to(root).as_posix(),
                "hash": digest,
                "prediction": None,
                "reference": None,
                "verified": False,
            }


def build(root=PILOT, speaker="Speaker_001"):
    scoped = root / "metadata" / f"{speaker.lower()}_metadata.jsonl"
    metadata = scoped if scoped.is_file() else root / "metadata/metadata.jsonl"
    records = []
    for line in metadata.read_text(encoding="utf-8").splitlines() if metadata.is_file() else ():
        row = json.loads(line)
        if row["speaker_id"] != speaker:
            continue
        records.append(
            {
                "id": row["recording_id"],
                "kind": row["recording_type"],
                "audio": row["processed_path"],
                "hash": row["processed_hash"],
                "prediction": row["predicted_transcript"],
                "reference": row["actual_transcript"],
                "verified": row["transcript_review_status"] == "VERIFIED",
            }
        )
    records = records or list(wav_records(root, speaker))
    if not records:
        raise ValueError(f"No recordings found for {speaker}")
    payload = json.dumps(records, ensure_ascii=False).replace("<", "\\u003c")
    page = root / "reports" / f"{speaker.lower()}_review.html"
    page.parent.mkdir(parents=True, exist_ok=True)
    template = (
        HTML.replace("Speaker 001", speaker.replace("_", " "))
        .replace("speaker-001", speaker.lower().replace("_", "-"))
        .replace("speaker_001", speaker.lower())
    )
    page.write_text(template.replace("RECORDS_JSON", payload), encoding="utf-8")
    return page


HTML = """<!doctype html>
<html lang="ar" dir="rtl"><meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>مراجعة تسجيلات Speaker 001</title>
<style>
body{font:16px system-ui;background:#f4f6f9;color:#17243a;margin:2rem auto;padding:0 1rem;max-width:1250px}
header,article{background:white;border:1px solid #dce3eb;border-radius:14px;padding:1rem;margin-bottom:1rem}
.tools{display:flex;gap:.75rem;flex-wrap:wrap;align-items:center}
button,select,input[type=search]{font:inherit;padding:.5rem;border:1px solid #8194a9;border-radius:7px}
button{background:#164f96;color:white;cursor:pointer}button:disabled{opacity:.55;cursor:default}
.grid{display:grid;grid-template-columns:minmax(230px,1fr) repeat(2,minmax(0,1fr));gap:1rem}
audio,textarea{width:100%}textarea{font:inherit;min-height:5rem;box-sizing:border-box;padding:.5rem}
p[dir=auto]{white-space:pre-wrap;overflow-wrap:anywhere}h1,h2,p{margin-top:.35rem}label{display:block}
:focus-visible{outline:3px solid #245fb7;outline-offset:2px}
@media(max-width:760px){.grid{grid-template-columns:1fr}}
</style>
<main><header><h1>مراجعة تسجيلات Speaker 001</h1>
<p>اسمع التسجيل، اكتب الكلام اللي اتقال، وعلّم «راجعت النص» بعد ما تتأكد منه. نزّل ملف المراجع بعد المراجعة.</p>
<div class="tools"><label for="kind">نوع التسجيل</label><select id="kind">
<option value="">الكل</option><option value="ASR">ASR</option>
<option value="Wake_Word_Positive">Wake Word Positive</option><option value="Wake_Word_Negative">Wake Word Negative</option>
</select><label for="query">بحث</label><input id="query" type="search">
<button id="download">نزّل المراجع المراجَعة</button></div><p id="progress" role="status"></p>
</header><div id="records"></div></main>
<script id="data" type="application/json">RECORDS_JSON</script>
<script>
const rows=JSON.parse(document.querySelector('#data').textContent);
const storageKey='fekry-speaker-001-review-v1';
let persistent=true, cached={};
try { cached=JSON.parse(localStorage.getItem(storageKey)||'{}'); } catch { persistent=false; }
const state=Object.fromEntries(rows.map(r=>[r.id,
  cached[r.id]?.hash===r.hash?cached[r.id]:{id:r.id, hash:r.hash, text:r.reference||'', verified:r.verified}]));
const q=document.querySelector('#query'), kind=document.querySelector('#kind'), list=document.querySelector('#records');
const download=document.querySelector('#download'), progress=document.querySelector('#progress');
const refs=()=>Object.values(state).filter(r=>r.verified&&r.text.trim()&&r.hash);
function updateProgress(){
  download.disabled=!refs().length;
  progress.textContent=rows.length+' تسجيل · '+refs().length+'/'+Object.keys(state).length+
  ' مرجع مراجَع · '+(persistent?'التعديلات بتتحفظ في المتصفح':'الحفظ في المتصفح غير متاح، نزّل المراجع قبل ما تقفل الصفحة');
}
function save(){try{localStorage.setItem(storageKey,JSON.stringify(state));}catch{persistent=false;}updateProgress();}
function element(tag,text){const node=document.createElement(tag);if(text!==undefined)node.textContent=text;return node;}
function render(){
  const term=q.value.trim().toLowerCase();
  const selected=rows.filter(r=>(!kind.value||r.kind===kind.value)&&
    [r.id,r.prediction,state[r.id]?.text].some(x=>x?.toLowerCase().includes(term)));
  list.replaceChildren(...selected.map(r=>{
    const article=element('article'), grid=element('div');grid.className='grid';
    const playback=element('div');playback.append(element('h2',r.id),element('p',r.kind));
    if(r.audio){const player=element('audio');player.controls=true;player.preload='none';
      player.src='../'+r.audio.split('/').map(encodeURIComponent).join('/');playback.append(player);}
    else playback.append(element('p','الصوت غير متاح'));
    grid.append(playback);
    if(state[r.id]){
      const model=element('div'), prediction=element('p',r.prediction||'مفيش تفريغ آلي للتسجيل ده');
      prediction.dir='auto';model.append(element('b','نص Whisper'),prediction);
      const review=element('div'), label=element('label','التفريغ المصحح'), area=element('textarea');
      area.id='text-'+r.id;label.htmlFor=area.id;area.dir='auto';area.value=state[r.id].text;
      const check=element('input');check.type='checkbox';check.checked=state[r.id].verified;
      check.disabled=!area.value.trim()||!r.audio;
      const checkLabel=element('label');checkLabel.append(check,' راجعت النص');
      area.oninput=()=>{state[r.id].text=area.value;state[r.id].verified=false;check.checked=false;
        check.disabled=!area.value.trim()||!r.audio;save();};
      check.onchange=()=>{state[r.id].verified=check.checked;save();};
      review.append(label,area,checkLabel);grid.append(model,review);
    }
    article.append(grid);return article;
  }));
  if(!selected.length)list.append(element('p','مفيش تسجيلات مطابقة'));
  updateProgress();
}
q.oninput=render;kind.onchange=render;
download.onclick=()=>{
  const url=URL.createObjectURL(new Blob([JSON.stringify({version:1,reviews:refs()},null,2)],{type:'application/json'}));
  const a=element('a');a.href=url;a.download='speaker_001_verified_references.json';a.click();
  setTimeout(()=>URL.revokeObjectURL(url),1000);
};
render();
</script></html>"""

if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument(
        "--speaker", choices=("Speaker_001", "Speaker_002", "Speaker_003"), default="Speaker_001"
    )
    print(build(speaker=parser.parse_args().speaker))
