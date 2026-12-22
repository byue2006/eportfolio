/* Brian Yue · portfolio · shared behavior for every page.
   Everything here is progressive: the site works with JS off. */
(function () {
  var doc = document.documentElement;
  var body = document.body;
  var base = body.getAttribute('data-base') || '';
  var reduce = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  var finePointer = window.matchMedia('(hover: hover) and (pointer: fine)').matches;

  /* ---------- header: solid after scroll, hides on scroll down ---------- */
  var header = document.querySelector('.site-header');
  var progress = document.querySelector('.progress');
  var lastY = window.scrollY, ticking = false;
  function onScroll() {
    var y = window.scrollY;
    if (header) {
      header.classList.toggle('scrolled', y > 12);
      var menuOpen = body.classList.contains('menu-open');
      if (!menuOpen && !doc.classList.contains('present') && y > 240 && y > lastY + 4) header.classList.add('hide');
      else if (y < lastY - 4 || y < 240) header.classList.remove('hide');
    }
    if (progress) {
      var max = document.documentElement.scrollHeight - window.innerHeight;
      progress.style.transform = 'scaleX(' + (max > 0 ? Math.min(1, y / max) : 0) + ')';
    }
    lastY = y;
    ticking = false;
  }
  window.addEventListener('scroll', function () {
    if (!ticking) { requestAnimationFrame(onScroll); ticking = true; }
  }, { passive: true });
  onScroll();

  /* ---------- mobile menu ---------- */
  var menuBtn = document.querySelector('.menu-btn');
  var menu = document.getElementById('menu');
  function setMenu(open) {
    if (!menu || !menuBtn) return;
    var r = menuBtn.getBoundingClientRect(), cx = r.left + r.width / 2, cy = r.top + r.height / 2;
    menu.style.setProperty('--ox', cx + 'px'); menu.style.setProperty('--oy', cy + 'px');
    menu.style.setProperty('--or', Math.ceil(Math.hypot(Math.max(cx, innerWidth - cx), Math.max(cy, innerHeight - cy))) + 'px');
    menu.classList.toggle('open', open);
    body.classList.toggle('menu-open', open);
    menuBtn.setAttribute('aria-expanded', open ? 'true' : 'false');
    var label = menuBtn.querySelector('span');
    label.textContent = open ? 'Close' : 'Menu';
    label.classList.remove('swap'); void label.offsetWidth; label.classList.add('swap');
    if (open) { header.classList.remove('hide'); menu.removeAttribute('inert'); }
    else menu.setAttribute('inert', '');
  }
  if (menuBtn) {
    menuBtn.addEventListener('click', function () { setMenu(!menu.classList.contains('open')); });
    menu.addEventListener('click', function (e) { if (e.target.closest('a')) setMenu(false); });
    document.addEventListener('keydown', function (e) { if (e.key === 'Escape' && menu.classList.contains('open')) setMenu(false); });
  }

  /* ---------- headline word reveal ---------- */
  document.querySelectorAll('.split').forEach(function (el) {
    var i = 0;
    function wrap(node) {
      Array.prototype.slice.call(node.childNodes).forEach(function (child) {
        if (child.nodeType === 3) {
          var frag = document.createDocumentFragment();
          child.textContent.split(/(\s+)/).forEach(function (part) {
            if (!part) return;
            if (/^\s+$/.test(part)) { frag.appendChild(document.createTextNode(part)); return; }
            var w = document.createElement('span'); w.className = 'w';
            var s = document.createElement('span'); s.textContent = part; s.style.setProperty('--i', i++);
            w.appendChild(s); frag.appendChild(w);
          });
          node.replaceChild(frag, child);
        } else if (child.nodeType === 1 && child.tagName !== 'BR') {
          wrap(child);
        }
      });
    }
    el.setAttribute('aria-label', el.textContent.replace(/\s+/g, ' ').trim());
    wrap(el);
    el.querySelectorAll('.w').forEach(function (w) { w.setAttribute('aria-hidden', 'true'); });
  });

  /* ---------- reveal on scroll ---------- */
  var revealEls = document.querySelectorAll('[data-reveal]');
  if ('IntersectionObserver' in window && !reduce) {
    var io = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (en.isIntersecting) { en.target.classList.add('in'); io.unobserve(en.target); }
      });
    }, { rootMargin: '0px 0px -8% 0px', threshold: 0.08 });
    revealEls.forEach(function (el) { io.observe(el); });
  } else {
    revealEls.forEach(function (el) { el.classList.add('in'); });
  }

  /* ---------- marquee: second copy for a seamless loop (kept out of the page text) ---------- */
  document.querySelectorAll('.marquee-track').forEach(function (track) {
    var ul = track.querySelector('ul');
    if (ul && track.children.length === 1) { var copy = ul.cloneNode(true); copy.setAttribute('aria-hidden', 'true'); track.appendChild(copy); }
  });

  /* ---------- hero crosshair with coordinate readout ---------- */
  var hero = document.querySelector('.hero');
  var xh = hero && hero.querySelector('.xhair');
  if (xh && finePointer && !reduce) {
    var xl = xh.querySelector('.xl'), yl = xh.querySelector('.yl'), ro = xh.querySelector('.ro');
    var hx = 0, hy = 0, raf = 0;
    hero.addEventListener('pointermove', function (e) {
      var r = hero.getBoundingClientRect();
      hx = e.clientX - r.left; hy = e.clientY - r.top;
      xh.classList.add('live');
      if (!raf) raf = requestAnimationFrame(function () {
        xl.style.transform = 'translateY(' + hy + 'px)';
        yl.style.transform = 'translateX(' + hx + 'px)';
        ro.style.transform = 'translate(' + hx + 'px,' + hy + 'px)';
        ro.textContent = 'X ' + String(Math.round(hx)).padStart(4, '0') + '  Y ' + String(Math.round(hy)).padStart(4, '0');
        raf = 0;
      });
    });
  }

  /* ---------- table of contents scroll-spy (project pages) ---------- */
  var tocLinks = document.querySelectorAll('.toc a');
  if (tocLinks.length && 'IntersectionObserver' in window) {
    var map = {};
    tocLinks.forEach(function (a) { map[a.getAttribute('href').slice(1)] = a; });
    var spy = new IntersectionObserver(function (entries) {
      entries.forEach(function (en) {
        if (en.isIntersecting) {
          tocLinks.forEach(function (a) { a.classList.remove('active'); });
          var a = map[en.target.id]; if (a) a.classList.add('active');
        }
      });
    }, { rootMargin: '-35% 0px -60% 0px' });
    Object.keys(map).forEach(function (id) { var s = document.getElementById(id); if (s) spy.observe(s); });
  }

  /* ---------- copy email ---------- */
  document.querySelectorAll('[data-copy]').forEach(function (btn) {
    var hint = btn.querySelector('.hint');
    var original = hint ? hint.textContent : '';
    btn.addEventListener('click', function () {
      var text = btn.getAttribute('data-copy');
      function done() {   // a pulse confirms it (CSS), and the hint fades in through a blur
        clearTimeout(btn._t); btn.classList.remove('done'); void btn.offsetWidth;
        btn.classList.add('done'); if (hint) hint.textContent = 'Copied';
        btn._t = setTimeout(function () { btn.classList.remove('done'); if (hint) hint.textContent = original; }, 1600);
      }
      if (navigator.clipboard && navigator.clipboard.writeText) {
        navigator.clipboard.writeText(text).then(done, function () { location.href = 'mailto:' + text; });
      } else { location.href = 'mailto:' + text; }
    });
  });

  /* ---------- local time in footer ---------- */
  var clock = document.querySelector('[data-clock]');
  if (clock && window.Intl) {
    var fmt = new Intl.DateTimeFormat('en-US', { hour: 'numeric', minute: '2-digit', timeZone: 'America/New_York', timeZoneName: 'short' });
    var tick = function () { clock.textContent = 'Durham, NC · ' + fmt.format(new Date()); };
    tick(); setInterval(tick, 30000);
  }

  /* ---------- personal page: build_site.py prerenders the tiles and photos; this lays the photos out in columns ---------- */
  var el = function (tag, cls, text) { var e = document.createElement(tag); if (cls) e.className = cls; if (text != null) e.textContent = text; return e; };
  var tiles = document.getElementById('ptiles');
  var sections = document.getElementById('psections');
  var layouts = [];
  if (tiles && sections) {
    sections.querySelectorAll('.masonry').forEach(function (grid) {
      var figs = Array.prototype.slice.call(grid.querySelectorAll('figure')).map(function (f) {
        var im = f.querySelector('img'); var w = im && +im.getAttribute('width'), h = im && +im.getAttribute('height');
        f._ratio = (w && h) ? h / w : 1; return f;
      });
      layouts.push({ grid: grid, figs: figs, n: 0 });
    });
  }
  if (layouts.length || (sections && tiles)) {
    /* row-major masonry: each photo goes to the shortest column, so reading order
       left to right follows the sorted order */
    var layoutAll = function (force) {
      layouts.forEach(function (L) {
        var w = L.grid.clientWidth || window.innerWidth;
        var n = w >= 980 ? 3 : (w >= 560 ? 2 : 1);
        if (!force && n === L.n) return;
        L.n = n; L.grid.innerHTML = '';
        var cols = [], hs = [];
        for (var k = 0; k < n; k++) { var col = el('div', 'col'); L.grid.appendChild(col); cols.push(col); hs.push(0); }
        L.figs.forEach(function (f) { var j = hs.indexOf(Math.min.apply(null, hs)); cols[j].appendChild(f); hs[j] += f._ratio + 0.12; });
      });
    };
    layoutAll(true);
    var rt; window.addEventListener('resize', function () { clearTimeout(rt); rt = setTimeout(function () { layoutAll(false); }, 120); });
    if ('IntersectionObserver' in window && !reduce) {
      var io2 = new IntersectionObserver(function (es) { es.forEach(function (en) { if (en.isIntersecting) { en.target.classList.add('in'); io2.unobserve(en.target); } }); }, { rootMargin: '0px 0px -8% 0px', threshold: 0.05 });
      sections.querySelectorAll('[data-reveal]').forEach(function (s) { io2.observe(s); });
    } else { sections.querySelectorAll('[data-reveal]').forEach(function (s) { s.classList.add('in'); }); }
    var hashEl = location.hash && document.getElementById(location.hash.slice(1));
    if (hashEl) setTimeout(function () { hashEl.scrollIntoView(); }, 60);
  }

  /* ---------- lightbox ----------
     The picture grows out of the thumbnail you clicked and shrinks back into it on close (the thumbnail's own copy shows at
     once, so the box is right before the full-size file arrives). Arrows, keys or a swipe move through the figure group; at
     the first or last picture it gives a little and springs back instead of wrapping. A swipe tilts with its speed. */
  var dlg = document.getElementById('lightbox');
  if (dlg && typeof dlg.showModal === 'function') {
    var lbImg = dlg.querySelector('img'), lbCap = dlg.querySelector('.lb-cap');
    var group = [], index = 0, closing = false, dragged = false;
    var motion = function () { return !reduce && !doc.classList.contains('present') && typeof lbImg.animate === 'function'; };
    var EASE = 'cubic-bezier(.2,.8,.2,1)';
    var captionFor = function (a) {
      if (a.getAttribute('data-caption')) return a.getAttribute('data-caption');
      var fig = a.closest('figure'); var cap = fig && fig.querySelector('figcaption');
      if (!cap) { var im = a.querySelector('img'); return im ? im.alt : ''; }
      var num = cap.querySelector('b'); var all = cap.textContent.trim();
      return num ? num.textContent + '  ' + all.slice(num.textContent.length).trim() : all;
    };
    var thumbOf = function (a) { var im = a && a.querySelector('img'); return im && im.complete && im.naturalWidth ? im : null; };
    var setNav = function () {
      var many = group.length > 1;
      dlg.querySelectorAll('[data-step]').forEach(function (b) {
        var s = Number(b.getAttribute('data-step'));
        var edge = many && ((s < 0 && index === 0) || (s > 0 && index === group.length - 1));
        b.hidden = !many; b.classList.toggle('at-edge', edge); b.setAttribute('aria-disabled', edge ? 'true' : 'false');
      });
    };
    /* show group member a: the copy already on the page first, sized as the full file will be, then the full file */
    var put = function (a) {
      var im = a.querySelector('img'), quick = thumbOf(a), full = a.getAttribute('href');
      dlg.classList.remove('zoomed'); dlg.classList.add('no-zoom');
      lbImg.style.width = '';
      var settle = function () {
        if (group[index] !== a || lbImg.getAttribute('src') !== full) return;
        lbImg.style.width = '';
        dlg.classList.toggle('no-zoom', lbImg.naturalWidth < lbImg.clientWidth * 1.2);
      };
      lbImg.onload = settle;
      lbImg.alt = im ? im.alt : '';
      lbCap.textContent = captionFor(a);
      var quickSrc = quick ? (quick.currentSrc || quick.src) : '';
      if (quickSrc && quickSrc !== new URL(full, location.href).href) {
        var nw = +quick.getAttribute('width') || quick.naturalWidth, nh = +quick.getAttribute('height') || quick.naturalHeight;
        var maxW = Math.min(innerWidth * 0.96, 1400), maxH = innerHeight * 0.94 - 72;
        lbImg.style.width = Math.round(Math.min(nw, maxW, maxH * nw / nh)) + 'px';
        lbImg.src = quickSrc;
        var pre = new Image();
        pre.onload = function () { if (group[index] === a) lbImg.src = full; };
        pre.src = full;
      } else {
        lbImg.src = full;
      }
    };
    /* the thumbnail's visible box, and how the full picture has to be scaled and cropped to match it */
    var flip = function (im, closingAnim) {
      if (!im || !motion()) return null;
      var T = im.getBoundingClientRect(), F = lbImg.getBoundingClientRect();
      if (!T.width || !F.width || T.bottom < 0 || T.top > innerHeight) return null;
      var cs = getComputedStyle(im), pos = (cs.objectPosition || '50% 50%').split(' ');
      var pct = function (v) { return /%$/.test(v || '') ? parseFloat(v) / 100 : 0.5; };
      var px = pct(pos[0]), py = pct(pos[1] || pos[0]);
      var pl = parseFloat(cs.paddingLeft) || 0, pr = parseFloat(cs.paddingRight) || 0, pt = parseFloat(cs.paddingTop) || 0, pb = parseFloat(cs.paddingBottom) || 0;
      var box = { left: T.left + pl, top: T.top + pt, width: T.width - pl - pr, height: T.height - pt - pb };
      if (cs.objectFit === 'contain') {   // the picture sits inside its box: start from the picture itself
        var c = Math.min(box.width / im.naturalWidth, box.height / im.naturalHeight), w = im.naturalWidth * c, h = im.naturalHeight * c;
        box = { left: box.left + (box.width - w) * px, top: box.top + (box.height - h) * py, width: w, height: h };
      }
      var s = Math.max(box.width / F.width, box.height / F.height);
      var ox = F.width - box.width / s, oy = F.height - box.height / s;
      var l = ox * px, r = ox - l, t = oy * py, b = oy - t;
      var tx = (box.left + box.width / 2) - (F.left + F.width / 2) - s * (l - r) / 2;
      var ty = (box.top + box.height / 2) - (F.top + F.height / 2) - s * (t - b) / 2;
      var frame = im.closest('.frame, .media, .ptile-media') || im;
      var rad = (parseFloat(getComputedStyle(frame).borderTopLeftRadius) || 0) / s;
      var small = { transform: 'translate(' + tx + 'px,' + ty + 'px) scale(' + s + ')', clipPath: 'inset(' + t + 'px ' + r + 'px ' + b + 'px ' + l + 'px round ' + rad + 'px)' };
      var big = { transform: 'none', clipPath: 'inset(0px 0px 0px 0px round 6px)' };
      im.style.visibility = 'hidden';
      var anim = lbImg.animate(closingAnim ? [big, small] : [small, big], { duration: closingAnim ? 300 : 440, easing: EASE, fill: 'forwards' });
      return anim;
    };
    var openLb = function (a) {
      put(a); setNav();
      dlg.showModal();
      var im = thumbOf(a), anim = flip(im, false);
      if (motion()) { dlg.classList.add('opening'); setTimeout(function () { dlg.classList.remove('opening'); }, 700); }
      if (anim) anim.onfinish = function () { anim.cancel(); im.style.visibility = ''; };
    };
    var closeLb = function () {
      if (!dlg.open || closing) return;
      var im = thumbOf(group[index]);
      if (!motion() || dlg.classList.contains('zoomed')) { dlg.close(); return; }
      closing = true; dlg.classList.add('closing');
      var anim = flip(im, true) || lbImg.animate([{ opacity: 1, transform: 'none' }, { opacity: 0, transform: 'scale(.96)' }], { duration: 200, easing: 'ease-in', fill: 'forwards' });
      anim.onfinish = function () {
        dlg.close(); anim.cancel(); if (im) im.style.visibility = '';
        closing = false; dlg.classList.remove('closing');
      };
    };
    /* past the first or last picture: give a little, then spring back */
    var rubber = function (x) { var d = 110, sgn = x < 0 ? -1 : 1; x = Math.abs(x); return sgn * (1 - 1 / (x * 0.55 / d + 1)) * d; };
    var bounce = function (dir) {
      if (!motion()) return;
      lbImg.animate([{ transform: 'none' }, { transform: 'translateX(' + (dir * 22) + 'px)', offset: 0.3 }, { transform: 'none' }], { duration: 420, easing: 'ease-out' });
    };
    var go = function (dir, from) {
      var j = index + dir;
      if (j < 0 || j >= group.length) { bounce(dir); return; }
      index = j; put(group[index]); setNav();
      if (motion()) lbImg.animate([{ transform: from || 'translateX(' + (dir * 48) + 'px)', opacity: 0 }, { transform: 'none', opacity: 1 }], { duration: 280, easing: EASE });
    };
    document.addEventListener('click', function (e) {
      var a = e.target.closest('a[data-lightbox]');
      if (!a || !a.getAttribute('href') || e.metaKey || e.ctrlKey || e.shiftKey) return;
      e.preventDefault();
      var name = a.getAttribute('data-lightbox');
      group = Array.prototype.filter.call(document.querySelectorAll('a[data-lightbox="' + name + '"]'), function (x) {
        return x.getAttribute('href') && !x.closest('[hidden]');
      });
      index = group.indexOf(a);
      openLb(a);
    });
    lbImg.addEventListener('click', function (e) {
      e.stopPropagation();
      if (dragged) { dragged = false; return; }
      if (dlg.classList.contains('no-zoom')) return;
      if (dlg.classList.contains('zoomed')) { dlg.classList.remove('zoomed'); return; }
      var r = lbImg.getBoundingClientRect();
      var fx = (e.clientX - r.left) / r.width, fy = (e.clientY - r.top) / r.height;
      lbImg.style.width = '';
      dlg.classList.add('zoomed');
      dlg.scrollLeft = fx * lbImg.naturalWidth - e.clientX;
      dlg.scrollTop = fy * lbImg.naturalHeight - e.clientY;
    });
    dlg.addEventListener('click', function (e) {
      var step = e.target.closest('[data-step]');
      if (step) { go(Number(step.getAttribute('data-step'))); return; }
      if (e.target.closest('[data-close]') || (!dlg.classList.contains('zoomed') && (e.target === dlg || e.target.classList.contains('lb-inner')))) closeLb();
    });
    dlg.addEventListener('cancel', function (e) { if (motion() && !dlg.classList.contains('zoomed')) { e.preventDefault(); closeLb(); } });
    document.addEventListener('keydown', function (e) {
      if (!dlg.open || group.length < 2) return;
      if (e.key === 'ArrowRight') go(1);
      if (e.key === 'ArrowLeft') go(-1);
    });
    /* swipe (touch and pen): the picture follows the finger and tilts with its speed */
    var drag = null;
    lbImg.addEventListener('pointerdown', function (e) {
      dragged = false;
      if (e.pointerType === 'mouse' || !e.isPrimary || dlg.classList.contains('zoomed') || closing) return;
      drag = { id: e.pointerId, x: e.clientX, y: e.clientY, lx: e.clientX, lt: e.timeStamp, v: 0, dx: 0, live: false };
    });
    lbImg.addEventListener('pointermove', function (e) {
      if (!drag || e.pointerId !== drag.id) return;
      var dx = e.clientX - drag.x, dy = e.clientY - drag.y;
      if (!drag.live) {
        if (Math.abs(dy) > 14 && Math.abs(dy) > Math.abs(dx)) { drag = null; return; }
        if (Math.abs(dx) < 10) return;
        drag.live = true; dragged = true;
        try { lbImg.setPointerCapture(e.pointerId); } catch (err) {}
      }
      var dt = Math.max(1, e.timeStamp - drag.lt);
      drag.v = 0.75 * drag.v + 0.25 * ((e.clientX - drag.lx) / dt); drag.lx = e.clientX; drag.lt = e.timeStamp; drag.dx = dx;
      if (!motion()) return;
      var edge = (dx > 0 && index === 0) || (dx < 0 && index === group.length - 1);
      var tilt = Math.max(-7, Math.min(7, drag.v * 5));
      lbImg.style.transform = 'translateX(' + (edge ? rubber(dx) : dx) + 'px) rotate(' + tilt + 'deg)';
    });
    var release = function (e) {
      if (!drag || e.pointerId !== drag.id) return;
      var d = drag; drag = null;
      if (!d.live) return;
      var cur = lbImg.style.transform || 'none'; lbImg.style.transform = '';
      var dir = d.dx < 0 ? 1 : -1;
      var can = dir > 0 ? index < group.length - 1 : index > 0;
      var far = Math.abs(d.dx) > Math.min(110, innerWidth * 0.22) || Math.abs(d.v) > 0.45;
      if (!motion()) { if (far && can) go(dir); return; }
      if (far && can) {
        var out = lbImg.animate([{ transform: cur, opacity: 1 }, { transform: 'translateX(' + (-dir * innerWidth * 0.55) + 'px) rotate(' + (-dir * 5) + 'deg)', opacity: 0 }], { duration: 170, easing: 'ease-in', fill: 'forwards' });
        out.onfinish = function () { go(dir, 'translateX(' + (dir * innerWidth * 0.3) + 'px) rotate(' + (dir * 3) + 'deg)'); out.cancel(); };
      } else {
        lbImg.animate([{ transform: cur }, { transform: 'none' }], { duration: 460, easing: 'cubic-bezier(.3,1.5,.5,1)' });
      }
    };
    lbImg.addEventListener('pointerup', release);
    lbImg.addEventListener('pointercancel', release);
    dlg.addEventListener('close', function () { lbImg.removeAttribute('src'); lbImg.style.width = ''; lbImg.style.transform = ''; dlg.classList.remove('zoomed'); });
  }
})();

