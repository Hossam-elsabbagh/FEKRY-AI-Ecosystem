(async()=>{
 const page=await figma.getNodeByIdAsync('0:1');if(!page||page.type!=='PAGE')throw Error('Page missing');await figma.setCurrentPageAsync(page);
 const rgb=h=>({r:parseInt(h.slice(1,3),16)/255,g:parseInt(h.slice(3,5),16)/255,b:parseInt(h.slice(5,7),16)/255});
 const screens=page.findAll(n=>n.type==='FRAME'&&n.width===393&&n.height===852&&n.name!=='Review reminder / Overlay');
 for(const n of screens){const light=/\/ Light$/.test(n.name);n.fills=[{type:'GRADIENT_LINEAR',gradientTransform:[[0,1,0],[-1,0,1]],gradientStops:[{position:0,color:{...rgb(light?'#E9E5FF':'#1B1641'),a:1}},{position:1,color:{...rgb(light?'#F0F3FF':'#080D22'),a:1}}]}];}
 figma.showUI('<body style="padding:24px;font:14px system-ui"><h2>Surface correction complete</h2><p>'+screens.length+' opaque backgrounds restored. No text or reactions changed.</p></body>',{width:480,height:180});
})().catch(e=>figma.showUI('<pre>'+String(e.stack||e)+'</pre>',{width:650,height:400}));
