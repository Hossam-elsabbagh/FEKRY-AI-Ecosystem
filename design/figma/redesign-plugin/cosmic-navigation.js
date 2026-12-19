// Native Figma Desktop plugin: five destinations and complete PNG handoff.
(async()=>{
 const page=await figma.getNodeByIdAsync('0:1');if(!page||page.type!=='PAGE')throw Error('Expected FEKRY page missing');await figma.setCurrentPageAsync(page);
 const home=await figma.getNodeByIdAsync('4:45');if(!home||home.name!=='home / Dark')throw Error('Expected home missing');
 figma.showUI(__html__,{width:560,height:520});
 const report={date:'2026-12-19',createdNodeIds:[],mutatedNodeIds:[],roots:[],navigation:[],reference:'User-provided Cosmic Crystal palette, screenshots and 12-second orb/composer video'};
 const rgb=h=>({r:parseInt(h.slice(1,3),16)/255,g:parseInt(h.slice(3,5),16)/255,b:parseInt(h.slice(5,7),16)/255});
 const solid=(h,a=1)=>({type:'SOLID',color:rgb(h),opacity:a});
 const gradient=(a,b,aa=1,ba=1)=>({type:'GRADIENT_LINEAR',gradientTransform:[[1,0,0],[0,1,0]],gradientStops:[{position:0,color:{...rgb(a),a:aa}},{position:1,color:{...rgb(b),a:ba}}]});
 const palette=t=>t==='Light'?{bg:'#F0F3FF',surface:'#FFFFFF',raised:'#E0E7FA',text:'#101831',muted:'#52617F',cyan:'#12677D',line:'#CCD5ED'}:{bg:'#080D22',surface:'#111A35',raised:'#223052',text:'#DBFAFF',muted:'#B4BED8',cyan:'#54DDEB',line:'#304465'};
 const made=n=>{report.createdNodeIds.push(n.id);return n;};
 const frame=(parent,name,x,y,w,h,fill)=>{const f=made(figma.createFrame());f.name=name;f.resize(w,h);f.fills=fill?[solid(fill)]:[];f.clipsContent=false;parent.appendChild(f);f.x=x;f.y=y;return f;};
 const text=(p,value,x,y,w,size,color,weight='Regular',rtl=false)=>{const n=made(figma.createText());n.name=value.slice(0,45);n.fontName={family:rtl?'Alexandria':'Inter',style:weight};n.characters=value;n.fontSize=size;n.lineHeight={unit:'PERCENT',value:rtl?145:132};n.textAutoResize='HEIGHT';n.resize(w,24);n.fills=[solid(color)];n.letterSpacing={unit:'PERCENT',value:size>=28?-2:0};p.appendChild(n);n.x=x;n.y=y;if(rtl)n.textAlignHorizontal='RIGHT';return n;};
 const icon=(p,key,x,y,size,color)=>{if(!CONFIG.icons[key])throw Error('Missing icon '+key);const n=made(figma.createNodeFromSvg(CONFIG.icons[key].replace(/#[0-9a-fA-F]{6}/g,color)));n.name='Icon / '+key;n.resize(size,size);p.appendChild(n);n.x=x;n.y=y;return n;};
 const avatarMaster=await figma.getNodeByIdAsync('3:2');if(!avatarMaster||avatarMaster.type!=='COMPONENT')throw Error('Avatar master missing');
 const orb=(p,x,y,size)=>{const n=made(avatarMaster.createInstance());n.name='Cosmic Crystal / original avatar';n.rescale(size/n.width);p.appendChild(n);n.x=x;n.y=y;return n;};
 const pending=[];
 const link=(n,id)=>{if(!id)throw Error('Missing destination for '+n.name);pending.push(n.setReactionsAsync([{trigger:{type:'ON_CLICK'},actions:[{type:'NODE',destinationId:id,navigation:'NAVIGATE',transition:{type:'DISSOLVE',easing:{type:'EASE_OUT'},duration:0.22},preserveScrollPosition:false}]}]));};
 const existing=page.findAll(n=>n.type==='FRAME'&&n.width===393&&n.height===852&&n.name!=='Review reminder / Overlay');
 for(const f of [{family:'Inter',style:'Regular'},{family:'Inter',style:'Medium'},{family:'Inter',style:'Semi Bold'},{family:'Alexandria',style:'Regular'},{family:'Alexandria',style:'SemiBold'}]){figma.ui.postMessage({type:'status',text:'Loading '+f.family+' / '+f.style});await Promise.race([figma.loadFontAsync(f),new Promise((_,reject)=>setTimeout(()=>reject(Error('Font unavailable: '+f.family+' / '+f.style)),20000))]);}
 const roots={};
 for(const s of existing){if(/^(home|history|profile) \/ (Dark|Light)$/.test(s.name)){const [route,theme]=s.name.split(' / ');roots[theme]??={};roots[theme][route]=s;}if(s.id==='5:2305'){roots.RTL??={};roots.RTL.home=s;}}
 const lookup=(route,theme)=>{const exact=existing.find(s=>s.name===route+' / '+theme);return exact?.id||CONFIG.screenMap[route];};
 let section=page.findOne(n=>n.type==='SECTION'&&n.name==='Cosmic Crystal / Five primary destinations');
 if(!section){
  section=made(figma.createSection());section.name='Cosmic Crystal / Five primary destinations';const bottom=Math.max(...page.children.filter(n=>n!==section).map(n=>n.y+n.height));page.appendChild(section);section.x=0;section.y=bottom+240;section.resizeWithoutConstraints(2250,2950);section.fills=[solid('#12172D')];
 }
 for(const theme of ['Dark','Light','RTL']){
  roots[theme]??={};
  for(const route of ['home','chats','main-avatar','history','profile']){
   if(!roots[theme][route]){const old=page.findOne(n=>n.type==='FRAME'&&n.name===route+' / '+theme);if(old)roots[theme][route]=old;else {const template=roots[theme].home||home;const n=made(template.clone());n.name=route+' / '+theme;roots[theme][route]=n;}}
  }
 }
 const rootRoutes=['home','chats','main-avatar','history','profile'];
 const words={Home:'الرئيسية',Chats:'الدردشات',History:'السجل',Profile:'حسابي',FEKRY:'فكري'};
 function control(p,label,x,y,w,h,key,destination,theme,rtl=false,primary=false){const c=palette(theme),f=frame(p,'Action / '+label,x,y,w,h,primary?'#633CE8':c.raised);f.cornerRadius=h>=52?18:14;if(key)icon(f,key,rtl?w-40:16,(h-22)/2,22,primary?'#FFFFFF':c.cyan);const t=text(f,label,key?(rtl?12:48):12,(h-20)/2,w-(key?60:24),14,primary?'#FFFFFF':c.text,'Semi Bold',false);if(rtl){t.fontName={family:'Alexandria',style:'SemiBold'};t.textAlignHorizontal='RIGHT';}if(!key)t.textAlignHorizontal='CENTER';link(f,destination);return f;}
 function row(p,title,detail,key,y,to,theme,rtl=false,height=78){const c=palette(theme),f=frame(p,'Row / '+title,24,y,345,height);const bubble=frame(f,'Icon surface',rtl?297:0,10,44,44,c.raised);bubble.cornerRadius=14;icon(bubble,key,11,11,22,c.cyan);text(f,title,rtl?0:58,8,270,16,c.text,rtl?'SemiBold':'Semi Bold',rtl);text(f,detail,rtl?0:58,34,270,13,c.muted,'Regular',rtl);const line=frame(f,'Divider',rtl?0:58,height-1,287,1,c.line);line.opacity=.55;link(f,to);return f;}
 function composer(s,theme,rtl){const c=palette(theme),f=frame(s,'Ask FEKRY / composer',24,664,345,60,c.raised);f.cornerRadius=30;f.strokes=[solid(c.line)];f.strokeWeight=1;text(f,rtl?'اسأل فكري…':'Ask anything…',rtl?58:20,20,242,14,c.muted,'Regular',rtl);const b=frame(f,'Speak to FEKRY',rtl?8:293,8,44,44,'#633CE8');b.cornerRadius=22;icon(b,'microphone',11,11,22,'#FFFFFF');link(b,lookup('voice',theme));link(f,lookup('text',theme));}
 function prep(s,theme,rtl,route){for(const n of [...s.children])if(n.name==='Scroll viewport'||n.name==='Top app bar'||n.name==='Expressive / action dock'||n.name.startsWith('Cosmic /')||n.name==='Ask FEKRY / composer')n.remove();s.fills=[gradient(theme==='Light'?'#E9E5FF':'#131130',palette(theme).bg)];s.clipsContent=true;report.mutatedNodeIds.push(s.id);const c=palette(theme);const h=frame(s,'Cosmic / top bar',24,44,345,48);text(h,route==='main-avatar'?'fekry.':rtl?({home:'فكري.',chats:'الدردشات',history:'السجل',profile:'حسابي'})[route]:({home:'fekry.',chats:'Chats',history:'History',profile:'Profile'})[route],rtl?84:0,7,250,23,c.text,rtl?'SemiBold':'Semi Bold',rtl);const b=frame(h,'Action / '+(route==='profile'?'Settings':'New conversation'),rtl?0:301,0,44,44,c.surface);b.cornerRadius=22;icon(b,route==='profile'?'settings':'add',11,11,22,'#A36BFF');link(b,lookup(route==='profile'?'appearance':'text',theme));return c;}
 for(const theme of ['Dark','Light','RTL'])for(let i=0;i<rootRoutes.length;i++){
  const route=rootRoutes[i],s=roots[theme][route],rtl=theme==='RTL',c=prep(s,theme,rtl,route);section.appendChild(s);s.x=40+i*437;s.y=80+['Dark','Light','RTL'].indexOf(theme)*950;
  if(route==='main-avatar'){
   const glow=made(figma.createEllipse());glow.name='Cosmic / lower-edge light';glow.resize(430,170);glow.fills=[gradient('#633CE8','#54DDEB',.18,.03)];glow.effects=[{type:'LAYER_BLUR',radius:60,visible:true}];s.appendChild(glow);glow.x=-18;glow.y=574;s.insertChild(0,glow);
   const stage=frame(s,'Cosmic / avatar stage',0,118,393,500);orb(stage,78.5,20,236);const hello=text(stage,rtl?'ذكاؤك الشخصي':'Your personal intelligence',24,282,345,13,c.muted,'Regular',rtl);hello.textAlignHorizontal='CENTER';const title=text(stage,rtl?'كيف أقدر أساعدك\nالنهارده؟':'How can I help\nyou today?',32,311,329,30,c.text,rtl?'SemiBold':'Semi Bold',rtl);title.textAlignHorizontal='CENTER';
   const wave=await figma.getNodeByIdAsync('3:456');if(wave&&wave.type==='COMPONENT'){const n=made(wave.createInstance());stage.appendChild(n);n.name='Waveform / ready';n.rescale(150/n.width);n.x=121.5;n.y=423;n.fills=[];n.effects=[];}
   composer(s,theme,rtl);
  }else if(route==='home'){
   const v=frame(s,'Cosmic / home content',0,100,393,548);v.clipsContent=true;v.overflowDirection='VERTICAL';const body=frame(v,'Content',0,0,393,660);
   text(body,rtl?'صباح الخير، أحمد':'Good morning, Ahmed',24,4,225,14,c.muted,'Regular',rtl);
   text(body,rtl?'يوم أوضح.\nوحياة أخف.':'A little clarity.\nA lighter day.',24,35,220,32,c.text,rtl?'SemiBold':'Semi Bold',rtl);orb(body,243,22,126);
   control(body,rtl?'المهام':'Tasks',24,156,166,56,'tasks',lookup('tasks',theme),theme,rtl);control(body,rtl?'التقويم':'Calendar',202,156,167,56,'calendar',lookup('calendar',theme),theme,rtl);
   text(body,rtl?'يومك في لمحة':'Your day, in focus',24,242,345,22,c.text,rtl?'SemiBold':'Semi Bold',rtl);text(body,rtl?'جدول تجريبي · ٣ مهام':'Example schedule · 3 things to do',24,277,345,13,c.muted,'Regular',rtl);
   row(body,rtl?'مراجعة تعلّم الآلة':'Machine Learning revision',rtl?'اليوم · ٧ مساءً · ٤٥ دقيقة':'Today · 7:00 PM · 45 minutes','study',310,lookup('study-intro',theme),theme,rtl);
   row(body,rtl?'متابعة المشروع':'Project check-in',rtl?'غدًا · ١٠ صباحًا':'Tomorrow · 10:00 AM','reminder',390,lookup('tasks',theme),theme,rtl);
   text(body,rtl?'ابدأ بحاجة بسيطة':'Make room for more',24,493,345,20,c.text,rtl?'SemiBold':'Semi Bold',rtl);
   control(body,rtl?'اكتب إيميل':'Write an email',24,535,166,56,'email',lookup('email-intro',theme),theme,rtl);control(body,rtl?'امسح جدول':'Scan timetable',202,535,167,56,'ocr',lookup('ocr-select',theme),theme,rtl);control(body,rtl?'اختصارات الوسائط':'Media shortcuts',24,603,345,52,'play',lookup('media',theme),theme,rtl);composer(s,theme,rtl);
  }else if(route==='chats'){
   const b=frame(s,'Cosmic / chats content',0,112,393,535);text(b,rtl?'مساحة لكل فكرة.':'A space for\nevery thought.',24,0,345,32,c.text,rtl?'SemiBold':'Semi Bold',rtl);text(b,rtl?'ابدأ محادثة مع فكري بالصوت أو الكتابة.':'Start a conversation with FEKRY,\nwith your voice or your words.',24,99,345,15,c.muted,'Regular',rtl);
   const feature=frame(b,'Example conversation',24,177,345,158,c.surface);feature.cornerRadius=16;icon(feature,'new-conversation',20,20,26,'#A36BFF');text(feature,rtl?'محادثة تجريبية':'Example conversation',20,66,305,13,c.muted,'Regular',rtl);text(feature,rtl?'خطط لجلسة مذاكرة':'Plan a study session',20,92,305,21,c.text,rtl?'SemiBold':'Semi Bold',rtl);link(feature,lookup('transcript',theme));
   row(b,rtl?'محادثة صوتية':'Talk it through',rtl?'افتح فكري وابدأ الكلام':'Open FEKRY and start speaking','microphone',361,roots[theme]['main-avatar'].id,theme,rtl);
   text(b,rtl?'حفظ المحادثات اختياري من إعدادات الخصوصية.':'Saving conversations is optional.\nManage it in Privacy & data.',24,469,345,13,c.muted,'Regular',rtl);
   control(s,rtl?'محادثة جديدة':'New conversation',24,664,345,60,'new-conversation',lookup('text',theme),theme,rtl,true);
  }else if(route==='history'){
   const b=frame(s,'Cosmic / history content',0,112,393,535);text(b,rtl?'ارجع لفكرتك.':'Pick up\na thought.',24,0,345,32,c.text,rtl?'SemiBold':'Semi Bold',rtl);text(b,rtl?'محادثاتك المحفوظة، في مكان واحد.':'Your saved conversations,\nall in one place.',24,99,345,15,c.muted,'Regular',rtl);
   control(b,rtl?'ابحث في السجل':'Search history',24,177,345,52,'search',lookup('history-search',theme),theme,rtl);
   text(b,rtl?'معاينة السجل':'History preview',24,264,345,20,c.text,rtl?'SemiBold':'Semi Bold',rtl);row(b,rtl?'تذكير بالمذاكرة':'Study reminder',rtl?'محادثة تجريبية · افتح للمراجعة':'Example conversation · Open to review','history',305,lookup('transcript',theme),theme,rtl);
   const note=frame(b,'History consent note',24,415,345,112,c.surface);note.cornerRadius=16;icon(note,'privacy',16,18,22,c.cyan);text(note,rtl?'أنت المتحكم في السجل':'History is your choice',52,16,277,15,c.text,rtl?'SemiBold':'Semi Bold',rtl);text(note,rtl?'لن يتم حفظ المحادثات إلا بموافقتك.':'Conversations are retained only\nwhen you opt in.',16,53,313,14,c.muted,'Regular',rtl);link(note,lookup('privacy',theme));
   control(s,rtl?'إعدادات الخصوصية':'Privacy & data',24,664,345,60,'privacy',lookup('privacy',theme),theme,rtl);
  }else if(route==='profile'){
   const v=frame(s,'Cosmic / profile content',0,108,393,618);v.clipsContent=true;v.overflowDirection='VERTICAL';const b=frame(v,'Content',0,0,393,840);orb(b,24,0,84);text(b,rtl?'أحمد':'Ahmed',128,13,241,28,c.text,rtl?'SemiBold':'Semi Bold',rtl);text(b,rtl?'ملف شخصي محلي':'Local profile',128,55,241,14,c.muted,'Regular',rtl);text(b,rtl?'فكري بطريقتك.':'Your FEKRY. Your rules.',24,116,345,24,c.text,rtl?'SemiBold':'Semi Bold',rtl);
   const rows=[['Appearance','الألوان والمظهر','Cosmic Crystal · Dark / Light','كريستال كوني · داكن / فاتح','preferences','appearance'],['Voice & wake word','الصوت وكلمة التنبيه','Choose how FEKRY listens','اختار طريقة الاستماع','microphone','wake-settings'],['Memory','الذاكرة','Review what FEKRY remembers','راجع ما يتذكره فكري','memory','memory'],['Connected accounts','الحسابات المتصلة','Manage your connections','إدارة الحسابات','connectivity','connections'],['Privacy & data','الخصوصية والبيانات','You control what is saved','أنت تتحكم في البيانات','privacy','privacy'],['Local AI','الذكاء المحلي','Model, storage and performance','النموذج والتخزين والأداء','model','model-status'],['Accessibility','إمكانية الوصول','Text size and motion','حجم النص والحركة','settings','accessibility'],['Help','المساعدة','Support and app information','الدعم ومعلومات التطبيق','help','help']];
   rows.forEach((r,j)=>row(b,rtl?r[1]:r[0],rtl?r[3]:r[2],r[4]==='help'?'notification':r[4],166+j*82,lookup(r[5],theme),theme,rtl,82));
  }
  report.roots.push({route,theme,id:s.id,name:s.name});
 }
 // Reusable navigation masters, used by every screen. The central orb is a destination.
 let library=page.findOne(n=>n.type==='FRAME'&&n.name==='Cosmic / navigation library');if(!library){library=frame(page,'Cosmic / navigation library',0,section.y-420,2250,300,'#111A35');}
 const navMasters={};
 for(const theme of ['Dark','Light','RTL'])for(let selected=0;selected<5;selected++){
  const c=palette(theme),rtl=theme==='RTL',comp=made(figma.createComponent());comp.name='Navigation / '+theme+' / '+rootRoutes[selected];comp.description='Five destinations: Home, Chats, Main Avatar (FEKRY orb), History, Profile. All targets exceed 48 dp.';comp.resize(369,88);comp.fills=[];comp.clipsContent=false;library.appendChild(comp);comp.x=20+selected*440;comp.y=10+['Dark','Light','RTL'].indexOf(theme)*96;
  const panel=frame(comp,'Floating navigation surface',0,12,369,76);panel.fills=[gradient(theme==='Light'?'#FFFFFF':'#1B2845',theme==='Light'?'#E0E7FA':'#111A35')];panel.cornerRadius=30;panel.strokes=[solid(c.line)];panel.strokeWeight=1;
  for(let j=0;j<5;j++){const route=rootRoutes[j],x=6+j*72,cell=frame(comp,'Destination / '+route,x,0,69,88);if(j===selected&&j!==2){const hi=frame(cell,'Selected destination',2,20,65,60,c.raised);hi.cornerRadius=20;}
   if(j===2){const ring=frame(cell,'Crystal pedestal',6,0,57,57,c.bg);ring.cornerRadius=29;ring.strokes=[solid(selected===2?'#54DDEB':'#A36BFF')];ring.strokeWeight=1;orb(cell,5,-1,59);}else icon(cell,['home','new-conversation','','history','profile'][j],22.5,28,24,j===selected?(theme==='Light'?'#633CE8':'#DBFAFF'):c.muted);
   const label=['Home','Chats','FEKRY','History','Profile'][j],t=text(cell,rtl?words[label]:label,0,62,69,10.5,j===selected?c.text:c.muted,rtl?(j===selected?'SemiBold':'Regular'):(j===selected?'Semi Bold':'Regular'),rtl);t.textAlignHorizontal='CENTER';
  }navMasters[theme+'/'+rootRoutes[selected]]=comp;
 }
 const screens=page.findAll(n=>n.type==='FRAME'&&n.width===393&&n.height===852&&n.name!=='Review reminder / Overlay');
 for(let i=0;i<screens.length;i++){
  const s=screens[i],theme=/\/ Light$/.test(s.name)?'Light':/RTL/.test(s.name)?'RTL':'Dark',base=s.name.split(' / ')[0].replace(/-ar$/,'');
  let active=base==='home'?'home':base==='chats'||base==='text'?'chats':base.startsWith('history')?'history':/^(profile|appearance|privacy|memory|connection|disconnect|help|about|storage|model|accessibility|notification-settings|wake-settings|voice-settings|conversation-controls)/.test(base)?'profile':/^(voice|main-avatar|transcript|clarify|review|speaking|listening)/.test(base)?'main-avatar':'home';
  const old=s.children.find(n=>n.name==='Primary navigation');if(old)old.remove();const n=made(navMasters[theme+'/'+active].createInstance());n.name='Primary navigation';s.appendChild(n);n.x=12;n.y=740;
  for(const cell of n.children.filter(c=>c.name.startsWith('Destination / '))){const route=cell.name.replace('Destination / ','');link(cell,roots[theme][route].id);}
  report.navigation.push({screen:s.id,active,theme,nav:n.id});if(i%40===0)figma.ui.postMessage({type:'status',text:'Updating navigation '+(i+1)+' / '+screens.length});
 }
 await Promise.all(pending);
 const ids=new Set(page.findAll().map(n=>n.id));report.invalidDestinations=[];for(const n of page.findAll(n=>'reactions'in n&&n.reactions.length))for(const r of n.reactions)for(const a of r.actions||[])if(a.type==='NODE'&&a.destinationId&&!ids.has(a.destinationId))report.invalidDestinations.push({id:n.id,to:a.destinationId});
 report.screenCount=screens.length;report.flowStarts=page.flowStartingPoints.length;report.navTargets=screens.length*5;
 page.selection=[roots.Dark['main-avatar']];figma.viewport.scrollAndZoomIntoView([roots.Dark['main-avatar']]);
 figma.ui.postMessage({type:'ready',report});
 figma.ui.onmessage=async m=>{
  if(m.type==='select'){const n=await figma.getNodeByIdAsync(m.id);if(n){page.selection=[n];figma.viewport.scrollAndZoomIntoView([n]);figma.closePlugin();}}
  if(m.type==='export'){
   const targets=m.mode==='preview'?report.roots.filter(r=>r.theme==='Dark'||r.route==='main-avatar').map(r=>screens.find(s=>s.id===r.id)):screens;
   figma.ui.postMessage({type:'start',report,mode:m.mode});
   for(let i=0;i<targets.length;i++){const n=targets[i];const bytes=await n.exportAsync({format:'PNG',constraint:{type:'SCALE',value:2}});figma.ui.postMessage({type:'file',name:n.name.replace(/[^a-zA-Z0-9_-]+/g,'-').toLowerCase()+'.png',bytes,progress:(i+1)+' / '+targets.length});}
   figma.ui.postMessage({type:'done',mode:m.mode});
  }
 };
})().catch(e=>figma.showUI('<pre style="white-space:pre-wrap">'+String(e.stack||e).replace(/</g,'&lt;')+'</pre>',{width:650,height:480}));