/* organization logos: if a logo file exists, show it instead of the typeset name */
(function () {
  document.querySelectorAll('img[data-logo]').forEach(function (img) {
    var org = img.closest('.org');
    var ok = function () { if (img.naturalWidth && org) org.classList.add('has-logo'); };
    if (img.complete) ok(); else img.addEventListener('load', ok);
  });
})();

/* ---------- present mode, for screen sharing in interviews ----------
   Press P (or open any page with ?present). Stops all motion, enlarges text, keeps the
   menu visible, forces the light theme, and makes the arrow keys move section by section.
   It stays on across pages until you press P again (or open ?present=0). */
(function () {
  var doc = document.documentElement, KEY = 'by-present';
  var store = function (on) { try { on ? sessionStorage.setItem(KEY, '1') : sessionStorage.removeItem(KEY); } catch (e) {} };
  var toast = document.createElement('div'); toast.className = 'present-toast'; toast.setAttribute('role', 'status');
  document.body.appendChild(toast);
  var tt;
  var say = function (html) { toast.innerHTML = html; toast.classList.add('show'); clearTimeout(tt); tt = setTimeout(function () { toast.classList.remove('show'); }, 3200); };
  var set = function (on) {
    doc.classList.toggle('present', on);
    doc.setAttribute('data-theme', on ? 'light' : (window.byTheme ? window.byTheme() : 'dark'));
    if (window.byThemeLabel) window.byThemeLabel();
    store(on);
    say(on ? 'Present mode on: <kbd>←</kbd><kbd>→</kbd> move between sections, <kbd>P</kbd> turns it off'
           : 'Present mode off');
  };
  var stops = function () {
    var els = Array.prototype.slice.call(document.querySelectorAll(
      'main > section, main > div > .p-lead, .p-body .glance, .p-sec, .pcat, .next, .site-footer'));
    return els.filter(function (el) { return el.offsetParent !== null && !el.closest('[hidden]'); });
  };
  var go = function (dir) {
    var header = document.querySelector('.site-header');
    var off = (header ? header.offsetHeight : 0) + 16;
    var list = stops().map(function (el) { return { el: el, top: el.getBoundingClientRect().top - off }; })
                      .sort(function (a, b) { return a.top - b.top; });
    var target = null;
    if (dir > 0) { for (var i = 0; i < list.length; i++) if (list[i].top > 24) { target = list[i]; break; } }
    else { for (var j = list.length - 1; j >= 0; j--) if (list[j].top < -24) { target = list[j]; break; } }
    if (!target) { window.scrollTo({ top: dir > 0 ? document.documentElement.scrollHeight : 0, behavior: 'smooth' }); return; }
    window.scrollTo({ top: window.scrollY + target.top, behavior: 'smooth' });
  };
  document.addEventListener('keydown', function (e) {
    if (e.metaKey || e.ctrlKey || e.altKey || e.defaultPrevented) return;
    var t = e.target; if (t && (t.isContentEditable || /^(INPUT|TEXTAREA|SELECT)$/.test(t.tagName))) return;
    var lb = document.getElementById('lightbox'); if (lb && lb.open) return;
    if (t && t.closest && t.closest('.stage')) return;  // keys belong to the 3D viewer / video player
    if (e.key === 'p' || e.key === 'P') { set(!doc.classList.contains('present')); return; }
    if (!doc.classList.contains('present')) return;
    if (e.key === 'ArrowRight' || e.key === 'ArrowDown' || e.key === 'PageDown' || (e.key === ' ' && !e.shiftKey)) { e.preventDefault(); go(1); }
    else if (e.key === 'ArrowLeft' || e.key === 'ArrowUp' || e.key === 'PageUp' || (e.key === ' ' && e.shiftKey)) { e.preventDefault(); go(-1); }
  });
  if (doc.classList.contains('present')) setTimeout(function () { say('Present mode: <kbd>←</kbd><kbd>→</kbd> move between sections, <kbd>P</kbd> turns it off'); }, 400);
})();

