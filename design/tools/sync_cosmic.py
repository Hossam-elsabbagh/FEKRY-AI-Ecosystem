from pathlib import Path
import json,re
root=Path(__file__).resolve().parents[1]
p=root/'figma/redesign-plugin'
ledger=json.loads((p/'cosmic-ledger.json').read_text());colors=ledger['palette']
old=json.loads((p/'ledger.json').read_text())['palette']
avatars=json.loads((root/'brand/cosmic-states.json').read_text())
src=(root/'figma/data.js').read_text(encoding='utf-8-sig')
data=json.loads(src[src.index('=')+1:].strip().rstrip(';'));data['colors']=colors;data['avatars']=avatars
def write(path,s): (root/path).write_text(s,encoding='utf-8')
write('prototype/data.json',json.dumps(data,ensure_ascii=False))
# Web preview references standalone SVG assets to avoid repeating embedded PNGs.
web=dict(data);web['avatars']={s:f'<img class="crystal-avatar" src="../avatar/{s}.svg" alt="FEKRY crystal: {s}">' for s in avatars}
write('prototype/data.js','window.FEKRY='+json.dumps(web,ensure_ascii=False)+';')
write('figma/data.js','const DATA='+json.dumps(data,ensure_ascii=False)+';')
build=root/'tools/build.py';s=build.read_text(encoding='utf-8');s=re.sub(r'^colors=.*$', 'colors='+repr(colors),s,flags=re.M)
start=s.index('def avatar(');end=s.index('for s in states:write',start)
s=s[:start]+"def avatar(state='idle',color=None):\n return json.loads((ROOT/'brand/cosmic-states.json').read_text(encoding='utf-8'))[state]\n"+s[end:]
s=s.replace('#A78BFA','#B48AFF');build.write_text(s,encoding='utf-8')
css=root/'prototype/style.css';s=css.read_text(encoding='utf-8');s=s.split('/* TVA-inspired')[0].split('/* Cosmic Crystal')[0]
for t in old:
 for k,v in old[t].items():s=re.sub(re.escape(v),colors[t][k],s,flags=re.I)
for a,b in {'#17120e':'#080D22','#4b392b':'#242A4C','#624a35':'#343D64','#806447':'#53628C','#745333':'#343D64','#b79c7c':'#B4BED8','#a65b2455':'#633ce833'}.items():s=s.replace(a,b)
s+='''
/* Cosmic Crystal — shared glass treatment */
.phone{background:radial-gradient(ellipse at 0 10%,#633ce825,transparent 60%),radial-gradient(ellipse at 100% 65%,#54ddeb0c,transparent 60%),var(--background)}
.card,.actions a,textarea,input.field{background:linear-gradient(135deg,#dbfaff12,#a36bff06),color-mix(in srgb,var(--surface) 72%,transparent);border:1px solid color-mix(in srgb,var(--accent) 22%,transparent);border-radius:22px;backdrop-filter:blur(20px);box-shadow:inset 0 1px 0 #dbfaff12,0 8px 24px #080d221a}
.actions a{border-radius:18px}.actions a:first-child,.home .actions a:first-child{background:linear-gradient(120deg,#633CE8,#4B27B8);color:#fff;border:1px solid #b48aff55;box-shadow:0 7px 24px #633ce838;border-radius:18px}
#nav{background:color-mix(in srgb,var(--surface) 75%,transparent);backdrop-filter:blur(20px);border-color:#a36bff22;border-radius:24px 24px 0 0}.gesture{background:transparent}.card-icon{border-radius:14px;background:color-mix(in srgb,var(--accent) 10%,transparent)}
.hero .crystal-avatar{height:175px;position:relative;animation:breathe 4s ease-in-out infinite;filter:drop-shadow(0 6px 15px #633ce83b)}.home .hero .crystal-avatar{height:170px}
'''
css.write_text(s,encoding='utf-8')
print('Updated palette, 16 orb assets, local prototype and rebuild source.')
