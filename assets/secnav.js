// The section bar on the articles index: the same wayfinding as the almanac's (index.html keeps its own copy,
// inside its render). The bar stays at the top; the section whose heading has passed under it is marked
// aria-current; on phones the row scrolls sideways with edge fades and keeps the current link in view.
// Dec 22: only links that are showing are marked.
(function () {
  'use strict';
  const navEl = document.querySelector('.secnav'), nav = navEl && navEl.querySelector('.sections-nav');
  if (!nav) return;
  const links = Array.from(nav.querySelectorAll('a'));
  // each link with the section it points at; a link the stylesheet hides at this width (the articles index lists its
  // topics one by one on a phone and as one "By topic" link where they sit in columns) is left out of the marking
  const pairs = links.map(a => [a, document.getElementById((a.getAttribute('href') || '').slice(1))]).filter(p => p[1]);
  const still = window.matchMedia('(prefers-reduced-motion: reduce)').matches;
  let current, ticking = false;
  function navH() { const h = navEl.offsetHeight; document.documentElement.style.setProperty('--nav-h', h + 'px'); return h; }
  function fades() { const max = nav.scrollWidth - nav.clientWidth; nav.classList.toggle('fade-l', nav.scrollLeft > 2); nav.classList.toggle('fade-r', max > 2 && nav.scrollLeft < max - 2); }
  function markCurrent() {
    ticking = false;
    const line = navH() + 24;
    let cur = null;
    pairs.forEach(p => { if (p[0].offsetParent !== null && p[1].getBoundingClientRect().top <= line) cur = p[1]; });
    if (cur === current) return;
    current = cur;
    links.forEach(a => { if (cur && a.getAttribute('href') === '#' + cur.id) a.setAttribute('aria-current', 'location'); else a.removeAttribute('aria-current'); });
    const a = links.find(x => x.hasAttribute('aria-current'));
    if (a && nav.scrollWidth > nav.clientWidth) {
      const ar = a.getBoundingClientRect(), ur = nav.getBoundingClientRect();
      if (ar.left < ur.left + 24 || ar.right > ur.right - 24) nav.scrollBy({ left: ar.left - ur.left - 28, behavior: still ? 'auto' : 'smooth' });
    }
  }
  window.addEventListener('scroll', () => { if (!ticking) { ticking = true; requestAnimationFrame(markCurrent); } }, { passive: true });
  window.addEventListener('resize', () => { navH(); fades(); markCurrent(); });
  nav.addEventListener('scroll', fades, { passive: true });
  navH(); fades(); markCurrent();
  // a long list opened by "Show N earlier pieces" gets a second way to close it, at its end
  document.querySelectorAll('details.earlier').forEach(d => {
    const sum = d.querySelector('summary'), less = sum && sum.querySelector('.less');
    if (!less) return;
    const p = document.createElement('p'), b = document.createElement('button');
    p.className = 'earlier-end'; b.type = 'button'; b.textContent = less.textContent;
    b.addEventListener('click', () => { d.open = false; sum.focus(); sum.scrollIntoView({ block: 'center', behavior: 'auto' }); });
    p.appendChild(b); d.appendChild(p);
  });
})();