/* ---------- 3D models and video ---------- */
(function () {
  var reduce = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
  function full(el) {
    if (document.fullscreenElement) { document.exitFullscreen(); return; }
    if (el.requestFullscreen) el.requestFullscreen(); else if (el.webkitRequestFullscreen) el.webkitRequestFullscreen();
    else { var v = el.querySelector('video'); if (v && v.webkitEnterFullscreen) v.webkitEnterFullscreen(); }
  }
  function pauseOthers(me) {
    Array.prototype.forEach.call(document.querySelectorAll('.vid:not(.loop) video'), function (v) { if (v !== me) v.pause(); });
    Array.prototype.forEach.call(document.querySelectorAll('.vid iframe'), function (f) { if (f !== me) f.closest('.vid').reset(); });
  }

  Array.prototype.forEach.call(document.querySelectorAll('.m3d'), function (fig) {
    var mv = fig.querySelector('model-viewer'); if (!mv) return;
    var stage = fig.querySelector('.stage'), home = mv.getAttribute('camera-orbit');
    var spin = fig.querySelector('[data-act="rotate"]');
    function setSpin(on) { mv.autoRotate = on; if (!on) mv.removeAttribute('auto-rotate'); spin.setAttribute('aria-pressed', on ? 'true' : 'false'); }
    if (reduce) setSpin(false);
    mv.addEventListener('progress', function (e) { fig.style.setProperty('--p', e.detail.totalProgress); });
    mv.addEventListener('load', function () { fig.classList.add('is-loaded'); });
    mv.addEventListener('camera-change', function (e) { if (e.detail.source === 'user-interaction') fig.classList.add('is-touched'); });
    mv.addEventListener('pointerdown', function () { setSpin(false); });
    fig.querySelector('.ctl').addEventListener('click', function (e) {
      var b = e.target.closest('button'); if (!b) return;
      var a = b.getAttribute('data-act');
      if (a === 'rotate') setSpin(!mv.autoRotate);
      else if (a === 'in' || a === 'out') {
        var o = mv.getCameraOrbit();
        mv.cameraOrbit = o.theta + 'rad ' + o.phi + 'rad ' + (o.radius * (a === 'in' ? 0.8 : 1.25)) + 'm';
      } else if (a === 'reset') { mv.cameraOrbit = home; mv.cameraTarget = 'auto auto auto'; mv.fieldOfView = 'auto'; mv.resetTurntableRotation && mv.resetTurntableRotation(0); }
      else if (a === 'full') full(stage);
    });
    var sw = fig.querySelector('.views');   // Outside / Cut-away: swap the model, its labels and its starting camera
    if (sw) sw.addEventListener('click', function (e) {
      var b = e.target.closest('button'); if (!b || b.getAttribute('aria-pressed') === 'true') return;
      var key = b.getAttribute('data-view');
      Array.prototype.forEach.call(sw.querySelectorAll('button'), function (x) { x.setAttribute('aria-pressed', x === b ? 'true' : 'false'); });
      Array.prototype.forEach.call(fig.querySelectorAll('.hs[data-view]'), function (h) { h.hidden = h.getAttribute('data-view') !== key; });
      fig.classList.remove('is-loaded');
      home = b.getAttribute('data-orbit');
      mv.addEventListener('load', function once() {   // the viewer keeps its camera across a model swap, so aim it once the new model is in
        mv.removeEventListener('load', once);
        if (mv.resetTurntableRotation) mv.resetTurntableRotation(0);   // auto-rotate turns the model itself; start each view square
        mv.cameraTarget = 'auto auto auto'; mv.fieldOfView = 'auto'; mv.cameraOrbit = home;
        if (mv.jumpCameraToGoal) mv.jumpCameraToGoal();
      });
      mv.setAttribute('camera-orbit', home);
      mv.setAttribute('src', b.getAttribute('data-src'));
    });
  });

  Array.prototype.forEach.call(document.querySelectorAll('.vid'), function (fig) {
    var stage = fig.querySelector('.stage'), v = fig.querySelector('video'), start = fig.querySelector('.start');
    var fb = fig.querySelector('[data-act="full"]');
    if (fb) fb.addEventListener('click', function () { full(stage); });
    if (fig.classList.contains('loop')) {
      var btn = fig.querySelector('[data-act="pause"]'), wanted = !reduce;
      function sync() {
        var playing = !v.paused;
        btn.setAttribute('aria-label', playing ? 'Pause video' : 'Play video'); btn.title = btn.getAttribute('aria-label');
        btn.innerHTML = playing ? '<svg viewBox="0 0 24 24" width="18" height="18" fill="none" stroke="currentColor" stroke-width="1.8" stroke-linecap="round" aria-hidden="true"><path d="M8 5v14M16 5v14"/></svg>'
                                : '<svg viewBox="0 0 24 24" width="18" height="18" aria-hidden="true"><path d="M8 5.5v13l11-6.5z" fill="currentColor"/></svg>';
      }
      v.addEventListener('play', sync); v.addEventListener('pause', sync); sync();
      btn.addEventListener('click', function () { wanted = v.paused; if (wanted) v.play(); else v.pause(); });
      if ('IntersectionObserver' in window) new IntersectionObserver(function (es) {
        es.forEach(function (en) {
          if (en.isIntersecting && wanted) { v.preload = 'auto'; var p = v.play(); if (p && p.catch) p.catch(function () {}); }
          else if (!en.isIntersecting) v.pause();
        });
      }, { threshold: 0.35 }).observe(fig);
      return;
    }
    fig.reset = function () {  // YouTube: swap the player back for the poster
      var f = stage.querySelector('iframe'); if (f) f.remove(); fig.classList.remove('is-playing');
    };
    start.addEventListener('click', function () {
      var id = start.getAttribute('data-yt');
      pauseOthers(null);
      fig.classList.add('is-playing');
      if (id) {
        var f = document.createElement('iframe');
        f.src = 'https://www.youtube-nocookie.com/embed/' + encodeURIComponent(id) + '?autoplay=1&rel=0&playsinline=1';
        f.title = start.getAttribute('aria-label').replace(/^Play video: /, '');
        f.allow = 'autoplay; encrypted-media; fullscreen; picture-in-picture'; f.allowFullscreen = true;
        f.referrerPolicy = 'strict-origin-when-cross-origin';
        stage.appendChild(f); f.focus();
        return;
      }
      v.controls = true; v.preload = 'auto'; v.focus();
      var p = v.play(); if (p && p.catch) p.catch(function () {});
    });
    if (v) v.addEventListener('play', function () { pauseOthers(v); });
  });
})();

