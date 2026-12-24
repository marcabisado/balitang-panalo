/* (c) 2026 Balitang Panalo. All rights reserved. https://balita.dunong.org/tungkol.html#copyright */
(function(){
  'use strict';
  var root=document.documentElement, SITE=root.hasAttribute('data-site');
  root.classList.add('js');
  function $(id){return document.getElementById(id)}
  function all(sel,el){return [].slice.call((el||document).querySelectorAll(sel))}
  function el(t,c,x){var e=document.createElement(t);if(c)e.className=c;if(x!=null)e.textContent=x;return e}
  function btn(c,x,fn){var b=el('button',c,x);b.type='button';b.addEventListener('click',fn);return b}
  function json(id){var s=$(id);return s?JSON.parse(s.textContent):null}
  // Saved only in this browser. Everything still works when storage is blocked.
  var store={
    get:function(k){try{return JSON.parse(localStorage.getItem('let:'+k))}catch(e){return null}},
    set:function(k,v){try{localStorage.setItem('let:'+k,JSON.stringify(v))}catch(e){}},
    del:function(k){try{localStorage.removeItem('let:'+k)}catch(e){}}
  };
  // Missed questions: only which question, by a fingerprint of its text, so a corrected question is never shown in its old form
  function qid(it){var h=5381,s=it.q+'|'+it.o.join('|');for(var i=0;i<s.length;i++)h=(h*33^s.charCodeAt(i))|0;return (h>>>0).toString(36)}
  function missAdd(src,it){var m=store.get('miss')||{},k=qid(it),keys;m[k]={s:src,n:(m[k]?m[k].n:0)+1,d:Date.now()};
    keys=Object.keys(m);if(keys.length>600)keys.sort(function(a,b){return m[a].d-m[b].d}).slice(0,keys.length-600).forEach(function(x){delete m[x]});store.set('miss',m)}
  function missDel(it){var m=store.get('miss')||{};delete m[qid(it)];store.set('miss',m)}
  // Study plan: finishing a practice set or a mock exam ticks it off
  function ymd(d){return d.getFullYear()+'-'+('0'+(d.getMonth()+1)).slice(-2)+'-'+('0'+d.getDate()).slice(-2)}
  function planDone(ref){
    var p=store.get('plan'),hit=false;if(!p||!p.items)return false;
    p.items.forEach(function(x){if(x.ref===ref&&(x.t==='lesson'||x.t==='mock')&&!x.done){x.done=ymd(new Date());hit=true}});
    if(hit)store.set('plan',p);return hit;
  }
  function pageUrl(id){return SITE?(window.LET_PATHS||{})[id]||'#':'#'+id}

  // ---- Menu (phones)
  var menuBtn=$('menu-btn'), menu=$('menu');
  function closeMenu(){menu.classList.remove('open');menuBtn.setAttribute('aria-expanded','false')}
  menuBtn.addEventListener('click',function(){var o=menu.classList.toggle('open');menuBtn.setAttribute('aria-expanded',o?'true':'false')});
  document.addEventListener('keydown',function(e){if(e.key==='Escape'&&menu.classList.contains('open')){closeMenu();menuBtn.focus()}});

  // ---- Pages (single-file version only; the website has real pages)
  var onLeave=[];
  if(!SITE){
    var views=all('.view'), ids=views.map(function(v){return v.id}), scrolls={}, current='', clicked=false;
    var GUIDE=['coverage','which-exam','apply','schedule','exam-day'];
    var tabOf=function(id){return GUIDE.indexOf(id)>=0?'coverage':/-mock$|^sp-tle-core$/.test(id)?'mock-exams':/^ge-/.test(id)?'general-education':/^pe-/.test(id)?'professional-education':/^sp-/.test(id)?'specializations':id};
    var show=function(first){
      var h=(location.hash||'#home').slice(1).split('=')[0], target=null, id=h;
      if(ids.indexOf(h)<0){target=$(h);var p=target&&target.closest('.view');id=p?p.id:'home';if(!p)target=null}
      if(first!==true&&id!==current)onLeave.forEach(function(f){f()});
      var moved=id!==current; current=id;
      views.forEach(function(v){v.classList.toggle('on',v.id===id)});
      all('#menu nav a').forEach(function(a){if(a.getAttribute('href')==='#'+tabOf(id))a.setAttribute('aria-current','page');else a.removeAttribute('aria-current')});
      all('.guide-nav a').forEach(function(a){if(a.getAttribute('href')==='#'+id)a.setAttribute('aria-current','page');else a.removeAttribute('aria-current')});
      var h1=$(id).querySelector('h1');
      document.title=id==='home'?'Free LET reviewer':h1.textContent+' | LET Reviewer';
      closeMenu();
      if(first!==true&&moved){h1.tabIndex=-1;h1.focus({preventScroll:true})}
      if(target)target.scrollIntoView({behavior:'instant'});
      else window.scrollTo({top:clicked||first===true?0:(scrolls[id]||0),behavior:'instant'});
      clicked=false;
    };
    document.addEventListener('click',function(e){var a=e.target.closest('a[href^="#"]');if(a&&a.getAttribute('href')!==location.hash)clicked=true});
    addEventListener('scroll',function(){scrolls[current]=scrollY},{passive:true});
    addEventListener('hashchange',show);
  }

  // ---- Countdown
  var c=$('countdown');
  if(c){var now=new Date(),d=Math.round((new Date(2027,2,21)-new Date(now.getFullYear(),now.getMonth(),now.getDate()))/864e5);
    c.textContent=d>1?d+' days to go.':d===1?'Tomorrow.':d===0?'Today.':'';}

  // ---- Exam chooser
  var G='General Education', P='Professional Education';
  var DEG=[
   ['Elementary','BEEd, Bachelor of Elementary Education','current or old curriculum',null,'Regular BEEd graduates take two parts only. Repeaters no longer need to appear in person if their documents are tagged within seven days after the deadline.',[]],
   ['Elementary','Bachelor of Special Needs Education','current curriculum','Special Needs Education','',['sp-sne']],
   ['Elementary','Bachelor of Early Childhood Education','current curriculum','Early Childhood Education','',['sp-ece']],
   ['Elementary','BEEd major in Special Needs Education','old curriculum','Special Needs Education','',['sp-sne']],
   ['Elementary','BEEd major in Early Childhood or Pre-school Education','old curriculum','Early Childhood Education','Pre-school Education graduates take the Early Childhood Education specialization.',['sp-ece']],
   ['Elementary',"Master's in Special Needs Education",'graduate degree','Special Needs Education','Your bachelor\'s degree must be education-related, or you must hold a Certificate in Professional Education.',['sp-sne']],
   ['Secondary','BSEd major in English, Filipino, Mathematics, Science, Social Studies or Values Education','','Your own major','Mathematics majors may bring one calculator for the specialization part.',['sp-english','sp-filipino','sp-math','sp-science','sp-social','sp-values']],
   ['Secondary','Bachelor of Physical Education','current curriculum','Physical Education','',['sp-pe']],
   ['Secondary','Bachelor of Culture and Arts Education','current curriculum','Culture and Arts Education','',['sp-cae']],
   ['Secondary','BSEd major in MAPEH','old curriculum','Physical Education or Culture and Arts Education, your choice','MAPEH is no longer one specialization. You choose one of the two when you apply.',['sp-pe','sp-cae']],
   ['Secondary','Bachelor of Technology and Livelihood Education','current curriculum','One of: Agriculture and Fishery Arts, Home Economics, Information and Communication Technology, Industrial Arts','',['sp-tle','sp-afa','sp-he','sp-ict','sp-ia']],
   ['Secondary','Bachelor of Technology and Livelihood Education','old curriculum','Exploratory courses, plus one of: Agriculture and Fishery Arts, Home Economics, Information and Communication Technology, Industrial Arts','',['sp-tle','sp-afa','sp-he','sp-ict','sp-ia']],
   ['Secondary','Bachelor of Technical-Vocational Teacher Education','current curriculum','Technical-Vocational Teacher Education','The subject covers introductory courses and common competencies.',['sp-tvted']],
   ['Secondary','Non-education degree with 18 units of professional education','','The major PRC approves for your degree','The Board uses its own guide to match non-education degrees to a major. Ask your PRC Regional Office which major applies before you file.',['specializations']]
  ];
  var SHORT={'sp-sne':'Special Needs Education','sp-ece':'Early Childhood Education','sp-english':'English','sp-filipino':'Filipino','sp-math':'Mathematics','sp-science':'Science','sp-social':'Social Studies','sp-values':'Values Education','sp-pe':'Physical Education','sp-cae':'Culture and Arts Education','sp-tle':'TLE shared lessons','sp-afa':'Agriculture and Fishery Arts','sp-he':'Home Economics','sp-ict':'ICT','sp-ia':'Industrial Arts','sp-tvted':'TVTEd','specializations':'All specializations','general-education':G,'professional-education':P};
  var dl=$('deglist'), dr=$('degres');
  if(dl&&dr){
    var btns=[], last='';
    var pick=function(i,scroll){
      var d=DEG[i], spec=d[3]; btns.forEach(function(b,j){b.setAttribute('aria-pressed',j===i?'true':'false')});
      dr.textContent='';
      dr.appendChild(el('div','lv',d[0]+' level'+(d[2]?' · '+d[2]:'')));
      dr.appendChild(el('h2',null,d[1]));
      var tr=el('div','track'), bar=el('div','bar'); bar.appendChild(tr);
      var seg=function(c,w,t){var s=el('span',c,t);s.style.width=w+'%';tr.appendChild(s)};
      if(spec){seg('g',20,'20%');seg('p',40,'ProfEd 40%');seg('s',40,'Major 40%')}else{seg('g',40,'GenEd 40%');seg('p',60,'ProfEd 60%')}
      dr.appendChild(bar);
      var ul=el('ul');
      ul.appendChild(el('li',null,G+': 150 items, 8:00 to 10:00 a.m., '+(spec?'20%':'40%')));
      ul.appendChild(el('li',null,P+': 150 items, 11:00 a.m. to 2:00 p.m., '+(spec?'40%':'60%')));
      if(spec)ul.appendChild(el('li',null,'Specialization: '+spec+', 3:00 to 6:30 p.m., 40%'));
      dr.appendChild(ul);
      dr.appendChild(el('p','note','Your exam day ends at '+(spec?'6:30 p.m.':'2:00 p.m.')+' To pass you need a 75% weighted average with no part below 50%.'));
      if(d[4])dr.appendChild(el('p','note',d[4]));
      if(i>0&&i!==6&&i!==13)dr.appendChild(el('p','note','PRC treats applicants in this group as first-timers, who present their documents in person at a PRC Regional Office.'));
      dr.appendChild(el('h3',null,'Review for these parts'));
      var go=el('div','chips');
      ['general-education','professional-education'].concat(d[5]).forEach(function(id){var a=el('a',null,SHORT[id]);a.href=pageUrl(id);go.appendChild(a)});
      dr.appendChild(go);
      if(scroll&&matchMedia('(max-width:760px)').matches)dr.scrollIntoView();
    };
    DEG.forEach(function(d,i){
      if(d[0]!==last){dl.appendChild(el('h2',null,d[0]));dl.appendChild(el('div','deg'));last=d[0]}
      var b=btn(null,d[1],function(){pick(i,true)});if(d[2])b.appendChild(el('small',null,d[2]));
      dl.lastChild.appendChild(b);btns.push(b);
    });
    pick(0);
  }

  // ---- Practice sets
  var ITEMS=json('items')||{};
  function isFil(node){return !!node.closest('[lang="fil"]')}

  // ---- Report an error: only where the page's footer has the #report link, which also holds where reports go
  var rep=$('report');
  function report(fil,label,it){
    var T=fil?{h:'Mag-ulat ng mali',p:'Isulat kung ano ang mali at, kung mayroon, ang source ng tamang sagot. Nakalagay na sa email ang page at ang aytem.',mail:'Mag-email',copy:'Kopyahin ang detalye',copied:'Nakopya na',fb:'I-message kami sa Facebook',no:'Isara',what:'Ano ang mali: ',src:'Source ng tamang sagot (kung mayroon): '}
      :{h:'Report an error',p:'Tell us what is wrong and, if you have one, the source of the right answer. The email already names this page'+(it?' and question.':'.'),mail:'Send by email',copy:'Copy the details',copied:'Copied',fb:'Message us on Facebook',no:'Close',what:'What is wrong: ',src:'Source of the right answer (if you have one): '};
    var url=document.querySelector('link[rel="canonical"]').href, q=it?(it.q.length>400?it.q.slice(0,400)+'…':it.q):'';
    var text='Page: '+url+'\n'+(it?(label+': '+q+'\n'+(fil?'Nakasulat na sagot: ':'Answer shown: ')+it.o[it.a]+'\n'):'')+'\n';
    var body=text+T.what+'\n\n'+T.src+'\n';
    var d=el('dialog','report'), h=el('h2',null,T.h), acts=el('div','acts'); h.id='rep-t';d.setAttribute('aria-labelledby','rep-t');
    d.appendChild(h);if(it)d.appendChild(el('p','rq',label+': '+(q.length>140?q.slice(0,140)+'…':q)));d.appendChild(el('p',null,T.p));
    var m=el('a','mkbtn',T.mail);m.href='mailto:'+rep.dataset.mail+'?subject='+encodeURIComponent('LET reviewer: '+(it?label+', ':'')+document.querySelector('h1').textContent)+'&body='+encodeURIComponent(body.replace(/\n/g,'\r\n'));
    var c=btn('mkbtn alt',T.copy,function(){
      var a=el('textarea');a.value=body;d.appendChild(a);a.select();var ok=false;try{ok=document.execCommand('copy')}catch(e){}a.remove();
      if(!ok&&navigator.clipboard)navigator.clipboard.writeText(body);c.textContent=T.copied});
    var f=el('a','mkbtn alt',T.fb);f.href=rep.dataset.fb;f.target='_blank';f.rel='noopener';
    acts.appendChild(m);acts.appendChild(c);acts.appendChild(f);acts.appendChild(btn('mkbtn alt',T.no,function(){d.close()}));d.appendChild(acts);
    d.appendChild(el('p','src',rep.dataset.mail));
    d.addEventListener('close',function(){d.remove()});
    ($('main')||document.body).appendChild(d);if(d.showModal)d.showModal();else d.setAttribute('open','');
  }
  function repBtn(fil,label,it){return btn('linkbtn rep',fil?'Mag-ulat ng mali':'Report an error',function(){report(fil,label,it)})}
  if(rep)rep.addEventListener('click',function(e){e.preventDefault();report(!!document.querySelector('.view[lang="fil"]'))});
  // opt.src(item): where the question is from. opt.onRight(item): called when it is answered correctly. opt.onEnd(right,total)
  function practice(box,list,fil,opt){
    function draw(){
      var done=0, right=0; box.textContent='';
      var bar=el('div','setbar'), score=el('span','score'); score.setAttribute('aria-live','polite');
      var again=btn('linkbtn',fil?'Ulitin ang pagsasanay':'Start over',function(){draw();box.scrollIntoView()});again.hidden=true;
      bar.appendChild(score);bar.appendChild(again);
      function upd(){
        again.hidden=!done;
        score.textContent=(fil?'Iskor: ':'Score: ')+right+' / '+list.length+(done<list.length?(fil?' · '+done+' na ang nasagot':' · '+done+' answered'):(fil?' · Tapos na':' · Finished')+(opt.planned?(fil?', at markado na sa plano mo':', and ticked off in your study plan'):''));
      }
      list.forEach(function(it,n){
        var q=el('div','q'), first=true, solved=false;if(it.fil)q.lang='fil';
        q.appendChild(el('div','n',(fil?'Aytem ':'Item ')+(n+1)));q.appendChild(el('p',null,it.q));
        var o=el('div','opts'), v=el('div','verdict'); v.setAttribute('aria-live','polite');
        var d=el('details');
        it.o.forEach(function(t,i){var b=btn(null,t,function(){
          if(solved)return;
          var ok=i===it.a;
          if(first){first=false;done++;if(ok)right++;else missAdd(opt.src(it),it);if(done===list.length&&opt.onEnd)opt.onEnd(right,list.length);upd()}
          if(ok&&opt.onRight)opt.onRight(it,right);
          b.classList.add(ok?'right':'wrong');
          if(ok){solved=true;d.open=true}
          v.textContent=ok?(fil?'Tama.':'Correct.'):(fil?'Hindi ito. Subukan muli, o buksan ang paliwanag.':'Not this one. Try again, or open the explanation.');
          v.style.color=ok?'var(--good)':'var(--bad)';
        });o.appendChild(b)});
        q.appendChild(o);q.appendChild(v);
        d.appendChild(el('summary',null,fil?'Paliwanag':'Explanation'));
        var p=el('p');p.appendChild(el('b',null,(fil?'Sagot: ':'Answer: ')+it.o[it.a]+(/[.?!]$/.test(it.o[it.a])?' ':'. ')));p.appendChild(document.createTextNode(it.x));
        if(it.t)p.appendChild(el('i',null,it.t));
        d.appendChild(p);if(rep)d.appendChild(repBtn(fil,(fil?'Aytem ':'Item ')+(n+1),it));q.appendChild(d);box.appendChild(q);
      });
      upd();box.appendChild(bar);
    }
    draw();
  }
  all('.set').forEach(function(box){
    var k=box.dataset.set, list=ITEMS[k]||[], opt={src:function(){return 'q:'+k}};
    opt.onEnd=function(r,n){store.set('done:'+k,{r:r,n:n,d:Date.now(),id:box.closest('.view').id});opt.planned=planDone(box.closest('.view').id)};
    if(list.length)practice(box,list,isFil(box),opt);
  });

  // ---- Mock exams
  var EN={item:'Item',of:' of ',answered:' answered',left:'Time left ',untimed:'Untimed',mark:'Mark for review',marked:'Marked for review',nextBlank:'Next unanswered',nextMark:'Next marked',
    blankQ:function(n){return n+(n>1?' items are':' item is')+' still unanswered.'},blankT:'An unanswered item counts as wrong. You can still go back.',goBlank:'Go to the first one',submitNow:'Submit now',quitQ:'Leave this test?',quitT:'Your answers in this test will be erased.',quit:'Leave test',stay:'Keep answering',
    result:'Your result',timeup:'Time ran out, so the test was submitted.',raw:'This is a raw percentage on practice items, not a PRC rating. On the real exam you need a 75% weighted average and no part below 50%.',cols:['Part','Score','Percent',''],again:'Take another test',retry:function(n){return 'Practice the '+n+' missed '+(n>1?'items':'item')+' again'},
    review:'Review',showWrong:function(n){return 'Missed items ('+n+')'},showAll:function(n){return 'All items ('+n+')'},perfect:'You got every item right.',correct:'Correct. ',yours:'Your answer: ',none:'none',ans:'Answer: ',
    resume:'You have an unfinished test',resumeD:function(a,n,t){return a+' of '+n+' answered'+(t?', '+t+' left on the clock':'')+'.'},cont:'Continue',drop:'Erase and start new',reset:'Reset this result',resetQ:'Reset this result?',resetT:'Your last score here will be erased, and you can take the test again from the start. Your missed questions stay in Missed questions.',resetY:'Reset',resetN:'Keep it',kept:'The questions you missed are saved for later in',keptA:'Missed questions',last:'Last score here: ',full:'full exam',saved:'Your answers are saved in this browser as you go. The clock stops while this page is closed or hidden.'};
  var FI={item:'Aytem',of:' sa ',answered:' nasagot',left:'Natitirang oras ',untimed:'Walang orasan',mark:'Markahan para balikan',marked:'Minarkahan para balikan',nextBlank:'Susunod na walang sagot',nextMark:'Susunod na minarkahan',
    blankQ:function(n){return n+' aytem pa ang walang sagot.'},blankT:'Mali ang bilang ng aytem na walang sagot. Maaari ka pang bumalik.',goBlank:'Pumunta sa una',submitNow:'Ipasa na',quitQ:'Iiwan ang pagsusulit?',quitT:'Mabubura ang mga sagot mo sa pagsusulit na ito.',quit:'Iwan',stay:'Ituloy ang pagsagot',
    result:'Ang iyong resulta',timeup:'Naubos ang oras, kaya kusang naipasa ang pagsusulit.',raw:'Porsiyento lamang ito sa mga aytem na pagsasanay, hindi rating ng PRC. Sa aktuwal na pagsusulit, kailangan ang 75% na weighted average at walang bahaging mas mababa sa 50%.',cols:['Bahagi','Iskor','Porsiyento',''],again:'Kumuha ng ibang pagsusulit',retry:function(n){return 'Sagutan muli ang '+n+' maling aytem'},
    review:'Balikan ang mga aytem',showWrong:function(n){return 'Mga mali ('+n+')'},showAll:function(n){return 'Lahat ('+n+')'},perfect:'Tama ang lahat ng sagot mo.',correct:'Tama. ',yours:'Sagot mo: ',none:'wala',ans:'Tamang sagot: ',
    resume:'May hindi ka pa natatapos na pagsusulit',resumeD:function(a,n,t){return a+' sa '+n+' ang nasagot'+(t?', '+t+' ang natitirang oras':'')+'.'},cont:'Ituloy',drop:'Burahin at magsimula muli',reset:'I-reset ang resulta',resetQ:'I-reset ang resultang ito?',resetT:'Mabubura ang huling iskor mo rito, at puwede mong ulitin ang pagsusulit mula sa simula. Mananatili sa Missed questions ang mga nagkamali kang tanong.',resetY:'I-reset',resetN:'Huwag',kept:'Naka-save ang mga nagkamali kang tanong sa',keptA:'Missed questions',last:'Huling iskor dito: ',full:'buong pagsusulit',saved:'Kusang nase-save sa browser na ito ang mga sagot mo. Humihinto ang orasan kapag isinara o itinago ang pahina.'};
  function fmt(s){s=Math.max(0,Math.ceil(s));var h=(s/3600)|0,m=((s%3600)/60)|0,x=s%60;return (h?h+':':'')+(h&&m<10?'0':'')+m+':'+(x<10?'0':'')+x}
  function ask(title,text,yes,no,onYes,onNo){
    var d=el('dialog'), t=el('h2',null,title), acts=el('div','acts'); t.id='dlg-t';d.setAttribute('aria-labelledby','dlg-t');
    d.appendChild(t);d.appendChild(el('p',null,text));
    var close=function(f){return function(){d.close();d.remove();if(f)f()}};
    acts.appendChild(btn('mkbtn',no,close(onNo)));acts.appendChild(btn('mkbtn alt',yes,close(onYes)));
    d.appendChild(acts);d.addEventListener('cancel',function(){setTimeout(function(){d.remove()})});
    ($('main')||document.body).appendChild(d);if(d.showModal)d.showModal();else d.setAttribute('open','');
  }
  function sign(bank){var h=7,s=bank.length+'';bank.forEach(function(i){s+=i.q.length+i.a+i.o[0].length});for(var i=0;i<s.length;i++)h=(h*31+s.charCodeAt(i))|0;return h}

  function setupMock(P,srcId,NAMES,secsPerItem){
    var MOCK=json(srcId), intro=$(P+'-intro'); if(!MOCK||!intro)return;
    var exam=$(P+'-exam'), res=$(P+'-result'), list=$(P+'-list'), cnt=$(P+'-count'), tim=$(P+'-time'), view=intro.closest('.view'), L=isFil(intro)?FI:EN, sig=sign(MOCK);
    var sel=[], ans={}, flag={}, part='ALL', left=null, prev=0, tick=null, nodes=[];
    var name=function(c){return P==='gk'?NAMES[c].replace(/^[^.]*\. /,''):NAMES[c]};
    var bar=exam.querySelector('.mkbar'), tools=el('div','mktools');
    tools.appendChild(btn('linkbtn',L.nextBlank,function(){jump(function(i){return !(i in ans)})}));
    var mk=btn('linkbtn',L.nextMark,function(){jump(function(i){return flag[i]})});tools.appendChild(mk);
    bar.insertBefore(tools,$(P+'-submit'));
    var quit=btn('linkbtn quit',L.quit,function(){ask(L.quitQ,L.quitT,L.quit,L.stay,function(){stop();store.del('run:'+P);home()})});
    $(P+'-submit2').after(quit);
    var note=el('p','saved',L.saved);intro.querySelector('.mkstart').before(note);
    var top=el('div','resume');top.hidden=true;intro.insertBefore(top,intro.firstChild);

    function visible(){return !document.hidden&&(SITE||view.classList.contains('on'))}
    function save(){store.set('run:'+P,{v:sig,sel:sel,ans:ans,flag:flag,part:part,left:left})}
    function count(){var n=sel.filter(function(i){return i in ans}).length;cnt.textContent=n+L.of+sel.length+L.answered;mk.hidden=!sel.some(function(i){return flag[i]});return n}
    function clock(){tim.textContent=left==null?L.untimed:L.left+fmt(left);tim.classList.toggle('low',left!=null&&left<300)}
    function stop(){clearInterval(tick);tick=null}
    function run(){
      stop();clock();if(left==null)return;prev=Date.now();
      tick=setInterval(function(){
        var t=Date.now();if(!visible()){prev=t;return}
        left-=(t-prev)/1000;prev=t;clock();if((left|0)%10===0)save();if(left<=0)finish(true);
      },1000);
    }
    document.addEventListener('visibilitychange',function(){if(tick){if(document.hidden){left-=(Date.now()-prev)/1000;save()}prev=Date.now()}});
    addEventListener('pagehide',function(){if(tick)save()});
    onLeave.push(function(){if(tick)save()});

    function jump(test){
      var y=bar.getBoundingClientRect().bottom+30, n=sel.length, at=0;
      for(var k=0;k<n;k++){if(nodes[k].getBoundingClientRect().top<y)at=k+1}
      for(var j=0;j<n;j++){var m=(at+j)%n;if(test(sel[m])){nodes[m].scrollIntoView({behavior:'instant'});nodes[m].querySelector('.opts button').focus({preventScroll:true});return}}
    }
    function build(){
      list.textContent='';nodes=[];
      sel.forEach(function(i,n){
        var it=MOCK[i], q=el('div','q'), head=el('div','n',L.item+' '+(n+1)+' · '+name(it.c));q.appendChild(head);
        q.appendChild(el('p',null,it.q));var o=el('div','opts');
        it.o.forEach(function(t,j){var b=btn(null,t,function(){ans[i]=j;all('button',o).forEach(function(x,k){x.setAttribute('aria-pressed',k===j?'true':'false')});count();save()});
          b.setAttribute('aria-pressed',ans[i]===j?'true':'false');o.appendChild(b)});
        q.appendChild(o);
        var f=btn('flag',flag[i]?L.marked:L.mark,function(){if(flag[i])delete flag[i];else flag[i]=1;f.setAttribute('aria-pressed',flag[i]?'true':'false');f.textContent=flag[i]?L.marked:L.mark;count();save()});
        f.setAttribute('aria-pressed',flag[i]?'true':'false');q.appendChild(f);
        list.appendChild(q);nodes.push(q);
      });
      intro.hidden=true;res.hidden=true;exam.hidden=false;count();run();exam.scrollIntoView({behavior:'instant'});
    }
    function start(c,only){
      part=only?'RETRY':c;sel=only||[];ans={};flag={};
      if(!only)MOCK.forEach(function(it,i){if(c==='ALL'||it.c===c)sel.push(i)});
      left=!only&&$(P+'-timed').checked?Math.round(sel.length*secsPerItem):null;
      build();save();
    }
    function trySubmit(){
      var n=sel.length-count(); if(!n)return finish(false);
      ask(L.blankQ(n),L.blankT,L.submitNow,L.goBlank,function(){finish(false)},function(){for(var k=0;k<sel.length;k++)if(!(sel[k] in ans)){nodes[k].scrollIntoView({behavior:'instant'});nodes[k].querySelector('.opts button').focus({preventScroll:true});break}});
    }
    function home(){res.hidden=true;exam.hidden=true;intro.hidden=false;offer();view.scrollIntoView({behavior:'instant'})}
    function finish(timeup){
      stop();store.del('run:'+P);all('dialog').forEach(function(d){d.remove()});
      exam.hidden=true;res.hidden=false;res.textContent='';
      var by={}, right=0, miss=[];
      sel.forEach(function(i){var it=MOCK[i];by[it.c]=by[it.c]||[0,0];by[it.c][1]++;if(ans[i]===it.a){by[it.c][0]++;right++}else{miss.push(i);missAdd('m:'+srcId,it)}});
      if(part==='ALL')planDone(view.id);
      var pct=Math.round(right/sel.length*100);
      if(part!=='RETRY')store.set('last:'+P,{r:right,n:sel.length,p:part,d:Date.now()});
      var h=el('h2',null,L.result);h.tabIndex=-1;res.appendChild(h);
      if(timeup)res.appendChild(el('p',null,L.timeup));
      res.appendChild(el('div','mkscore',right+' / '+sel.length+'  ('+pct+'%)'));
      res.appendChild(el('p',null,L.raw));
      var tw=el('div','tw'),tb=el('table','restable'),th=el('thead'),tr=el('tr');L.cols.forEach(function(t){tr.appendChild(el('th',null,t))});th.appendChild(tr);tb.appendChild(th);
      var bd=el('tbody');
      Object.keys(NAMES).filter(function(c){return by[c]}).forEach(function(c){var r=el('tr'),p=Math.round(by[c][0]/by[c][1]*100);
        r.appendChild(el('td',null,name(c)));r.appendChild(el('td','n',by[c][0]+' / '+by[c][1]));r.appendChild(el('td','n',p+'%'));
        var m=el('td'),b=el('div','mkmeter'),f=el('i',p<50?'low':p<75?'mid':null);f.style.width=p+'%';b.appendChild(f);m.appendChild(b);r.appendChild(m);bd.appendChild(r)});
      tb.appendChild(bd);tw.appendChild(tb);res.appendChild(tw);
      var acts=el('div','acts');
      if(miss.length)acts.appendChild(btn('mkbtn',L.retry(miss.length),function(){start(null,miss)}));
      acts.appendChild(btn('mkbtn alt',L.again,home));res.appendChild(acts);
      if(miss.length&&view.dataset.missed){var mp=el('p',null,L.kept+' '),ma=el('a',null,L.keptA);ma.href=view.dataset.missed;mp.appendChild(ma);res.appendChild(mp)}
      res.appendChild(el('h2',null,L.review));
      var box=el('div');
      var draw=function(wrong){
        box.textContent='';
        sel.forEach(function(i,n){var it=MOCK[i],ok=ans[i]===it.a;if(wrong&&ok)return;var d=el('div','rv '+(ok?'ok':'no'));
          var p=el('p');p.appendChild(el('b',null,(n+1)+'. '));p.appendChild(document.createTextNode(it.q));d.appendChild(p);
          if(!ok)d.appendChild(el('p','yours',L.yours+(i in ans?it.o[ans[i]]:L.none)));
          d.appendChild(el('p','key',(ok?L.correct:L.ans)+it.o[it.a]));
          d.appendChild(el('p',null,it.x));if(rep)d.appendChild(repBtn(L===FI,L.item+' '+(n+1)+' ('+name(it.c)+')',it));box.appendChild(d)});
      };
      if(!miss.length)res.appendChild(el('p',null,L.perfect));
      else if(miss.length<sel.length){
        var tg=el('div','acts'), a=btn('pill',L.showWrong(miss.length),function(){set(true)}), b=btn('pill',L.showAll(sel.length),function(){set(false)});
        var set=function(w){a.setAttribute('aria-pressed',w?'true':'false');b.setAttribute('aria-pressed',w?'false':'true');draw(w)};
        tg.appendChild(a);tg.appendChild(b);res.appendChild(tg);
      }
      res.appendChild(box);if(set)set(true);else draw(false);
      res.scrollIntoView({behavior:'instant'});h.focus({preventScroll:true});
    }
    function offer(){
      top.textContent='';
      var r=store.get('run:'+P), l=store.get('last:'+P);
      if(r&&r.v===sig&&r.sel&&r.sel.length){
        top.className='resume';top.appendChild(el('b',null,L.resume));
        top.appendChild(el('p',null,L.resumeD(Object.keys(r.ans).length,r.sel.length,r.left==null?'':fmt(r.left))));
        var a=el('div','acts');
        a.appendChild(btn('mkbtn',L.cont,function(){sel=r.sel;ans=r.ans;flag=r.flag||{};part=r.part;left=r.left;build()}));
        a.appendChild(btn('mkbtn alt',L.drop,function(){store.del('run:'+P);offer()}));top.appendChild(a);
      }else if(l){
        top.className='lastscore';top.textContent=L.last+l.r+' / '+l.n+' ('+Math.round(l.r/l.n*100)+'%), '+(l.p==='ALL'?L.full:NAMES[l.p]?name(l.p):'')+', '+new Date(l.d).toLocaleDateString(L===FI?'fil-PH':'en-PH',{month:'long',day:'numeric',year:'numeric'})+'. ';
        top.appendChild(btn('linkbtn',L.reset,function(){ask(L.resetQ,L.resetT,L.resetY,L.resetN,function(){store.del('last:'+P);offer()})}));
      }
      top.hidden=!top.textContent;
    }
    offer();
    all('.mkstart button',intro).forEach(function(b){b.addEventListener('click',function(){
      if(store.get('run:'+P)&&!top.hidden&&top.className==='resume')ask(L.resume,L.quitT,L.drop,L.cont,function(){start(b.dataset.c)},function(){top.querySelector('button').click()});
      else start(b.dataset.c)})});
    $(P+'-submit').addEventListener('click',trySubmit);$(P+'-submit2').addEventListener('click',trySubmit);
  }
  setupMock('mk','mock-pe',{A:'A. The Teaching Profession',B:'B. Curriculum, Methods and Technology',C:'C. Child and Adolescent Learners',D:'D. Assessment of Learning',E:'E. Field Study and Internship'},72);
  setupMock('fk','mock-fil',{A:'Wika at Lingguwistika',B:'Pagtuturo at Pagtataya',C:'Pagsasalin, Pananaliksik, at Pamamahayag',D:'Panitikan'},84);
  setupMock('vk','mock-ve',{A:'Foundations of Values Education',B:'Personhood Development',C:'Transformative Education',D:'Work Ethics',E:'Teaching Approaches and Strategies',F:'Research and Evaluation'},84);
  setupMock('ek','mock-en',{A:'Language and Linguistics',B:'Literature',C:'Teaching and Assessment',D:'Writing, Journalism and Speech'},84);
  setupMock('sk','mock-ss',{A:'Trends and Issues',B:'Geography',C:'Economics',D:'World and Asian History',E:'Sociology and Anthropology',F:'Governance, Laws and Politics',G:'Teaching Approaches',H:'Research'},84);
  setupMock('tk','mock-tl',{A:'Home Economics and Entrepreneurship',B:'Industrial Arts and Common Competencies',C:'Agriculture, Fishery, ICT and Technology for Teaching',D:'Trainers\' Methodology',E:'Assessment and Research'},84);
  setupMock('xk','mock-mt',{A:'Algebra, Trigonometry, Number and Logic',B:'Geometry, Calculus and Matrices',C:'Statistics, Problem Solving and History',D:'Teaching Mathematics'},105);
  setupMock('ck','mock-sc',{A:'Biology',B:'Chemistry',C:'Physics, Earth and Environment',D:'Teaching Science and Research'},84);
  setupMock('hk','mock-ph',{A:'Disciplinal knowledge',B:'Movement competency',C:'Program planning and evaluation'},84);
  setupMock('rk','mock-af',{A:'Crop production',B:'Animal production',C:'Crop protection',D:'Aquaculture',E:'Fish capture',F:'Fishery gear repair and maintenance',G:'Fish processing and packaging',H:'Technical skills, safety and tools'},84);
  setupMock('pk','mock-ic',{A:'Animation',B:'Computer programming',C:'Computer hardware servicing',D:'Visual graphic design',E:'Principles of computer systems',F:'Technical skills',G:'Safety, ethics, tools and technology'},84);
  setupMock('dk','mock-tv',{A:'Industrial Arts',B:'Home Economics',C:'ICT',D:'Agriculture and Fishery Arts',E:'Entrepreneurship',F:'Common competencies'},84);
  setupMock('ik','mock-ia',{A:'Automotive mechanics',B:'Civil technology',C:'Electronics',D:'Electricity',E:'Metal works',F:'Graphic arts',G:'Refrigeration and air conditioning',H:'Safety, ethics, tools and technology'},84);
  setupMock('bk','mock-he',{A:'Home management and consumer education',B:'Food science and nutrition',C:'Food service management',D:'Family life and child development',E:'Arts and crafts',F:'Clothing construction and design',G:'Safety, ethics, tools and technology'},84);
  setupMock('wk','mock-tc',{A:'Industrial Arts',B:'Home Economics',C:'Introduction to ICT',D:'Agriculture and Fishery Arts',E:'Common competencies, entrepreneurship and technology for teaching',F:'Assessment and evaluation',G:'Research'},84);
  setupMock('yk','mock-ec',{A:'Content and pedagogical knowledge',B:'Appreciation for diversity',C:'Collaborative skills',D:'Innovative thinking',E:'Critical and problem-solving skills',F:'Advocacy and ethics',G:'Lifelong learning'},84);
  setupMock('nk','mock-sn',{A:'Foundation',B:'Learner development and differences',C:'Learning environments',D:'Curricular content knowledge',E:'Instructional planning and strategies',F:'Assessment'},84);
  setupMock('ak','mock-ca',{A:'Disciplinal knowledge',B:'Pedagogical practice',C:'Creative expressions',D:'Professional accountability',E:'Research and extension'},84);
  setupMock('gk','mock-ge',{EN:'English. Purposive Communication',FI:'Filipino. Malayuning Komunikasyon',HI:'History. Readings in Philippine History',RZ:'Rizal. Life and Works',CW:'World. The Contemporary World',AR:'Art. Art Appreciation',SC:'Science. Science and Technology',MA:'Math. Mathematics',ET:'Ethics. Ethics',SE:'Self. Understanding the Self'},48);

  // ---- Last scores and unfinished tests, on the mock exam list and Home
  function scores(){
    var open=[];
    all('[data-mock]').forEach(function(n){
      var k=n.dataset.mock, r=store.get('run:'+k), l=store.get('last:'+k);
      n.textContent=r&&r.sel?'Unfinished: '+Object.keys(r.ans).length+' of '+r.sel.length+' answered':l?'Last score: '+Math.round(l.r/l.n*100)+'%'+(l.p==='ALL'?'':' (one part)'):'';
      if(n.textContent)open.push(k);
    });
    var rs=$('mock-reset');if(rs){rs.textContent='';if(open.length)rs.appendChild(btn('mkbtn alt','Reset all my results',function(){ask('Reset all mock exam results?','Your last scores and unfinished tests will be erased, so you can start every mock exam again. Your missed questions stay in Missed questions.','Reset all','Keep them',function(){open.forEach(function(k){store.del('run:'+k);store.del('last:'+k)});scores()})}))}
  }
  scores();onLeave.push(function(){setTimeout(scores)});

  // ---- Today's part of the study plan, on Home
  var up=root.dataset.up||'';
  function itemUrl(x){return !x.ref?null:SITE?up+x.p:'#'+x.ref}
  function today(){
    var box=$('plan-today'), p=store.get('plan'); if(!box||!p||!p.items)return;
    var t=ymd(new Date()), now=p.items.filter(function(x){return x.d===t}), late=p.items.filter(function(x){return x.d<t&&!x.done&&x.t!=='review'}).length;
    var todo=now.filter(function(x){return !x.done}), next=p.items.filter(function(x){return x.d>t&&!x.done}).sort(function(a,b){return a.d<b.d?-1:1})[0], all_=p.items.filter(function(x){return x.t!=='review'}), fin=all_.filter(function(x){return x.done}).length;
    var plan=box.querySelector('a').getAttribute('href');box.textContent='';
    box.appendChild(el('h2',null,'Your study plan'));
    box.appendChild(el('p',null,fin===all_.length?'You have finished everything in your plan.':todo.length?'For today:':now.length?'Done for today.':next?'Nothing is planned for today. Next: '+next.x+', '+new Date(next.d+'T12:00').toLocaleDateString('en-PH',{weekday:'long',month:'long',day:'numeric'})+'.':'Nothing is planned for today.'));
    if(todo.length){var ul=el('ul');todo.forEach(function(x){var li=el('li'),u=itemUrl(x);if(u){var a=el('a',null,x.x);a.href=u;li.appendChild(a)}else li.textContent=x.x;li.appendChild(document.createTextNode(' · '+x.m+' min'));ul.appendChild(li)});box.appendChild(ul)}
    box.appendChild(el('p','note',fin+' of '+all_.length+' done'+(late?' · '+late+' overdue':'')));
    var a=el('a','mkbtn','Open my plan');a.href=plan;box.appendChild(a);
  }
  today();onLeave.push(function(){setTimeout(today)});

  // ---- Invitations to the pre-test and the post-review test
  // A small card at the bottom, never over the whole page: Google marks down pages whose pop-ups cover the content.
  // It waits for a second page, so nobody meets it on arrival from a search. Each one is shown at most twice, a week apart.
  function invite(){
    var tests=store.get('test')||{}, pop=store.get('pop')||{}, plan=store.get('plan'), t=ymd(new Date()), n=0, seen={}, which='';
    var tool=document.querySelector('.tool'), here=tool?tool.dataset.tool:'';
    if(!SITE||store.get('trun')||document.querySelector('[id$="-exam"]')||(here&&here!=='planner'))return;
    var pages=(store.get('pages')||0)+1;store.set('pages',pages);if(pages<2||store.get('pages')!==pages)return;
    if(!tests.pre&&!tests.post){
      try{for(var i=0;i<localStorage.length;i++)if(/^let:(done|last):/.test(localStorage.key(i)))n++}catch(e){}
      if(n<5&&!here)which='pre';   // too late for a "before" score once much of the review is done
    }else if(tests.pre&&!tests.post){
      var end=plan&&plan.o&&plan.o.end, d=end&&new Date(end+'T12:00'), ls=plan&&plan.items?plan.items.filter(function(x){return x.t==='lesson'}):[];
      if(d&&plan.o.exam)d.setDate(d.getDate()-2);
      if(d&&plan.o.exam&&t>=end)return;   // the exam is here or over
      try{for(var j=0;j<localStorage.length;j++){var k=localStorage.key(j);if(/^let:done:/.test(k))seen[(store.get(k.slice(4))||{}).id]=1}}catch(e){}
      if(ls.length&&ls.every(function(x){return x.done})||d&&t>=ymd(d)||Object.keys(tests.pre.by).every(function(id){return seen[id]}))which='post';
    }
    var p=pop[which];if(!which||p&&(p.n>1||Date.now()-p.d<7*864e5))return;
    setTimeout(function(){
      if(document.querySelector('dialog[open],.opts .right,.opts .wrong')||menu.classList.contains('open'))return;
      var T=which==='pre'?{h:'Where do you stand today?',p:'Take a short pre-test. It shows your weak lessons, so you know what to review first.',y:'Go to the test'}
        :{h:'See how much you learned',p:'It is time for the post-review test. Compare your score with your pre-test.',y:'Go to the test'};
      var c=el('section','invite'), h=el('h2',null,T.h), a=el('a','mkbtn',T.y), acts=el('div','acts');h.id='inv-t';c.setAttribute('aria-labelledby','inv-t');
      var count=function(){pop[which]={n:(p?p.n:0)+1,d:Date.now()};store.set('pop',pop)};
      var off=function(){c.remove();document.removeEventListener('keydown',key);document.removeEventListener('click',busy)};
      var key=function(e){if(e.key==='Escape')off()}, busy=function(e){if(e.target.closest('.opts,#menu-btn'))off()};
      a.href=up+'let-pre-test-and-post-test/';acts.appendChild(a);acts.appendChild(btn('mkbtn alt','Not now',off));
      c.appendChild(h);c.appendChild(el('p',null,T.p));c.appendChild(acts);$('main').appendChild(c);count();
      document.addEventListener('keydown',key);document.addEventListener('click',busy);
    },4000);
  }
  invite();

  // ---- Browser reminder. It can only appear while the reviewer is open in a tab.
  function remind(){
    if(!store.get('notify')||!('Notification' in window)||Notification.permission!=='granted')return;
    var p=store.get('plan');if(!p||!p.items||!p.time)return;
    var n=new Date(), t=ymd(n), todo=p.items.filter(function(x){return x.d===t&&!x.done}), at=new Date(t+'T'+p.time), late=(n-at)/6e4;
    if(!todo.length||late<0||late>60||store.get('notified')===t)return;
    store.set('notified',t);notify('Time to review',todo.map(function(x){return x.x}).join(', '),(todo.length===1&&itemUrl(todo[0]))||'');
  }
  function notify(title,text,url){
    var o={body:text,tag:'let-plan',icon:'/assets/icon-192.png',data:url?new URL(url,location.href).href:location.href};
    if(SITE&&navigator.serviceWorker)return navigator.serviceWorker.register(up+'sw.js').then(function(){return navigator.serviceWorker.ready}).then(function(r){return r.showNotification(title,o)});
    return Promise.resolve(new Notification(title,o));
  }
  if(store.get('notify')){remind();setInterval(remind,30000)}

  // For the review tools (tools.js)
  window.LET={planDone:planDone,$:$,all:all,el:el,btn:btn,json:json,store:store,practice:practice,qid:qid,missDel:missDel,missAdd:missAdd,ymd:ymd,itemUrl:itemUrl,ask:ask,notify:notify,remind:remind,SITE:SITE,up:up,onLeave:onLeave};

  // ---- Search
  var form=$('search-form'), box=$('search-box'), out=$('search-results'), index=null;
  function norm(s){return s.toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'')}
  function buildIndex(){
    return views.filter(function(v){return ['search','build-log','home'].indexOf(v.id)<0}).map(function(v){
      var cl=v.cloneNode(true);all('.set,[id$="-exam"],[id$="-result"],.guide-nav,.src,.toc-in,.crumb,.pager',cl).forEach(function(x){x.remove()});
      var cr=v.querySelector('.crumb');
      return {u:'#'+v.id,t:v.querySelector('h1').textContent,c:cr?cr.textContent.replace(/\s*\/\s*[^/]*$/,''):'',h:all('h2,h3',cl).map(function(x){return x.textContent}).join(' · '),x:all('p,li,td,th',cl).map(function(x){return x.textContent}).join(' ').replace(/\s+/g,' ')};
    });
  }
  function search(q){
    var words=norm(q).split(/[^a-z0-9ñ]+/).filter(function(w){return w.length>1});
    out.textContent='';
    if(!words.length){out.appendChild(el('p',null,'Type a topic, such as "Piaget", "ng at nang" or "documents".'));return}
    var hits=index.map(function(d){
      if(!d.n)d.n=[norm(d.t),norm(d.h),norm(d.x)];
      var s=0;for(var k=0;k<words.length;k++){var w=words[k],a=d.n[0].indexOf(w)>=0?12:0,b=d.n[1].indexOf(w)>=0?5:0,c=Math.min(4,d.n[2].split(w).length-1);if(!a&&!b&&!c)return null;s+=a+b+c}
      return {d:d,s:s};
    }).filter(Boolean).sort(function(a,b){return b.s-a.s});
    out.appendChild(el('p',null,hits.length?(hits.length>20?'Best 20 of '+hits.length:hits.length)+(hits.length===1?' page':' pages')+' for "'+q+'"':'No page has "'+q+'". Try one word, or a shorter word.'));
    var ul=el('ul','hits');
    hits.slice(0,20).forEach(function(h){
      var li=el('li'),a=el('a',null,h.d.t);a.href=h.d.u;li.appendChild(a);if(h.d.c)li.appendChild(el('small',null,h.d.c));
      var raw=h.d.x,at=h.d.n[2].indexOf(words[0]);
      if(at>=0&&h.d.n[2].length===raw.length){var st=Math.max(0,at-60);if(st)st=raw.indexOf(' ',st)+1;li.appendChild(el('span',null,(st?'… ':'')+raw.slice(st,at+110)+' …'))}
      ul.appendChild(li);
    });
    out.appendChild(ul);
  }
  if(!SITE){
    form.addEventListener('submit',function(e){e.preventDefault();index=index||buildIndex();search(box.value.trim());box.blur();clicked=true;if(location.hash==='#search'){closeMenu();window.scrollTo(0,0)}else location.hash='search'});
    show(true);
  }else if(out){
    var q=new URLSearchParams(location.search).get('q')||'';box.value=q;
    fetch(out.dataset.index).then(function(r){return r.json()}).then(function(j){index=j;search(q.trim())}).catch(function(){out.textContent='Search could not load. Please refresh the page.'});
  }
})();
