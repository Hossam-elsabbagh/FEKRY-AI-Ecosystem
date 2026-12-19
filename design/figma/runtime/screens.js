const mains={};await Promise.all([...new Set([...Object.values(L.components),...Object.values(L.avatar),...Object.values(L.icons)])].map(async id=>{const n=await figma.getNodeByIdAsync(id);if(!n||n.type!=='COMPONENT')throw Error('Missing component '+id);mains[id]=n}));
const result={},links=[],titles=[];
function instance(parent,id){const n=track(mains[id].createInstance());parent.appendChild(n);return n;}
function recolor(n,theme){if(theme==='dark')return;const darkIds=Object.fromEntries(Object.entries(F.vars.dark).map(([k,v])=>[v,k]));for(const x of [n,...n.findAll()]){for(const field of ['fills','strokes']){if(!(field in x)||!Array.isArray(x[field]))continue;x[field]=x[field].map(p=>{const id=p.boundVariables&&p.boundVariables.color&&p.boundVariables.color.id;return darkIds[id]?paint(darkIds[id],theme):p})}}}
function labelInstance(n,id,title,detail,w,theme){const pr=L.props[id];const obj={};if(pr.label)obj[pr.label]=title;if(pr.title)obj[pr.title]=title;if(pr.detail)obj[pr.detail]=detail||'';n.setProperties(obj);n.resize(w,n.height);for(const t of n.findAllWithCriteria({types:['TEXT']})){t.resize(w-32,24);t.textAutoResize='HEIGHT';}recolor(n,theme);}
for(let i=0;i<SCREENS.length;i++){
 const s=SCREENS[i],theme=s.theme||'dark',rtl=!!s.rtl,w=s.width||393,idx=OFFSET+i;
 const outer=track(figma.createFrame());outer.name=s.id+' / '+(rtl?'Arabic RTL':theme==='light'?'Light':'Dark');outer.resize(w,852);outer.fills=[paint('background',theme)];outer.clipsContent=true;page.appendChild(outer);outer.x=200+(idx%8)*480;outer.y=200+Math.floor(idx/8)*980;roots.push(outer);result[s.id]=outer.id;
 outer.layoutGrids=[{pattern:'COLUMNS',alignment:'STRETCH',gutterSize:16,count:4,offset:24,visible:false,color:{r:.65,g:.55,b:.98,a:.1}}];
 const status=await txt(outer,'9:41                                         ▰ 86%','Caption','text',w-48,theme);status.x=24;status.y=10;
 const header=box(outer,'Top app bar',w,'background',theme,'HORIZONTAL');header.x=0;header.y=32;header.paddingTop=header.paddingBottom=0;header.primaryAxisSizingMode='FIXED';header.resize(w,56);header.counterAxisAlignItems='CENTER';
 const back=instance(header,L.icons.back);links.push({id:back.id,to:'home',source:s.id});if(rtl)back.rotation=180;
 await txt(header,'fekry','Title','text',w-230,theme);const local=await txt(header,'● On-device','Caption','secondary',110,theme);links.push({id:local.id,to:'model-status',source:s.id});
 const viewport=track(figma.createFrame());viewport.name='Scroll viewport';viewport.resize(w,664);viewport.x=0;viewport.y=88;viewport.fills=[];viewport.clipsContent=true;viewport.overflowDirection='VERTICAL';outer.appendChild(viewport);
 const body=box(viewport,'Content',w,'background',theme);body.paddingLeft=body.paddingRight=24;body.setBoundVariable('paddingLeft',V.space[24]);body.setBoundVariable('paddingRight',V.space[24]);body.itemSpacing=16;body.setBoundVariable('itemSpacing',V.space[16]);
 await txt(body,s.page===8?'YOUR EVERYDAY COMPANION':D.pages[s.page].toUpperCase(),'Caption','accent',w-48,theme);
 const hero=['home','voice','welcome','splash','meet','onboarding-done'].includes(s.id)||s.state==='success';if(hero){const holder=box(body,'Avatar presence',w-48,'background',theme);holder.paddingTop=holder.paddingBottom=0;holder.counterAxisAlignItems='CENTER';const a=instance(holder,L.avatar[s.state]);a.rescale(.76);}
 const title=await txt(body,s.rtl&&s.ar?s.ar:s.title,'Display','text',w-48,theme);titles.push(title.id);await txt(body,s.body,'Label','muted',w-48,theme);
 if(s.state==='listening'){const wave=instance(body,L.components.Waveform);wave.resize(w-48,wave.height);recolor(wave,theme);}
 async function action(a,primary){const id=L.components[primary?'Button/Primary':'Button/Secondary'];const b=instance(body,id);labelInstance(b,id,a.label,'',w-48,theme);b.name='Action / '+a.label;links.push({id:b.id,to:a.to,source:s.id});return b;}
 if(s.id==='home')await action(s.actions[0],true);
 if(s.kind==='calendar'){const cal=box(body,'December 2026',w-48,'surface',theme);cal.paddingLeft=cal.paddingRight=0;const line=await txt(cal,'M    T    W    T    F    S    S\n       1    2    3    4    5    6\n7    8    9   10   11   12   13\n14  15  16  17  18  19   20\n21  22  23  24  25  26   27\n28  29  30  31','Body','muted',w-64,theme);links.push({id:cal.id,to:'calendar-day',source:s.id});}
 for(const card of s.cards){const family=card.icon==='study'?'Study session':card.icon==='tasks'?'Task card':card.icon==='calendar'?'Calendar event':card.icon==='draft'?'Email draft':'Action review card';const id=L.components[family];const c=instance(body,id);labelInstance(c,id,card.title,card.detail,w-48,theme);c.name=family+' / '+card.title;}
 if(s.kind==='form'&&!s.cards.length){const id=L.components['Text field'];const c=instance(body,id);labelInstance(c,id,'Example input',s.body,w-48,theme);}
 for(let j=0;j<s.actions.length;j++){if(s.id==='home'&&j===0)continue;await action(s.actions[j],j===0);}
 await txt(body,'Interactive simulation · No live services','Caption','muted',w-48,theme);
 if(rtl)for(const t of body.findAllWithCriteria({types:['TEXT']}))t.textAlignHorizontal='RIGHT';
 const nav=box(outer,'Primary navigation',w,'surface',theme,'HORIZONTAL');nav.x=0;nav.y=752;nav.paddingTop=nav.paddingBottom=8;nav.paddingLeft=nav.paddingRight=12;nav.itemSpacing=0;nav.primaryAxisSizingMode='FIXED';nav.resize(w,76);nav.primaryAxisAlignItems='SPACE_BETWEEN';
 let items=[['home','Home'],['tasks','Tasks'],['assistant','FEKRY'],['calendar','Calendar'],['profile','You']];if(rtl)items=[['profile','حسابك'],['calendar','التقويم'],['assistant','فكري'],['tasks','المهام'],['home','الرئيسية']];
 for(const [key,label]of items){const cell=box(nav,'Nav / '+key,64,'surface',theme);cell.paddingTop=cell.paddingBottom=cell.paddingLeft=cell.paddingRight=0;cell.itemSpacing=0;cell.counterAxisAlignItems='CENTER';const icon=instance(cell,L.icons[key]);recolor(icon,theme);if(key==='assistant'){icon.fills=[paint('elevated',theme)];icon.cornerRadius=16;}const t=await txt(cell,label,'Caption',key===s.id?'accent':'muted',64,theme);t.fontSize=10;t.textAlignHorizontal='CENTER';links.push({id:cell.id,to:key==='assistant'?'voice':key,source:s.id});}
 const g=track(figma.createRectangle());g.name='System gesture';g.resize(100,4);g.cornerRadius=2;g.fills=[paint('muted',theme)];outer.appendChild(g);g.x=(w-100)/2;g.y=836;
}
return {screens:result,links,createdNodeIds:allIds(roots),frameCount:roots.length,titleIds:titles};