/* ---------- theme switch: dark by default; a visitor's choice is remembered ---------- */
(function () {
  var doc = document.documentElement, meta = document.querySelector('meta[name="theme-color"]');
  window.byTheme = function () { var t = null; try { t = localStorage.getItem('by-theme'); } catch (e) {} return t === 'light' ? 'light' : 'dark'; };
  window.byThemeLabel = function () {
    var dark = doc.getAttribute('data-theme') === 'dark', t = dark ? 'Switch to light theme' : 'Switch to dark theme';
    Array.prototype.forEach.call(document.querySelectorAll('.theme-btn'), function (b) { b.setAttribute('aria-label', t); b.title = t; });
    if (meta) meta.content = dark ? '#0b0c0d' : '#f5f5f2';
  };
  document.addEventListener('click', function (e) {
    if (!e.target.closest || !e.target.closest('.theme-btn')) return;
    var next = doc.getAttribute('data-theme') === 'dark' ? 'light' : 'dark';
    var btn = e.target.closest('.theme-btn'); btn.classList.remove('squash'); void btn.offsetWidth; btn.classList.add('squash');
    doc.setAttribute('data-theme', next);
    try { localStorage.setItem('by-theme', next); } catch (err) {}
    window.byThemeLabel();
  });
  window.byThemeLabel();
})();

