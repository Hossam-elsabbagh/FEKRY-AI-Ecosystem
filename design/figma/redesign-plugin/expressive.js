// Native Figma Desktop plugin. Preserves existing screen and reaction identities.
(async()=>{
 const page=await figma.getNodeByIdAsync('0:1'),home=await figma.getNodeByIdAsync('4:45');
 if(!page||page.type!=='PAGE'||!home||home.type!=='FRAME'||home.name!=='home / Dark')throw Error('Expected FEKRY file not found');
 await figma.setCurrentPageAsync(page);
 if(home.findOne(n=>n.name==='Expressive / action dock'))throw Error('Expressive layout already applied. Use targeted fixes instead of rebuilding.');
 figma.showUI('<body style="background:#080d22;color:#dbfaff;padding:24px;font:15px system-ui"><h2>Composing expressive FEKRY</h2><p id="p">Loading existing fonts and design tokens…</p><script>onmessage=e=>document.getElementById("p").textContent=e.data.pluginMessage;</script></body>',{width:480,height:180});
 const nodes=page.findAll(),fonts=new Map(),before=new Map(),starts=JSON.stringify(page.flowStartingPoints);
 for(const n of nodes){if('reactions'in n&&n.reactions.length)before.set(n.id,JSON.stringify(n.reactions));if(n.type==='TEXT'){const fs=n.characters.length?n.getRangeAllFontNames(0,n.characters.length):[n.fontName];for(const f of fs)if(f&&typeof f!=='symbol')fonts.set(f.family+'/'+f.style,f);}}
 figma.ui.postMessage('Discovering font weights…'); const available=await figma.listAvailableFontsAsync();
 const semi=available.find(f=>f.fontName.family==='Inter'&&/^Semi ?Bold$/.test(f.fontName.style));
 const medium=available.find(f=>f.fontName.family==='Inter'&&f.fontName.style==='Medium');
 if(!semi||!medium)throw Error('Required existing Inter weights not available');
 fonts.set('Inter/semibold',semi.fontName);fonts.set('Inter/medium',medium.fontName);
 for(const f of fonts.values()){figma.ui.postMessage('Loading '+f.family+' / '+f.style);await Promise.race([figma.loadFontAsync(f),new Promise((_,reject)=>setTimeout(()=>reject(Error('Font load timed out: '+f.family+' / '+f.style)),20000))]);} figma.ui.postMessage('Resolving semantic color tokens…');
 const V={};for(const theme of ['dark','light']){V[theme]={};await Promise.all(Object.entries(CONFIG.vars[theme]).map(async([r,id])=>{const v=await figma.variables.getVariableByIdAsync(id);if(!v)throw Error('Missing token '+id);V[theme][r]=v;}));}
 const report={screens:[],createdNodeIds:[],mutatedNodeIds:[],reactionNodesBefore:before.size,reactionChanges:[],flowStarts:page.flowStartingPoints.length,skipped:[],clipping:[],fonts:[...fonts.keys()]};
 const changed=new Set(),created=new Set();
 const rgb=h=>({r:parseInt(h.slice(1,3),16)/255,g:parseInt(h.slice(3,5),16)/255,b:parseInt(h.slice(5,7),16)/255});
 const solid=(h,opacity=1)=>({type:'SOLID',color:rgb(h),opacity});
 const paint=(r,t)=>figma.variables.setBoundVariableForPaint(solid(CONFIG.palette[t][r]),'color',V[t][r]);
 const gradient=(a,b,alpha=1,beta=1)=>({type:'GRADIENT_LINEAR',gradientTransform:[[1,0,0],[0,1,0]],gradientStops:[{position:0,color:{...rgb(a),a:alpha}},{position:1,color:{...rgb(b),a:beta}}]});
 function mark(n){changed.add(n.id);return n;}
 function unbind(n,keys){for(const k of keys)if(n.boundVariables&&n.boundVariables[k])n.setBoundVariable(k,null);}
 function box(parent,name,w,direction='VERTICAL',gap=12){const f=figma.createFrame();created.add(f.id);f.name='Expressive / '+name;f.layoutMode=direction;f.resize(w,48);f.primaryAxisSizingMode=direction==='HORIZONTAL'?'FIXED':'AUTO';f.counterAxisSizingMode=direction==='HORIZONTAL'?'AUTO':'FIXED';f.itemSpacing=gap;f.fills=[];f.clipsContent=false;parent.appendChild(f);return f;}
 function type(t,w,size,theme,role='text',weight='regular'){
  mark(t);t.textAutoResize='HEIGHT';t.resize(w,Math.max(20,t.height));t.fontSize=size;t.lineHeight={unit:'PERCENT',value:/[\u0600-\u06ff]/.test(t.characters)?145:135};t.letterSpacing={unit:'PERCENT',value:size>=28?-2:0};
  if(t.fontName!==figma.mixed&&t.fontName.family==='Inter'&&weight!=='regular')t.fontName=weight==='semi'?semi.fontName:medium.fontName;
  t.fills=[paint(role,theme)];return t;
 }
 function text(parent,value,w,size,theme,role='text',weight='regular'){const t=figma.createText();created.add(t.id);t.fontName={family:'Inter',style:'Regular'};t.characters=value;t.name='Expressive / '+value.slice(0,35);parent.appendChild(t);return type(t,w,size,theme,role,weight);}
 function clearSurface(n){mark(n);n.fills=[];if('strokes'in n)n.strokes=[];if('effects'in n)n.effects=[];}
 function button(n,w,primary,theme){
  mark(n);unbind(n,['cornerRadius','paddingTop','paddingBottom','paddingLeft','paddingRight','itemSpacing']);
  n.resize(w,56);n.primaryAxisSizingMode='FIXED';n.counterAxisSizingMode='FIXED';n.primaryAxisAlignItems='CENTER';n.counterAxisAlignItems='CENTER';n.paddingLeft=n.paddingRight=12;n.paddingTop=n.paddingBottom=8;n.cornerRadius=18;
  n.fills=primary?[gradient('#633CE8','#4B27B8')]:[paint('elevated',theme)];n.strokes=[];
  n.effects=primary?[{type:'DROP_SHADOW',color:{...rgb('#633CE8'),a:theme==='dark'?.28:.16},offset:{x:0,y:6},radius:18,spread:0,visible:true,blendMode:'NORMAL'}]:[];
  for(const t of n.findAllWithCriteria({types:['TEXT']})){type(t,w-24,14,theme,'text','semi');t.textAlignHorizontal='CENTER';if(primary)t.fills=[solid('#FFFFFF')];}
 }
 function panel(n,w,theme,flat=false){
  mark(n);unbind(n,['cornerRadius','paddingTop','paddingBottom','paddingLeft','paddingRight','itemSpacing']);
  n.resize(w,n.height);n.primaryAxisSizingMode='AUTO';n.counterAxisSizingMode='FIXED';n.paddingLeft=n.paddingRight=flat?0:18;n.paddingTop=n.paddingBottom=flat?4:16;n.itemSpacing=6;n.cornerRadius=16;n.effects=[];n.strokes=[];n.fills=flat?[]:[paint('surface',theme)];
  const ts=n.findAllWithCriteria({types:['TEXT']});ts.forEach((t,i)=>type(t,w-(flat?0:36),i===0?16:14,theme,i===0?'text':'muted',i===0?'semi':'regular'));
 }
 function move(parent,n,index){parent.insertChild(index,n);mark(n);}
 const screens=nodes.filter(n=>n.type==='FRAME'&&n.width===393&&n.height===852&&n.name!=='Review reminder / Overlay');
 for(let index=0;index<screens.length;index++){
  const screen=screens[index],route=screen.name.split(' / ')[0],base=route.replace(/-ar$/,''),theme=/\/ Light$/.test(screen.name)?'light':'dark',rtl=/RTL/.test(screen.name);
  const viewport=screen.children.find(n=>n.type==='FRAME'&&n.name==='Scroll viewport');
  const body=viewport&&viewport.children.find(n=>n.type==='FRAME'&&n.name==='Content');
  const header=screen.children.find(n=>n.type==='FRAME'&&n.name==='Top app bar'),nav=screen.children.find(n=>n.type==='FRAME'&&n.name==='Primary navigation');
  if(!body||!header||!nav){report.skipped.push({id:screen.id,name:screen.name,reason:'Unexpected structure'});continue;}
  const originals=[...body.children],title=originals.find(n=>n.type==='TEXT'&&n.name==='Display'),intro=originals.find(n=>n.type==='TEXT'&&n.name==='Label');
  const kicker=originals.find(n=>n.type==='TEXT'&&n.name==='Caption'&&!/simulation/.test(n.characters));
  const disclosure=originals.find(n=>n.type==='TEXT'&&/Interactive simulation/.test(n.characters));
  const avatar=originals.find(n=>n.type==='FRAME'&&n.name==='Avatar presence');
  const actions=originals.filter(n=>n.type==='INSTANCE'&&n.name.startsWith('Action / '));
  if(!title||!intro||!actions.length){report.skipped.push({id:screen.id,name:screen.name,reason:'Required title or action missing'});continue;}
  mark(screen);mark(body);mark(viewport);mark(header);mark(nav);
  screen.fills=[gradient(theme==='dark'?'#141635':'#E9E5FF',CONFIG.palette[theme].background),paint('background',theme)];
  body.fills=[];body.effects=[];body.strokes=[];body.cornerRadius=0;body.clipsContent=false;
  unbind(body,['paddingTop','paddingBottom','paddingLeft','paddingRight','itemSpacing']);body.paddingLeft=body.paddingRight=24;body.paddingTop=16;body.paddingBottom=24;body.itemSpacing=16;body.primaryAxisSizingMode='AUTO';body.resize(393,body.height);
  viewport.resize(393,552);viewport.y=88;
  if(kicker){kicker.visible=false;mark(kicker);}
  type(title,345,base==='home'?34:32,theme,'text','semi');type(intro,345,15,theme,'muted');
  if(disclosure)type(disclosure,345,12,theme,'muted');
  const cards=originals.filter(n=>n.type==='INSTANCE'&&!n.name.startsWith('Action / ')&&n.name!=='Waveform');
  for(const card of cards)panel(card,345,theme,base==='home'&&card===cards[0]);
  clearSurface(header);header.paddingLeft=header.paddingRight=16;header.itemSpacing=8;
  const headerTexts=header.children.filter(n=>n.type==='TEXT');
  const brand=headerTexts.find(n=>n.characters==='fekry');
  if(brand){type(brand,151,base==='home'?23:18,theme,'text','semi');if(base!=='home'&&kicker&&!rtl){const label=kicker.characters.replace(/ & .*/,'').toLowerCase();brand.characters=label.charAt(0).toUpperCase()+label.slice(1);}}
  const status=headerTexts.find(n=>/On-device/.test(n.characters));
  if(status){type(status,110,12,theme,'secondary','medium');const pill=box(header,'device status',110,'HORIZONTAL',0);pill.resize(110,48);pill.primaryAxisSizingMode='FIXED';pill.primaryAxisAlignItems='CENTER';pill.counterAxisAlignItems='CENTER';pill.appendChild(status);status.layoutSizingHorizontal='FIXED';if(status.reactions.length)await pill.setReactionsAsync(status.reactions);}
  if(avatar){
   clearSurface(avatar);unbind(avatar,['paddingTop','paddingBottom','paddingLeft','paddingRight','itemSpacing']);avatar.paddingTop=avatar.paddingBottom=avatar.paddingLeft=avatar.paddingRight=0;avatar.itemSpacing=0;avatar.counterAxisAlignItems='CENTER';avatar.primaryAxisAlignItems='CENTER';
   const av=avatar.children.find(n=>n.type==='INSTANCE');
   if(av){const size=base==='home'?168:base==='voice'?216:160;av.rescale(size/av.width);mark(av);avatar.resize(base==='home'?165:345,av.height);avatar.primaryAxisSizingMode='AUTO';}
  }
  if(base==='home'&&avatar){
   move(body,intro,0);const stage=box(body,'orb and headline',345,'HORIZONTAL',0);stage.counterAxisAlignItems='CENTER';stage.primaryAxisSizingMode='FIXED';stage.counterAxisSizingMode='AUTO';
   move(body,stage,1);stage.appendChild(title);type(title,180,34,theme,'text','semi');stage.appendChild(avatar);avatar.resize(165,avatar.height);
   if(rtl){stage.insertChild(0,avatar);title.textAlignHorizontal='RIGHT';}
  }else if(base==='voice'&&avatar){
   move(body,title,0);move(body,intro,1);move(body,avatar,2);title.textAlignHorizontal='CENTER';intro.textAlignHorizontal='CENTER';
   const wave=originals.find(n=>n.type==='INSTANCE'&&n.name==='Waveform');if(wave){clearSurface(wave);move(body,wave,3);}
  }else if(avatar){move(body,title,0);move(body,intro,1);move(body,avatar,2);}
  const main=actions[0];const secondary=base==='home'?actions.find(n=>/Type a request/.test(n.name)):actions.find(n=>/Action \/ (Cancel|Back home|Back to profile|Not now|Decline)$/i.test(n.name))||actions[1];
  const dock=box(screen,'action dock',393,'HORIZONTAL',12);dock.x=0;dock.y=656;dock.paddingLeft=dock.paddingRight=24;dock.paddingTop=8;dock.paddingBottom=16;dock.fills=[paint('background',theme)];dock.resize(393,80);dock.primaryAxisSizingMode='FIXED';dock.counterAxisAlignItems='CENTER';
  dock.appendChild(main);button(main,secondary?221:345,true,theme);
  if(secondary){dock.appendChild(secondary);button(secondary,112,false,theme);}
  const rest=actions.filter(n=>n!==main&&n!==secondary);
  for(let j=0;j<rest.length;j+=2){const row=box(body,'secondary actions',345,'HORIZONTAL',12);for(const n of rest.slice(j,j+2)){row.appendChild(n);button(n,rest[j+1]?166.5:345,false,theme);}if(disclosure)body.insertChild(body.children.indexOf(disclosure),row);}
  if(base==='home'){for(const card of cards.slice(1))panel(card,345,theme);}
  // A real 7-column calendar grid replaces proportional spaces. Existing calendar reaction stays on its original frame.
  const cal=originals.find(n=>n.type==='FRAME'&&n.name==='December 2026');
  if(cal){
   mark(cal);clearSurface(cal);unbind(cal,['paddingLeft','paddingRight','paddingTop','paddingBottom','itemSpacing']);cal.paddingLeft=cal.paddingRight=cal.paddingTop=cal.paddingBottom=0;cal.itemSpacing=4;
   for(const n of [...cal.children]){n.visible=false;mark(n);}
   const values=['M','T','W','T','F','S','S',null,...Array.from({length:31},(_,i)=>String(i+1))];while(values.length%7)values.push(null);
   for(let r=0;r<values.length/7;r++){const row=box(cal,'calendar week',345,'HORIZONTAL',5);for(let c=0;c<7;c++){const value=values[r*7+c];const cell=box(row,'date '+(value||'empty'),45,'VERTICAL',0);cell.resize(45,r===0?28:44);cell.primaryAxisSizingMode='FIXED';cell.primaryAxisAlignItems='CENTER';cell.counterAxisAlignItems='CENTER';cell.cornerRadius=14;if(value==='18')cell.fills=[solid('#633CE8')];if(value){const label=text(cell,value,45,r===0?12:15,theme,r===0?'muted':'text',value==='18'?'semi':'regular');label.textAlignHorizontal='CENTER';if(value==='18')label.fills=[solid('#FFFFFF')];}}}
  }
  // Tab selection follows the screen family, while each existing nav cell retains its destination.
  const active=base==='home'?'home':/^(task|reminder|date-time)/.test(base)?'tasks':/^(calendar|event|availability)/.test(base)?'calendar':/^(profile|appearance|privacy|memory|connection|disconnect|help|about|storage|model|accessibility|notification-settings|wake-settings|voice-settings|conversation-controls)/.test(base)?'profile':'assistant';
  unbind(nav,['cornerRadius','paddingLeft','paddingRight','paddingTop','paddingBottom']);nav.fills=[paint('surface',theme)];nav.strokes=[];nav.effects=[];nav.cornerRadius=24;nav.resize(369,76);nav.x=12;nav.y=752;nav.paddingLeft=nav.paddingRight=8;nav.paddingTop=nav.paddingBottom=8;
  for(const cell of nav.children){if(cell.type!=='FRAME')continue;mark(cell);const key=cell.name.replace('Nav / ','');clearSurface(cell);unbind(cell,['cornerRadius','paddingLeft','paddingRight','paddingTop','paddingBottom','itemSpacing']);cell.paddingTop=cell.paddingBottom=cell.paddingLeft=cell.paddingRight=0;cell.itemSpacing=2;cell.cornerRadius=16;cell.resize(64,60);cell.primaryAxisSizingMode='FIXED';cell.primaryAxisAlignItems='CENTER';cell.counterAxisAlignItems='CENTER';if(key===active)cell.fills=[paint('elevated',theme)];
   const icon=cell.children.find(n=>n.type==='INSTANCE');if(icon){mark(icon);icon.resize(48,36);icon.fills=[];icon.effects=[];}
   for(const t of cell.children.filter(n=>n.type==='TEXT')){type(t,64,11,theme,key===active?'text':'muted',key===active?'semi':'regular');t.textAlignHorizontal='CENTER';}
  }
  report.screens.push({id:screen.id,name:screen.name,bodyHeight:body.height,viewportHeight:viewport.height,dockId:dock.id,activeTab:active});
  if(index%20===0)figma.ui.postMessage('Redesigning screen '+(index+1)+' of '+screens.length+' · '+screen.name);
 }
 // Review overlay keeps its original geometry and reactions; strengthen its text/panel hierarchy only.
 const overlay=await figma.getNodeByIdAsync('9:7924');if(overlay&&overlay.type==='FRAME'){for(const t of overlay.findAllWithCriteria({types:['TEXT']})){if(t.fontSize<14)type(t,t.width,14,'dark','text');}}
 for(const[id,value]of before){const n=await figma.getNodeByIdAsync(id);if(!n||!('reactions'in n)||JSON.stringify(n.reactions)!==value)report.reactionChanges.push(id);}
 report.flowsUnchanged=starts===JSON.stringify(page.flowStartingPoints);report.reactionNodesAfter=page.findAll(n=>'reactions'in n&&n.reactions.length).length;
 report.createdNodeIds=[...created];report.mutatedNodeIds=[...changed];report.screenCount=report.screens.length;
 if(report.reactionChanges.length||!report.flowsUnchanged)throw Error('Interaction preservation audit failed: '+JSON.stringify(report.reactionChanges));
 const summary={screenCount:report.screenCount,createdNodes:created.size,mutatedNodes:changed.size,existingReactionNodes:report.reactionNodesBefore,changedExistingReactions:report.reactionChanges.length,flowStarts:report.flowStarts,flowsUnchanged:report.flowsUnchanged,skipped:report.skipped};
 page.selection=[home];figma.viewport.scrollAndZoomIntoView([home]);
 const samples=[['Home dark','4:45'],['Home light','5:2891'],['Voice','4:125'],['Tasks','4:465'],['Calendar','4:999'],['Review','4:349'],['Arabic Home','5:2305']];
 figma.showUI('<body style="background:#080d22;color:#dbfaff;padding:22px;font:14px system-ui"><h2>Expressive redesign applied</h2><pre>'+JSON.stringify(summary,null,2)+'</pre><p>Existing prototype controls and flow starts preserved.</p>'+samples.map(([name,id])=>'<button data-id="'+id+'" style="margin:4px;padding:10px">'+name+'</button>').join('')+'<p><a style="color:#54ddeb" download="fekry-expressive-report.json" href="data:application/json;charset=utf-8,'+encodeURIComponent(JSON.stringify(report,null,2))+'">Save validation report</a></p><script>document.querySelectorAll("button").forEach(b=>b.onclick=()=>parent.postMessage({pluginMessage:b.dataset.id},"*"));</script></body>',{width:520,height:500});
 figma.ui.onmessage=async id=>{if(!samples.some(x=>x[1]===id))return;const n=await figma.getNodeByIdAsync(id);if(n&&n.type==='FRAME'){page.selection=[n];figma.viewport.scrollAndZoomIntoView([n]);figma.closePlugin();}};
})().catch(e=>figma.showUI('<body style="padding:20px;font:14px system-ui"><h2>Redesign stopped</h2><pre>'+String(e.stack||e).replace(/</g,'&lt;')+'</pre></body>',{width:700,height:430}));


