/* Homepage: live story list with topic filters, search and Saved; welcome-back note; upcoming-date countdowns.
   The sections above the list are already in the page (built by scripts/home.py), so they show even before this runs. */
(function(){
"use strict";
// category -> [chip background, chip text]: the same colors as the graphics (scripts/style.py CAT_COLORS)
var CATS={"Benefits":["#F2B705","#111111"],"Jobs & Economy":["#F26B1D","#111111"],"Sports":["#D7263D","#FFFFFF"],"Nature":["#7CC242","#111111"],
"Health":["#12A150","#0B1220"],"Achievers":["#FFB347","#111111"],"Community":["#E0368C","#FFFFFF"],"Arts":["#E0368C","#FFFFFF"],
"Infrastructure":["#8FA3BF","#111111"],"Education":["#2F6FE4","#FFFFFF"],"Faith":["#F5F0E6","#111111"],"Inspiring":["#FFB347","#111111"],
"Sale at Promo":["#FF4F6D","#111111"],"Holiday":["#1FB5D6","#111111"],"Technology":["#7B61FF","#FFFFFF"],"OFW":["#5AA9FF","#111111"]};
// fallback photo per category when a story has no "bg" yet (scripts/style.py BG_FOR_CAT)
var BG={"Benefits":"benefits","Jobs & Economy":"jobs","Sports":"sports","Nature":"nature","Health":"health","Achievers":"inspiring",
"Community":"festival","Arts":"festival","Infrastructure":"infrastructure","Education":"education","Faith":"faith","Inspiring":"inspiring",
"Sale at Promo":"sale","Holiday":"holiday","Technology":"technology","OFW":"ofw"};
var SOURCES=[["Philippine News Agency","State newswire","https://pna.gov.ph/"],["PTV News","State broadcaster","https://ptvnews.ph/"],
["Presidential Communications Office","Official releases","https://pco.gov.ph/"],["DOH, DSWD, DOLE, DepEd, DOST at iba pa","Official pages at Facebook posts","https://www.gov.ph/"],
["LGUs ng Metro Manila, Cebu at Davao","Official pages at Facebook posts","https://balita.dunong.org/lugar/"],
["GMA News, Inquirer, Philstar","National outlets","https://www.gmanetwork.com/news/"],["Manila Bulletin, Daily Tribune","National outlets","https://mb.com.ph/"],
["SunStar, The Freeman, Panay News","Regional outlets","https://www.sunstar.com.ph/"]];
var $=function(id){return document.getElementById(id)};
var esc=function(s){return String(s==null?"":s).replace(/[&<>"']/g,function(c){return{"&":"&amp;","<":"&lt;",">":"&gt;",'"':"&quot;","'":"&#39;"}[c]})};
var fmt=function(d){var t=new Date(d+"T00:00:00");return isNaN(t)?"":t.toLocaleDateString("en-PH",{month:"short",day:"numeric",year:"numeric"})};
var tslug=function(x){return String(x||"").normalize("NFKD").replace(/[̀-ͯ]/g,"").toLowerCase().replace(/[^a-z0-9]+/g,"-").replace(/^-+|-+$/g,"")||"iba"};
var store={get:function(k,d){try{var v=localStorage.getItem(k);return v==null?d:JSON.parse(v)}catch(e){return d}},set:function(k,v){try{localStorage.setItem(k,JSON.stringify(v))}catch(e){}}};
var saved=new Set(store.get("mb-saved",[]));
var stories=[],cat="All",src="all",q="";
var DAYS=["Linggo","Lunes","Martes","Miyerkules","Huwebes","Biyernes","Sabado"],MONS=["Enero","Pebrero","Marso","Abril","Mayo","Hunyo","Hulyo","Agosto","Setyembre","Oktubre","Nobyembre","Disyembre"];

// today's date in the hero
var now=new Date();
$("today").textContent=DAYS[now.getDay()]+", "+MONS[now.getMonth()]+" "+now.getDate()+", "+now.getFullYear();

// upcoming dates: hide the ones that have passed, count the days left
(function(){
  var t0=new Date(now.getFullYear(),now.getMonth(),now.getDate()),shown=0;
  document.querySelectorAll(".up").forEach(function(a){
    var s=new Date(a.dataset.start+"T00:00:00"),e=new Date(a.dataset.end+"T00:00:00");
    if(e<t0||shown>=6){a.hidden=true;return}
    shown++;
    var n=Math.round((s-t0)/864e5),w=a.querySelector(".up-w"),lab=n<=0?"Ngayon na":n===1?"Bukas na":n+" araw na lang";
    if(w)w.innerHTML='<i>'+lab+'</i> · '+w.innerHTML;
  });
  var sec=document.querySelector(".upsec");if(sec&&!shown)sec.hidden=true;
})();

var isNew=function(s){var t=Date.parse(s.added);return !isNaN(t)&&Date.now()-t<864e5};
var href=function(s){return s.slug?"/kuwento/"+esc(s.slug)+".html":(typeof s.url==="string"&&s.url.indexOf("https://")===0?esc(s.url):"#")};
function row(s){
  return (isNew(s)?'<span class="new">BAGO</span>':"")+'<a class="cat" href="/kategorya/'+tslug(s.category)+'.html">'+esc(s.category)+'</a>'+
    (s.sourceType==="gov"?'<span class="gov">Gov</span>':"")+'<span>'+esc(s.source)+'</span><a href="/petsa/'+esc(s.date)+'.html">'+esc(fmt(s.date))+'</a>'+
    (s.region?'<a href="/lugar/'+tslug(s.region)+'.html">'+esc(s.region)+'</a>':"");
}
function card(s){
  var c=CATS[s.category]||["#8FA3BF","#111111"],k=esc(s.bg||BG[s.category]||"inspiring"),on=saved.has(s.id);
  return '<article class="sc"><a class="sc-a" href="'+href(s)+'" tabindex="-1" aria-hidden="true"><span class="sc-img" style="--cc:'+c[0]+';--cf:'+c[1]+'">'+
    '<img src="/assets/bg/web/'+k+'-sm.jpg" srcset="/assets/bg/web/'+k+'-sm.jpg 400w, /assets/bg/web/'+k+'.jpg 800w" sizes="(max-width:640px) 100vw, 420px" alt="" width="400" height="225" loading="lazy">'+
    '<span class="sc-cat">'+esc(s.category)+'</span></span></a><div class="sc-b"><div class="row">'+row(s)+'</div>'+
    '<h3><a href="'+href(s)+'">'+esc(s.title)+'</a></h3><p class="sum">'+esc(s.summary)+'</p>'+
    (s.howto&&s.howto.steps&&s.howto.steps.length?'<div class="sc-f"><a class="pill-how" href="'+href(s)+'#paano">May Paano i-claim</a></div>':"")+
    '<div class="acts2"><button type="button" class="btn line" data-save="'+esc(s.id)+'" aria-pressed="'+on+'">'+(on?"♥ Saved":"♡ I-save")+'</button>'+
    '<button type="button" class="btn line" data-copy="'+esc(s.id)+'">Kopyahin ang link</button></div></div></article>';
}
function chips(){
  var have=Object.keys(CATS).filter(function(c){return stories.some(function(s){return s.category===c})});
  var list=["All","Paano i-claim"].concat(have,["Saved"]);
  $("chips").innerHTML=list.map(function(c){
    var lab=c==="All"?"Lahat":c==="Saved"?"♥ Saved ("+saved.size+")":c==="Paano i-claim"?"✓ Paano i-claim":c;
    var dot=CATS[c]?'<i style="--dc:'+CATS[c][0]+'"></i>':"";
    return '<button type="button" class="chip'+(c==="Paano i-claim"?" how":"")+'" data-cat="'+esc(c)+'" aria-pressed="'+(c===cat)+'">'+dot+esc(lab)+'</button>';
  }).join("");
}
function render(){
  var term=q.trim().toLowerCase();
  var list=stories.filter(function(s){
    var okc=cat==="All"||(cat==="Saved"?saved.has(s.id):cat==="Paano i-claim"?!!(s.howto&&s.howto.steps&&s.howto.steps.length):s.category===cat);
    return okc&&(src==="all"||s.sourceType===src)&&(!term||[s.title,s.summary,s.source,s.region,s.category].join(" ").toLowerCase().indexOf(term)>=0);
  });
  var SHOW=24,shown=list.slice(0,SHOW),older=list.slice(SHOW);
  $("count").textContent=list.length?list.length+" na kuwento"+(cat!=="All"||term||src!=="all"?" ang tugma":""):"";
  $("feed").innerHTML=list.length?shown.map(card).join(""):'<div class="empty">'+(cat==="Saved"?"Wala ka pang saved stories. I-tap ang ♡ I-save sa kahit anong kuwento para mabalikan mo ito rito.":"Walang tugma. Subukan ang ibang topic o i-clear ang search.")+'</div>';
  $("older").innerHTML=older.length?'<details class="older"><summary>Iba pang balita ('+older.length+')</summary><ul>'+older.map(function(s){return '<li><div class="row">'+row(s)+'</div><a class="t" href="'+href(s)+'">'+esc(s.title)+'</a></li>'}).join("")+'</ul></details>':"";
}
function syncCount(){document.querySelectorAll(".bp-n").forEach(function(i){i.textContent=saved.size;i.hidden=!saved.size})}
function pick(c,scroll){cat=c;chips();render();if(scroll){var h=$("lahat");if(h)h.scrollIntoView({behavior:"smooth",block:"start"})}}
var tt;function toast(m){var t=$("toast");t.textContent=m;t.classList.add("on");clearTimeout(tt);tt=setTimeout(function(){t.classList.remove("on")},1900)}

$("chips").addEventListener("click",function(e){var b=e.target.closest("[data-cat]");if(b)pick(b.dataset.cat)});
$("src").addEventListener("change",function(e){src=e.target.value;render()});
$("q").addEventListener("input",function(e){q=e.target.value;render()});
document.addEventListener("click",function(e){
  var g=e.target.closest("[data-go]");if(g){e.preventDefault();pick(g.dataset.go,true);return}
  var sv=e.target.closest("[data-save]");
  if(sv){var id=sv.dataset.save;if(saved.has(id)){saved.delete(id);toast("Tinanggal sa Saved")}else{saved.add(id);toast("Na-save ♥ Makikita sa Saved")}
    store.set("mb-saved",Array.from(saved));syncCount();chips();render();return}
  var cp=e.target.closest("[data-copy]");
  if(cp){var s=stories.find(function(x){return x.id===cp.dataset.copy});if(!s)return;
    var u=s.slug?"https://balita.dunong.org/kuwento/"+s.slug+".html":s.url;
    if(navigator.clipboard&&navigator.clipboard.writeText)navigator.clipboard.writeText(s.title+" "+u).then(function(){toast("Na-copy ang link")},function(){toast("Hindi ma-copy dito")});else toast("Hindi ma-copy dito")}
});
function fromHash(){if(location.hash==="#saved"){pick("Saved",true)}}
window.addEventListener("hashchange",fromHash);

$("sources").innerHTML=SOURCES.map(function(x){return '<li><a href="'+x[2]+'" target="_blank" rel="noopener">'+esc(x[0])+'</a><small>'+esc(x[1])+'</small></li>'}).join("");

$("copyfb").addEventListener("click",function(){
  var items=[].map.call(document.querySelectorAll("#toplist .tt b"),function(b,i){return (i+1)+". "+b.textContent});
  var wk=(document.querySelector(".kick2")||{}).textContent||"";wk=wk.split("·").pop().trim();
  var txt="☀️ TOP 10 GOOD NEWS NGAYONG LINGGO"+(wk?" ("+wk+")":"")+"\n\n"+items.join("\n")+"\n\nBasahin lahat at alamin kung paano i-claim: https://balita.dunong.org/#top10\n\n#BalitangPanalo #GoodNewsPH";
  if(navigator.clipboard&&navigator.clipboard.writeText)navigator.clipboard.writeText(txt).then(function(){toast("Na-copy ang Top 10. I-paste sa Facebook!")},function(){toast("Hindi ma-copy dito")});else toast("Hindi ma-copy dito");
});

fetch("/stories.json",{cache:"no-store"}).then(function(r){if(!r.ok)throw 0;return r.json()}).then(function(d){
  stories=(Array.isArray(d.stories)?d.stories:[]).filter(function(s){return s&&s.title}).sort(function(a,b){return String(b.date).localeCompare(String(a.date))||String(b.added||"").localeCompare(String(a.added||""))});
  var up=new Date(d.updated);
  if(!isNaN(up))$("upd").textContent="Na-update "+up.toLocaleTimeString("en-PH",{hour:"numeric",minute:"2-digit"})+(up.toDateString()===now.toDateString()?"":", "+up.toLocaleDateString("en-PH",{month:"short",day:"numeric"}));
  // welcome back: how many stories were added since the last visit
  var last=store.get("bp-last",0),n=last?stories.filter(function(s){var t=Date.parse(s.added);return !isNaN(t)&&t>last}).length:0;
  if(n>0){$("welcome").innerHTML="👋 Welcome back! May <b>&nbsp;"+n+"&nbsp;</b> bagong good news mula nang huli kang bumisita. <a href=\"#latest\">Tingnan ›</a>";$("welcome").hidden=false}
  setTimeout(function(){store.set("bp-last",Date.now())},4000);
  chips();render();syncCount();fromHash();
}).catch(function(){$("feed").insertAdjacentHTML("afterbegin",'<div class="empty">Hindi ma-load ang pinakabagong listahan ngayon. Subukang i-refresh mamaya.</div>')});
})();
