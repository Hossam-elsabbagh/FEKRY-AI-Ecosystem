(async()=>{
 const page=await figma.getNodeByIdAsync('0:1');if(!page||page.type!=='PAGE')throw Error('Page missing');await figma.setCurrentPageAsync(page);
 const all=page.findAll(),screens=all.filter(n=>n.type==='FRAME'&&n.width===393&&n.height===852&&n.name!=='Review reminder / Overlay'),fonts=new Map(),before=new Map();
 for(const n of all){if('reactions'in n&&n.reactions.length)before.set(n.id,JSON.stringify(n.reactions));if(n.type==='TEXT'&&n.characters.length)for(const f of n.getRangeAllFontNames(0,n.characters.length))fonts.set(f.family+'/'+f.style,f);}
 figma.showUI('<body style="padding:24px;font:15px system-ui">Refining layout bounds and button labels…</body>',{width:440,height:150});
 await Promise.all([...fonts.values()].map(f=>figma.loadFontAsync(f)));
 const mutated=[],diagnostics=[];
 const rgb=h=>({r:parseInt(h.slice(1,3),16)/255,g:parseInt(h.slice(3,5),16)/255,b:parseInt(h.slice(5,7),16)/255});
 for(const s of screens){
  const light=/\/ Light$/.test(s.name),body=s.findOne(n=>n.name==='Content'&&n.type==='FRAME');
  if(s.fills.length===2){s.fills=[s.fills[1],{type:'GRADIENT_LINEAR',gradientTransform:[[1,0,0],[0,1,0]],gradientStops:[{position:0,color:{...rgb(light?'#A36BFF':'#633CE8'),a:light?.12:.13}},{position:1,color:{...rgb(light?'#54DDEB':'#080D22'),a:0}}]}];mutated.push(s.id);}
  for(const n of s.findAll(n=>n.type==='FRAME'&&['Expressive / orb and headline','Expressive / secondary actions','Expressive / calendar week'].includes(n.name))){n.primaryAxisSizingMode='FIXED';n.counterAxisSizingMode='AUTO';mutated.push(n.id);}
  for(const n of s.findAll(n=>n.type==='INSTANCE'&&n.name.startsWith('Action / '))){
   n.primaryAxisSizingMode='FIXED';n.counterAxisSizingMode='FIXED';n.resize(n.width,56);n.primaryAxisAlignItems='CENTER';n.counterAxisAlignItems='CENTER';
   const main=n.parent&&n.parent.name==='Expressive / action dock'&&n.parent.children[0]===n;
   if(main)n.fills=[{type:'SOLID',color:rgb('#633CE8')}];
   for(const t of n.findAllWithCriteria({types:['TEXT']})){
    t.layoutSizingHorizontal='FIXED';t.textAutoResize='HEIGHT';t.resize(n.width-24,20);t.textAutoResize='HEIGHT';t.textAlignHorizontal='CENTER';
    // Text may inherit auto-width from the main component; explicitly disable that override.
    t.layoutSizingHorizontal='FIXED';t.layoutAlign='INHERIT';
    mutated.push(t.id);
    if(diagnostics.length<8)diagnostics.push({screen:s.name,text:t.characters,x:t.x,y:t.y,w:t.width,h:t.height,parentW:n.width,parentH:n.height,resize:t.textAutoResize,sizing:t.layoutSizingHorizontal});
   }
   mutated.push(n.id);
  }
  if(body){const stage=body.children.find(n=>n.name==='Expressive / orb and headline');if(stage&&stage.type==='FRAME'){const title=stage.children.find(n=>n.type==='TEXT'),avatar=stage.children.find(n=>n.type==='FRAME'&&n.name==='Avatar presence');if(title){title.layoutSizingHorizontal='FIXED';title.resize(180,title.height);title.textAutoResize='HEIGHT';mutated.push(title.id);}if(avatar){avatar.primaryAxisSizingMode='AUTO';avatar.counterAxisSizingMode='FIXED';avatar.resize(165,avatar.height);mutated.push(avatar.id);}stage.primaryAxisSizingMode='FIXED';stage.counterAxisSizingMode='AUTO';}}
 }
 const reactionChanges=[];for(const[id,value]of before){const n=await figma.getNodeByIdAsync(id);if(!n||JSON.stringify(n.reactions)!==value)reactionChanges.push(id);}
 const home=await figma.getNodeByIdAsync('4:45');if(home){page.selection=[home];figma.viewport.scrollAndZoomIntoView([home]);}
 figma.showUI('<body style="padding:20px;font:13px system-ui"><h2>Layout correction complete</h2><pre>'+JSON.stringify({mutated:mutated.length,reactionChanges,diagnostics},null,2)+'</pre></body>',{width:650,height:680});
})().catch(e=>figma.showUI('<pre>'+String(e.stack||e).replace(/</g,'&lt;')+'</pre>',{width:650,height:400}));
