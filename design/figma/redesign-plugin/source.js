// Desktop Plugin API. Updates existing shared assets; never rewires routes.
(async()=>{
 const page=await figma.getNodeByIdAsync(LEDGER.pageId),home=await figma.getNodeByIdAsync('4:45'),source=await figma.getNodeByIdAsync(LEDGER.generatedMissMinutes);
 if(!page||page.type!=='PAGE'||!home||home.type!=='FRAME'||!source||source.type!=='FRAME')throw Error('Expected FEKRY page, Home or generated Miss Minutes source missing.');
 let owner=home;while(owner&&owner.type!=='PAGE')owner=owner.parent;if(!owner||owner.id!==page.id)throw Error('Wrong file/page');
 await figma.setCurrentPageAsync(page);
 figma.showUI('<body style="font:14px system-ui;padding:20px;background:#f4e9d5;color:#2b2118"><h2>FEKRY · TVA redesign</h2><p id="status">Checking existing assets…</p><script>onmessage=e=>document.getElementById("status").textContent=e.data.pluginMessage;</script>',{width:480,height:220});
 const progress=s=>figma.ui.postMessage(s),report={avatarStates:0,avatarInstances:0,updatedVariables:[],mutatedNodeIds:[],createdNodeIds:[],removedNodeIds:[],reactionsBefore:0,reactionsAfter:0,reactionChanges:[],pages:figma.root.children.length};
 const before=new Map();for(const n of page.findAll(n=>'reactions'in n&&n.reactions.length)){before.set(n.id,JSON.stringify(n.reactions));report.reactionsBefore++;}
 const starts=JSON.stringify(page.flowStartingPoints);
 const fonts=new Map();for(const t of page.findAllWithCriteria({types:['TEXT']})){const list=t.characters.length?t.getRangeAllFontNames(0,t.characters.length):[t.fontName];for(const f of list)if(f&&typeof f!=='symbol')fonts.set(f.family+'/'+f.style,f);}
 for(const f of fonts.values())await figma.loadFontAsync(f);
 const targets=[];for(const [state,id]of Object.entries(LEDGER.avatar)){const c=await figma.getNodeByIdAsync(id);if(!c||c.type!=='COMPONENT'||!c.parent||c.parent.id!=='3:271')throw Error('Required avatar component missing: '+state);targets.push({state,c});}
 const rgb=h=>({r:parseInt(h.slice(1,3),16)/255,g:parseInt(h.slice(3,5),16)/255,b:parseInt(h.slice(5,7),16)/255});
 const paint=h=>({type:'SOLID',color:rgb(h)});
 progress('Applying TVA color foundations…');
 for(const theme of ['dark','light'])for(const [role,id]of Object.entries(LEDGER.vars[theme])){
  const semantic=await figma.variables.getVariableByIdAsync(id);if(!semantic||semantic.resolvedType!=='COLOR'||semantic.variableCollectionId!==LEDGER.collections[theme])throw Error('Required theme variable missing '+id);
  for(const [mode,value]of Object.entries(semantic.valuesByMode)){if(!value||value.type!=='VARIABLE_ALIAS')throw Error('Expected primitive alias '+id);const primitive=await figma.variables.getVariableByIdAsync(value.id);if(!primitive)throw Error('Missing primitive');for(const pmode of Object.keys(primitive.valuesByMode))primitive.setValueForMode(pmode,rgb(LEDGER.palette[theme][role]));report.updatedVariables.push(primitive.id);}
  semantic.setVariableCodeSyntax('WEB','var(--'+role+')');semantic.setVariableCodeSyntax('ANDROID','FekryColors.'+role);report.updatedVariables.push(semantic.id);
 }
 // Slightly squarer TVA control corners, without altering screen geometry.
 for(const [key,value]of Object.entries({'12':6,'16':8,'20':12,'28':20})){const v=await figma.variables.getVariableByIdAsync(LEDGER.vars.radius[key]);if(!v)throw Error('Missing radius');for(const m of Object.keys(v.valuesByMode))v.setValueForMode(m,value);report.updatedVariables.push(v.id);}
 function reshape(n,w,h){const cx=n.x+n.width/2,cy=n.y+n.height/2;n.resize(w,h);n.x=cx-w/2;n.y=cy-h/2;}
 function shapeSVG(art,name,x,y,w,h,body){const n=figma.createNodeFromSvg('<svg xmlns="http://www.w3.org/2000/svg" width="'+w+'" height="'+h+'" viewBox="0 0 '+w+' '+h+'">'+body+'</svg>');n.name=name;art.appendChild(n);n.x=x;n.y=y;return n;}
 const exported={};
 for(const {state,c}of targets){
  progress('Refining Miss Minutes · '+state);
  const marker='Miss Minutes / '+state;let art=c.children.find(n=>n.type==='FRAME'&&n.name===marker);
  if(!art){
   const old=[...c.children];art=source.clone();art.name=marker;art.fills=[];art.clipsContent=false;c.appendChild(art);art.x=art.y=0;
   const part=name=>{const n=art.children.find(n=>n.name===name);if(!n)throw Error('Missing character layer '+name);return n;};
   const eyes=part('eyes'),pupils=part('pupils'),mouth=part('mouth'),lashes=part('lashes');
   const hands=art.children.find(n=>n.name==='clock-hands');if(hands)hands.visible=false;
   if(['idle','listening','planning','confirmation','executing','offline','microphone-disabled'].includes(state))reshape(mouth,state==='executing'?25:38,state==='offline'?7:12);
   if(state==='listening'){reshape(eyes,eyes.width,48);pupils.x-=3;}
   if(state==='wake-word'){reshape(eyes,eyes.width,47);reshape(mouth,22,22);}
   if(state==='processing'){pupils.x+=4;pupils.y-=3;reshape(mouth,22,7);}
   if(state==='planning'){pupils.x-=4;pupils.y-=2;}
   if(state==='clarification'){pupils.x+=3;reshape(mouth,15,16);}
   if(state==='speaking')reshape(mouth,44,25);
   if(state==='executing')pupils.y+=3;
   if(state==='partial-success'){reshape(mouth,29,9);pupils.x+=3;}
   if(state==='error'){
    mouth.visible=false;shapeSVG(art,'Concerned mouth',mouth.x,mouth.y,mouth.width,mouth.height,'<path d="M4 17 Q24 2 45 17" fill="none" stroke="#442918" stroke-width="3.5" stroke-linecap="round"/>');
   }
   if(state==='success'||state==='sleeping'){
    eyes.visible=false;pupils.visible=false;lashes.visible=false;
    const path=state==='success'?'M3 26 Q14 7 26 26 M43 26 Q54 7 66 26':'M3 24 Q14 36 26 24 M43 24 Q54 36 66 24';
    shapeSVG(art,'Closed eyes',eyes.x,eyes.y,68,44,'<path d="'+path+'" fill="none" stroke="#442918" stroke-width="4" stroke-linecap="round"/>');
    if(state==='sleeping')reshape(mouth,15,5);
   }
   if(state==='offline')art.opacity=.74;
   if(state==='microphone-disabled'){mouth.visible=false;shapeSVG(art,'Quiet mouth',mouth.x,mouth.y,mouth.width,mouth.height,'<path d="M10 7 H30" stroke="#442918" stroke-width="3" stroke-linecap="round"/>');}
   for(const n of old){report.removedNodeIds.push(n.id);n.remove();}
   report.createdNodeIds.push(art.id,...art.findAll().map(n=>n.id));
  }
  c.description='Miss Minutes from Marvel Studios Loki / TVA. '+state+' expression. Editable vector layers; simulated assistant state.';report.mutatedNodeIds.push(c.id);report.avatarStates++;
  exported[state]=await c.exportAsync({format:'SVG_STRING'});
 }
 // Recolor remaining literal legacy fills; semantic bindings already inherit the palette.
 const oldColors=OLD_COLORS;
 function hx(c){return '#'+[c.r,c.g,c.b].map(v=>Math.round(v*255).toString(16).padStart(2,'0')).join('').toUpperCase();}
 let literalChanges=0;report.lightBindingsFixed=0;
 const lightVars={};for(const [role,id]of Object.entries(LEDGER.vars.light))lightVars[role]=await figma.variables.getVariableByIdAsync(id);
 const darkRole=Object.fromEntries(Object.entries(LEDGER.vars.dark).map(([role,id])=>[id,role]));
 for(const n of page.findAll()){
  let a=n,isCharacter=false,theme='dark';while(a&&a.type!=='PAGE'){if(a.id===source.id||Object.values(LEDGER.avatar).includes(a.id)){isCharacter=true;break;}if(/\/ Light$|\/ light$/.test(a.name))theme='light';a=a.parent;}if(isCharacter)continue;
  for(const field of ['fills','strokes'])if(field in n&&Array.isArray(n[field])){
   let changed=false;const paints=n[field].map(p=>{if(p.type!=='SOLID')return p;if(p.boundVariables&&p.boundVariables.color){const role=darkRole[p.boundVariables.color.id];if(theme==='light'&&role){changed=true;report.lightBindingsFixed++;return figma.variables.setBoundVariableForPaint({...p},'color',lightVars[role]);}return p;}const key=Object.keys(oldColors[theme]).find(k=>oldColors[theme][k].toUpperCase()===hx(p.color));if(!key)return p;changed=true;return {...p,color:rgb(LEDGER.palette[theme][key])};});if(changed){n[field]=paints;literalChanges++;report.mutatedNodeIds.push(n.id);}
  }
 }
 report.literalChanges=literalChanges;
 const abandoned=await figma.getNodeByIdAsync(LEDGER.generatedOrb);if(abandoned&&abandoned.type==='FRAME'&&abandoned.parent&&abandoned.parent.id===page.id){report.removedNodeIds.push(abandoned.id);abandoned.remove();}
 source.name='Miss Minutes / editable vector source';source.x=3000;source.y=1700;report.mutatedNodeIds.push(source.id);
 const avatarSet=await figma.getNodeByIdAsync('3:271');if(avatarSet&&avatarSet.type==='COMPONENT_SET'){avatarSet.description='Miss Minutes · TVA aesthetic. Sixteen vector expression states for the FEKRY prototype.';report.mutatedNodeIds.push(avatarSet.id);}
 for(const n of page.findAllWithCriteria({types:['INSTANCE']})){const c=await n.getMainComponentAsync();if(c&&Object.values(LEDGER.avatar).includes(c.id))report.avatarInstances++;}
 for(const [id,reactions]of before){const n=await figma.getNodeByIdAsync(id);if(!n||!('reactions'in n)||JSON.stringify(n.reactions)!==reactions)report.reactionChanges.push(id);}
 report.reactionsAfter=page.findAll(n=>'reactions'in n&&n.reactions.length).length;report.flowsUnchanged=starts===JSON.stringify(page.flowStartingPoints);report.flowStarts=page.flowStartingPoints.length;
 report.screenFrames=page.findAll(n=>n.type==='FRAME'&&n.width===393&&n.height===852).length;
 if(report.reactionChanges.length||!report.flowsUnchanged)throw Error('Interaction preservation check failed');
 page.selection=[home];figma.viewport.scrollAndZoomIntoView([home]);
 const payload={report,colors:LEDGER.palette,avatars:exported};
 const summary={avatarStates:report.avatarStates,avatarInstances:report.avatarInstances,colorVariables:40,radiusVariables:4,lightBindingsFixed:report.lightBindingsFixed,screenFrames:report.screenFrames,reactionsBefore:report.reactionsBefore,reactionsAfter:report.reactionsAfter,reactionChanges:report.reactionChanges.length,flowStarts:report.flowStarts,flowsUnchanged:report.flowsUnchanged,pages:report.pages};
 const download='data:application/json;charset=utf-8,'+encodeURIComponent(JSON.stringify(payload,null,2));
 figma.showUI('<body style="font:14px system-ui;padding:20px;background:#f4e9d5;color:#2b2118"><h2>Miss Minutes · TVA applied</h2><pre>'+JSON.stringify(summary,null,2)+'</pre><a id="save" href="'+download+'" download="fekry-tva-redesign.json" style="display:inline-block;padding:12px;background:#963e12;color:#fff8ea;border-radius:6px;text-decoration:none">Save updated assets & report</a></body>',{width:490,height:500});

})().catch(e=>{figma.showUI('<body style="font:14px system-ui;padding:20px"><h2>Redesign stopped</h2><pre>'+String(e.message+'\n'+(e.stack||'')).replace(/</g,'&lt;')+'</pre>',{width:600,height:360});});
