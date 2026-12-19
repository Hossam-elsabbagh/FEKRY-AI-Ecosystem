(async()=>{
 const page=await figma.getNodeByIdAsync('0:1');if(!page||page.type!=='PAGE')throw Error('Page missing');await figma.setCurrentPageAsync(page);
 const all=page.findAll(),fonts=new Map(),before=new Map();for(const n of all){if('reactions'in n&&n.reactions.length)before.set(n.id,JSON.stringify(n.reactions));if(n.type==='TEXT'&&n.characters.length)for(const f of n.getRangeAllFontNames(0,n.characters.length))fonts.set(f.family+'/'+f.style,f);}
 await Promise.all([...fonts.values()].map(f=>figma.loadFontAsync(f)));
 const mutated=[];
 for(const id of ['3:416','3:418','3:420','3:422']){const c=await figma.getNodeByIdAsync(id);if(!c||c.type!=='COMPONENT')throw Error('Button master missing');for(const t of c.findAllWithCriteria({types:['TEXT']})){t.textAutoResize='HEIGHT';t.layoutAlign='STRETCH';t.layoutSizingHorizontal='FILL';mutated.push(t.id);}}
 const screens=all.filter(n=>n.type==='FRAME'&&n.width===393&&n.height===852&&n.name!=='Review reminder / Overlay');
 for(const s of screens){
  for(const b of s.findAll(n=>n.type==='INSTANCE'&&n.name.startsWith('Action / '))){
   for(const t of b.findAllWithCriteria({types:['TEXT']})){t.textAutoResize='HEIGHT';t.layoutAlign='STRETCH';t.layoutSizingHorizontal='FILL';mutated.push(t.id);}
   b.primaryAxisSizingMode='AUTO';b.minHeight=56;mutated.push(b.id);
  }
  const dock=s.children.find(n=>n.name==='Expressive / action dock'&&n.type==='FRAME'),viewport=s.children.find(n=>n.name==='Scroll viewport'&&n.type==='FRAME');
  if(dock&&viewport){dock.primaryAxisSizingMode='FIXED';dock.counterAxisSizingMode='AUTO';const h=Math.max(...dock.children.map(n=>n.height))+24;dock.resize(393,h);dock.counterAxisSizingMode='AUTO';dock.y=736-h;viewport.resize(393,dock.y-104);mutated.push(dock.id,viewport.id);}
 }
 const overflows=[],reactionChanges=[];for(const s of screens)for(const b of s.findAll(n=>n.type==='INSTANCE'&&n.name.startsWith('Action / ')))for(const t of b.findAllWithCriteria({types:['TEXT']}))if(t.x<-.5||t.y<-.5||t.x+t.width>b.width+.5||t.y+t.height>b.height+.5)overflows.push({screen:s.name,text:t.characters,x:t.x,y:t.y,w:t.width,h:t.height,bw:b.width,bh:b.height});
 for(const[id,value]of before){const n=await figma.getNodeByIdAsync(id);if(!n||JSON.stringify(n.reactions)!==value)reactionChanges.push(id);}
 figma.showUI('<body style="font:14px system-ui;padding:20px"><h2>Label layout corrected</h2><pre>'+JSON.stringify({mutations:mutated.length,overflowCount:overflows.length,overflows:overflows.slice(0,8),reactionChanges},null,2)+'</pre></body>',{width:600,height:420});
})().catch(e=>figma.showUI('<pre>'+String(e.stack||e).replace(/</g,'&lt;')+'</pre>',{width:650,height:400}));
