/* rNettWow: «Maskoten viser vei». Lastes sist på alle sidene. Stilen ligger i css/wow.css.
   1. Bakgrunnen og framdriftslinja følger rullingen (alle sider).
   2. Forsiden åpner inne i matbildet (#skann): rullingen zoomer ut til skanneren, skannlinja går over retten, og hver ingrediens får
      nivået sitt når linja passerer. Maskoten står ved siden av og skanner. Så glir turen opp over scenen som et ark.
      Turen (#features) er en festet scene der rullingen bytter stopp, snur dreieskiva og ruller i telefonene.
   3. Maskoten er én fast figur for hele siden. I turen følger den rullingen (hopp med piruett mellom stoppene). Etterpå hopper
      den til plassene (.maskot-plass[data-bev]) i seksjonene, og på bred skjerm går den i hjørnet imellom.
      3D-modellen (js/maskot1/maskot_pakke.js, lages av dsl/rNettWow_data/pakk_maskot.py i fodmapp-kode) hentes etter at siden er lastet; til da, og uten WebGL eller med «spar data», vises stillbilder.
   Med «reduser bevegelse» gjør skriptet ingenting: da står turen som vanlige seksjoner (se css/wow.css). */
(function () {
  'use strict';
  var d = document, rot = d.documentElement, W = window;
  var skript = d.currentScript, jsSti = skript && skript.src ? skript.src.replace(/wow\.js.*$/, '') : 'js/';
  var rolig = !!(W.matchMedia && W.matchMedia('(prefers-reduced-motion: reduce)').matches);
  var klem = function (x) { return x < 0 ? 0 : x > 1 ? 1 : x; };
  var glatt = function (h) { return h * h * h * (h * (h * 6 - 15) + 10); };
  var liste = function (rotEl, q) { return Array.prototype.slice.call(rotEl.querySelectorAll(q)); };

  var bak = d.createElement('div'); bak.className = 'wow-bak'; bak.setAttribute('aria-hidden', 'true'); bak.innerHTML = '<i></i><i></i><i></i>';
  d.body.insertBefore(bak, d.body.firstChild);
  if (rolig) return;
  var linje = d.createElement('div'); linje.className = 'wow-linje'; linje.setAttribute('aria-hidden', 'true'); linje.innerHTML = '<i></i>';
  d.body.appendChild(linje);
  var sisteY = -1;
  function side() {
    var y = W.pageYOffset || 0; if (y === sisteY) return; sisteY = y;
    var s = klem(y / Math.max(1, rot.scrollHeight - W.innerHeight)).toFixed(4);
    bak.style.setProperty('--side', s); linje.style.setProperty('--side', s);
  }

  var tur = d.querySelector('.tur'), skann = d.getElementById('skann'), mk = d.getElementById('maskot');
  if (!tur || !skann || !mk || W.innerHeight < 520) {            // undersidene: bare bakgrunnen og linja
    var venter = false;
    W.addEventListener('scroll', function () { if (venter) return; venter = true; requestAnimationFrame(function () { venter = false; side(); }); }, { passive: true });
    side(); return;
  }

  rot.classList.add('wow-paa');
  var scene = tur.querySelector('.tur-scene'), stopp = liste(tur, '.stopp'), N = stopp.length;
  var lys = liste(tur, '.tur-lys i'), prikker = liste(tur, '.tur-prikker li');
  var bobler = liste(mk, '.boble'), dra = mk.querySelector('.maskot-dra'), kropp = mk.querySelector('.maskot-kropp');
  var lerret = d.getElementById('maskotLerret'), plakat = d.getElementById('maskotPlakat');
  var bildeSti = plakat.getAttribute('src').replace(/[^\/]+\.webp.*$/, '');
  var IDS = stopp.map(function (s) { return s.getAttribute('data-bev'); });
  var tlfKropp = stopp.map(function (s) { return s.querySelector('.tlf-kropp'); });
  var plasser = liste(d, '.maskot-plass');
  var rtl = rot.getAttribute('dir') === 'rtl';
  var A = [], grunn = 400, m3d = null, vist = 'vinker', bred = true, B = 0, H = 0;
  var maalP = 0, naaP = 0, aktiv = -1, boble = -1, hopperTur = false, sisteSkive = -1;
  var pose = null, hopp = null, nokkel = 'skann', borte = false, plassNaa = null;

  // Båndene med navnet (glir sidelengs med rullingen) og elementene som får dybde av rullingen (--v, se css/wow.css)
  [['#how', ''], ['.cta-outer', ' varm']].forEach(function (b) {
    var foer = d.querySelector(b[0]); if (!foer) return;
    var el = d.createElement('div'); el.className = 'wow-band' + b[1]; el.setAttribute('aria-hidden', 'true'); el.innerHTML = '<span></span>';
    foer.parentNode.insertBefore(el, foer);
  });
  var dybde = liste(d, '.fane-scene,.dagbok-scene,.toalett-scene,.naering-scene,.demo-scene,.rapport-bilde,.cta-section,.wow-band'), dybdeY = -1;
  function settDybde(vh) {
    var y = W.pageYOffset || 0; if (y === dybdeY) return; dybdeY = y;
    for (var i = 0; i < dybde.length; i++) {
      var r = dybde[i].getBoundingClientRect(); if (!r.height || r.bottom < -120 || r.top > vh + 120) continue;
      var v = Math.max(-1, Math.min(1, (r.top + r.height / 2 - vh / 2) / (vh / 2 + r.height / 2)));
      dybde[i].style.setProperty('--v', v.toFixed(3));
    }
  }

  // Plassene til maskoten på hvert stopp: x og y som andel av scenen, s = størrelse i px, v = hvilken vei den ser.
  function maal() {
    var hode = d.getElementById('siteHeader'); if (hode) rot.style.setProperty('--w-hode', hode.offsetHeight + 'px');
    B = scene.clientWidth; H = scene.clientHeight; bred = B >= 900; A = [];
    var i, s, a;
    if (bred) {
      s = Math.min(H * .5, B * .29);
      for (i = 0; i < N; i++) A.push(i % 2 === 0 ? { x: .85, y: .61, s: s, v: -.38 } : { x: .15, y: .61, s: s, v: .38 });
    } else {
      s = Math.min(B * .5, H * .27);
      for (i = 0; i < N; i++) A.push(i % 2 === 0 ? { x: .79, y: .835, s: s, v: -.3 } : { x: .21, y: .835, s: s, v: .3 });
    }
    if (rtl) for (i = 0; i < A.length; i++) { a = A[i]; a.x = 1 - a.x; a.v = -a.v; }
    maalSkann();
    grunn = Math.round(Math.max.apply(null, A.concat([SK.start, SK.skann, SK.svar]).map(function (p) { return p.s; })));
    kropp.style.setProperty('--grunn', grunn + 'px');
  }

  function settAktiv(a) {
    if (a === aktiv) return; aktiv = a;
    for (var k = 0; k < N; k++) {
      stopp[k].classList.toggle('er-paa', k === a); stopp[k].classList.toggle('er-forbi', k < a);
      if (lys[k]) lys[k].classList.toggle('er-paa', k === a);
      if (prikker[k]) prikker[k].classList.toggle('er-paa', k === a);
    }
  }
  function settBoble(nr) {   // -1 = ingen
    if (nr === boble) return; boble = nr;
    bobler.forEach(function (b) { b.classList.toggle('er-paa', +b.getAttribute('data-nr') === nr); });
    if (dra) dra.classList.toggle('er-paa', nr === 0);
  }

  // ── Skann-åpningen ── q = 0–1 mens scenen spiller, dekk = 0–1 mens turen glir over den.
  var sScene = skann.querySelector('.skann-scene'), ramme = skann.querySelector('.ramme'), funn = liste(skann, '.funn'), SK = {}, R = 0, naaY = -1, sisteY2 = -1;
  var S = { z: 0, sk: 0, m: 0, dekk: 0 };
  var myk = function (t) { t = klem(t); return t * t * (3 - 2 * t); };
  function maalSkann() {
    R = ramme.offsetWidth;
    // Bildet er 4:3 og stikker utenfor den kvadratiske ramma til den er zoomet ut, så det holder å dekke skjermen med hele bildet
    skann.style.setProperty('--s0', (Math.max(B / (R * 4 / 3), H / R) * 1.03).toFixed(3));
    SK = bred ? {
      start: { x: .8, y: .6, s: Math.min(H * .62, B * .33), v: -.25 },
      skann: { x: .5 + (R / 2 + Math.min(H * .5, B * .27) * .42) / B, y: .62, s: Math.min(H * .5, B * .27), v: -.55 },
      svar: { x: .27 + R * .4 / B, y: .77, s: Math.min(H * .34, B * .2), v: .3 }
    } : {
      start: { x: .74, y: .27, s: Math.min(B * .5, H * .25), v: -.2 },
      skann: { x: .75, y: .845, s: Math.min(B * .54, H * .27), v: -.35 },
      svar: { x: .84, y: .39, s: Math.min(B * .36, H * .19), v: -.2 }
    };
    if (rtl) Object.keys(SK).forEach(function (k) { SK[k].x = 1 - SK[k].x; SK[k].v = -SK[k].v; });
    // Lange navn på smal skjerm: pilla skyves inn mot prikken, så den aldri går utenfor skjermkanten
    funn.forEach(function (f) {
      var p = f.querySelector('.pille'), v = f.classList.contains('v'), x = (B - R) / 2 + f.offsetLeft, b = p.offsetWidth;
      var ut = v ? 8 - (x - 14 - b) : x + 14 + b - (B - 8);
      p.style[v ? 'marginRight' : 'marginLeft'] = ut > 0 ? -Math.ceil(ut) + 'px' : '';
    });
    sisteY2 = -1;
  }
  function tegnSkann(vh) {
    var maal = Math.min(Math.max(0, -skann.getBoundingClientRect().top), skann.offsetHeight);
    if (naaY < 0) naaY = maal; naaY += (maal - naaY) * .16; if (Math.abs(maal - naaY) < .3) naaY = maal;
    if (naaY === sisteY2) return; sisteY2 = naaY;
    var l = Math.max(1, skann.offsetHeight - 2 * H), q = klem(naaY / l);
    // arket følger den ekte rullingen, ikke den glattede: --dekk regnes av hvor turen faktisk er
    S.z = myk(q / .2); S.sk = klem((q - .23) / .42); S.m = myk((q - .72) / .2);
    var st = skann.style;
    st.setProperty('--z', S.z.toFixed(4)); st.setProperty('--sk', S.sk.toFixed(4)); st.setProperty('--m', S.m.toFixed(4));
    funn.forEach(function (f) { f.classList.toggle('er-paa', S.z > .97 && S.sk * 100 >= +f.getAttribute('data-y')); });
    skann.classList.toggle('er-rullet', S.z > .24); skann.classList.toggle('er-zoomet', S.z > .5); skann.classList.toggle('er-ferdig', S.m > .55);
    // Toppen er hvit så lenge bildet når opp bak den
    var s0 = +skann.style.getPropertyValue('--s0') || 3;
    rot.classList.toggle('over-foto', R * (s0 - (s0 - 1) * S.z) / 2 > H / 2 - 24);
  }
  function settDekk(topp) {
    var n = klem(1 - topp / H); if (n === S.dekk) return; S.dekk = n;
    skann.style.setProperty('--dekk', n.toFixed(4)); tur.style.setProperty('--dekk', n.toFixed(4));
  }
  function skannPose() {
    var f = SK.start, t = SK.skann, e = S.z, id = e < .5 ? 'vinker' : 'skanner';
    if (S.m > 0) { f = SK.skann; t = SK.svar; e = S.m; id = e < .5 ? 'skanner' : 'tommel'; }
    var bue = Math.sin(Math.PI * e), retning = (t.x >= f.x) !== (S.m > 0) ? 1 : -1;
    return { x: (f.x + (t.x - f.x) * e) * B, y: (f.y + (t.y - f.y) * e) * H - bue * H * .1, s: (f.s + (t.s - f.s) * e) * (1 - .08 * bue),
      v: f.v + (t.v - f.v) * e + retning * e * Math.PI * 2, id: id, n: 'skann' };
  }

  // Turen: x = hvor langt (0–N). Maskoten står i ro midt i et stopp og hopper i en bue med en hel piruett over hver grense.
  // Bevegelsen byttes midt i hoppet, akkurat når den har ryggen til.
  function turPose(x, topp) {
    var b = Math.max(1, Math.min(N - 1, Math.round(x))), h = klem((x - (b - .23)) / .46), e = glatt(h);
    var fra = A[b - 1], til = A[b], bue = Math.sin(Math.PI * e), retning = til.x >= fra.x ? 1 : -1;
    hopperTur = e > .03 && e < .97;
    return {
      x: (fra.x + (til.x - fra.x) * e) * B, y: topp + (fra.y + (til.y - fra.y) * e) * H - bue * H * .15,
      s: (fra.s + (til.s - fra.s) * e) * (1 - .1 * bue),
      v: fra.v + (til.v - fra.v) * e + retning * e * Math.PI * 2 + Math.sin(x * Math.PI * 2) * .16,
      id: IDS[e < .5 ? b - 1 : b], n: 'tur'
    };
  }

  // Etter turen: plassen som er synlig, ellers hjørnet (bred skjerm) eller borte (smal skjerm).
  function plassPose(vh) {
    var best = null, bd = 1e9, i, r, cy, dd;
    if (plassNaa) {
      r = plassNaa.getBoundingClientRect(); cy = r.top + r.height / 2;
      if (r.width && cy > vh * .04 && cy < vh * .96) best = plassNaa; else plassNaa = null;
    }
    if (!best) for (i = 0; i < plasser.length; i++) {
      r = plasser[i].getBoundingClientRect(); if (!r.width) continue; cy = r.top + r.height / 2;
      if (cy > vh * .12 && cy < vh * .92) { dd = Math.abs(cy - vh * .5); if (dd < bd) { bd = dd; best = plasser[i]; } }
    }
    if (best) {
      plassNaa = best; r = best.getBoundingClientRect();
      return { x: r.left + r.width / 2, y: r.top + r.height / 2, s: r.width * 1.32, v: 0, id: best.getAttribute('data-bev'), n: 'p' + plasser.indexOf(best) };
    }
    if (!bred) return null;
    return { x: rtl ? 78 : W.innerWidth - 78, y: vh - 76, s: 142, v: rtl ? .4 : -.4, id: 'tur', n: 'hjorne' };
  }

  function tegn(p) {
    mk.style.transform = 'translate3d(' + p.x.toFixed(1) + 'px,' + p.y.toFixed(1) + 'px,0)';
    mk.style.setProperty('--ms', p.s.toFixed(1) + 'px');
    kropp.style.transform = 'translate(-50%,-50%) scale(' + (p.s / grunn).toFixed(4) + ')';
    if (m3d) { m3d.snu(p.v); m3d.velg(p.id); }
    else if (vist !== p.id) { vist = p.id; plakat.src = bildeSti + p.id + '.webp'; }
  }

  function slag(na) {
    requestAnimationFrame(slag);
    side();
    var r = tur.getBoundingClientRect(), vh = W.innerHeight, lengde = Math.max(1, r.height - H);
    settDybde(vh);
    maalP = klem(-r.top / lengde);
    naaP += (maalP - naaP) * .16; if (Math.abs(maalP - naaP) < .00005) naaP = maalP;
    var x = naaP * N, a = Math.min(N - 1, Math.floor(x)), iTur = r.bottom > vh * .62;
    settAktiv(a);
    if (Math.abs(naaP - sisteSkive) > .0002) { sisteSkive = naaP; scene.style.setProperty('--p', naaP.toFixed(4)); }
    // Telefonen på det aktive stoppet ruller litt i innholdet mens man er der
    var tk = tlfKropp[a];
    if (tk && iTur) { var mx = Math.min(tk.scrollHeight - tk.clientHeight, tk.clientHeight * .9); if (mx > 4) tk.scrollTop = mx * glatt(klem((x - a - .22) / .6)); }

    tegnSkann(vh); settDekk(r.top);
    // Maskoten bytter fra skanneren til turen når arket har dekket halve skjermen
    var iSkann = r.top > vh * .5, m = iSkann ? skannPose() : iTur ? turPose(x, scene.getBoundingClientRect().top) : plassPose(vh);
    settBoble(hopp ? -1 : iSkann ? (S.z < .02 ? 0 : S.sk > .02 && S.sk < .98 ? 1 : -1) :
      iTur && a > 0 && !hopperTur && Math.abs(maalP - naaP) < .02 ? a + 1 : -1);
    var ny = m ? m.n : 'borte';
    if (ny !== nokkel) {
      if (!m) { borte = true; mk.classList.add('borte'); hopp = null; }
      else if (borte || !pose) { borte = false; mk.classList.remove('borte'); hopp = null; }
      else hopp = { fra: { x: pose.x, y: pose.y, s: pose.s, v: pose.v, id: pose.id }, t0: na, tid: 950, retning: m.x >= pose.x ? 1 : -1 };
      nokkel = ny;
    }
    mk.classList.toggle('hopper', !!hopp || (iTur && !iSkann && hopperTur));
    if (r.top <= 0) rot.classList.add('forbi-skann');
    if (!m) return;
    if (hopp) {
      var e = glatt(klem((na - hopp.t0) / hopp.tid)), bue = Math.sin(Math.PI * e), f = hopp.fra;
      pose = { x: f.x + (m.x - f.x) * e, y: f.y + (m.y - f.y) * e - bue * Math.min(vh * .16, 150), s: (f.s + (m.s - f.s) * e) * (1 - .1 * bue),
        v: f.v + (m.v - f.v) * e + hopp.retning * e * Math.PI * 2, id: e < .5 ? f.id : m.id };
      if (e >= 1) { hopp = null; pose.v = m.v; }
    } else pose = m;
    tegn(pose);
  }

  maal();
  W.addEventListener('resize', maal);
  if (d.fonts && d.fonts.ready) d.fonts.ready.then(maal);   // navnenes bredde måles når skriften er på plass
  // Tastatur: et fokusert element i et stopp som ikke vises, ruller siden dit
  stopp.forEach(function (s, k) {
    s.addEventListener('focusin', function () {
      if (k === aktiv) return; var r = tur.getBoundingClientRect();
      W.scrollTo(0, (W.pageYOffset || 0) + r.top + (k + .5) / N * (r.height - H));
    });
  });
  // Et trykk på rulletegnet spiller av skanningen. Stopper med en gang brukeren ruller selv.
  var rullTil = 0;
  function stoppRull() { rullTil = 0; }
  ['wheel', 'touchstart', 'pointerdown', 'keydown'].forEach(function (n) { W.addEventListener(n, stoppRull, { passive: true }); });
  skann.querySelector('.skann-rull').addEventListener('click', function () {
    var fra = W.pageYOffset || 0, til = skann.getBoundingClientRect().top + fra + (skann.offsetHeight - 2 * H) * .96, t0 = 0, nr = rullTil = Math.random();
    requestAnimationFrame(function steg(na) {
      if (rullTil !== nr) return; if (!t0) t0 = na;
      var t = klem((na - t0) / 5600);
      W.scrollTo({ top: fra + (til - fra) * (t < .12 ? t * t / .24 * 1.064 : (t - .06) * 1.064), behavior: 'instant' });
      if (t < 1) requestAnimationFrame(steg);
    });
  });
  // Lerretet rundt figuren er større enn figuren: et trykk uten å dra går videre til knappen som ligger under
  var ned = null;
  lerret.addEventListener('pointerdown', function (e) { ned = [e.clientX, e.clientY]; });
  lerret.addEventListener('click', function (e) {
    if (ned && Math.abs(e.clientX - ned[0]) + Math.abs(e.clientY - ned[1]) > 10) return;
    var l = d.elementsFromPoint(e.clientX, e.clientY);
    for (var i = 0; i < l.length; i++) {
      var t = mk.contains(l[i]) ? null : l[i].closest('a,button,summary,input,textarea,.faq-question,.stlf');
      if (t) { if (/^(INPUT|TEXTAREA)$/.test(t.tagName)) t.focus(); else t.click(); return; }
    }
  });
  requestAnimationFrame(slag);

  // 3D-modellen hentes etter at siden er tegnet. Til den er klar (eller uten WebGL / med «spar data») vises stillbildene.
  function hent3d() {
    var nett = navigator.connection; if (nett && nett.saveData) return;
    import(jsSti + 'maskot1/maskot_pakke.js').then(function (modul) {
      try {
        m3d = modul.start(lerret, { id: vist, klar: function () { rot.classList.add('har-3d'); } });
        m3d.forbered(['vinker', 'skanner', 'tommel'].concat(IDS, plasser.map(function (p) { return p.getAttribute('data-bev'); }), ['tur']));
      } catch (feil) { m3d = null; }
    }).catch(function () { });
  }
  if (d.readyState === 'complete') hent3d(); else W.addEventListener('load', hent3d);
})();
