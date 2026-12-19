// Figma Desktop development-plugin continuation. No network or account operations.
// Uses the ordinary Desktop Plugin API; not the MCP-only Interactivity API.
(async()=>{
 const page=await figma.getNodeByIdAsync('0:1');if(!page||page.type!=='PAGE')throw Error('Open the existing FEKRY file. Target page missing.');
 const home=await figma.getNodeByIdAsync(STATE.screenMap.home);if(!home||home.type!=='FRAME')throw Error('This is not the expected FEKRY file.');
 let ancestor=home;while(ancestor&&ancestor.type!=='PAGE')ancestor=ancestor.parent;if(ancestor?.id!==page.id)throw Error('Home is not on the expected page');
 await figma.setCurrentPageAsync(page);
 figma.showUI('<html><body style="font:14px system-ui;padding:20px"><h2>Continuing FEKRY</h2><p id="status">Recovering screens…</p><script>onmessage=e=>document.getElementById("status").textContent=e.data.pluginMessage;</script></body></html>',{width:440,height:240});
 const progress=message=>figma.ui.postMessage(message);
 const screenMap={...STATE.screenMap},links=[...STATE.links],report={created:[],wired:0,missing:[],sections:[]};
 const lightVars={};for(const [k,id]of Object.entries(STATE.foundation.vars.light)){const v=await figma.variables.getVariableByIdAsync(id);if(!v)throw Error('Missing color variable');lightVars[k]=v;}
 const darkIds=Object.fromEntries(Object.entries(STATE.foundation.vars.dark).map(([k,v])=>[v,k]));
 function recolor(root){for(const n of [root,...root.findAll()])for(const field of ['fills','strokes'])if(field in n&&Array.isArray(n[field]))n[field]=n[field].map(p=>{const key=darkIds[p.boundVariables?.color?.id];return key?figma.variables.setBoundVariableForPaint({...p},'color',lightVars[key]):p})}
 function pair(a,b,map){map[a.id]=b.id;if('children'in a&&'children'in b){if(a.children.length!==b.children.length)throw Error('Clone hierarchy differs');a.children.forEach((c,i)=>pair(c,b.children[i],map));}}
 const extraResults=['reminder-success-am','tasks-am','reminder-success-arabizi','tasks-arabizi','email-review-original'];
 for(const id of [...DATA.screens.map(s=>s.id),...extraResults]){
  const key=id+'-light',src=await figma.getNodeByIdAsync(screenMap[id]);
  if(!src||src.type!=='FRAME')throw Error('Missing source '+id);
  let copy=screenMap[key]?await figma.getNodeByIdAsync(screenMap[key]):page.findOne(n=>n.type==='FRAME'&&n.name===id+' / Light');
  if(!copy){copy=src.clone();copy.name=id+' / Light';page.appendChild(copy);copy.x=src.absoluteTransform[0][2]+4200;copy.y=src.absoluteTransform[1][2];recolor(copy);report.created.push(copy.id);}
  screenMap[key]=copy.id;
  const pairs={};pair(src,copy,pairs);
  for(const l of STATE.links.filter(l=>l.source===id))if(pairs[l.id]&&!links.some(x=>x.id===pairs[l.id]))links.push({id:pairs[l.id],source:key,to:l.to+'-light'});
 }
 function corrected(l){const light=l.source.endsWith('-light'),source=light?l.source.slice(0,-6):l.source,to=light&&l.to.endsWith('-light')?l.to.slice(0,-6):l.to;let result=to;if(source==='review-am'&&to==='reminder-success')result='reminder-success-am';if(source==='arabizi-review'&&to==='reminder-success')result='reminder-success-arabizi';if(source==='email-draft'&&to==='email-review')result='email-review-original';return result+(light?'-light':'');}
 progress('Wiring '+links.length+' controls…');
 const instant={type:'DISSOLVE',easing:{type:'EASE_OUT'},duration:.25};
 for(const l of links){const n=await figma.getNodeByIdAsync(l.id),dest=screenMap[corrected(l)];if(!n||!dest){report.missing.push(l);continue;}if(dest===screenMap[l.source])continue;await n.setReactionsAsync([{trigger:{type:'ON_CLICK'},actions:[{type:'NODE',destinationId:dest,navigation:'NAVIGATE',transition:instant,resetVideoPosition:false}]}]);report.wired++;}
 page.flowStartingPoints=DATA.flows.map(([name,id])=>({name,nodeId:screenMap[id]}));
 page.flowStartingPoints=[...page.flowStartingPoints,{name:'Arabic reminder',nodeId:screenMap['home-ar']},{name:'Light theme',nodeId:screenMap['home-light']}];
 // A real temporary confirmation overlay, with explicit close and exact approval.
 let overlay=page.findOne(n=>n.type==='FRAME'&&n.name==='Review reminder / Overlay');
 const overlaySource=await figma.getNodeByIdAsync(screenMap['review-pm']);
 if(!overlay){overlay=overlaySource.clone();page.appendChild(overlay);overlay.name='Review reminder / Overlay';overlay.x=8600;overlay.y=4200;report.created.push(overlay.id);}
 // Overlay placement/background are read-only in the Desktop Plugin API.
 const overlayPairs={};pair(overlaySource,overlay,overlayPairs);
 for(const l of links.filter(l=>l.source==='review-pm')){const n=await figma.getNodeByIdAsync(overlayPairs[l.id]);if(n)await n.setReactionsAsync([{trigger:{type:'ON_CLICK'},actions:l.to==='declined'?[{type:'CLOSE'}]:[{type:'NODE',destinationId:screenMap[l.to],navigation:'NAVIGATE',transition:instant,resetVideoPosition:false}]}]);}
 const clarifyPm=links.find(l=>l.source==='clarify'&&l.to==='review-pm');if(clarifyPm){const n=await figma.getNodeByIdAsync(clarifyPm.id);if(n)await n.setReactionsAsync([{trigger:{type:'ON_CLICK'},actions:[{type:'NODE',destinationId:overlay.id,navigation:'OVERLAY',transition:{type:'MOVE_IN',direction:'BOTTOM',matchLayers:false,easing:{type:'EASE_OUT'},duration:.36},resetVideoPosition:false}]}]);}
 progress('Organizing all screens on the same page…');
 // Numbered module sections; preserve top-level screen identity and connections.
 const groups={};for(const s of DATA.screens){groups[s.page]??=[];groups[s.page].push(s.id);}
 let y=4400;for(const [module,ids]of Object.entries(groups)){for(const theme of ['dark','light']){const label=String(module).padStart(2,'0')+' — '+DATA.pages[module]+' / '+theme;let section=page.children.find(n=>n.type==='SECTION'&&n.name===label);if(!section){section=figma.createSection();section.name=label;page.appendChild(section);section.x=theme==='dark'?100:4300;section.y=y;section.resizeWithoutConstraints(4000,Math.ceil(ids.length/8)*960+140);for(let i=0;i<ids.length;i++){const node=await figma.getNodeByIdAsync(screenMap[ids[i]+(theme==='light'?'-light':'')]);if(node&&node.type==='FRAME'){section.appendChild(node);node.x=80+(i%8)*480;node.y=100+Math.floor(i/8)*960;}}report.sections.push(section.id);}}y+=Math.ceil(ids.length/8)*960+300;}
 const extraKeys=Object.keys(screenMap).filter(k=>!DATA.screens.some(s=>k===s.id||k===s.id+'-light'));let extra=page.children.find(n=>n.type==='SECTION'&&n.name==='19 — Arabic & exact-result branches');if(!extra){extra=figma.createSection();extra.name='19 — Arabic & exact-result branches';page.appendChild(extra);extra.x=100;extra.y=y;extra.resizeWithoutConstraints(4000,Math.ceil(extraKeys.length/8)*960+140);for(let i=0;i<extraKeys.length;i++){const n=await figma.getNodeByIdAsync(screenMap[extraKeys[i]]);if(n&&n.type==='FRAME'){extra.appendChild(n);n.x=80+(i%8)*480;n.y=100+Math.floor(i/8)*960;}}report.sections.push(extra.id);}
 async function note(name,body,x,y){let n=page.children.find(n=>n.type==='FRAME'&&n.name===name);if(n)return;n=figma.createFrame();n.name=name;n.resize(1100,500);n.x=x;n.y=y;n.fills=[{type:'SOLID',color:{r:.063,g:.063,b:.094}}];page.appendChild(n);const t=figma.createText();await figma.loadFontAsync({family:'Inter',style:'Regular'});t.fontName={family:'Inter',style:'Regular'};t.fontSize=24;t.characters=body;t.fills=[{type:'SOLID',color:{r:.96,g:.96,b:.98}}];t.resize(1000,420);t.textAutoResize='HEIGHT';t.x=50;t.y=40;n.appendChild(t);report.created.push(n.id);}
 await note('00 — FEKRY / Overview','FEKRY · فكري\nA little clarity. A lighter day.\n\nEditable Android design and simulated prototype.\n10 core journeys + Arabic and light-theme starts.\nUse Present and select a flow.\nAll speech, OCR and service outcomes are simulations.',3200,200);
 await note('01 — References / unverified','Instagram references were inaccessible.\nDc5YDjKI9ta · DeDKTzrCIx6 · Det6RW1z-Tv · DcdECdlx9Dm\n\nProvisional Living AI direction: lilac twin-crest creature, mint state badge, rounded icons and calm productivity cards. No observed-reference timing or material claims.',4400,200);
 await note('23 — Android handoff','Kotlin / Jetpack Compose proposed by Milestone 6.\n393×852 reference; safe drawing insets; 48 dp controls.\nInter + Alexandria; start/end layout; isolate mixed text.\nApproval binds to exact payload version. Edits reset approval.\nLocal tasks remain offline. Google operations require connectivity and scopes. Unknown send status must reconcile before retry.\nSee local design/handoff for tokens, state machine and motion specs.',3200,900);
 await note('24 — QA and source limitations','Final SRS unavailable; FR-01–29 derived from Milestone 6.\nReferences unverified. Arabic translation is representative.\nDesktop continuation created '+report.created.length+' nodes and wired '+report.wired+' targets; '+report.missing.length+' unresolved targets.\nVisual review, motion completion, all branches and native Android testing remain required.\nNo production integration or runtime animation asset is claimed.',4400,900);
 for(const id of ['2:4','2:5']){const p=await figma.getNodeByIdAsync(id);if(p&&p.type==='PAGE'&&p.children.length===0)p.remove();}
 report.screens=Object.keys(screenMap).length;report.flowStarts=page.flowStartingPoints.length;report.invalidDestinations=[];
 for(const n of page.findAll(n=>'reactions'in n&&n.reactions.length>0))for(const r of n.reactions)for(const a of r.actions||[])if(a.type==='NODE'&&a.destinationId){const target=await figma.getNodeByIdAsync(a.destinationId);let owner=target;while(owner&&owner.type!=='PAGE')owner=owner.parent;if(!target||owner?.id!==page.id)report.invalidDestinations.push({source:n.id,destination:a.destinationId});}
 page.selection=[home];
 figma.viewport.scrollAndZoomIntoView([home]);figma.notify('FEKRY continuation: '+report.wired+' links wired; '+report.missing.length+' missing. Inspect before sharing.',{timeout:10000});
 figma.showUI('<html><body style="font:14px system-ui;padding:20px"><h2>FEKRY continuation results</h2><pre style="white-space:pre-wrap">'+JSON.stringify({wired:report.wired,missing:report.missing.length,screens:report.screens,flowStarts:report.flowStarts,invalidDestinations:report.invalidDestinations.length,newNodes:report.created.length},null,2)+'</pre><p>Run Present to test the journeys. Visual QA and remaining motion work are still required.</p></body></html>',{width:440,height:300});
})().catch(e=>{figma.notify('FEKRY continuation stopped: '+e.message,{error:true,timeout:10000});figma.showUI('<html><body style="font:14px system-ui;padding:20px"><h2>Continuation stopped</h2><pre>'+String(e.message+'\n'+(e.stack||'')).replace(/</g,'&lt;')+'</pre></body></html>',{width:600,height:350});});
