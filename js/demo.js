/* Demoen i «Se FODMAPP i aksjon» (2.1.5): en lett animasjon av helsidebildene av appen (images/app/<språk>/), i samme
   telefonramme som de andre. Løkka: Hjem → skanneknappen (→ skannvalgene, når bildet finnes) → matretten → tilbake → ketchupen fra Hjem → Dagbok → Analyse →
   Chat, der spørsmålet og svaret kommer → Hjem.
   Bevegelsene har appens egne tider og kurver: fanebytte = FdFaneRute, underside = FdSideRute, markøren i bunnlinja 280 ms,
   chatboble = FdBobleInn. Bunnlinja og statuslinja står fast mens innholdet bytter.
   Alle trykkpunkter og rullemål er per språk og kommer fra js/app-skjermer.js (lages av lag_bilder.py fra appens ankere).
   Står stille når den ikke er synlig, når fanen er skjult, på pause og ved prefers-reduced-motion (da et stillbilde). */
(function(){
  'use strict';
  var fig=document.querySelector('figure[data-demo]'),tlf=window.fodmappTlf;if(!fig||!tlf||!tlf.data.r.skann)return;
  var D=tlf.data,R=D.r,C=D.chat,B=430,H=932,RTL=D.rtl?-1:1;
  function klem(x){return x<0?0:x>1?1:x}
  // cubic-bezier(x1,y1,x2,y2) som i CSS og Flutter (Cubic)
  function kurve(x1,y1,x2,y2){function b(a,c,t){return 3*a*t*(1-t)*(1-t)+3*c*t*t*(1-t)+t*t*t}
    return function(x){if(x<=0)return 0;if(x>=1)return 1;var l=0,h=1,t=x;for(var i=0;i<18;i++){if(b(x1,x2,t)<x)l=t;else h=t;t=(l+h)/2}return b(y1,y2,t)}}
  var INN=kurve(.3,.9,.3,1),FANE=kurve(.2,.8,.2,1),MARK=kurve(.3,1.3,.5,1),RULL=kurve(.45,.05,.25,1),BOBLE=kurve(.3,1.4,.5,1);
  function maks(s){return Math.max(0,D.s[s].h-H)}
  function til(s,y){return Math.round(Math.max(0,Math.min(maks(s),y)))}

  // ── Manus: hvert steg har varighet og en funksjon som gir bildet ved p (0–1) ──
  // Tilstanden: side = øverste side, under = siden den kom inn over, y = rulling per side, fane = markert fane.
  var S={side:'hjem',under:null,y:{},fane:'hjem',q:0,a:0},SEG=[],TOT=0;
  function kopi(o){var r={};for(var k in o)r[k]=o[k];r.y={};for(k in o.y)r.y[k]=o.y[k];return r}
  function steg(d,navn,endre,vis){var foer=kopi(S);endre(S);SEG.push({t0:TOT,d:d,navn:navn,foer:foer,etter:kopi(S),vis:vis});TOT+=d}
  function ingen(){}
  function vent(d){steg(d,'vent',ingen)}
  function rull(d,y){y=til(S.side,y);var fra=S.y[S.side]||0;steg(d,'rull',function(s){s.y[s.side]=y},function(st,p){st.y[st.side]=fra+(y-fra)*RULL(p)})}
  function trykk(r,navn,iKropp){var x=r[0],y=r[1]-(iKropp?S.y[S.side]||0:0);steg(.42,'trykk '+navn,ingen,function(st,p){st.ring={x:x,y:y,p:p}})}
  function inn(s){steg(.3,'inn',function(o){o.under=o.side;o.side=s;o.y[s]=0;o.fane=null},function(st,p){st.o={h:'inn',p:INN(p)};st.mark=p})}
  function ut(){steg(.3,'ut',function(o){o.side=o.under;o.under=null;o.fane='hjem'},function(st,p){st.o={h:'ut',p:INN(p)};st.mark=p})}
  function fane(s,y){steg(.28,'fane',function(o){o.under=null;o.forrige=o.side;o.side=s;o.y[s]=y||0;o.fane=s;o.q=o.a=0},function(st,p){st.o={h:'fane',p:FANE(p)};st.mark=p})}
  function boble(hva,y){var fra=S.y.chat||0;steg(hva==='a'?.5:.32,'boble '+hva,function(o){o[hva]=1;o.y.chat=y},function(st,p){st[hva]=klem(p*(hva==='a'?.5:.32)/.25);st.y.chat=fra+(y-fra)*FANE(p)})}

  var bunnluft=C?D.s.chat.h-(C.s[0]+C.s[1]):0,yq=C?til('chat',C.s[0]-12+bunnluft-H):0;
  vent(1.3);rull(1.5,300);vent(.5);
  if(D.valg){rull(1,0);vent(.3)} // skannvalg-bildet er tegnet over Hjem øverst på siden
  trykk(R.skann,'skann');
  if(D.valg){steg(.28,'valg',function(o){o.valg=1},function(st,p){st.valg=FANE(p)});vent(.9);trykk(D.valg,'valg');steg(.16,'valg ut',function(o){o.valg=0},function(st,p){st.valg=1-p})}
  inn('matrett');vent(1.5);rull(1.9,R.matrett_y);vent(1.5);rull(1.5,R.matrett_y+430);vent(1.1);
  trykk(R.hjem,'hjem');ut();vent(.35);
  rull(1.3,R.ketchup[1]-560);vent(.35);trykk(R.ketchup,'ketchup',true);
  inn('strekkode');vent(1.4);rull(1.8,R.strekkode_y);vent(1.6);
  trykk(R.dagbok,'dagbok');fane('dagbok');vent(1.1);rull(1.7,R.dagbok_y);vent(1.3);
  trykk(R.analyse,'analyse');fane('analyse');vent(1);rull(1.9,R.analyse_y);vent(1.9);
  trykk(R.chat,'chat');fane('chat',yq);
  if(C){vent(.7);boble('q',yq);vent(1);boble('a',maks('chat'));vent(3)}else vent(2.4);
  trykk(R.hjem,'hjem');fane('hjem',0);

  // Stillbildet (prefers-reduced-motion): matretten slik den åpner seg
  var STILL=0;SEG.some(function(g){if(g.navn==='inn'){STILL=g.t0+g.d+.6;return true}});
  function segment(t){for(var i=0;i<SEG.length;i++)if(t<SEG[i].t0+SEG[i].d)return SEG[i];return SEG[SEG.length-1]}
  function tilstand(t){var g=segment(t),st=kopi(g.etter);st.fraFane=g.foer.fane;st.fraSide=g.foer.side;st.mark=1;
    if(g.navn==='rull'||g.navn.indexOf('boble')===0)st.y=kopi(g.foer).y;
    if(g.vis)g.vis(st,klem((t-g.t0)/g.d));return st}

  // ── Tegning. Det er to telefoner når fullskjerm er åpen ──
  var inst=[];
  function lag(f){var i={f:f,flate:f.querySelector('.demo-flate'),sk:{},akt:{}};
    f.querySelectorAll('.demo-skjerm').forEach(function(e){i.sk[e.getAttribute('data-s')]={e:e,k:e.querySelector('.demo-kropp'),skygge:e.querySelector('.demo-skygge'),glass:e.querySelector('.demo-glass'),topp:e.querySelector('.demo-topp')}});
    f.querySelectorAll('.demo-linje img[data-fane]').forEach(function(e){i.akt[e.getAttribute('data-fane')]=e;
      e.style.clipPath='inset('+(D.s[e.getAttribute('data-fane')].b-(H-R.pille[1])).toFixed(1)+'px '+(B-R.pille[0]-R.pille[2])+'px '+(H-R.pille[1]-R.pille[3])+'px '+R.pille[0]+'px round 33px)'});
    i.felt=f.querySelector('.demo-felt');i.mark=f.querySelector('.demo-markoer');i.valg=f.querySelector('.demo-valglag');i.ring=f.querySelector('.demo-trykk');i.q=f.querySelector('.demo-q');i.a=f.querySelector('.demo-a');
    if(i.felt)i.felt.style.clipPath='inset(0 0 '+(H-R.pille[1]+4)+'px 0)';
    if(C&&i.q){i.q.style.clipPath='inset('+(C.q[0]-10)+'px 0 '+(D.s.chat.h-C.s[0]+12)+'px 0)';i.a.style.clipPath='inset('+(C.s[0]-12)+'px 0 0 0)';
      i.q.style.transformOrigin=(RTL>0?B-20:20)+'px '+(C.q[0]+C.q[1])+'px';i.a.style.transformOrigin=(RTL>0?20:B-20)+'px '+C.s[0]+'px'}
    i.mark.style.width=R.fane[0]+'px';i.mark.style.height=R.fane[1]+'px';i.mark.style.top=R.hjem[1]-R.fane[1]/2+'px';i.mark.style.left=-R.fane[0]/2+'px';
    function skaler(){var w=i.flate.clientWidth;if(w)f.querySelector('.demo-lerret').style.setProperty('--demo-k',String(w/B))}
    skaler();if('ResizeObserver' in window){i.ro=new ResizeObserver(skaler);i.ro.observe(i.flate)}
    return i}
  function legg(i,s,y,z,x,dy,o,m,vist){var k=i.sk[s],e=k.e.style;vist[s]=1;e.visibility='visible';e.zIndex=z;e.opacity=o;
    e.transform='translate3d('+x.toFixed(2)+'px,'+dy.toFixed(2)+'px,0)';e.boxShadow=z===2&&x?RTL*-18+'px 0 30px -10px rgba(20,28,23,.35)':'none';
    k.k.style.transform='translate3d(0,'+(-y).toFixed(2)+'px,0)';k.skygge.style.opacity=m.toFixed(3);
    var g=tlf.glass(s,y).g;[k.glass,k.topp].forEach(function(el){if(el){el.style.visibility=g?'':'hidden';el.style.opacity=g.toFixed(3)}})} // glasset og raden hører til siden og følger den. Ikke display:none: da lastes aldri «lazy»-bildet i raden, og klar() venter for alltid
  function tegnI(i,st){var vist={},o=st.o,s=st.side,g=tlf.glass(s,st.y[s]||0),p=o?o.p:1;
    function y(n){return st.y[n]||0}
    if(o&&o.h==='inn'){legg(i,st.under,y(st.under),1,-.3*B*p*RTL,0,1,.18*p,vist);legg(i,s,y(s),2,B*(1-p)*RTL,0,1,0,vist)}
    else if(o&&o.h==='ut'){legg(i,s,y(s),1,-.3*B*(1-p)*RTL,0,1,.18*(1-p),vist);legg(i,st.fraSide,y(st.fraSide),2,B*p*RTL,0,1,0,vist)}
    else if(o){legg(i,st.fraSide,y(st.fraSide),1,0,0,1,0,vist);legg(i,s,y(s),2,0,8*(1-p),p.toFixed(3),0,vist)}
    else legg(i,s,y(s),1,0,0,1,0,vist);
    for(var n in i.sk)if(!vist[n])i.sk[n].e.style.visibility='hidden';
    if(o){var f=tlf.glass(st.fraSide,y(st.fraSide));g={g:f.g+(g.g-f.g)*p,lys:p<.5?f.lys:g.lys}}
    tlf.settGlass(i.f,g);

    // Bunnlinja: umarkert pille underst, markøren glir, og riktig fane (med farget ikon og tekst) tones inn over den
    var a=st.fraFane,b=st.fane,q=st.mark,glir=a&&b&&a!==b&&q<1;
    for(n in i.akt){var op=a===b||q>=1?(n===b?1:0):n===a?klem(1-q/.45):n===b?klem((q-.55)/.45):0;i.akt[n].style.opacity=op.toFixed(3)}
    i.mark.style.opacity=glir?1:a!==b&&q<1&&(a||b)?(b?q:1-q).toFixed(3):0;
    if(a!==b&&q<1&&(a||b)){var x0=R[a||b][0],x1=R[b||a][0];i.mark.style.transform='translate3d('+(x0+(x1-x0)*MARK(q)).toFixed(2)+'px,0,0)'}
    if(i.felt)i.felt.style.opacity=(s==='chat'?p:o&&st.fraSide==='chat'?1-p:0).toFixed(3);
    if(i.q){i.q.style.opacity=st.q;i.q.style.transform='translateX('+(30*RTL*(1-BOBLE(st.q))).toFixed(2)+'px) scale('+(.9+.1*BOBLE(st.q)).toFixed(4)+')';
      i.a.style.opacity=st.a;i.a.style.transform='scale('+(.85+.15*BOBLE(st.a)).toFixed(4)+')'}
    if(i.valg){var v=st.valg||0;i.valg.style.visibility=v?'visible':'hidden';i.valg.style.opacity=klem(v).toFixed(3)}
    var r=i.ring.style;if(st.ring){var t=st.ring.p;r.opacity=(.95*(t<.18?t/.18:1-(t-.18)/.82)).toFixed(3);r.transform='translate3d('+st.ring.x+'px,'+st.ring.y.toFixed(1)+'px,0) scale('+(.55+.7*t).toFixed(3)+')'}else r.opacity=0}

  // ── Avspilling ──
  var t=0,siste=null,spiller=false,raf=0,synlig=false,fullAapen=false,brukerPause=false,brukerStart=false;
  var mq=window.matchMedia?matchMedia('(prefers-reduced-motion: reduce)'):null,knapp=document.querySelector('.demo-pause');
  function redusert(){return !!(mq&&mq.matches)}
  function tegn(){var st=tilstand(t);inst.forEach(function(i){tegnI(i,st)})}
  // Klokka venter hvis bildet av neste side ikke er lastet ennå, så ingenting blinker hvitt på en treg linje.
  function klar(tid){var g=segment(tid%TOT);return [g.etter.side,g.foer.side].every(function(s){return inst.every(function(i){return Array.prototype.every.call(i.sk[s].e.querySelectorAll('img'),function(b){return b.complete})})})}
  function ramme(ts){if(siste!==null){var n=t+Math.min(.1,(ts-siste)/1000);if(klar(n+.5)&&klar(n))t=n%TOT}siste=ts;tegn();raf=requestAnimationFrame(ramme)}
  function tekst(k,s){return (typeof T==='object'&&typeof currentLang==='string'&&T[currentLang]&&T[currentLang][k])||s}
  function oppdater(){var skal=!brukerPause&&(!redusert()||brukerStart)&&!document.hidden&&(synlig||fullAapen);
    if(skal&&!spiller){spiller=true;siste=null;raf=requestAnimationFrame(ramme)}
    else if(!skal&&spiller){spiller=false;cancelAnimationFrame(raf)}
    fig.setAttribute('data-spiller',spiller?'1':'0');
    if(knapp){knapp.querySelector('span').textContent=spiller?tekst('web_f82_demo_pause','Pause'):tekst('web_f82_demo_spill','Play');knapp.setAttribute('aria-pressed',spiller?'false':'true');
      knapp.querySelector('.ikon-pause').style.display=spiller?'':'none';knapp.querySelector('.ikon-spill').style.display=spiller?'none':''}}
  inst.push(lag(fig));if(redusert())t=STILL;tegn();
  if(knapp)knapp.addEventListener('click',function(){brukerPause=spiller;if(!spiller&&redusert())brukerStart=true;oppdater()});
  if(mq&&mq.addEventListener)mq.addEventListener('change',function(){if(redusert()&&!brukerStart){t=STILL;tegn()}oppdater()});
  document.addEventListener('visibilitychange',oppdater);
  if('IntersectionObserver' in window)new IntersectionObserver(function(e){synlig=e[e.length-1].isIntersecting;oppdater()},{threshold:.2}).observe(fig);else synlig=true;
  oppdater();
  window.fodmappDemo={
    vis:function(k){inst.push(lag(k));fullAapen=true;tegn();oppdater()},
    skjul:function(k){inst=inst.filter(function(i){if(i.f!==k)return true;if(i.ro)i.ro.disconnect();return false});fullAapen=false;oppdater()},
    // Til kontroll og forhåndsvisning:
    tid:function(){return t},spiller:function(){return spiller},varighet:TOT,still:STILL,
    steg:SEG.map(function(g){return {t:+g.t0.toFixed(3),d:g.d,navn:g.navn,side:g.foer.side}}),
    sett:function(x){t=((+x||0)%TOT+TOT)%TOT;tegn()},pause:function(){brukerPause=true;oppdater()}};
})();