/* Animated card posters (Smaller work). Each card runs a small physics loop while hovered (or focused, or on screen on
   touch devices): an RK4 orbit with drag (ISS), a spring-loaded snap-fit you push with the cursor, and a shuttle that
   banks toward the cursor through a starfield. Pointer input is smoothed (critically damped), so motion eases instead of
   jumping. Nothing runs under prefers-reduced-motion; at rest every card shows a still frame. */
(function () {
  var els = document.querySelectorAll('.media.anim[data-anim]');
  if (!els.length) return;
  var reduce = window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches;
  var canHover = window.matchMedia && matchMedia('(hover: hover)').matches;
  var NS = 'http://www.w3.org/2000/svg';
  function clamp(v, a, b) { return v < a ? a : v > b ? b : v; }
  function ease(cur, tgt, rate, dt) { return cur + (tgt - cur) * (1 - Math.exp(-rate * dt)); }

  var SIMS = {
    /* ---- ISS: gravity + exponential-atmosphere drag, integrated with RK4 (the same method as the project) ---- */
    iss: function (el, st) {
      var svg = el.querySelector('svg'), stn = svg.querySelector('.iss-st'), dot = svg.querySelector('.iss-dot'),
          flare = svg.querySelector('.iss-flare'), segs = svg.querySelectorAll('.iss-trail line'), alt = el.querySelector('.alt');
      var CX = 250, CY = 200, R0 = 138, RA = 91, MU = Math.pow(2 * Math.PI * R0 / 1.7, 2) * R0, K = 0.00034, H = 17.5;
      var s, trail = [], boom = 0, acc = 0, rest = -40 * Math.PI / 180;
      function reset(a) { var v = Math.sqrt(MU / R0); s = [R0 * Math.sin(a), -R0 * Math.cos(a), v * Math.cos(a), v * Math.sin(a)]; trail = []; }
      function f(y) {
        var r = Math.sqrt(y[0] * y[0] + y[1] * y[1]), g = -MU / (r * r * r), sp = Math.sqrt(y[2] * y[2] + y[3] * y[3]),
            d = K * Math.exp(-(r - RA) / H) * sp;
        return [y[2], y[3], g * y[0] - d * y[2], g * y[1] - d * y[3]];
      }
      function rk4(h) {
        var k1 = f(s), y2 = [], y3 = [], y4 = [], i;
        for (i = 0; i < 4; i++) y2[i] = s[i] + h / 2 * k1[i];
        var k2 = f(y2); for (i = 0; i < 4; i++) y3[i] = s[i] + h / 2 * k2[i];
        var k3 = f(y3); for (i = 0; i < 4; i++) y4[i] = s[i] + h * k3[i];
        var k4 = f(y4); for (i = 0; i < 4; i++) s[i] += h / 6 * (k1[i] + 2 * k2[i] + 2 * k3[i] + k4[i]);
      }
      reset(rest);
      return {
        step: function (dt) {
          var live = st.on || st.auto;
          if (boom > 0) { boom -= dt / 0.9; if (boom <= 0) { boom = 0; reset(Math.random() * Math.PI * 2); } return true; }
          if (!live) return false;
          var h = 1 / 240, n = Math.ceil(dt / h);
          for (var i = 0; i < n; i++) {
            rk4(dt / n);
            acc += dt / n;
            if (acc >= 1 / 60) { acc = 0; trail.push([s[0], s[1]]); if (trail.length > segs.length + 1) trail.shift(); }
            if (s[0] * s[0] + s[1] * s[1] < RA * RA) { boom = 1; break; }
          }
          return true;
        },
        draw: function () {
          var r = Math.sqrt(s[0] * s[0] + s[1] * s[1]), heat = clamp((R0 - r) / (R0 - RA), 0, 1);
          stn.setAttribute('transform', 'translate(' + (CX + s[0]).toFixed(1) + ' ' + (CY + s[1]).toFixed(1) + ')');
          var hot = Math.pow(heat, 2.2);
          dot.style.fill = 'rgb(' + Math.round(237 + 3 * hot) + ',' + Math.round(237 - 99 * hot) + ',' + Math.round(235 - 160 * hot) + ')';
          var fl = boom > 0 ? Math.sin(boom * Math.PI) : hot * 0.35;
          flare.setAttribute('opacity', fl.toFixed(3));
          flare.setAttribute('r', (9 + 19 * (boom > 0 ? 1 - boom : hot)).toFixed(1));
          dot.setAttribute('opacity', boom > 0 ? boom.toFixed(3) : 1);
          var n = trail.length;
          for (var i = 0; i < segs.length; i++) {
            var a = trail[n - 2 - i], b = trail[n - 1 - i], ln = segs[i];
            if (!a || !b || boom > 0.6) { ln.setAttribute('opacity', 0); continue; }
            var k = 1 - i / segs.length;
            ln.setAttribute('x1', (CX + a[0]).toFixed(1)); ln.setAttribute('y1', (CY + a[1]).toFixed(1));
            ln.setAttribute('x2', (CX + b[0]).toFixed(1)); ln.setAttribute('y2', (CY + b[1]).toFixed(1));
            ln.setAttribute('opacity', (0.55 * k * k * (boom > 0 ? boom : 1)).toFixed(3));
            ln.setAttribute('stroke-width', (0.6 + 3.2 * k).toFixed(2));
          }
          if (alt) alt.textContent = boom > 0 ? '120' : Math.round(120 + clamp((r - RA) / (R0 - RA), 0, 1) * 300);
        }
      };
    },

    /* ---- Snap-fit: the cube follows the cursor on a spring; the arms ride the tabs, then spring back (and ring) ---- */
    snap: function (el, st) {
      var svg = el.querySelector('svg'), cube = svg.querySelector('.cube'), arms = svg.querySelectorAll('.arm'),
          strains = svg.querySelectorAll('.arm-strain'), rings = svg.querySelectorAll('.snapring'), eps = svg.querySelector('.eps');
      var x = 0, v = 0, th = 0, w = 0, dir = -1, contact = false, ring = 0, autoT = 0;
      var OUT = 280, INNER = 43, OUTER = 212, RAMP = 22, MAXD = -4.5;
      return {
        step: function (dt) {
          var target = 0;
          if (st.on) target = clamp((st.tx + 0.55) / 1.4, 0, 1) * OUT;                    // cursor left = push in, right = pull out
          else if (st.auto) { autoT += dt; target = Math.floor(autoT / 1.9) % 2 ? OUT : 0; }
          var n = Math.ceil(dt / (1 / 240)), h = dt / n;
          for (var i = 0; i < n; i++) {
            var a = 160 * (target - x) - 2 * Math.sqrt(160) * 0.82 * v;                 // slightly underdamped spring
            v += a * h; x += v * h;
            if (Math.abs(v) > 3) dir = v < 0 ? -1 : 1;
            var amt = 0;
            if (x > INNER && x < OUTER) amt = dir < 0 ? Math.min(1, (OUTER - x) / RAMP) : Math.min(1, (x - INNER) / RAMP);
            if (amt > 0) { var g = MAXD * amt; w = (g - th) / h; th = g; contact = true; }
            else {
              if (contact) { contact = false; ring = 1; }
              var aa = -1100 * th - 2 * Math.sqrt(1100) * 0.11 * w;                        // the arm snaps back and rings down
              w += aa * h; th += w * h;
            }
          }
          ring = Math.max(0, ring - dt * 2.4);
          return Math.abs(x - target) > 0.3 || Math.abs(v) > 0.5 || Math.abs(th) > 0.02 || Math.abs(w) > 0.2 || ring > 0;
        },
        draw: function () {
          cube.setAttribute('transform', 'translate(' + x.toFixed(2) + ' 0)');
          for (var i = 0; i < arms.length; i++) arms[i].setAttribute('transform', 'rotate(' + th.toFixed(3) + ' 122 107)');
          var sv = clamp(-th / -MAXD, 0, 1);
          for (i = 0; i < strains.length; i++) strains[i].setAttribute('opacity', sv.toFixed(3));
          for (i = 0; i < rings.length; i++) { rings[i].setAttribute('opacity', (ring * 0.95).toFixed(3)); rings[i].setAttribute('r', (6 + (1 - ring) * 26).toFixed(1)); }
          eps.style.opacity = (0.5 + 0.5 * sv).toFixed(3);
        }
      };
    },

    /* ---- Vanguard: throttle spools up, three plumes flicker, stars stream past, the ship banks toward the cursor ---- */
    fly: function (el, st) {
      var cv = el.querySelector('canvas'), ctx = cv.getContext('2d'), ship = el.querySelector('.ship'),
          plumes = el.querySelectorAll('.plume'), thrEl = el.querySelector('.thr');
      var stars = [], thr = 0, t = 0, W = 0, Hh = 0, dx = Math.cos(15 * Math.PI / 180), dy = Math.sin(15 * Math.PI / 180);
      for (var i = 0; i < 70; i++) stars.push({ x: Math.random(), y: Math.random(), z: 0.25 + Math.random() * 0.75 });
      function size() {
        var r = cv.getBoundingClientRect(), d = Math.min(2, window.devicePixelRatio || 1);
        if (Math.round(r.width * d) !== cv.width || Math.round(r.height * d) !== cv.height) {
          cv.width = Math.round(r.width * d); cv.height = Math.round(r.height * d);
        }
        W = cv.width; Hh = cv.height;
      }
      return {
        step: function (dt) {
          t += dt;
          var want = (st.on || st.auto) ? 0.78 + 0.22 * clamp((st.sx + 1) / 2, 0, 1) : 0;   // cursor toward the plume side = more thrust
          thr = ease(thr, want, want > thr ? 2.6 : 3.4, dt);
          var sp = 0.025 + 0.85 * thr;
          for (var i = 0; i < stars.length; i++) {
            var p = stars[i];
            p.x += dx * sp * p.z * dt; p.y += dy * sp * p.z * dt * 1.25;
            if (p.x > 1.05 || p.y > 1.05) { if (Math.random() < 0.5) { p.x = -0.05; p.y = Math.random(); } else { p.x = Math.random(); p.y = -0.05; } }
          }
          return thr > 0.004 || st.on || st.auto;
        },
        draw: function () {
          size();
          ctx.clearRect(0, 0, W, Hh);
          var sp = 0.025 + 0.85 * thr;
          ctx.lineCap = 'round';
          for (var i = 0; i < stars.length; i++) {
            var p = stars[i], x = p.x * W, y = p.y * Hh, len = (2 + sp * p.z * 90) * (W / 500);
            ctx.strokeStyle = 'rgba(255,255,255,' + (0.18 + 0.5 * p.z).toFixed(3) + ')';
            ctx.lineWidth = (0.6 + p.z) * (W / 500);
            ctx.beginPath(); ctx.moveTo(x, y); ctx.lineTo(x - dx * len, y - dy * len); ctx.stroke();
          }
          var bank = st.sy * 4 + Math.sin(t * 1.4) * 0.8 * thr, lift = st.sy * 2.2 + Math.sin(t * 1.1) * 0.9 * thr;
          ship.style.transform = 'translate(' + (-st.sx * 1.6 - thr * 1.2).toFixed(2) + '%,' + lift.toFixed(2) + '%) rotate(' + bank.toFixed(2) + 'deg)';
          for (var j = 0; j < plumes.length; j++) {
            var fl = 0.86 + 0.09 * Math.sin(t * 37 + j * 2.1) + 0.06 * Math.sin(t * 61 + j * 1.3) + 0.05 * Math.sin(t * 13 + j);
            plumes[j].style.transform = 'rotate(var(--na)) scaleX(' + (thr * fl).toFixed(3) + ') scaleY(' + (0.75 + 0.25 * thr).toFixed(3) + ')';
            plumes[j].style.opacity = Math.min(1, thr * 1.4).toFixed(3);
          }
          if (thrEl) thrEl.textContent = Math.round(thr * 100);
        }
      };
    }
  };

  els.forEach(function (el) {
    var kind = el.getAttribute('data-anim'), card = el.closest('.card') || el;
    var st = { on: false, auto: false, tx: 0, ty: 0, sx: 0, sy: 0, vx: 0, vy: 0, raf: 0, last: 0 };
    var sim = SIMS[kind] && SIMS[kind](el, st);
    if (!sim) return;
    sim.draw();
    if (reduce) return;
    function loop(now) {
      var dt = st.last ? Math.min(0.05, (now - st.last) / 1000) : 1 / 60; st.last = now;
      // critically damped follow of the pointer (smooth, no overshoot), like a lerp but frame-rate independent
      var k = 60, c = 2 * Math.sqrt(k);
      st.vx += (k * (st.tx - st.sx) - c * st.vx) * dt; st.sx += st.vx * dt;
      st.vy += (k * (st.ty - st.sy) - c * st.vy) * dt; st.sy += st.vy * dt;
      el.style.setProperty('--px', st.sx.toFixed(4)); el.style.setProperty('--py', st.sy.toFixed(4));
      var busy = sim.step(dt);
      sim.draw();
      var moving = Math.abs(st.tx - st.sx) > 0.002 || Math.abs(st.ty - st.sy) > 0.002 || Math.abs(st.vx) + Math.abs(st.vy) > 0.004;
      if (st.on || st.auto || busy || moving) st.raf = requestAnimationFrame(loop);
      else { st.raf = 0; st.last = 0; }
    }
    function kick() { if (!st.raf) st.raf = requestAnimationFrame(loop); }
    function point(e) {
      var r = el.getBoundingClientRect();
      st.tx = clamp((e.clientX - r.left) / r.width * 2 - 1, -1, 1); st.ty = clamp((e.clientY - r.top) / r.height * 2 - 1, -1, 1);
      el.style.setProperty('--mx', (e.clientX - r.left).toFixed(0) + 'px'); el.style.setProperty('--my', (e.clientY - r.top).toFixed(0) + 'px');
    }
    card.addEventListener('pointerenter', function (e) { if (e.pointerType === 'mouse' || e.pointerType === 'pen') { st.on = true; point(e); kick(); } });
    card.addEventListener('pointermove', function (e) { if (st.on) { point(e); kick(); } });
    card.addEventListener('pointerleave', function () { st.on = false; st.tx = 0; st.ty = 0; kick(); });
    card.addEventListener('focusin', function () { st.auto = true; kick(); });
    card.addEventListener('focusout', function () { st.auto = false; kick(); });
    if (!canHover && 'IntersectionObserver' in window) {
      new IntersectionObserver(function (es) { st.auto = es[0].isIntersecting; kick(); }, { threshold: 0.55 }).observe(card);
    }
  });
})();

