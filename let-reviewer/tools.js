/* (c) 2026 Balitang Panalo. All rights reserved. https://balita.dunong.org/tungkol.html#copyright */
/* Review tools: flashcards, quick quiz, missed questions, study planner, rating calculator. Everything is kept in the reader's browser. */
(function(){
  'use strict';
  var L=window.LET, el=L.el, btn=L.btn, all=L.all, store=L.store, $=L.$, ymd=L.ymd, ask=L.ask;
  var MAP=L.json('let-map'); if(!MAP)return;
  var GR={}, LS={}; MAP.groups.forEach(function(g){GR[g.g]=g;g.l.forEach(function(l){l.g=g.g;LS[l.id]=l})});
  var TR={}; MAP.tracks.forEach(function(t){TR[t.k]=t});
  var cache={};
  function load(k){
    if(!cache[k]){var s=$('d-'+k);
      cache[k]=s?Promise.resolve(JSON.parse(s.textContent)):fetch(L.up+'data/'+k+'.json?v='+document.documentElement.dataset.v).then(function(r){if(!r.ok)throw 0;return r.json()});
      cache[k].catch(function(){delete cache[k]})}
    return cache[k];
  }
  function shuffle(a){for(var i=a.length-1;i>0;i--){var j=Math.random()*(i+1)|0,t=a[i];a[i]=a[j];a[j]=t}return a}
  function plural(n,w){return n.toLocaleString('en-PH')+' '+w+(n===1?'':'s')}
  function clear(n){n.textContent='';return n}
  function p(t,c){return el('p',c,t)}
  function acts(){var d=el('div','acts');[].slice.call(arguments).forEach(function(x){if(x)d.appendChild(x)});return d}
  function link(t,href,c){var a=el('a',c,t);a.href=href;return a}
  function field(label,input,hint){var d=el('div','fld'),l=el('label',null,label);input.id=input.id||'f'+(field.n=(field.n||0)+1);l.htmlFor=input.id;d.appendChild(l);d.appendChild(input);if(hint)d.appendChild(el('small',null,hint));return d}
  function select(opts,val,fn){var s=el('select');opts.forEach(function(o){var x=el('option',null,o[1]);x.value=o[0];s.appendChild(x)});s.value=val;if(s.selectedIndex<0)s.selectedIndex=0;if(fn)s.addEventListener('change',function(){fn(s.value)});return s}
  function check(label,on,fn){var l=el('label','ck'),i=el('input');i.type='checkbox';i.checked=on;i.addEventListener('change',function(){fn(i.checked,i)});l.appendChild(i);l.appendChild(el('span',null,label));l.box=i;return l}
  function oops(box,again){clear(box);box.appendChild(p('This could not load. Check your connection, then try again.'));box.appendChild(btn('mkbtn','Try again',again))}
  function focusOn(n){n.tabIndex=-1;n.focus({preventScroll:true})}
  function top(box){if(box.getBoundingClientRect().top<0)box.scrollIntoView({behavior:'instant'})}
  // the exam the reader is taking, shared by all the tools
  function myTrack(){var t=store.get('me');return TR[t]?t:null}
  function trackSel(fn,blank){return select((blank?[['','Choose your exam']]:[]).concat(MAP.tracks.map(function(t){return [t.k,t.n]})),myTrack()||(blank?'':'elem'),function(v){if(v)store.set('me',v);fn(v)})}
  function lessonsOf(t){return t.g.reduce(function(a,g){return a.concat(GR[g].l)},[]).filter(function(l){return t.x.indexOf(l.id)<0})}
  // group choices: the reader's own parts first
  function groupOpts(){
    var t=TR[myTrack()], mine=t?t.g:['ge','pe'], rest=MAP.groups.filter(function(g){return mine.indexOf(g.g)<0});
    return mine.map(function(g){return [g,GR[g].n]}).concat(rest.map(function(g){return [g.g,g.n]}));
  }

  // ---- Flashcards
  function flashcards(box){
    var GAP=[0,1,3,7,16,35], day=function(){var d=new Date();return Math.round(Date.UTC(d.getFullYear(),d.getMonth(),d.getDate())/864e5)};
    var fc=store.get('fc')||{}, own=store.get('own')||[], grp=store.get('fcg')||'pe', size=20;
    if(!GR[grp]&&grp!=='own')grp='pe';
    var stat=function(ids){var t=day(),s={due:0,fresh:0,known:0,n:ids.length};ids.forEach(function(i){var c=fc[i];if(!c)s.fresh++;else{if(c[1]<=t)s.due++;if(c[0]>=3)s.known++}});return s};
    var ownDeck=function(){return own.map(function(c){return {i:c.i,k:'own',c:'My cards',f:c.f,b:[['',c.b]]}})};
    function home(){
      clear(box);
      box.appendChild(field('Part',select(groupOpts().concat([['own','My own cards']]),grp,function(v){grp=v;store.set('fcg',v);home();box.querySelector('select').focus()})));
      if(grp==='own')return mine();
      var g=GR[grp], ids=g.l.reduce(function(a,l){return a.concat(l.c)},[]), s=stat(ids);
      box.appendChild(field('Cards in one session',select([[10,'10'],[20,'20'],[40,'40'],[9999,'All']],size,function(v){size=+v})));
      box.appendChild(p(plural(s.n,'card')+' · '+s.due+' due today · '+s.fresh+' not seen yet · '+s.known+' well known','note'));
      box.appendChild(acts(btn('mkbtn',s.due?'Study due and new cards':s.fresh?'Study new cards':'Study ahead',function(){begin(g.l.map(function(l){return l.id}),g.n)})));
      box.appendChild(el('h2',null,'Or study one lesson'));
      var ul=el('ul','decks');
      g.l.forEach(function(l){
        var st=stat(l.c),li=el('li'),b=btn('deck',null,function(){begin([l.id],l.t)});
        b.appendChild(el('b',null,l.t));b.appendChild(el('span',null,plural(st.n,'card')+(st.due?' · '+st.due+' due':'')+(st.fresh<st.n?' · '+(st.n-st.fresh)+' seen':'')));
        li.appendChild(b);ul.appendChild(li);
      });
      box.appendChild(ul);
      if(s.fresh<s.n)box.appendChild(btn('linkbtn','Start this part over',function(){ask('Start over?','The progress of all '+s.n+' cards in '+g.n+' will be erased.','Start over','Keep my progress',function(){ids.forEach(function(i){delete fc[i]});store.set('fc',fc);home()})}));
    }
    function begin(lessons,title){
      var gs={};lessons.forEach(function(i){gs[LS[i].g]=1});
      Promise.all(Object.keys(gs).map(load)).then(function(r){
        var cards=[];r.forEach(function(ls){ls.forEach(function(l){if(lessons.indexOf(l.id)>=0)l.cards.forEach(function(c){c.fil=l.fil;c.from=l.id;cards.push(c)})})});
        run(cards,title,function(){begin(lessons,title)});
      }).catch(function(){oops(box,function(){begin(lessons,title)})});
    }
    function run(cards,title,again){
      var t=day(), due=shuffle(cards.filter(function(c){return fc[c.i]&&fc[c.i][1]<=t})), fresh=shuffle(cards.filter(function(c){return !fc[c.i]}));
      var later=cards.filter(function(c){return fc[c.i]&&fc[c.i][1]>t}).sort(function(a,b){return fc[a.i][1]-fc[b.i][1]});
      var ahead=!due.length&&!fresh.length, q=(ahead?later:due.concat(fresh)).slice(0,size), total=q.length, fin=0, missed={};
      if(!total)return home();
      clear(box);
      var head=el('div','fc-head'), h=el('h2',null,title), n=el('span'), m=el('div','mkmeter'), f=el('i'), face=el('div'), say=el('div','sr');say.setAttribute('aria-live','polite');
      m.appendChild(f);head.appendChild(h);head.appendChild(n);box.appendChild(head);box.appendChild(m);box.appendChild(face);box.appendChild(say);box.appendChild(btn('linkbtn','End this session',end));
      focusOn(h);top(box);
      function next(){
        n.textContent=fin+' of '+total+' done';f.style.width=fin/total*100+'%';
        if(!q.length)return end();
        var c=q[0];clear(face);
        var d=el('div','card');if(c.fil)d.lang='fil';
        d.appendChild(el('div','n',c.c));d.appendChild(el('div','f',c.f));
        if(c.k==='row'&&c.b.length===1&&c.b[0][0])d.appendChild(el('div','hint',c.b[0][0]+'?'));
        else if(c.b.length>1)d.appendChild(el('div','hint',c.b.map(function(x){return x[0]}).join(' · ')));
        var turn=btn('mkbtn','Show answer',show);face.appendChild(d);var a=acts(turn);a.classList.add('fc-acts');face.appendChild(a);
        if(say.textContent||fin||missed[c.i])turn.focus({preventScroll:true});
        function show(){
          var b=el('div','b');c.b.forEach(function(x){var r=el('p');if(x[0])r.appendChild(el('b',null,x[0]+': '));r.appendChild(document.createTextNode(x[1]));b.appendChild(r)});
          d.appendChild(b);say.textContent=b.textContent;clear(a);
          var ok=btn('mkbtn','I knew it',function(){grade(true)});a.appendChild(btn('mkbtn alt','Study again',function(){grade(false)}));a.appendChild(ok);ok.focus({preventScroll:true});
          if(c.from)face.appendChild(link('Read the lesson',L.itemUrl({ref:c.from,p:LS[c.from].p}),'src'));
        }
        function grade(ok){
          q.shift();var o=fc[c.i]||[0,0];
          if(ok){fin++;if(!missed[c.i]){var bx=Math.min(5,o[0]+1);fc[c.i]=[bx,day()+GAP[bx]]}else fc[c.i]=[1,day()+1]}
          else{missed[c.i]=1;fc[c.i]=[0,day()];q.splice(Math.min(q.length,4),0,c)}
          store.set('fc',fc);next();
        }
      }
      function end(){
        clear(box);var k=Object.keys(missed).length;
        var h=el('h2',null,fin>=total?'Session finished':'Session ended');box.appendChild(h);
        box.appendChild(p(plural(fin,'card')+' done.'+(k?' '+plural(k,'card')+' needed another look.':fin?' You knew every one the first time.':'')));
        box.appendChild(acts(btn('mkbtn','Study more',again),btn('mkbtn alt','Choose another deck',home)));focusOn(h);top(box);
      }
      next();
    }
    function mine(){
      var s=stat(own.map(function(c){return c.i}));
      if(own.length){box.appendChild(p(plural(s.n,'card')+' · '+s.due+' due today · '+s.fresh+' not seen yet','note'));box.appendChild(acts(btn('mkbtn','Study my cards',function go(){run(ownDeck(),'My own cards',go)})))}
      var fm=el('form','own'), a=el('textarea'), b=el('textarea');a.rows=2;b.rows=3;a.required=b.required=true;a.maxLength=500;b.maxLength=1000;
      fm.appendChild(el('h2',null,'Add a card'));fm.appendChild(field('Question or term',a));fm.appendChild(field('Answer',b));var ok=el('button','mkbtn','Add card');ok.type='submit';fm.appendChild(ok);
      fm.addEventListener('submit',function(e){e.preventDefault();if(!a.value.trim()||!b.value.trim())return;own.push({i:'own'+Date.now().toString(36),f:a.value.trim(),b:b.value.trim()});store.set('own',own);home();box.querySelector('textarea').focus()});
      box.appendChild(fm);
      if(own.length){box.appendChild(el('h2',null,'My cards'));var ul=el('ul','plain');own.slice().reverse().forEach(function(c){var li=el('li'),d=el('div');d.appendChild(el('b',null,c.f));d.appendChild(el('span',null,c.b));li.appendChild(d);
        var x=btn('linkbtn','Delete',function(){ask('Delete this card?',c.f,'Delete','Keep it',function(){own=own.filter(function(o){return o!==c});delete fc[c.i];store.set('own',own);store.set('fc',fc);home()})});x.setAttribute('aria-label','Delete card: '+c.f);li.appendChild(x);ul.appendChild(li)});box.appendChild(ul)}
    }
    var deep=function(){var d=location.hash.slice(1).split('=').pop();if(LS[d]){grp=LS[d].g;begin([d],LS[d].t);return true}};
    addEventListener('hashchange',deep);
    if(!deep())home();
  }

  // ---- Quick quiz
  function quiz(box){
    var t=TR[myTrack()], pick={}, size=10;(t?t.g:['ge','pe']).forEach(function(g){pick[g]=1});
    function home(){
      clear(box);var fs=el('fieldset','cks');fs.appendChild(el('legend',null,'Parts to include'));
      groupOpts().forEach(function(g){fs.appendChild(check(g[1],!!pick[g[0]],function(on){if(on)pick[g[0]]=1;else delete pick[g[0]];go.disabled=!Object.keys(pick).length}))});
      box.appendChild(fs);box.appendChild(field('Number of questions',select([[5,'5'],[10,'10'],[20,'20'],[30,'30']],size,function(v){size=+v})));
      var go=btn('mkbtn','Start the quiz',start);box.appendChild(acts(go));
    }
    function start(){
      var ks=Object.keys(pick);if(!ks.length)return;
      Promise.all(ks.map(load)).then(function(r){
        // the same share from each part, in random order
        var pools=r.map(function(ls){return shuffle(ls.reduce(function(a,l){return a.concat(l.q.map(function(q){return {q:q.q,o:q.o,a:q.a,x:q.x,t:q.t,fil:l.fil,src:'q:'+l.k}}))},[]))}), list=[], i=0;
        while(list.length<size&&pools.some(function(x){return x.length})){var pl=pools[i++%pools.length];if(pl.length)list.push(pl.pop())}
        shuffle(list);clear(box);
        var h=el('h2',null,'Your quiz'), set=el('div','set'), end=el('div');box.appendChild(h);box.appendChild(set);box.appendChild(end);
        L.practice(set,list,false,{src:function(it){return it.src},onEnd:function(right,n){
          clear(end);end.appendChild(p('You got '+right+' of '+n+' on the first try, or '+Math.round(right/n*100)+'%.'+(right<n?' The rest are saved in your missed questions.':'')));
        }});
        box.appendChild(acts(btn('mkbtn','New quiz',start),btn('mkbtn alt','Change the parts',home)));
        focusOn(h);box.scrollIntoView({behavior:'instant'});
      }).catch(function(){oops(box,start)});
    }
    home();
  }

  // ---- Missed questions
  function missed(box){
    var where={};MAP.groups.forEach(function(g){g.l.forEach(function(l){where['q:'+l.k]={f:g.g,k:l.k,n:g.n+': '+l.t}})});
    Object.keys(MAP.mocks).forEach(function(i){var m=MAP.mocks[i];where['m:'+m.b]={f:m.b,n:m.t,fil:m.fil}});
    var from='';
    function home(){
      var m=store.get('miss')||{}, ks=Object.keys(m).filter(function(k){return where[m[k].s]}), by={};
      clear(box);
      if(!ks.length){box.appendChild(p('Nothing here yet. When you get a question wrong in a practice set, a quick quiz or a mock exam, it is added for you.'));box.appendChild(acts(link('Take a quick quiz',L.itemUrl({ref:'quick-quiz',p:MAP.quiz}),'mkbtn')));return}
      ks.forEach(function(k){by[m[k].s]=(by[m[k].s]||0)+1});if(!by[from])from='';
      box.appendChild(p(plural(ks.length,'question')+' to go over.','note'));
      box.appendChild(field('Show',select([['','All parts ('+ks.length+')']].concat(Object.keys(by).sort().map(function(s){return [s,where[s].n+' ('+by[s]+')']})),from,function(v){from=v})));
      box.appendChild(acts(btn('mkbtn','Practice them',go),btn('mkbtn alt','Clear the list',function(){ask('Clear the list?','All '+plural(ks.length,'missed question')+' will be removed.','Clear the list','Keep it',function(){store.del('miss');home()})})));
    }
    function go(){
      var m=store.get('miss')||{}, ks=Object.keys(m).filter(function(k){return where[m[k].s]&&(!from||m[k].s===from)}).sort(function(a,b){return m[b].n-m[a].n||m[a].d-m[b].d}), files={};
      ks.forEach(function(k){files[where[m[k].s].f]=1});
      var fs=Object.keys(files);
      Promise.all(fs.map(load)).then(function(r){
        var found={}, src;fs.forEach(function(f,i){if(GR[f])r[i].forEach(function(l){l.q.concat(l.post).forEach(function(q){found[L.qid(q)]={it:q,fil:l.fil}})});else{src=where['m:'+f];r[i].forEach(function(q){found[L.qid(q)]={it:q,fil:src.fil}})}});
        // a question that has since been corrected or removed on the site is dropped
        var gone=ks.filter(function(k){return !found[k]});if(gone.length){gone.forEach(function(k){delete m[k]});store.set('miss',m)}
        var list=ks.filter(function(k){return found[k]}).slice(0,20).map(function(k){var f=found[k].it;return {q:f.q,o:f.o,a:f.a,x:f.x,t:f.t,fil:found[k].fil,src:m[k].s}});
        if(!list.length)return home();
        clear(box);var h=el('h2',null,'Try them again'), set=el('div','set');box.appendChild(h);
        box.appendChild(p('A question leaves the list when you get it right on the first try.'+(ks.length-gone.length>20?' Showing 20 at a time.':'')));box.appendChild(set);
        var tries={};
        L.practice(set,list,false,{src:function(it){tries[L.qid(it)]=1;return it.src},onRight:function(it){if(!tries[L.qid(it)])L.missDel(it)}});
        box.appendChild(acts(btn('mkbtn','Back to my list',function(){home();top(box)})));focusOn(h);box.scrollIntoView({behavior:'instant'});
      }).catch(function(){oops(box,go)});
    }
    home();
  }

  // ---- Rating calculator
  function calculator(box){
    var out=el('div','res'), inp={}, spec;out.setAttribute('aria-live','polite');
    function draw(){
      var t=TR[myTrack()]||TR.elem;spec=t.m.length>2;clear(box);
      box.appendChild(field('Your exam',trackSel(function(){draw();box.querySelector('select').focus()})));
      var parts=[['ge','General Education',spec?20:40,['ge-mock']],['pe','Professional Education',spec?40:60,['pe-mock']]];if(spec)parts.push(['sp','Specialization',40,t.m.slice(2)]);
      var row=el('div','frow'), last={};
      parts.forEach(function(x){
        var i=el('input');i.type='number';i.min=0;i.max=100;i.step='any';i.inputMode='decimal';i.value=inp[x[0]]||'';i.addEventListener('input',function(){inp[x[0]]=i.value;calc()});x.i=i;row.appendChild(field(x[1]+' ('+x[2]+'%)',i,'0 to 100'));
        var r=0,n=0,ok=x[3].every(function(m){var l=store.get('last:'+MAP.mocks[m].k);if(!l||l.p!=='ALL')return false;r+=l.r;n+=l.n;return true});if(ok)last[x[0]]=Math.round(r/n*1000)/10;
      });
      box.appendChild(row);
      if(Object.keys(last).length)box.appendChild(btn('linkbtn','Use my last mock exam scores',function(){parts.forEach(function(x){if(last[x[0]]!=null){x.i.value=last[x[0]];inp[x[0]]=x.i.value}});calc()}));
      box.appendChild(out);
      function calc(){
        clear(out);var v=parts.map(function(x){return x.i.value===''?null:+x.i.value}), left=parts.filter(function(x,k){return v[k]==null});
        if(v.some(function(n){return n!=null&&(isNaN(n)||n<0||n>100)})){out.appendChild(p('Scores must be from 0 to 100.'));return}
        if(left.length>1){out.appendChild(p('Fill in your scores to see the result.'));return}
        var sum=0;parts.forEach(function(x,k){if(v[k]!=null)sum+=v[k]*x[2]/100});
        if(left.length){
          var need=Math.max(50,Math.ceil((75-sum)/left[0][2]*1000-1e-9)/10), low=parts.some(function(x,k){return v[k]!=null&&v[k]<50});
          out.appendChild(p(low?'One part is below 50%, so this would not pass, whatever the other score is.':need>100?'With these scores, a 75% average is out of reach. Raise the other part first.':'You need at least '+need+'% in '+left[0][1]+' to pass.'));return}
        sum=Math.round(sum*100)/100;var bad=parts.filter(function(x,k){return v[k]<50}), pass=sum>=75&&!bad.length;
        out.appendChild(el('div','mkscore',sum.toFixed(2)+'%'));
        out.appendChild(p(pass?'This meets the passing rule.':bad.length?'This does not pass, because '+bad.map(function(x){return x[1]}).join(' and ')+' is below 50%.'+(sum<75?' The average is also below 75%.':''):'This does not pass yet. You are '+(75-sum).toFixed(2)+' points short of 75%.',pass?'good':'bad'));
      }
      calc();
    }
    draw();
  }

  // ---- Pre-test and post-review test
  function lessonsScore(r){var a=[0,0];Object.keys(r.by).forEach(function(i){a[0]+=r.by[i][0];a[1]+=r.by[i][1]});return a}
  function pct(a){return Math.round(a[0]/a[1]*100)}
  function when(ms){return new Date(ms).toLocaleDateString('en-PH',{month:'long',day:'numeric',year:'numeric'})}
  function weakOf(r){return Object.keys(r.by).filter(function(i){return LS[i]&&r.by[i][0]/r.by[i][1]<.5})}
  var NAME={pre:'Pre-test',post:'Post-review test'};
  function test(box){
    var T=store.get('test')||{};
    function count(t){return lessonsOf(t).reduce(function(a,l){return a+l.n},0)}
    function home(){
      T=store.get('test')||{};clear(box);var run=store.get('trun'), g=el('div','parts');
      box.appendChild(field('Your exam',trackSel(function(v){home();box.querySelector('select').focus()},true)));
      var t=TR[myTrack()];
      ['pre','post'].forEach(function(w){
        var d=el('div'), r=T[w];d.appendChild(el('h3',null,NAME[w]));
        if(run&&run.w===w&&TR[run.track]){
          d.appendChild(p('You have an unfinished test: '+Object.keys(run.ans).length+' answered.'));
          d.appendChild(acts(btn('mkbtn','Continue',function(){open(w,run)}),btn('mkbtn alt','Erase it',function(){store.del('trun');home()})));
        }else{
          var n=t?count(t):0;
          d.appendChild(p(r?'Taken on '+when(r.d)+': '+lessonsScore(r).join(' of ')+', or '+pct(lessonsScore(r))+'%.':w==='pre'?'Take it before you review.':'Take it when you have finished your review.'));
          if(t)d.appendChild(p(n+' questions, about '+Math.round(n*.9/5)*5+' minutes. No time limit.','note'));
          var b=btn('mkbtn'+(r||w==='post'&&!T.pre?' alt':''),r?'Take it again':'Start the '+NAME[w].toLowerCase(),function(){
            var go=function(){open(w,{w:w,track:myTrack(),ans:{}})};
            if(run)ask('Start a new test?','Your unfinished '+NAME[run.w].toLowerCase()+' will be erased.','Start new','Go back',go);
            else if(r)ask('Take it again?','The questions are the same as before, so a new score may be higher just because you remember them. It will replace the old one.','Take it again','Go back',go);
            else go()});
          b.disabled=!t;d.appendChild(acts(b));
        }
        g.appendChild(d);
      });
      box.appendChild(g);
      if(!t)box.appendChild(p('Choose your exam first, so the tests cover the right parts.','note'));
      if(T.pre||T.post)results();
    }
    function results(){
      var a=T.pre, b=T.post, both=a&&b, one=b||a;
      box.appendChild(el('h2',null,both?'Before and after':'Your '+(a?'pre-test':'post-review test')+' by subject'));
      var ids=Object.keys(one.by).filter(function(i){return LS[i]&&(!both||a.by[i]&&b.by[i])});
      if(both&&a.track!==b.track)box.appendChild(p('You took the two tests for different exams, so only the lessons in both are compared.','note'));
      var tw=el('div','tw'), tb=el('table','cmp'), hr=el('tr'), th=el('thead'), bd=el('tbody');tw.tabIndex=0;tw.setAttribute('role','region');tw.setAttribute('aria-label','Scores');
      (both?['Subject','Before','After','Change']:['Subject','Score']).forEach(function(x){hr.appendChild(el('th',null,x))});th.appendChild(hr);tb.appendChild(th);tb.appendChild(bd);
      var row=function(name,x,y,part){
        var r=el('tr',part?'part':''), s=function(v){return part?pct(v)+'%':v[0]+' of '+v[1]};r.appendChild(el('td',null,name));r.appendChild(el('td','n',s(x)));
        if(y){r.appendChild(el('td','n',s(y)));var d=part?pct(y)-pct(x):y[0]-x[0];r.appendChild(el('td','n'+(d>0?' up':d<0?' down':''),d===0?'Same':(d>0?'+':'−')+Math.abs(d)+(part?' points':'')))}
        bd.appendChild(r)};
      var sum=function(r,ls){return ls.reduce(function(s,i){return [s[0]+r.by[i][0],s[1]+r.by[i][1]]},[0,0])};
      if(ids.length)row('All parts',sum(both?a:one,ids),both?sum(b,ids):null,true);
      MAP.groups.forEach(function(g){var ls=g.l.map(function(l){return l.id}).filter(function(i){return ids.indexOf(i)>=0});if(!ls.length)return;
        row(g.n,sum(both?a:one,ls),both?sum(b,ls):null,true);ls.forEach(function(i){row(LS[i].t,both?a.by[i]:one.by[i],both?b.by[i]:null)})});
      tw.appendChild(tb);box.appendChild(tw);
      var weak=weakOf(one);box.appendChild(el('h2',null,'What to review next'));
      if(weak.length){box.appendChild(p('You got fewer than half of the questions right in these lessons:'));var ul=el('ul');weak.forEach(function(i){var li=el('li');li.appendChild(link(LS[i].t,L.itemUrl({ref:i,p:LS[i].p})));ul.appendChild(li)});box.appendChild(ul)}
      else box.appendChild(p('You got at least half of the questions right in every lesson. Mock exams will show finer gaps.'));
      var ac=acts();if(!b)ac.appendChild(link(store.get('plan')?'Open my plan':'Make a plan from this result',L.itemUrl({ref:'study-planner',p:MAP.planner}),'mkbtn'));else ac.appendChild(link('Take a mock exam',L.itemUrl({ref:'mock-exams',p:MAP.mock}),'mkbtn'));
      ac.appendChild(btn('mkbtn alt','Reset both tests',function(){ask('Reset both tests?','Your pre-test and post-review test scores will be erased.','Reset','Keep them',function(){store.del('test');store.del('trun');home();top(box)})}));box.appendChild(ac);
      box.appendChild(p('These scores are a progress check. They do not predict your LET rating.','note'));
    }
    function open(w,run){
      var t=TR[run.track], ls=lessonsOf(t);
      Promise.all(t.g.map(load)).then(function(r){
        var by={}, qs=[];r.forEach(function(x){x.forEach(function(l){by[l.id]=l})});
        ls.forEach(function(l){by[l.id][w].forEach(function(q){qs.push({q:q,l:l.id,fil:by[l.id].fil,g:l.g,k:'q:'+l.k,id:L.qid(q)})})});
        store.set('trun',run);clear(box);
        var h=el('h2',null,NAME[w]), c=el('p','note'), g='', nodes=[];c.setAttribute('aria-live','polite');box.appendChild(h);
        box.appendChild(p('If you don\'t know an answer, leave it blank instead of guessing, so your result shows what to review. Answers are shown at the end.'));
        var upd=function(){c.textContent=qs.filter(function(x){return x.id in run.ans}).length+' of '+qs.length+' answered. Saved as you go.'};
        qs.forEach(function(x,n){
          if(x.g!==g){g=x.g;box.appendChild(el('h3',null,GR[g].n))}
          var d=el('div','q'), o=el('div','opts');if(x.fil)d.lang='fil';d.appendChild(el('div','n',(x.fil?'Aytem ':'Item ')+(n+1)));d.appendChild(el('p',null,x.q.q));
          x.q.o.forEach(function(s,j){var b=btn(null,s,function(){if(run.ans[x.id]===j)delete run.ans[x.id];else run.ans[x.id]=j;all('button',o).forEach(function(y,k){y.setAttribute('aria-pressed',run.ans[x.id]===k?'true':'false')});upd();store.set('trun',run)});b.setAttribute('aria-pressed',run.ans[x.id]===j?'true':'false');o.appendChild(b)});
          d.appendChild(o);box.appendChild(d);nodes.push(d);
        });
        upd();box.appendChild(c);
        box.appendChild(acts(btn('mkbtn','Finish and see my result',function(){
          var left=qs.filter(function(x){return !(x.id in run.ans)}).length;
          if(left)ask(plural(left,'question')+' left blank','Blank answers count as not yet known. That is fine if you did not know them.','Finish','Go back',function(){done()});else done();
        }),btn('mkbtn alt','Save and leave',function(){home();top(box)})));
        focusOn(h);box.scrollIntoView({behavior:'instant'});
        function done(){
          var res={d:Date.now(),track:run.track,by:{}};
          qs.forEach(function(x){var s=res.by[x.l]=res.by[x.l]||[0,0];s[1]++;if(run.ans[x.id]===x.q.a)s[0]++;else L.missAdd(x.k,x.q)});
          T=store.get('test')||{};T[w]=res;store.set('test',T);store.del('trun');if(w==='post')L.planDone('progress-test');
          home();
          var rv=el('details','weak');rv.appendChild(el('summary',null,'See the answers and explanations'));
          qs.forEach(function(x,n){var ok=run.ans[x.id]===x.q.a, d=el('div','rv '+(ok?'ok':'no'));if(x.fil)d.lang='fil';var q=el('p');q.appendChild(el('b',null,(n+1)+'. '));q.appendChild(document.createTextNode(x.q.q));d.appendChild(q);
            if(!ok)d.appendChild(el('p','yours',(x.fil?'Sagot mo: ':'Your answer: ')+(x.id in run.ans?x.q.o[run.ans[x.id]]:x.fil?'wala':'none')));d.appendChild(el('p','key',(ok?(x.fil?'Tama. ':'Correct. '):(x.fil?'Tamang sagot: ':'Answer: '))+x.q.o[x.q.a]));d.appendChild(el('p',null,x.q.x));rv.appendChild(d)});
          box.appendChild(rv);
          var h2=box.querySelector('h2');focusOn(h2);h2.scrollIntoView({behavior:'instant'});
        }
      }).catch(function(){oops(box,function(){open(w,run)})});
    }
    home();
  }

  // ---- Move my progress: a file the reader carries to another device. Nothing is uploaded.
  var KEEP=/^(me|fc|fcg|own|miss|plan|test|trun|(done|last|run):[\w-]{1,20})$/;
  function move(box){
    function gather(){var d={};try{for(var i=0;i<localStorage.length;i++){var k=localStorage.key(i);if(k.indexOf('let:')===0&&KEEP.test(k.slice(4)))d[k.slice(4)]=store.get(k.slice(4))}}catch(e){}return d}
    function about(d){
      var n=function(o){return o?Object.keys(o).length:0}, a=[];
      if(d.plan&&d.plan.items)a.push('a study plan');if(n(d.fc))a.push(plural(n(d.fc),'studied card'));if(d.own&&d.own.length)a.push(plural(d.own.length,'card')+' of your own');
      if(n(d.miss))a.push(plural(n(d.miss),'missed question'));var m=Object.keys(d).filter(function(k){return /^(last|run|done):/.test(k)}).length;if(m)a.push(plural(m,'practice or mock result'));if(d.test)a.push('your pre-test or post-review test');
      return a.length?a.join(', ').replace(/, ([^,]*)$/,' and $1'):'';
    }
    // only the shapes this site writes, so a file from someone else can't add anything unexpected
    function clean(s){
      var f;try{f=JSON.parse(s)}catch(e){return null}
      if(!f||f.app!=='let-reviewer'||f.v!==1||typeof f.data!=='object'||!f.data)return null;
      var out={};Object.keys(f.data).forEach(function(k){if(KEEP.test(k)&&f.data[k]!=null)out[k]=f.data[k]});
      var str=function(x,n){return typeof x==='string'&&x.length<=n}, obj=function(x){return x&&typeof x==='object'&&!Array.isArray(x)}, day=/^\d{4}-\d\d-\d\d$/, num=function(x){return typeof x==='number'&&isFinite(x)};
      var pl=out.plan;
      if(pl&&!(obj(pl)&&obj(pl.o)&&/^\d\d:\d\d$/.test(pl.time)&&TR[pl.o.track]&&day.test(pl.o.end)&&day.test(pl.o.start)&&Array.isArray(pl.o.days)&&pl.o.days.every(function(w){return w>=0&&w<7})&&num(pl.o.wd)&&num(pl.o.we)&&num(pl.o.remind)&&Array.isArray(pl.o.weak)&&Array.isArray(pl.items)&&pl.items.length<3000&&
        pl.items.every(function(x){return obj(x)&&str(x.x,300)&&str(x.t,10)&&day.test(x.d)&&num(x.m)&&(!x.ref||str(x.ref,60)&&/^[\w=-]+$/.test(x.ref)&&str(x.p,120)&&/^[a-z0-9\/-]+(#[\w-]+)?$/.test(x.p))})))delete out.plan;
      if(out.own&&!(Array.isArray(out.own)&&out.own.every(function(c){return obj(c)&&str(c.i,40)&&str(c.f,500)&&str(c.b,1000)})))delete out.own;
      if(out.fc&&!(obj(out.fc)&&Object.keys(out.fc).every(function(k){var c=out.fc[k];return Array.isArray(c)&&num(c[0])&&num(c[1])})))delete out.fc;
      if(out.miss&&!(obj(out.miss)&&Object.keys(out.miss).every(function(k){var c=out.miss[k];return obj(c)&&str(c.s,30)&&num(c.n)&&num(c.d)})))delete out.miss;
      var tr=function(r){return !r||obj(r)&&TR[r.track]&&num(r.d)&&obj(r.by)&&Object.keys(r.by).every(function(i){var c=r.by[i];return Array.isArray(c)&&num(c[0])&&num(c[1])&&c[1]>0})};
      if(out.test&&!(obj(out.test)&&tr(out.test.pre)&&tr(out.test.post)))delete out.test;
      if(out.trun&&!(obj(out.trun)&&NAME[out.trun.w]&&TR[out.trun.track]&&obj(out.trun.ans)))delete out.trun;
      Object.keys(out).forEach(function(k){var v=out[k];
        if(/^run:/.test(k)&&!(obj(v)&&Array.isArray(v.sel)&&v.sel.every(function(i){return num(i)})&&obj(v.ans)&&(v.left==null||num(v.left))))delete out[k];
        if(/^(last|done):/.test(k)&&!(obj(v)&&num(v.r)&&num(v.n)&&v.n>0))delete out[k];
        if((k==='me'||k==='fcg')&&!str(v,10))delete out[k]});
      return {data:out,at:num(f.at)?f.at:0};
    }
    function text(d){return JSON.stringify({app:'let-reviewer',v:1,at:Date.now(),data:d})}
    function home(msg){
      clear(box);var d=gather(), has=about(d), m=p(msg||'','note');m.setAttribute('role','status');
      if(msg)box.appendChild(m);
      box.appendChild(el('h2',null,'1. On this device'));
      if(!has)box.appendChild(p('There is no progress saved in this browser yet.'));
      else{
        box.appendChild(p('Saved here: '+has+'.'));
        var file=function(){return new File([text(d)],'let-reviewer-progress.txt',{type:'text/plain'})}, a=acts(btn('mkbtn','Download my progress',function(){var u=URL.createObjectURL(file()), x=link('',u);x.download='let-reviewer-progress.txt';document.body.appendChild(x);x.click();x.remove();setTimeout(function(){URL.revokeObjectURL(u)},6e4)}));
        try{if(navigator.canShare&&navigator.canShare({files:[file()]}))a.appendChild(btn('mkbtn alt','Send it to my other device',function(){navigator.share({files:[file()],title:'My LET review progress'}).catch(function(){})}))}catch(e){}
        box.appendChild(a);
      }
      box.appendChild(el('h2',null,'2. On the other device'));
      box.appendChild(p('Open this same page there and choose the file.'));
      var i=el('input');i.type='file';i.accept='.txt,.json,text/plain,application/json';box.appendChild(field('Progress file',i));
      var err=p('','bad');err.setAttribute('role','alert');box.appendChild(err);
      i.addEventListener('change',function(){
        var f=i.files[0];err.textContent='';if(!f)return;if(f.size>5e6){err.textContent='This is not a progress file from this site.';return}
        f.text().then(function(s){
          var c=clean(s), what=c&&about(c.data);if(!what){err.textContent='This is not a progress file from this site, or it is empty.';i.value='';return}
          var go=function(){
            Object.keys(gather()).forEach(function(k){store.del(k)});Object.keys(c.data).forEach(function(k){store.set(k,c.data[k])});
            home(Object.keys(c.data).every(function(k){return store.get(k)!=null})?'Done. This device now has '+what+'.':'Some of it could not be saved, because this browser is blocking storage or has no space left.');top(box)};
          var old=about(gather());
          ask('Use this progress here?','The file has '+what+(c.at?', saved on '+when(c.at):'')+'.'+(old?' It will replace what is on this device now: '+old+'.':''),'Use it','Cancel',go,function(){i.value=''});
        });
      });
    }
    home();
  }

  // ---- Study planner
  var DAY=['Sun','Mon','Tue','Wed','Thu','Fri','Sat'], FULL=['Sunday','Monday','Tuesday','Wednesday','Thursday','Friday','Saturday'];
  function D(s){return new Date(s+'T12:00')}
  function addDays(s,n){var d=D(s);d.setDate(d.getDate()+n);return ymd(d)}
  function nice(s,o){return D(s).toLocaleDateString('en-PH',o||{weekday:'short',month:'short',day:'numeric'})}
  function hrs(m){var h=Math.round(m/30)/2;return h<1?m+' minutes':h+(h===1?' hour':' hours')}
  var PRESET={
    steady:{n:'Steady',d:'Monday to Saturday, 1 hour a day, 1.5 on Saturday',days:[1,2,3,4,5,6],wd:60,we:90},
    weekend:{n:'Weekends only',d:'Saturday and Sunday, 3 hours a day',days:[0,6],wd:60,we:180},
    light:{n:'A little every day',d:'Seven days a week, 45 minutes a day',days:[0,1,2,3,4,5,6],wd:45,we:45},
    full:{n:'Full-time review',d:'Monday to Saturday, 3 hours a day',days:[1,2,3,4,5,6],wd:180,we:180}};
  function units(o){
    var t=TR[o.track], u=[], n=0, weak=o.weak||[];
    var parts=t.g.map(function(g){return GR[g].l.filter(function(l){return t.x.indexOf(l.id)<0})});
    // Professional Education first, then General Education, then the major, as in the 12-week plan
    var seq=[parts[1],parts[0]].concat(parts.slice(2)).map(function(ls){return ls.slice().sort(function(a,b){return (weak.indexOf(b.id)>=0)-(weak.indexOf(a.id)>=0)})}), ls=[];
    if(o.order==='mix'){var len=seq.map(function(x){return x.length}), at=[];seq.forEach(function(s,i){s.forEach(function(l,j){at.push([(j+.5)/len[i],i,l])})});ls=at.sort(function(a,b){return a[0]-b[0]||a[1]-b[1]}).map(function(x){return x[2]})}
    else seq.forEach(function(s){ls=ls.concat(s)});
    ls.forEach(function(l){u.push({t:'lesson',ref:l.id,p:l.p,x:l.t,m:40});if(++n%6===0)u.push({t:'review',ref:'missed',p:MAP.missed,x:'Go over your missed questions',m:20})});
    if(o.second!=='none')ls.forEach(function(l){if(o.second==='all'||weak.indexOf(l.id)>=0)u.push({t:'again',ref:'flashcards='+l.id,p:MAP.cards+'#'+l.id,x:'Second look: '+l.t,m:20})});
    if(o.mocks!==false){t.m.forEach(function(m){u.push({t:'mock',ref:m,p:MAP.mocks[m].p,x:MAP.mocks[m].t,m:MAP.mocks[m].m})});u.push({t:'mock',ref:'progress-test',p:MAP.test,x:'Post-review test',m:45})}
    return u;
  }
  function key(x){return x.t+'|'+(x.ref||x.x)+'|'+(x.s||'')}
  // Puts the sessions on the study days, in order and evenly. Returns how much longer each day must be when time is short.
  function place(us,o,from){
    var last=o.exam?addDays(o.end,-2):o.end, days=[], cap=0, d=from;
    for(var i=0;d<=last&&i<800;i++,d=addDays(from,i)){var w=D(d).getDay();if(o.days.indexOf(w)>=0){var c=w===0||w===6?o.we:o.wd;days.push({d:d,c:c});cap+=c}}
    if(!days.length)return null;
    var big=Math.max.apply(null,days.map(function(x){return x.c})), need=us.reduce(function(a,x){return a+x.m},0), res=null, k=Math.max(1,need/cap), tries=[[1,1],[1,.93],[1,.86],[1,.75],[1,.6],[1,0]];   // [longer days, how evenly to spread]
    for(i=0;i<60;i++)tries.push([k*Math.pow(1.05,i),0]);
    for(var t=0;t<tries.length&&!res;t++){
      var f=tries[t][0], pace=tries[t][1], q=[];if(f<k-1e-9)continue;
      us.forEach(function(x){
        var lim=Math.max(30,big*f), n=x.t==='mock'&&!x.s&&x.m>lim*1.05?Math.ceil(x.m/lim):1;
        for(var j=1;j<=n;j++)q.push({t:x.t,ref:x.ref,p:x.p,x:x.x+(n>1?', sitting '+j+' of '+n:''),s:n>1?j+'/'+n:x.s||'',m:Math.round(x.m/n)});
      });
      var got=[], cum=0, sum=0, qi=0;
      days.forEach(function(y){
        cum+=y.c;var ld=0,room=y.c*f;
        while(qi<q.length){var z=q[qi];if(pace&&qi&&sum+z.m/2>need*cum/cap/pace+.01)break;if(ld+z.m>room*1.05&&!(ld===0&&z.m<=room*1.4))break;z.d=y.d;got.push(z);ld+=z.m;sum+=z.m;qi++}
        y.ld=ld;
      });
      if(qi===q.length)res={items:got,f:f};
    }
    if(!res||days.some(function(y){return y.ld>720}))return null;
    days.forEach(function(y){if(!y.ld)res.items.push({t:'review',ref:'flashcards',p:MAP.cards,x:'Flashcards due today',s:y.d,m:15,d:y.d})});
    if(o.exam)res.items.push({t:'rest',ref:'exam-day',p:MAP.guide,x:'Rest, and prepare your exam-day kit',s:'',m:30,d:addDays(o.end,-1)});
    res.items.sort(function(a,b){return a.d<b.d?-1:a.d>b.d?1:0});
    res.need=need;res.cap=cap;res.days=days.length;return res;
  }
  function planner(box){
    var today=ymd(new Date()), exams=MAP.exams.filter(function(e){return e.d>addDays(today,3)}), plan=store.get('plan');
    if(plan&&!plan.items)plan=null;
    function defaults(){
      var weak=[];MAP.groups.forEach(function(g){g.l.forEach(function(l){var r=store.get('done:'+l.k);if(r&&r.r/r.n<.7)weak.push(l.id)})});
      var pre=(store.get('test')||{}).pre;if(pre)weakOf(pre).forEach(function(i){if(weak.indexOf(i)<0)weak.push(i)});
      return {track:myTrack()||'',end:exams.length?exams[0].d:addDays(today,60),exam:exams.length?exams[0].id:'',start:today,preset:'steady',days:PRESET.steady.days.slice(),wd:60,we:90,time:'19:00',remind:30,order:'part',second:'weak',weak:weak,mocks:true};
    }
    function form(o,editing){
      clear(box);var out=el('div','res'), h=el('h2',null,editing?'Change your plan':'Make your plan');out.setAttribute('aria-live','polite');box.appendChild(h);if(editing)focusOn(h);
      if(!editing&&!(store.get('test')||{}).pre){var tp=el('div','tip');tp.appendChild(document.createTextNode('Not sure where you are weak? '));tp.appendChild(link('Take the pre-test first',L.itemUrl({ref:'progress-test',p:MAP.test})));tp.appendChild(document.createTextNode('. It takes about 45 minutes, and the planner will give your weak lessons more time.'));box.appendChild(tp)}
      var weakBox=el('details','weak'), dayBtns=[], pre={}, wd, we, dates=el('div','frow');
      // 1. exam
      box.appendChild(field('Which exam are you taking?',trackSel(function(v){o.track=v;o.weak=o.weak.filter(function(i){return v&&lessonsOf(TR[v]).some(function(l){return l.id===i})});weak();calc()},true)));
      // 2. dates
      box.appendChild(field('Finish by',select(exams.map(function(e){return [e.id,e.label]}).concat([['','My own date']]),o.exam||'',function(v){var e=exams.filter(function(x){return x.id===v})[0];o.exam=v;if(e)o.end=e.d;drawDates();calc()})));
      function date(label,k,min){var i=el('input');i.type='date';i.min=min;i.value=o[k];i.addEventListener('change',function(){o[k]=i.value;calc()});return field(label,i)}
      function drawDates(){clear(dates);dates.appendChild(date('Start on','start',today));if(!o.exam)dates.appendChild(date('Finish on','end',today))}
      drawDates();box.appendChild(dates);
      // 3. presets
      var fs=el('fieldset');fs.appendChild(el('legend',null,'How do you want to study?'));var pg=el('div','presets');
      Object.keys(PRESET).forEach(function(k){var x=PRESET[k],b=btn('preset',null,function(){o.preset=k;o.days=x.days.slice();o.wd=x.wd;o.we=x.we;sync();calc()});b.appendChild(el('b',null,x.n));b.appendChild(el('span',null,x.d));pre[k]=b;pg.appendChild(b)});
      fs.appendChild(pg);box.appendChild(fs);
      // 4. days and time
      var df=el('fieldset'), dg=el('div','days');df.appendChild(el('legend',null,'Study days'));
      [1,2,3,4,5,6,0].forEach(function(w){var b=btn('pill',DAY[w],function(){var i=o.days.indexOf(w);if(i>=0)o.days.splice(i,1);else o.days.push(w);custom()});b.setAttribute('aria-label',FULL[w]);b.w=w;dayBtns.push(b);dg.appendChild(b)});df.appendChild(dg);box.appendChild(df);
      var MIN=[30,45,60,75,90,120,150,180,240,300].map(function(m){return [m,m<60?m+' minutes':hrsL(m)]}), row=el('div','frow');
      function hrsL(m){var h=m/60|0,r=m%60;return h+(h>1?' hours':' hour')+(r?' '+r+' minutes':'')}
      wd=select(MIN,o.wd,function(v){o.wd=+v;custom()});we=select(MIN,o.we,function(v){o.we=+v;custom()});
      row.appendChild(field('Time on a weekday',wd));row.appendChild(field('Time on a weekend day',we));
      var tm=el('input');tm.type='time';tm.value=o.time;tm.addEventListener('change',function(){if(tm.value)o.time=tm.value});row.appendChild(field('Study time starts at',tm));
      row.appendChild(field('Remind me',select([[0,'At the start'],[10,'10 minutes before'],[30,'30 minutes before'],[60,'1 hour before']],o.remind,function(v){o.remind=+v})));box.appendChild(row);
      function custom(){o.preset='';sync();calc()}
      function sync(){Object.keys(pre).forEach(function(k){pre[k].setAttribute('aria-pressed',o.preset===k?'true':'false')});dayBtns.forEach(function(b){b.setAttribute('aria-pressed',o.days.indexOf(b.w)>=0?'true':'false')});wd.value=o.wd;we.value=o.we}
      // 5. options
      var r2=el('div','frow'), sec;r2.appendChild(field('Order',select([['part','One part at a time'],['mix','Mix the parts']],o.order,function(v){o.order=v;calc()})));
      sec=select([['weak','My weak lessons only'],['all','Every lesson'],['none','No second look']],o.second,function(v){o.second=v;calc()});r2.appendChild(field('Second look at lessons',sec));box.appendChild(r2);
      box.appendChild(check('Include the mock exams and the post-review test',o.mocks!==false,function(on){o.mocks=on;calc()}));
      function weak(){
        clear(weakBox);weakBox.hidden=!o.track;if(!o.track)return;
        weakBox.appendChild(el('summary',null,'Mark your weak lessons'+(o.weak.length?' ('+o.weak.length+' marked)':'')));
        weakBox.appendChild(p('Marked lessons come first in their part and get a second look. We marked the ones where your practice or pre-test score was low.','note'));
        TR[o.track].g.forEach(function(g){var f=el('fieldset','cks');f.appendChild(el('legend',null,GR[g].n));GR[g].l.forEach(function(l){if(TR[o.track].x.indexOf(l.id)>=0)return;f.appendChild(check(l.t,o.weak.indexOf(l.id)>=0,function(on){o.weak=o.weak.filter(function(i){return i!==l.id});if(on)o.weak.push(l.id);weakBox.querySelector('summary').textContent='Mark your weak lessons'+(o.weak.length?' ('+o.weak.length+' marked)':'');calc()}))});weakBox.appendChild(f)});
      }
      weak();box.appendChild(weakBox);
      box.appendChild(out);
      var go=btn('mkbtn',editing?'Save the changes':'Make my plan',save);box.appendChild(acts(go,editing?btn('mkbtn alt','Cancel',function(){show()}):null));
      var made=null;
      function fix(t,fn){return btn('pill',t,function(){fn();o.preset='';sync();sec.value=o.second;calc()})}
      function calc(){
        clear(out);made=null;go.disabled=true;
        var from=o.start<today||!o.start?today:o.start;
        if(!o.track)return out.appendChild(p('Choose your exam to see how the plan fits.'));
        if(!o.days.length)return out.appendChild(p('Choose at least one study day.'));
        if(!o.end||o.end<from)return out.appendChild(p('The finish date must be after the start date.'));
        var us=units(o), r=place(us,o,from);
        if(!r)return out.appendChild(p('There is not enough time between these dates. Choose a later finish date, an earlier start or more study days.'));
        made=r;go.disabled=false;
        var nl=us.filter(function(x){return x.t==='lesson'}).length, nm=us.filter(function(x){return x.t==='mock'&&x.ref!=='progress-test'}).length, ends=r.items.filter(function(x){return x.t!=='review'&&x.t!=='rest'}).pop().d;
        out.appendChild(el('h3',null,r.f>1.6?'This is a very tight plan':r.f>1.02?'This is a tight plan':'This plan fits'));
        out.appendChild(p(plural(nl,'lesson')+(nm?', '+plural(nm,'mock exam')+' and the post-review test':'')+' need about '+hrs(r.need)+'. You have '+plural(r.days,'study day')+' with about '+hrs(r.cap)+'. Your last session is on '+nice(ends,{weekday:'long',month:'long',day:'numeric'})+'.'));
        var sg=el('div','sug'), up5=function(m){return Math.min(300,MIN.map(function(x){return x[0]}).filter(function(x){return x>=m*r.f*.98})[0]||300)};
        if(r.f>1.02){
          out.appendChild(p('To finish on time, study about '+Math.round(r.f*100-100)+'% longer each day than you chose. Or try one of these:'));
          if(up5(o.wd)>o.wd||up5(o.we)>o.we)sg.appendChild(fix('Study longer each day',function(){var a=up5(o.wd),b=up5(o.we);o.wd=a;o.we=b}));
          if(o.days.length<7)sg.appendChild(fix('Add a study day',function(){[0,6,5,4,3,2,1].some(function(w){if(o.days.indexOf(w)<0){o.days.push(w);return true}})}));
          if(o.second==='all')sg.appendChild(fix('Second look at weak lessons only',function(){o.second='weak'}));
          else if(o.second==='weak'&&o.weak.length)sg.appendChild(fix('Skip the second looks',function(){o.second='none'}));
        }else if(r.need<r.cap*.6&&o.second!=='all'){
          out.appendChild(p('You have time to spare. Days with no lesson are for flashcards. You could also:'));
          sg.appendChild(fix('Take a second look at every lesson',function(){o.second='all'}));
        }
        if(sg.firstChild)out.appendChild(sg);
      }
      function save(){
        if(!made)return;var old={}, own=[];
        if(plan)plan.items.forEach(function(x){if(x.t==='own')own.push(x);else if(x.done)old[key(x)]=x});
        var items=made.items.map(function(x){var k=key(x);if(old[k]){x.done=old[k].done;delete old[k]}return x}).concat(own);
        plan={v:1,o:o,time:o.time,items:items};put();show();top(box);
        if(!store.get('plan'))box.insertBefore(p('Your browser is blocking storage, so this plan will be gone when you leave the page. Download the calendar file to keep it.','warn'),box.firstChild);
      }
      sync();calc();
    }
    function put(){plan.items.sort(function(a,b){return a.d<b.d?-1:a.d>b.d?1:0});store.set('plan',plan)}
    function line(x){
      var li=el('li',x.done?'done':''), c=el('input');c.type='checkbox';c.checked=!!x.done;c.setAttribute('aria-label','Done: '+x.x);
      c.addEventListener('change',function(){x.done=c.checked?ymd(new Date()):0;put();li.className=x.done?'done':'';head()});
      var d=el('div'), u=L.itemUrl(x);d.appendChild(u?link(x.x,u):el('span','t',x.x));d.appendChild(el('small',null,x.m+' min'));
      li.appendChild(c);li.appendChild(d);
      var mv=btn('linkbtn','Move',function(){
        if(li.querySelector('.mv')){li.querySelector('.mv').remove();return}
        var w=el('div','mv'), i=el('input');i.type='date';i.value=x.d;i.min=today;i.setAttribute('aria-label','New date for '+x.x);
        w.appendChild(i);w.appendChild(btn('pill','Save',function(){if(i.value){x.d=i.value;put();show(true)}}));
        if(x.t==='own')w.appendChild(btn('linkbtn','Delete',function(){plan.items=plan.items.filter(function(y){return y!==x});put();show(true)}));
        li.appendChild(w);i.focus();
      });mv.setAttribute('aria-label','Move '+x.x);li.appendChild(mv);return li;
    }
    var headBox;
    function head(){
      clear(headBox);var core=plan.items.filter(function(x){return x.t!=='review'&&x.t!=='rest'}), fin=core.filter(function(x){return x.done}).length;
      var late=plan.items.filter(function(x){return x.d<today&&!x.done&&x.t!=='review'&&x.t!=='rest'}), left=Math.round((D(plan.o.end)-D(today))/864e5);
      headBox.appendChild(p(fin+' of '+core.length+' sessions done · '+(left>0?plural(left,'day')+' to '+nice(plan.o.end,{month:'long',day:'numeric',year:'numeric'}):left===0?'Today is your finish date':'Your finish date has passed'),'note'));
      var m=el('div','mkmeter'), f=el('i');f.style.width=(core.length?fin/core.length*100:0)+'%';m.appendChild(f);headBox.appendChild(m);
      if(late.length&&left>0){var w=el('div','tip');w.appendChild(p(plural(late.length,'session')+' overdue. You can spread what is left over the days that remain.'));w.appendChild(acts(btn('mkbtn','Fit it in from today',replan)));headBox.appendChild(w)}
    }
    function replan(){
      plan.items.forEach(function(x){if(x.t==='own'&&!x.done&&x.d<today)x.d=today});
      var keep=plan.items.filter(function(x){return x.done||x.t==='own'}), us=[], seen={};
      plan.items.filter(function(x){return !x.done&&x.t!=='own'&&x.t!=='rest'&&!(x.t==='review'&&x.ref==='flashcards')}).forEach(function(x){us.push({t:x.t,ref:x.ref,p:x.p,x:x.x,s:x.s,m:x.m})});
      var r=us.length&&place(us,plan.o,today);
      if(!r)return ask('There are no study days left','Choose a later finish date or more study days.','Change my plan','Not now',function(){form(copy(plan.o),true)});
      plan.items=keep.concat(r.items);put();show();
      if(r.f>1.02)headBox.appendChild(p('This is tight: about '+Math.round(r.f*100-100)+'% more time each day than you planned.','note'));
    }
    function copy(o){return JSON.parse(JSON.stringify(o))}
    function show(stay){
      var y=scrollY, open=stay?all('details.wk',box).filter(function(d){return d.open}).map(function(d){return d.dataset.k}):null;
      clear(box);var h=el('h2',null,'Your plan');box.appendChild(h);if(!stay)focusOn(h);
      box.appendChild(p(TR[plan.o.track]?TR[plan.o.track].n:'','note'));
      headBox=el('div');box.appendChild(headBox);head();
      var now=plan.items.filter(function(x){return x.d===today}), late=plan.items.filter(function(x){return x.d<today&&!x.done&&x.t!=='review'&&x.t!=='rest'});
      box.appendChild(el('h3',null,'Today, '+nice(today,{weekday:'long',month:'long',day:'numeric'})));
      if(now.length){var ul=el('ul','tasks');now.forEach(function(x){ul.appendChild(line(x))});box.appendChild(ul)}else box.appendChild(p('No session today.'));
      if(late.length){var ld=el('details','wk');ld.dataset.k='late';ld.open=!!(open&&open.indexOf('late')>=0);ld.appendChild(el('summary',null,'Overdue ('+late.length+')'));var lu=el('ul','tasks');late.forEach(function(x){lu.appendChild(line(x))});ld.appendChild(lu);box.appendChild(ld)}
      cal();
      box.appendChild(el('h3',null,'The whole plan'));
      var wks={}, order=[];plan.items.forEach(function(x){var d=D(x.d), k=addDays(x.d,-((d.getDay()+6)%7));if(!wks[k]){wks[k]=[];order.push(k)}wks[k].push(x)});
      var first=order.filter(function(k){return addDays(k,6)>=today})[0];
      order.forEach(function(k){
        var w=wks[k], d=el('details','wk'), dn=w.filter(function(x){return x.done}).length;d.dataset.k=k;d.open=open?open.indexOf(k)>=0:k===first;
        d.appendChild(el('summary',null,nice(k,{month:'short',day:'numeric'})+' to '+nice(addDays(k,6),{month:'short',day:'numeric'})+' · '+dn+' of '+w.length+' done'));
        var cur='', ul;w.forEach(function(x){if(x.d!==cur){cur=x.d;d.appendChild(el('h4',null,nice(cur)));ul=el('ul','tasks');d.appendChild(ul)}ul.appendChild(line(x))});box.appendChild(d);
      });
      var fm=el('form','own'), t=el('input'), dt=el('input'), mn=select([[15,'15 minutes'],[30,'30 minutes'],[45,'45 minutes'],[60,'1 hour'],[120,'2 hours']],30), row=el('div','frow');
      t.type='text';t.required=true;t.maxLength=120;dt.type='date';dt.required=true;dt.value=today;dt.min=today;fm.appendChild(el('h3',null,'Add your own session'));
      row.appendChild(field('What',t));row.appendChild(field('Date',dt));row.appendChild(field('How long',mn));fm.appendChild(row);var ok=el('button','mkbtn alt','Add to my plan');ok.type='submit';fm.appendChild(ok);
      fm.addEventListener('submit',function(e){e.preventDefault();if(!t.value.trim())return;plan.items.push({t:'own',x:t.value.trim(),s:Date.now().toString(36),m:+mn.value,d:dt.value});put();show(true)});box.appendChild(fm);
      box.appendChild(acts(btn('mkbtn alt','Change my plan',function(){form(copy(plan.o),true);top(box)}),btn('mkbtn alt','Delete my plan',function(){ask('Delete your plan?','Your sessions and check marks will be erased. Events already in your calendar stay there.','Delete it','Keep it',function(){store.del('plan');store.del('notify');plan=null;form(defaults());top(box)})})));
      if(stay)window.scrollTo({top:y,behavior:'instant'});
    }

    // ---- Calendar and reminders
    function byDay(){var m={}, a=[];plan.items.forEach(function(x){if(x.done||x.d<today)return;if(!m[x.d]){m[x.d]=[];a.push(x.d)}m[x.d].push(x)});return a.sort().map(function(d){return {d:d,items:m[d],m:m[d].reduce(function(s,x){return s+x.m},0)}})}
    function stamp(d,time,plus){var x=new Date(d+'T'+time);x.setMinutes(x.getMinutes()+(plus||0));return ymd(x).replace(/-/g,'')+'T'+('0'+x.getHours()).slice(-2)+('0'+x.getMinutes()).slice(-2)+'00'}
    function here(){return location.href.split('#')[0]}
    function ics(dates){
      var out=['BEGIN:VCALENDAR','VERSION:2.0','PRODID:-//Balitang Panalo//LET Study Planner//EN','CALSCALE:GREGORIAN','METHOD:PUBLISH','X-WR-CALNAME:LET study plan'], now=new Date().toISOString().replace(/[-:]|\.\d+/g,'');
      var esc=function(s){return s.replace(/([\\;,])/g,'\\$1').replace(/\n/g,'\\n')};
      var add=function(l){ // lines are at most 75 bytes
        var cur='', n=0;Array.from(l).forEach(function(ch){var b=unescape(encodeURIComponent(ch)).length;if(n+b>73){out.push(cur);cur=' ';n=1}cur+=ch;n+=b});out.push(cur)};
      var ev=function(uid,start,end,title,text,alarms){add('BEGIN:VEVENT');add('UID:'+uid+'@let-reviewer.balita.dunong.org');add('DTSTAMP:'+now);add(start);add(end);add('SUMMARY:'+esc(title));add('DESCRIPTION:'+esc(text));add('URL:'+here());alarms.forEach(function(a){add('BEGIN:VALARM');add('ACTION:DISPLAY');add('DESCRIPTION:'+esc(title));add('TRIGGER:'+a);add('END:VALARM')});add('END:VEVENT')};
      byDay().forEach(function(y){ev('plan-'+y.d,'DTSTART:'+stamp(y.d,plan.time),'DTEND:'+stamp(y.d,plan.time,y.m),'LET review: '+y.items[0].x+(y.items.length>1?' and '+(y.items.length-1)+' more':''),y.items.map(function(x){return '- '+x.x+' ('+x.m+' min)'}).join('\n')+'\n\nMy plan: '+here(),[plan.o.remind?'-PT'+plan.o.remind+'M':'PT0M'])});
      var e=MAP.exams.filter(function(x){return x.id===plan.o.exam})[0];
      if(dates&&e){var allday=function(uid,d,t,x,a){if(d>=today)ev(uid,'DTSTART;VALUE=DATE:'+d.replace(/-/g,''),'DTEND;VALUE=DATE:'+addDays(d,1).replace(/-/g,''),t,x,a)};
        allday('file-'+e.id,e.file,'LET: PRC filing deadline','Confirm the deadline on prc.gov.ph before you file.',['-P7D','-P1D']);allday('exam-'+e.id,e.d,'LET exam day','Check your testing center and room on prc.gov.ph.',['-P7D','-P1D'])}
      out.push('END:VCALENDAR');return out.join('\r\n')+'\r\n';
    }
    function gcal(title,d,mins,text,rule){return 'https://calendar.google.com/calendar/render?action=TEMPLATE&text='+encodeURIComponent(title)+'&dates='+stamp(d,plan.time)+'/'+stamp(d,plan.time,mins)+'&details='+encodeURIComponent(text)+(rule?'&recur='+encodeURIComponent('RRULE:'+rule):'')}
    function cal(){
      var o=plan.o, s=el('section','remind'), dates=true;s.appendChild(el('h3',null,'Calendar and reminders'));
      s.appendChild(p('Calendar reminders are the dependable choice. Your phone shows them even when this site is closed.'));
      if(/FBAN|FBAV|FB_IAB|Messenger|Instagram|TikTok/i.test(navigator.userAgent)){s.appendChild(p('You are inside another app\'s browser, which may block downloads and forget your plan. Open this page in Chrome or Safari first.','warn'))}
      var g=el('div','cals'), a=el('div'), b=el('div');
      a.appendChild(el('h4',null,'Google Calendar'));a.appendChild(p('Adds your weekly study time as a repeating event that links to this plan. Google uses your own default reminder, which you can change before you save.'));
      var days=byDay(), ga=el('div','acts'), last=o.exam?addDays(o.end,-2):o.end, start=o.start>today?o.start:today;
      var rep=function(label,ds,m){if(!ds.length)return;var d=start;for(var i=0;i<7&&ds.indexOf(D(d).getDay())<0;i++)d=addDays(d,1);if(d>last)return;
        var x=link(label,gcal('LET review',d,m,'Today\'s lessons: '+here(),'FREQ=WEEKLY;BYDAY='+ds.map(function(w){return DAY[w].slice(0,2).toUpperCase()}).join(',')+';UNTIL='+last.replace(/-/g,'')+'T235959Z'),'mkbtn alt');x.target='_blank';x.rel='noopener';ga.appendChild(x)};
      var wk=o.days.filter(function(w){return w>0&&w<6}), we=o.days.filter(function(w){return w===0||w===6});
      if(o.wd===o.we||!wk.length||!we.length)rep('Add my study time',o.days.slice().sort(),wk.length?o.wd:o.we);else{rep('Add my weekdays',wk.sort(),o.wd);rep('Add my weekends',we.sort(),o.we)}
      a.appendChild(ga);g.appendChild(a);
      b.appendChild(el('h4',null,'iPhone, Outlook and other calendars'));b.appendChild(p('Downloads a calendar file with every session and its lesson. The reminder is set for '+(o.remind?(o.remind===60?'1 hour':o.remind+' minutes')+' before':'the start')+'. Open the file, then choose to add all events.'));
      if(o.exam)b.appendChild(check('Include the filing deadline and exam day',true,function(on){dates=on}));
      b.appendChild(acts(btn('mkbtn alt','Download calendar file',function(){var u=URL.createObjectURL(new Blob([ics(dates)],{type:'text/calendar;charset=utf-8'})),x=link('',u);x.download='let-study-plan.ics';document.body.appendChild(x);x.click();x.remove();setTimeout(function(){URL.revokeObjectURL(u)},6e4)})));g.appendChild(b);
      s.appendChild(g);s.appendChild(p('Your calendar does not follow later changes here. If you change your plan, delete the old "LET review" events and add it again.','note'));
      // browser reminder
      var n=el('div','nt'), msg=p('','note');msg.setAttribute('aria-live','polite');n.appendChild(el('h4',null,'Browser reminder'));
      n.appendChild(p('Shows a notification at your study time, but only while the LET Reviewer is open in a tab. It cannot reach you when the site is closed.'));
      if(!('Notification' in window))n.appendChild(p('This browser does not support it. Use a calendar reminder.','note'));
      else{
        var on=function(){return !!store.get('notify')&&Notification.permission==='granted'};
        var ck=check('Remind me while the reviewer is open',on(),function(v,i){
          if(!v){store.del('notify');msg.textContent='Turned off.';return}
          Promise.resolve(Notification.requestPermission()).then(function(r){
            if(r!=='granted'){i.checked=false;msg.textContent='Notifications are blocked for this site. Allow them in your browser settings, or use a calendar reminder.';return}
            store.set('notify',1);if(!planner.t)planner.t=setInterval(L.remind,30000);
            L.notify('Reminders are on','You will see one like this at your study time.','').then(function(){msg.textContent='Turned on. A sample notification was sent.'},function(){msg.textContent='Your browser did not show the sample. Use a calendar reminder instead.'});
          });
        });n.appendChild(ck);
      }
      n.appendChild(msg);s.appendChild(n);box.appendChild(s);
    }
    if(plan)show(true);else form(defaults());
  }
  var RUN={flashcards:flashcards,quiz:quiz,missed:missed,planner:planner,calculator:calculator,test:test,move:move};
  all('.tools-nav').forEach(function(n){var a=n.querySelector('[aria-current]');if(a)n.scrollLeft=a.offsetLeft-n.offsetLeft-60});
  all('.tool').forEach(function(b){RUN[b.dataset.tool](b)});
})();
