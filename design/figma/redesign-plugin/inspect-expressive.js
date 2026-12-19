(async()=>{
 const page=await figma.getNodeByIdAsync('0:1');if(!page||page.type!=='PAGE')throw Error('Expected FEKRY page missing');await figma.setCurrentPageAsync(page);
 const screens=page.findAll(n=>n.type==='FRAME'&&n.width===393&&n.height===852);
 function tree(n,d=0){return {id:n.id,name:n.name,type:n.type,x:n.x,y:n.y,w:n.width,h:n.height,layout:n.layoutMode,visible:n.visible,text:n.type==='TEXT'?n.characters:undefined,children:d<3&&'children'in n?n.children.map(c=>tree(c,d+1)):undefined};}
 const pick=['home / Dark','voice / Dark','tasks / Dark','calendar / Dark','review-pm / Dark','home / Light','home / RTL'];
 const report=screens.filter(n=>pick.includes(n.name)).map(n=>({id:n.id,name:n.name,body:n.findAll(x=>x.type==='FRAME'&&x.name==='Content').map(b=>({id:b.id,w:b.width,h:b.height,children:b.children.map(c=>({id:c.id,name:c.name,type:c.type,w:c.width,h:c.height,text:c.type==='TEXT'?c.characters:undefined}))}))}));
 const html='<body style="font:12px system-ui;padding:16px"><h2>FEKRY design inspection</h2><textarea style="width:100%;height:580px">'+JSON.stringify(report,null,2).replace(/</g,'&lt;')+'</textarea></body>';
 figma.showUI(html,{width:700,height:680});
})().catch(e=>figma.showUI('<pre>'+String(e.stack||e)+'</pre>',{width:700,height:400}));

