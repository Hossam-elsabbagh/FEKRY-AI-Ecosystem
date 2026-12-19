// Desktop continuation: preserve existing node identities and prototype reactions.
(async()=>{
 const page=await figma.getNodeByIdAsync(LEDGER.pageId),source=await figma.getNodeByIdAsync('44:5657'),home=await figma.getNodeByIdAsync('4:45');
 if(!page||page.type!=='PAGE'||!source||source.type!=='FRAME'||!home||home.type!=='FRAME')throw Error('Required design targets missing');
 let owner=home;while(owner&&owner.type!=='PAGE')owner=owner.parent;if(!owner||owner.id!==page.id)throw Error('Wrong page');
 await figma.setCurrentPageAsync(page);
 const imagePaint=source.fills.find(p=>p.type==='IMAGE');if(!imagePaint)throw Error('Crystal image missing');
 const report={createdNodeIds:[],mutatedNodeIds:[],removedNodeIds:[],updatedVariableIds:[],avatars:0,screens:0,glassPanels:0,buttons:0};
 const changed=n=>report.mutatedNodeIds.push(n.id),made=n=>{report.createdNodeIds.push(n.id);return n;};
 const before=new Map(page.findAll(n=>'reactions'in n&&n.reactions.length).map(n=>[n.id,JSON.stringify(n.reactions)])),flows=JSON.stringify(page.flowStartingPoints);
 figma.showUI('<body style="background:#080d22;color:#dbfaff;font:14px system-ui;padding:24px"><h2>Cosmic Crystal</h2><p id="s">Updating shared design system…</p><script>onmessage=e=>document.getElementById("s").textContent=e.data.pluginMessage</script>',{width:460,height:180});
 const fonts=new Map();for(const t of page.findAllWithCriteria({types:['TEXT']}))for(const f of t.characters.length?t.getRangeAllFontNames(0,t.characters.length):[t.fontName])if(f&&typeof f!=='symbol')fonts.set(f.family+'/'+f.style,f);for(const f of fonts.values())await figma.loadFontAsync(f);
 const rgb=h=>({r:parseInt(h.slice(1,3),16)/255,g:parseInt(h.slice(3,5),16)/255,b:parseInt(h.slice(5,7),16)/255});
 const solid=(h,opacity=1)=>({type:'SOLID',color:rgb(h),opacity});
 const gradient=(a,b,oa=1,ob=1)=>({type:'GRADIENT_LINEAR',gradientTransform:[[.8,.6,0],[-.6,.8,.3]],gradientStops:[{position:0,color:{...rgb(a),a:oa}},{position:1,color:{...rgb(b),a:ob}}]});
 const vars={},roleIds={};for(const theme of ['dark','light']){vars[theme]={};for(const [role,id]of Object.entries(LEDGER.vars[theme])){const v=await figma.variables.getVariableByIdAsync(id);if(!v||v.resolvedType!=='COLOR')throw Error('Missing token '+id);vars[theme][role]=v;roleIds[id]=role;for(const value of Object.values(v.valuesByMode)){if(!value||value.type!=='VARIABLE_ALIAS')throw Error('Expected primitive alias');const p=await figma.variables.getVariableByIdAsync(value.id);if(!p)throw Error('Missing primitive');for(const m of Object.keys(p.valuesByMode))p.setValueForMode(m,rgb(LEDGER.palette[theme][role]));report.updatedVariableIds.push(p.id);}report.updatedVariableIds.push(id);}}
 const bound=(role,theme,opacity=1)=>figma.variables.setBoundVariableForPaint(solid(LEDGER.palette[theme][role],opacity),'color',vars[theme][role]);
 for(const [key,value]of Object.entries({'12':14,'16':18,'20':24,'28':32})){const v=await figma.variables.getVariableByIdAsync(LEDGER.vars.radius[key]);if(!v)throw Error('Missing radius');for(const m of Object.keys(v.valuesByMode))v.setValueForMode(m,value);report.updatedVariableIds.push(v.id);}
 const avatarIds=Object.values(LEDGER.avatar);
 let index=0;for(const [state,id]of Object.entries(LEDGER.avatar)){
  const c=await figma.getNodeByIdAsync(id);if(!c||c.type!=='COMPONENT'||!c.parent||c.parent.id!=='3:271')throw Error('Missing avatar '+state);
  for(const n of [...c.children]){report.removedNodeIds.push(n.id);n.remove();}
  const orb=made(figma.createEllipse());orb.name='Cosmic crystal / '+state;c.appendChild(orb);orb.resize(200,200);orb.x=10;orb.y=0;orb.fills=[{...imagePaint,scaleMode:'FILL'}];
  const quiet=['offline','microphone-disabled','sleeping'].includes(state);orb.opacity=quiet?.48:1;
  orb.effects=[{type:'DROP_SHADOW',color:{...rgb(index%2?'#54DDEB':'#633CE8'),a:quiet?.08:.22},offset:{x:0,y:5},radius:18,spread:0,visible:true,blendMode:'NORMAL'}];
  // State variation uses light and energy, never a face or cartoon appendages.
  const energy=made(figma.createEllipse());energy.name='State energy / '+state;c.appendChild(energy);energy.resize(158,5);energy.x=31;energy.y=204;energy.fills=[gradient('#A36BFF','#54DDEB',quiet?.18:.8,quiet?.18:.8)];
  if(['error','partial-success'].includes(state))energy.fills=[solid(state==='error'?'#FF98BA':'#E9C476')];
  c.description='Cosmic Crystal · '+state+'. Iridescent glass orb; state intensity is a static prototype treatment.';changed(c);report.avatars++;index++;
 }
 figma.ui.postMessage('Applying glass surfaces across all existing screens…');
 const roots=page.findAll(n=>n.type==='FRAME'&&n.height===852&&n.width>=360&&n.width<=412),rootIds=new Set(roots.map(n=>n.id));
 function context(n){let a=n,theme='dark';while(a&&a.type!=='PAGE'){if(avatarIds.includes(a.id)||a.id===source.id)return null;if(/\/ Light$|\/ light$|light\b/i.test(a.name))theme='light';a=a.parent;}return theme;}
 const panels=new Set(['Task card','Calendar event','Study session','Email draft','Action review card','Chat message','Input composer','Voice control','Permission dialog','Bottom sheet','Text field','Empty state','Error state','Confirmation dialog','Status indicator']);
 for(const n of page.findAll()){
  const theme=context(n);if(!theme)continue;
  const light=theme==='light';
  // Bring all nested icon/text bindings into the screen's theme.
  for(const field of ['fills','strokes'])if(field in n&&Array.isArray(n[field])){let edit=false;const arr=n[field].map(p=>{if(p.type!=='SOLID')return p;const id=p.boundVariables&&p.boundVariables.color&&p.boundVariables.color.id;const role=roleIds[id];if(role){edit=true;return bound(role,theme,p.opacity===undefined?1:p.opacity);}for(const role of Object.keys(OLD_COLORS[theme]))if(JSON.stringify(rgb(OLD_COLORS[theme][role]))===JSON.stringify(p.color)){edit=true;return bound(role,theme,p.opacity===undefined?1:p.opacity);}return p;});if(edit){n[field]=arr;changed(n);}}
  if(rootIds.has(n.id)){n.fills=[gradient(light?'#DBFAFF':'#633CE8',light?'#A36BFF':'#54DDEB',light?.25:.13,light?.08:.025),bound('background',theme)];n.cornerRadius=32;changed(n);report.screens++;continue;}
  if(!['FRAME','COMPONENT','INSTANCE'].includes(n.type))continue;
  if(['Content','Top app bar','Avatar presence'].includes(n.name)||n.name.startsWith('Nav / ')){n.fills=[];changed(n);continue;}
  const role=n.name.split(' / ')[0],isPrimary=['Style=Primary','Style=Pressed'].includes(n.name)||n.name.startsWith('Action / ')&&n.fills.some(p=>p.type==='SOLID'&&p.boundVariables&&roleIds[p.boundVariables.color?.id]==='accent');
  if(isPrimary){n.fills=[gradient('#633CE8','#4B27B8')];n.strokes=[gradient('#DBFAFF','#A36BFF',.45,.15)];n.strokeWeight=1;n.strokeAlign='INSIDE';n.cornerRadius=18;n.effects=[{type:'DROP_SHADOW',color:{...rgb('#633CE8'),a:.22},offset:{x:0,y:6},radius:18,spread:0,visible:true,blendMode:'NORMAL'}];for(const t of n.findAllWithCriteria({types:['TEXT']})){t.fills=[solid('#FFFFFF')];changed(t);}changed(n);report.buttons++;continue;}
  const glass=panels.has(role)||n.name==='Style=Secondary'||n.name.startsWith('Action / ')||n.name==='Primary navigation'||n.name==='Bottom navigation'||/^December/.test(n.name);
  if(glass){n.fills=[gradient(light?'#FFFFFF':'#DBFAFF',light?'#FFFFFF':'#A36BFF',light?.72:.075,light?.45:.025),bound('surface',theme,light?.55:.70)];n.strokes=[gradient(light?'#FFFFFF':'#DBFAFF','#A36BFF',light?.9:.22,light?.3:.08)];n.strokeWeight=1;n.strokeAlign='INSIDE';n.cornerRadius=n.name.includes('navigation')?24:22;n.effects=[{type:'BACKGROUND_BLUR',radius:20,visible:true,blurType:'NORMAL'},{type:'DROP_SHADOW',color:{...rgb('#080D22'),a:light?.06:.16},offset:{x:0,y:6},radius:20,spread:0,visible:true,blendMode:'NORMAL'}];changed(n);report.glassPanels++;}
 }
 // Restore white labels after the nested semantic pass.
 for(const n of page.findAll(n=>['FRAME','COMPONENT','INSTANCE'].includes(n.type)&&n.fills.some(p=>p.type==='GRADIENT_LINEAR'&&p.gradientStops[0].color.r===rgb('#633CE8').r&&p.gradientStops[0].color.a===1)))for(const t of n.findAllWithCriteria({types:['TEXT']})){t.fills=[solid('#FFFFFF')];changed(t);}
 source.name='Cosmic Crystal / source image';source.x=3000;source.y=1700;source.resize(440,440);changed(source);
 const old=await figma.getNodeByIdAsync('30:4481');if(old&&old.type==='FRAME'&&old.parent?.id===page.id){report.removedNodeIds.push(old.id);old.remove();}
 const set=await figma.getNodeByIdAsync('3:271');if(set&&set.type==='COMPONENT_SET'){set.name='03 / Cosmic Crystal Avatar';set.description='Sixteen crystal orb state variants. Shared raster artwork, editable Figma lighting and energy layers.';changed(set);}
 report.reactionsBefore=before.size;report.reactionChanges=[];for(const [id,value]of before){const n=await figma.getNodeByIdAsync(id);if(!n||!('reactions'in n)||JSON.stringify(n.reactions)!==value)report.reactionChanges.push(id);}
 report.reactionsAfter=page.findAll(n=>'reactions'in n&&n.reactions.length).length;report.flowsUnchanged=flows===JSON.stringify(page.flowStartingPoints);report.flowStarts=page.flowStartingPoints.length;report.pages=figma.root.children.length;
 if(report.reactionChanges.length||!report.flowsUnchanged)throw Error('Prototype preservation failed');
 page.selection=[home];figma.viewport.scrollAndZoomIntoView([home]);
 const summary={avatars:report.avatars,screens:report.screens,glassPanels:report.glassPanels,buttons:report.buttons,reactionsBefore:report.reactionsBefore,reactionsAfter:report.reactionsAfter,reactionChanges:report.reactionChanges.length,flowStarts:report.flowStarts,flowsUnchanged:report.flowsUnchanged,pages:report.pages};
 figma.showUI('<body style="background:#080d22;color:#dbfaff;font:14px system-ui;padding:24px"><h2>Cosmic Crystal applied</h2><pre>'+JSON.stringify(summary,null,2)+'</pre><p>All screens remain on the existing page.</p></body>',{width:460,height:430});
})().catch(e=>figma.showUI('<pre>'+String(e.stack||e).replace(/</g,'&lt;')+'</pre>',{width:600,height:400}));
