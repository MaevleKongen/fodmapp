/* rNettPuss (22. des 2026). Lastes sist på alle sidene.
   1) Mobilmenyen lukkes ved valg, trykk utenfor og Escape. 2) «Last ned» i hodet får tekst når
   man ruller. 3) FAQ kan åpnes med tastaturet.
   4) Innholdslista på personvern og vilkår. 5) Korte sitater får større skrift. */
(function(){
  'use strict';
  var d=document;
  /* 1) Menyen */
  var meny=d.getElementById('mobileNav'),knapp=d.querySelector('.hamburger');
  if(meny&&knapp&&typeof window.closeMobileNav==='function'){
    var lukk=window.closeMobileNav;
    meny.addEventListener('click',function(e){if(e.target.closest('a'))lukk()});
    d.addEventListener('click',function(e){if(meny.classList.contains('apen')&&!e.target.closest('#mobileNav,.hamburger'))lukk()});
    d.addEventListener('keydown',function(e){if(e.key!=='Escape')return;
      if(meny.classList.contains('apen')){lukk();knapp.focus()}
      if(typeof window.closeLangModalForce==='function')window.closeLangModalForce()});
  }
  /* 2) «Last ned» i hodet får tekst når knappen i toppen av siden er rullet bort */
  var hode=d.querySelector('header'),maal=d.querySelector('.hero-buttons')||d.querySelector('.page-hero');
  if(hode&&maal&&hode.querySelector('.btn-mobile-download span')&&'IntersectionObserver' in window)
    new IntersectionObserver(function(l){var e=l[l.length-1];hode.classList.toggle('rullet',!e.isIntersecting&&e.boundingClientRect.top<200)},{rootMargin:'-64px 0px 0px 0px'}).observe(maal);
  /* Rask rulling: alt over og rett under skjermen er klart, så man aldri ser tomme felt */
  var venter=[].slice.call(d.querySelectorAll('.reveal:not(.visible)')),planlagt=false;
  function klar(){planlagt=false;venter=venter.filter(function(e){if(e.getBoundingClientRect().top>window.innerHeight+260)return true;e.classList.add('visible');return false});
    if(!venter.length)window.removeEventListener('scroll',ved)}
  function ved(){if(!planlagt){planlagt=true;requestAnimationFrame(klar)}}
  window.addEventListener('scroll',ved,{passive:true});ved();
  /* 3) FAQ */
  var faq=d.querySelectorAll('.faq-item');
  function merk(){faq.forEach(function(i){i.querySelector('.faq-question').setAttribute('aria-expanded',String(i.classList.contains('active')))})}
  faq.forEach(function(i){var q=i.querySelector('.faq-question');q.setAttribute('role','button');q.tabIndex=0;
    q.addEventListener('keydown',function(e){if(e.key==='Enter'||e.key===' '){e.preventDefault();i.click()}});
    i.addEventListener('click',function(){setTimeout(merk,0)})});
  merk();
  /* 4) Innholdslista */
  var inn=d.getElementById('innhold');
  if(inn){
    var rot=inn.parentNode,nav=inn.querySelector('nav');
    rot.querySelectorAll('h2').forEach(function(h,n){if(!h.id)h.id='del-'+(n+1);
      var a=d.createElement('a');a.href='#'+h.id;a.textContent=h.textContent;a.addEventListener('click',function(){inn.open=false});nav.appendChild(a)});
    inn.hidden=!nav.children.length;
  }
  /* 5) Sitatene */
  d.querySelectorAll('.review-quote').forEach(function(q){var n=q.textContent.length*(/[\u3040-\u9fff\uac00-\ud7af]/.test(q.textContent)?2:1);
    if(n<75)q.classList.add('kort-sitat');else if(n<150)q.classList.add('middels-sitat');else if(n>210)q.classList.add('langt-sitat')});
})();
