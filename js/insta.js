/* rInsta (29. nov 2026): karusellen med de siste Instagram-innleggene på forsiden. Kilde: fodmapp-kode
   dsl/rInsta_data/insta.js (kopieres av rett_rinsta_nettside.py). Lastes etter js/r210.js på index.html.
   - Ruller ett kort fram hvert 4. sekund og starter forfra etter det siste.
   - Står stille når musa er over karusellen, når noe i den har fokus, mens en finger er på den, når den ikke er på
     skjermen, når fanen er skjult, og når brukeren har valgt redusert bevegelse (prefers-reduced-motion).
   - Pause/spill-knapp (WCAG 2.2.2) og forrige/neste. Knappene lages her, så siden uten JavaScript bare er en rad
     man kan sveipe/rulle i.
   - Tekstene til knappene er kjøretidsnøklene i T (web_f210_karusell_*, web_f82_demo_pause/spill).
   - Høyre-til-venstre (ar): scrollLeft er 0 ved start og negativ mot slutten. */
(function(){
  'use strict';
  var INTERVALL=4000;
  function lang(){try{if(typeof currentLang!=='undefined'&&currentLang)return currentLang}catch(e){}return 'en'}
  function tekst(k,reserve){try{var t=T[lang()]||T.en;return (t&&t[k])||(T.en&&T.en[k])||reserve}catch(e){return reserve}}
  var SVG='<svg viewBox="0 0 16 16" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true" focusable="false">';
  var PIL=SVG+'<path d="M10 3L5 8l5 5"/></svg>',PIL_H=SVG+'<path d="M6 3l5 5-5 5"/></svg>';
  var PAUSE=SVG+'<path d="M5.5 3.5v9M10.5 3.5v9"/></svg>';
  var SPILL='<svg viewBox="0 0 16 16" aria-hidden="true" focusable="false"><path d="M5 3.2v9.6L12.6 8z" fill="currentColor"/></svg>';

  function start(){
    var spor=document.querySelector('.insta-spor');if(!spor||spor._insta)return;spor._insta=true;
    var boks=spor.parentNode;
    var redusert=window.matchMedia?matchMedia('(prefers-reduced-motion:reduce)'):{matches:false};
    var nav=document.createElement('div');nav.className='insta-nav';nav.hidden=true;
    nav.innerHTML='<button type="button" class="forrige">'+PIL+'</button><button type="button" class="pause"></button><button type="button" class="neste">'+PIL_H+'</button>';
    boks.appendChild(nav);
    var bForr=nav.querySelector('.forrige'),bPause=nav.querySelector('.pause'),bNeste=nav.querySelector('.neste');
    bForr.setAttribute('aria-label',tekst('web_f210_karusell_forrige','Previous'));
    bNeste.setAttribute('aria-label',tekst('web_f210_karusell_neste','Next'));
    var stoppet=redusert.matches,over=false,fokus=false,finger=false,synlig=!('IntersectionObserver' in window),timer=null;

    function rtl(){return getComputedStyle(spor).direction==='rtl'}
    function maks(){return Math.max(0,spor.scrollWidth-spor.clientWidth)}
    function pos(){return Math.abs(spor.scrollLeft)}
    function steg(){var k=spor.querySelector('.insta-kort');if(!k)return spor.clientWidth;
      var cs=getComputedStyle(spor),g=parseFloat(cs.columnGap||cs.gap)||0;return k.getBoundingClientRect().width+g}
    function gaa(maal){var m=maks();maal=Math.max(0,Math.min(m,maal));
      var x=rtl()?-maal:maal;
      if(spor.scrollTo)spor.scrollTo({left:x,behavior:redusert.matches?'auto':'smooth'});else spor.scrollLeft=x}
    function flytt(retning){var m=maks();if(m<=2)return;var p=pos();
      if(retning>0&&p>=m-2)gaa(0);
      else if(retning<0&&p<=2)gaa(m);
      else gaa(Math.round(p/steg()+retning)*steg())}
    function merkPause(){bPause.innerHTML=stoppet?SPILL:PAUSE;
      bPause.setAttribute('aria-label',stoppet?tekst('web_f82_demo_spill','Play'):tekst('web_f82_demo_pause','Pause'))}
    function stopp(){if(timer){clearInterval(timer);timer=null}}
    function kjor(){stopp();if(stoppet||over||fokus||finger||!synlig||document.hidden||maks()<=2)return;
      timer=setInterval(function(){flytt(1)},INTERVALL)}
    function oppdater(){var trengs=maks()>2;nav.hidden=!trengs;kjor()}

    bForr.addEventListener('click',function(){flytt(-1);kjor()});
    bNeste.addEventListener('click',function(){flytt(1);kjor()});
    bPause.addEventListener('click',function(){stoppet=!stoppet;merkPause();kjor()});
    spor.addEventListener('mouseenter',function(){over=true;stopp()});
    spor.addEventListener('mouseleave',function(){over=false;kjor()});
    boks.addEventListener('focusin',function(){fokus=true;stopp()});
    boks.addEventListener('focusout',function(e){if(!boks.contains(e.relatedTarget)){fokus=false;kjor()}});
    spor.addEventListener('touchstart',function(){finger=true;stopp()},{passive:true});
    spor.addEventListener('touchend',function(){finger=false;kjor()},{passive:true});
    spor.addEventListener('touchcancel',function(){finger=false;kjor()},{passive:true});
    document.addEventListener('visibilitychange',kjor);
    if(redusert.addEventListener)redusert.addEventListener('change',function(){if(redusert.matches){stoppet=true;merkPause()}kjor()});
    if('IntersectionObserver' in window){
      new IntersectionObserver(function(es){es.forEach(function(e){synlig=e.isIntersecting});kjor()},{threshold:0}).observe(spor)}
    var plan=false;function snart(){if(plan)return;plan=true;requestAnimationFrame(function(){plan=false;oppdater()})}
    window.addEventListener('resize',snart);window.addEventListener('load',snart);
    merkPause();oppdater()}
  if(document.readyState==='loading')document.addEventListener('DOMContentLoaded',start);else start();
})();