/* ---------- motion details ----------
   Image placeholders, odometer key figures, labels that decode into place, the gliding Outside / Cut-away pill, and a home
   card that grows into its project's banner when you open it. All of it decorates content that is already in the HTML
   (search engines and screen readers get the plain text), and none of it runs in present mode or with reduced motion. */
(function () {
  var doc = document.documentElement;
  var calm = function () { return doc.classList.contains('present') || (window.matchMedia && matchMedia('(prefers-reduced-motion: reduce)').matches); };
  var onView = function (els, fn, opts) {
    if (!els.length) return;
    if (!('IntersectionObserver' in window)) { els.forEach(fn); return; }
    var io = new IntersectionObserver(function (es) {
      es.forEach(function (en) { if (en.isIntersecting) { io.unobserve(en.target); fn(en.target); } });
    }, opts || { rootMargin: '0px 0px -8% 0px', threshold: 0.25 });
    els.forEach(function (el) { io.observe(el); });
  };

  /* placeholders: a picture that hasn't arrived yet shows a soft shimmer in its frame, then fades in (CSS) */
  document.querySelectorAll('.frame img').forEach(function (img) {
    if (img.complete) return;
    img.classList.add('is-waiting');
    var done = function () { img.classList.remove('is-waiting'); };
    img.addEventListener('load', done); img.addEventListener('error', done);
  });

  /* expand the same element across pages: the home card you click grows into the project's banner, and back */
  var path = function (u) { try { return new URL(u, location.href).pathname.replace(/(index)?\.html$/, '').replace(/\/$/, ''); } catch (e) { return null; } };
  var isHome = function (u) { var p = path(u); return p !== null && (p === '' || /\/eportfolio$/.test(p)); };
  var lead = function () { var l = document.querySelector('.p-lead'); return l && l.querySelector(':scope > .frame, :scope > .stage'); };
  var cardFor = function (u) {
    var p = path(u), hit = null;
    document.querySelectorAll('.card > a[href]').forEach(function (a) { if (!hit && path(a.href) === p) hit = a.querySelector('.media'); });
    return hit;
  };
  var morph = function (el, vt) {
    if (!el || !vt) return;
    el.style.viewTransitionName = 'lead';
    var clear = function () { el.style.viewTransitionName = ''; };
    vt.finished.then(clear, clear);
  };
  window.addEventListener('pageswap', function (e) {
    if (!e.viewTransition || !e.activation || !e.activation.entry) return;
    var to = e.activation.entry.url;
    morph(cardFor(to) || (isHome(to) ? lead() : null), e.viewTransition);
  });
  window.addEventListener('pagereveal', function (e) {
    if (!e.viewTransition) return;
    if (calm()) { e.viewTransition.skipTransition(); return; }
    var from = window.navigation && navigation.activation && navigation.activation.from;
    if (!from || !from.url) return;
    morph(cardFor(from.url) || (isHome(from.url) ? lead() : null), e.viewTransition);
  });

  if (calm()) return;

  /* tap pill glide: the Outside / Cut-away highlight slides to the button you pick */
  document.querySelectorAll('.stage .views').forEach(function (sw) {
    var g = document.createElement('span'); g.className = 'glide'; g.setAttribute('aria-hidden', 'true');
    sw.insertBefore(g, sw.firstChild); sw.classList.add('has-glide');
    var place = function (instant) {
      var b = sw.querySelector('button[aria-pressed="true"]'); if (!b) return;
      if (instant) g.style.transition = 'none';
      g.style.width = b.offsetWidth + 'px'; g.style.height = b.offsetHeight + 'px';
      g.style.transform = 'translate(' + b.offsetLeft + 'px,' + b.offsetTop + 'px)';
      if (instant) { void g.offsetWidth; g.style.transition = ''; }
    };
    place(true);
    if (document.fonts && document.fonts.ready) document.fonts.ready.then(function () { place(true); });
    sw.addEventListener('click', function () { place(false); });
    window.addEventListener('resize', function () { place(true); });
  });

  /* odometer: when a key-figure grid first comes into view, each digit rolls up into place. The real number stays in the
     page the whole time (its digits only go see-through while reels sit exactly on top of them), so the text, its
     spacing and what screen readers and search engines get never change. */
  var grids = Array.prototype.filter.call(document.querySelectorAll('.stats'), function (g) { return /\d/.test(g.textContent); });
  var arm = function (grid) {
    grid.querySelectorAll('.big').forEach(function (big) {
      if (big.children.length || !/\d/.test(big.textContent)) return;
      var text = big.textContent; big._odoText = text; big.textContent = '';
      Array.prototype.forEach.call(text, function (ch) {
        if (!/\d/.test(ch)) { big.appendChild(document.createTextNode(ch)); return; }
        var s = document.createElement('span'); s.className = 'odo-ch'; s.textContent = ch; big.appendChild(s);
      });
      big.normalize();
    });
    var place = function () {
      grid.querySelectorAll('.big').forEach(function (big) {
        var box = big.getBoundingClientRect(), i = 0;
        var layer = big.querySelector('.odo') || big.appendChild(Object.assign(document.createElement('span'), { className: 'odo' }));
        layer.setAttribute('aria-hidden', 'true');
        big.querySelectorAll('.odo-ch').forEach(function (ch) {
          var r = ch.getBoundingClientRect();
          var cell = layer.children[i] || layer.appendChild(document.createElement('span'));
          if (!cell.firstChild) {
            cell.className = 'odo-d';
            var reel = document.createElement('span'); reel.className = 'odo-reel';
            for (var k = 0; k <= 10; k++) reel.appendChild(document.createElement('span')).textContent = k % 10;
            reel.setAttribute('data-to', ch.textContent === '0' ? 10 : ch.textContent);
            reel.style.setProperty('--dl', (i * 0.07) + 's'); reel.style.setProperty('--t', (1.1 + i * 0.12) + 's');
            cell.appendChild(reel);
          }
          cell.style.cssText = 'left:' + (r.left - box.left) + 'px;top:' + (r.top - box.top) + 'px;width:' + r.width + 'px;height:' + r.height + 'px;--h:' + r.height + 'px';
          i++;
        });
      });
    };
    place();
    grid.classList.add('odo-on');
    var onResize = function () { place(); };
    window.addEventListener('resize', onResize);
    grid._odoDone = function () {
      window.removeEventListener('resize', onResize);
      grid.classList.remove('odo-on');
      grid.querySelectorAll('.big').forEach(function (big) { if (big._odoText != null) big.textContent = big._odoText; });   // back to the plain original text
    };
  };
  var roll = function (grid) {
    if (!grid._odoDone) return;
    requestAnimationFrame(function () {
      var longest = 0;
      grid.querySelectorAll('.odo-reel').forEach(function (r) {
        r.style.transform = 'translateY(' + (-100 * r.getAttribute('data-to') / 11) + '%)';
        longest = Math.max(longest, parseFloat(r.style.getPropertyValue('--t')) + parseFloat(r.style.getPropertyValue('--dl')));
      });
      setTimeout(grid._odoDone, longest * 1000 + 120);
    });
  };
  if (grids.length) {
    var ready = document.fonts && document.fonts.ready ? document.fonts.ready : Promise.resolve();
    ready.then(function () { grids.forEach(arm); onView(grids, roll); });
  }

  /* code to text: short monospace labels decode from scrambled characters, left to right */
  var GLYPHS = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ0123456789<>/_=+';
  var decode = function (el) {
    var final = el.textContent, n = final.length, start = 0, last = 0;
    var dur = Math.min(950, 420 + n * 14);
    var tick = function (now) {
      if (!start) start = now;
      var p = Math.min(1, (now - start) / dur);
      if (p === 1) { el.textContent = final; return; }
      if (now - last > 40) {
        last = now;
        var fixed = Math.floor(n * p * p * (3 - 2 * p)), out = '';
        for (var j = 0; j < n; j++) out += (j < fixed || !/[A-Za-z0-9]/.test(final[j])) ? final[j] : GLYPHS[(Math.random() * GLYPHS.length) | 0];
        el.textContent = out;
      }
      requestAnimationFrame(tick);
    };
    requestAnimationFrame(tick);
  };
  var labels = Array.prototype.filter.call(document.querySelectorAll('.label'), function (el) {
    var t = el.textContent;
    return !el.children.length && t.trim().length > 2 && t.length <= 48 && !el.closest('.menu, .site-header, a, button, .site-footer') &&
           /mono/i.test(getComputedStyle(el).fontFamily);
  });
  onView(labels, decode, { rootMargin: '0px 0px -6% 0px', threshold: 1 });
})();
