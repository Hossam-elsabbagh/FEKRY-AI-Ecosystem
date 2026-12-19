"""Package native Figma PNG exports without modifying the images."""
from pathlib import Path
import json, zipfile, struct, html, shutil

repo = Path(__file__).resolve().parents[2]
source = Path.home() / 'Downloads/fekry-cosmic-all.zip'
out = repo / 'design/exports/cosmic-crystal'
out.mkdir(parents=True, exist_ok=True)
with zipfile.ZipFile(source) as archive:
    if archive.testzip() is not None:
        raise RuntimeError('Corrupt export ZIP')
    for item in archive.infolist():
        target = (out / item.filename).resolve()
        if not target.is_relative_to(out.resolve()):
            raise RuntimeError('Unexpected archive path')
    archive.extractall(out)
report = json.loads((out / 'validation.json').read_text(encoding='utf-8'))
final_primary = Path.home() / 'Downloads/fekry-cosmic-primary-final.zip'
with zipfile.ZipFile(final_primary) as archive:
    if archive.testzip() is not None:
        raise RuntimeError('Corrupt primary export ZIP')
    for name in archive.namelist():
        if name.endswith('.png') and '/' not in name and '\\' not in name:
            (out / name).write_bytes(archive.read(name))
    (out / 'primary-validation.json').write_bytes(archive.read('validation.json'))
if report['invalidDestinations'] or report['missingNavigation']:
    raise RuntimeError('Navigation validation failed')
if report['screenCount'] != 270 or len(report['roots']) != 15:
    raise RuntimeError('Unexpected screen coverage')
images = list(out.rglob('*.png'))
for p in images:
    raw = p.read_bytes()
    if raw[:8] != b'\x89PNG\r\n\x1a\n':
        raise RuntimeError(f'Invalid PNG: {p}')
    width, height = struct.unpack('>II', raw[16:24])
    if p.name != 'overview.png' and (width != 786 or height < 1704):
        raise RuntimeError(f'Unexpected dimensions: {p}, {width}, {height}')

primary = {(r['route'], r['theme']): r for r in report['roots']}
order = ['home', 'chats', 'main-avatar', 'history', 'profile']
files = {f['id']: f for f in report['files']}
cards = []
ordered = [files[primary[(route, theme)]['id']] for theme in ['Dark', 'Light', 'RTL'] for route in order]
used = {f['id'] for f in ordered}
ordered += [f for f in report['files'] if f['id'] not in used]
full = {f['id']: f for f in report.get('fullContentFiles', [])}
for f in ordered:
    name, filename = html.escape(f['name']), html.escape(f['file'])
    figma = 'https://www.figma.com/design/7AEjmVOiTict31pxhtn2v6?node-id=' + f['id'].replace(':', '-')
    extra = f'<a href="{html.escape(full[f["id"]]["file"])}">Full scrolling page ↗</a>' if f['id'] in full else ''
    cards.append(f'<article data-name="{name.lower()}"><a href="{filename}"><img loading="lazy" src="{filename}" alt="{name}"></a><h2>{name}</h2><div><a href="{filename}" download>PNG ↓</a><a href="{figma}">Figma ↗</a>{extra}</div></article>')
gallery = '''<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>FEKRY — Cosmic Crystal screens</title>
<style>body{margin:0;background:#080d22;color:#dbfaff;font:16px system-ui;padding:40px 5vw}h1{font-size:clamp(32px,4vw,56px);letter-spacing:-.04em;margin:8px 0 16px}p{color:#b4bed8;max-width:760px;line-height:1.6}a{color:#54ddeb;text-underline-offset:4px}input{box-sizing:border-box;width:min(100%,520px);background:#111a35;border:1px solid #304465;border-radius:16px;padding:16px;color:#dbfaff;font:inherit;margin:16px 0 32px}input:focus-visible{outline:2px solid #54ddeb;outline-offset:3px}main{display:grid;grid-template-columns:repeat(auto-fill,minmax(220px,1fr));gap:40px 24px}article{min-width:0}article img{display:block;width:100%;height:auto;border-radius:20px}article h2{font-size:16px;margin:16px 0 10px}article div{display:flex;flex-wrap:wrap;gap:12px;font-size:13px}article[hidden]{display:none}.count{font-size:14px}footer{margin-top:50px;color:#b4bed8}</style>
<h1>FEKRY · Cosmic Crystal</h1><p>Home, Chats, Main Avatar, History and Profile. The center FEKRY orb opens Main Avatar. This package includes dark, light and representative Arabic screens, plus full scrolling images where needed.</p><p>Native Figma design exports at 2×. Select an image to open its full resolution. These are static design images.</p><input type="search" aria-label="Filter screens" placeholder="Find a screen… home, light, RTL, calendar"><p class="count"></p><main>''' + ''.join(cards) + '''</main><footer>Original crystal avatar and repository icons reused. See validation.json and HANDOFF.md for scope and source details.</footer><script>const field=document.querySelector('input'),cards=[...document.querySelectorAll('article')];function filter(){let n=0;for(const c of cards){c.hidden=!c.dataset.name.includes(field.value.toLowerCase());if(!c.hidden)n++;}document.querySelector('.count').textContent=n+' screens';}field.oninput=filter;filter();</script></html>'''
(out / 'index.html').write_text(gallery, encoding='utf-8')
shutil.copy2(repo / 'design/handoff/cosmic-five-destinations.md', out / 'HANDOFF.md')
provenance = {'source': 'Native Figma exports', 'fileKey': '7AEjmVOiTict31pxhtn2v6', 'avatar': 'design/brand/cosmic-crystal.png (existing artwork)', 'icons': 'design/icons (existing SVG assets)', 'reference': 'User-supplied Cosmic Crystal screenshots and 12-second MP4', 'newRasterArtGenerated': False, 'screens': report['files'], 'fullContent': report.get('fullContentFiles', [])}
(out / 'provenance.json').write_text(json.dumps(provenance, ensure_ascii=False, indent=2), encoding='utf-8')
bundle = repo / 'design/exports/FEKRY-Cosmic-Crystal-Full-App.zip'
with zipfile.ZipFile(bundle, 'w', compression=zipfile.ZIP_DEFLATED, compresslevel=6) as archive:
    for p in out.rglob('*'):
        if p.is_file():
            archive.write(p, p.relative_to(out))
print(json.dumps({'screens': report['screenCount'], 'primaryScreens': len(report['roots']), 'pngFiles': len(images), 'fullContentImages': len(report.get('fullContentFiles', [])), 'zipMB': round(bundle.stat().st_size / 1048576, 1), 'gallery': str(out / 'index.html'), 'archive': str(bundle)}, indent=2))
