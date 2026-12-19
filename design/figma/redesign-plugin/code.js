(async()=>{
 const page=await figma.getNodeByIdAsync('0:1');if(!page||page.type!=='PAGE')throw Error('Wrong file');await figma.setCurrentPageAsync(page);
 const screens=page.findAll(n=>n.type==='FRAME'&&n.width===393&&n.height===852&&n.name!=='Review reminder / Overlay');
 const roots=screens.filter(n=>/^(home|chats|main-avatar|history|profile) \/ (Dark|Light|RTL)$/.test(n.name)).map(n=>({id:n.id,name:n.name,route:n.name.split(' / ')[0],theme:n.name.split(' / ')[1]}));
 const all=page.findAll(),ids=new Set(all.map(n=>n.id)),report={date:'2026-12-19',screenCount:screens.length,roots,invalidDestinations:[],missingNavigation:[],navTargets:0,selectedTabNoOp:15,flowStarts:page.flowStartingPoints.length,files:[],fullContentFiles:[]};
 for(const n of all)if('reactions'in n)for(const r of n.reactions)for(const a of r.actions||[])if(a.type==='NODE'&&a.destinationId&&!ids.has(a.destinationId))report.invalidDestinations.push({id:n.id,to:a.destinationId});
 for(const s of screens){const n=s.children.find(n=>n.name==='Primary navigation');if(!n||n.type!=='INSTANCE'){report.missingNavigation.push(s.id);continue;}const cells=n.children.filter(n=>n.name.startsWith('Destination / '));report.navTargets+=cells.filter(n=>n.reactions.length).length;if(cells.length!==5)report.missingNavigation.push(s.id);}
 figma.showUI(__html__,{width:560,height:520});figma.ui.postMessage({type:'ready',report});
 figma.ui.onmessage=async m=>{
  if(m.type==='select'){const n=await figma.getNodeByIdAsync(m.id);if(n){page.selection=[n];figma.viewport.scrollAndZoomIntoView([n]);figma.closePlugin();}}
  if(m.type==='export'){
   const targets=m.mode==='preview'?roots.map(r=>screens.find(s=>s.id===r.id)):screens;
   report.files=targets.map(n=>({id:n.id,name:n.name,file:n.name.replace(/[^a-zA-Z0-9_-]+/g,'-').toLowerCase()+'.png'}));
   figma.ui.postMessage({type:'start',report,mode:m.mode});
   for(let i=0;i<targets.length;i++){const n=targets[i];const bytes=await n.exportAsync({format:'PNG',constraint:{type:'SCALE',value:2}});figma.ui.postMessage({type:'file',name:report.files[i].file,bytes,progress:(i+1)+' / '+targets.length});}
   if(m.mode==='all'){for(let i=0;i<targets.length;i++){
    const original=targets[i],v=original.children.find(n=>n.type==='FRAME'&&(n.name==='Scroll viewport'||n.name==='Cosmic / home content'||n.name==='Cosmic / profile content'));if(!v)continue;const body=v.children.find(n=>n.type==='FRAME'&&n.name==='Content');if(!body)continue;const delta=Math.ceil(body.height-v.height);if(delta<16)continue;
    const clone=original.clone();page.appendChild(clone);clone.x=original.absoluteTransform[0][2]+3000;clone.y=original.absoluteTransform[1][2];const cv=clone.children.find(n=>n.name===v.name);if(!cv){clone.remove();continue;}const bottom=v.y+v.height;clone.resize(393,852+delta);cv.resize(cv.width,cv.height+delta);cv.overflowDirection='NONE';for(const c of clone.children)if(c!==cv&&c.y>=bottom)c.y+=delta;
    const name='full-content/'+report.files[i].file;try{const bytes=await clone.exportAsync({format:'PNG',constraint:{type:'SCALE',value:2}});figma.ui.postMessage({type:'file',name,bytes,progress:'full content '+(i+1)+' / '+targets.length});report.fullContentFiles.push({id:original.id,file:name,height:clone.height*2});}finally{clone.remove();}
   }}
   figma.ui.postMessage({type:'finalreport',report});
   figma.ui.postMessage({type:'done',mode:m.mode});
  }
 };
})().catch(e=>figma.showUI('<pre>'+String(e.stack||e).replace(/</g,'&lt;')+'</pre>',{width:650,height:400}));
