/* Telefonene på forsiden (2.1.5): startposisjonen i hver telefon, glasset bak statuslinja når det rulles, fullskjerm og
   hintet «Scroll for å se mer». Målene kommer fra js/app-skjermer.js (lages av lag_bilder.py): logiske px, 430 x 932.
   Demoen er en egen fil (js/demo.js), men åpnes i fullskjerm herfra. */
(function(){
  'use strict';
  var d=document,STOR='(max-width:600px) 92vw, 440px';
  function kropp(f){return f&&f.querySelector('.tlf-kropp')}
  function klem(x){return x<0?0:x>1?1:x}
  // Språkmappa står i bildene i HTML-en (bygg_spraak.py velger den).
  var forste=d.querySelector('img[data-app-bilde]'),m=forste&&/images\/app\/([^/]+)\//.exec(forste.getAttribute('src'));
  var D=((window.FODMAPP_SKJERMER||{})[m?m[1]:'en'])||{s:{},r:{}};

  // Glasset (eller bakgrunnen bak statuslinja på sider uten rad) kommer over «over» px fra «etter», med inn-og-ut-kurven i appen; klokka er lys over mørke bilder til glasset er halvveis.
  function glass(s,y){var i=D.s[s]||{},x=klem((y-(i.etter||0))/(i.over||52));return {g:x*x*(3-2*x),lys:!!i.lys&&x<.5}}
  function settGlass(f,g){f.style.setProperty('--glass',g.g.toFixed(3));f.classList.toggle('rullet',g.g>0);f.classList.toggle('lys',g.lys)}
  window.fodmappTlf={data:D,glass:glass,settGlass:settGlass};

  // Raden i toppen av chatten finnes bare på språk der svaret er så langt at siden kan rulles. HTML-en er lik på alle språk, så den legges inn her.
  d.querySelectorAll('.tlf-glass,.demo-glass').forEach(function(g){
    var demo=g.classList.contains('demo-glass'),boks=g.parentNode,s=demo?boks.getAttribute('data-s'):boks.parentNode.getAttribute('data-tlf'),inf=D.s[s];
    var forbilde=boks.querySelector(demo?'.demo-kropp img[data-app-bilde="'+s+'_kropp"]':'.tlf-kropp img');
    if(!inf||!inf.t||!forbilde||boks.querySelector('.tlf-topp,.demo-topp'))return;
    var i=forbilde.cloneNode(false),t=d.createElement('div');i.removeAttribute('class');i.removeAttribute('data-alt');i.alt='';i.setAttribute('height',Math.round(inf.t));
    ['src','srcset','data-app-bilde'].forEach(function(a){i.setAttribute(a,i.getAttribute(a).split(s+'_kropp').join(s+'_topp'))});
    t.className=demo?'demo-topp':'tlf-topp';t.appendChild(i);boks.insertBefore(t,g.nextSibling);
    g.classList.add('rad');if(inf.t<90)g.style.setProperty('--rad','54')});

  function skala(k){return k.clientWidth/430}
  function hopp(k,y){k.style.scrollBehavior='auto';k.scrollTop=y;k.style.scrollBehavior=''}
  function koble(f){var k=kropp(f);if(!k)return;
    var i=k.querySelector('img'),s=f.getAttribute('data-tlf'),inf=D.s[s];
    if(i&&inf){i.width=430;i.height=Math.round(inf.h)}
    function vis(){if(k.clientWidth)settGlass(f,glass(s,k.scrollTop/skala(k)))}
    k.addEventListener('scroll',vis,{passive:true});vis()}
  // Første gang telefonen har en bredde: gå til startstedet. Senere (ny bredde): samme sted i appen, ikke samme antall px.
  function tilpass(f){var k=kropp(f),b=k?k.clientWidth:0;if(!b||b===f._b)return;
    var inf=D.s[f.getAttribute('data-tlf')]||{};
    hopp(k,f._b?k.scrollTop*b/f._b:(inf.start||0)*skala(k));if(!f._b)f._start=k.scrollTop;else f._start*=b/f._b;f._b=b}

  var alle=Array.prototype.filter.call(d.querySelectorAll('figure.stlf'),function(f){return !!kropp(f)});
  alle.forEach(function(f){koble(f);tilpass(f)});
  if('ResizeObserver' in window){var ro=new ResizeObserver(function(l){l.forEach(function(e){tilpass(e.target.closest('figure'))})});alle.forEach(function(f){ro.observe(kropp(f))})}
  else window.addEventListener('resize',function(){alle.forEach(tilpass)});

  // Musehjulet går videre til siden så snart telefonen er rullet til enden (nettleseren holder det ellers låst til telefonen).
  alle.forEach(function(f){var k=kropp(f);k.addEventListener('wheel',function(e){
    if(e.ctrlKey||!e.deltaY||Math.abs(e.deltaX)>Math.abs(e.deltaY))return;
    var dy=e.deltaY*(e.deltaMode===1?16:e.deltaMode===2?innerHeight:1);
    if(dy>0?k.scrollTop>=k.scrollHeight-k.clientHeight-1:k.scrollTop<=1){e.preventDefault();window.scrollBy({top:dy,left:0,behavior:'instant'})}},{passive:false})});
  // Reserve for nettlesere uten overflow:clip: beholderen skal ikke flytte seg når noe i telefonen får fokus.
  d.querySelectorAll('.hero-wrap,.fane-scene,.dagbok-scene,.toalett-scene,.naering-scene,.demo-scene').forEach(function(c){c.addEventListener('scroll',function(){if(c.scrollTop||c.scrollLeft){c.scrollTop=0;c.scrollLeft=0}})});

  // ── Fullskjerm ──
  var full=d.getElementById('tlfFull'),aapen=null,klon=null,forrige=null,iHistorikk=false;
  function etikett(f){var i=f.querySelector('.tlf-kropp img'),fl=f.querySelector('.demo-flate');return i?i.alt:fl?fl.getAttribute('aria-label')||'':''}
  function fokuserbare(){return Array.prototype.filter.call(full.querySelectorAll('button,[tabindex="0"]'),function(e){return e.getClientRects().length>0})}
  function aapne(f){if(aapen||!full)return;
    var k0=kropp(f),y=k0&&k0.clientWidth?k0.scrollTop/skala(k0):0;
    forrige=d.activeElement;aapen=f;
    klon=f.cloneNode(true);klon.classList.remove('tlf-bak','tlf-foran');
    var v=klon.querySelector('.tlf-vis');if(v)v.remove();
    klon.querySelectorAll('img').forEach(function(i){i.loading='eager';i.sizes=STOR});
    var plass=full.querySelector('.tlf-full-plass');plass.textContent='';plass.appendChild(klon);
    full.setAttribute('aria-label',etikett(f));full.hidden=false;d.documentElement.classList.add('tlf-full-aapen');
    if(k0){koble(klon);var k1=kropp(klon);hopp(k1,y*skala(k1));k1.focus({preventScroll:true})}
    else{if(window.fodmappDemo)window.fodmappDemo.vis(klon);full.querySelector('.tlf-full-lukk').focus({preventScroll:true})}
    try{history.scrollRestoration='manual';history.pushState({tlfFull:1},'');iHistorikk=true}catch(e){iHistorikk=false}}
  function lukk(fraTilbake){if(!aapen)return;var f=aapen;aapen=null;
    if(!kropp(f)&&window.fodmappDemo)window.fodmappDemo.skjul(klon);
    full.hidden=true;d.documentElement.classList.remove('tlf-full-aapen');full.querySelector('.tlf-full-plass').textContent='';klon=null;
    if(iHistorikk){iHistorikk=false;if(!fraTilbake)try{history.back()}catch(e){}}
    var mot=forrige&&forrige!==d.body&&d.contains(forrige)?forrige:kropp(f)||f.querySelector('.tlf-vis');if(mot)mot.focus({preventScroll:true})}
  window.tlfAapne=aapne;window.tlfLukk=function(){lukk(false)};
  d.addEventListener('click',function(e){var t=e.target;if(!t||!t.closest)return;
    if(t.closest('#tlfFull')){if(!t.closest('figure.stlf'))lukk(false);return}
    var f=t.closest('figure.stlf');if(f){e.preventDefault();aapne(f)}});
  d.addEventListener('keydown',function(e){if(!aapen)return;
    if(e.key==='Escape'){e.preventDefault();lukk(false)}
    else if(e.key==='Tab'){var l=fokuserbare(),i=l.indexOf(d.activeElement);if(!l.length)return;e.preventDefault();
      l[e.shiftKey?(i<=0?l.length-1:i-1):(i<0||i>=l.length-1?0:i+1)].focus()}});
  d.addEventListener('focusin',function(e){if(aapen&&!full.contains(e.target)){var l=fokuserbare();if(l.length)l[0].focus()}});
  window.addEventListener('popstate',function(){setTimeout(function(){try{history.scrollRestoration='auto'}catch(e){}},50);if(aapen){iHistorikk=false;lukk(true)}});

  // ── Hintet «Scroll for å se mer» ──
  var N='web_f82_rull_hint',tk=(typeof T==='object'&&typeof currentLang==='string'&&T[currentLang])||{};
  var PIL='<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M8 2.5v11M4.8 5.7 8 2.5l3.2 3.2M4.8 10.3 8 13.5l3.2-3.2"/></svg>';
  if(tk[N])alle.forEach(function(f){if((D.s[f.getAttribute('data-tlf')]||{h:0}).h<=940)return; // hele siden får plass: ingenting å rulle til
    var k=kropp(f),h=d.createElement('span');h.className='tlf-rull-hint';h.setAttribute('aria-hidden','true');
    h.innerHTML=PIL+'<span></span>';h.lastChild.textContent=tk[N];f.querySelector('.tlf-skjerm').appendChild(h);
    function skjul(){h.classList.add('skjult')}
    ['wheel','touchstart','pointerdown','keydown'].forEach(function(n){k.addEventListener(n,skjul,{passive:true,once:true})});
    f.addEventListener('click',skjul)});
})();
