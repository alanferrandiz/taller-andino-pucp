// Índice lateral: marca la sección que se está leyendo, filtra por texto y se abre en pantallas chicas.
(() => {
  const indice = document.getElementById('indice'), boton = document.getElementById('ver-indice'), arbol = indice.querySelector('.arbol');
  const filtro = document.getElementById('filtro'), nada = document.getElementById('nada');
  const grupos = [...arbol.querySelectorAll('details')], propio = arbol.querySelector('.aqui');

  const abrir = v => { document.body.classList.toggle('con-indice', v); boton.setAttribute('aria-expanded', v); boton.textContent = v ? 'Cerrar índice' : 'Índice'; };
  boton.onclick = () => { abrir(!document.body.classList.contains('con-indice')); ver(); };
  document.addEventListener('keydown', e => { if (e.key === 'Escape' && document.body.classList.contains('con-indice')) { abrir(false); boton.focus(); } });
  indice.addEventListener('click', e => { if (e.target.closest('a')) abrir(false); });

  const simple = t => t.normalize('NFD').replace(/[\u0300-\u036f]/g, '').toLowerCase().trim();
  let antes = null;
  filtro.addEventListener('input', () => {
    const q = simple(filtro.value); let hay = 0;
    if (q && !antes) antes = grupos.map(g => g.open);
    grupos.forEach((g, i) => {
      const pagina = simple(g.querySelector('summary').textContent).includes(q); let n = 0;
      g.querySelectorAll('a').forEach(a => { const si = !q || pagina || (!a.classList.contains('todo') && simple(a.textContent).includes(q)); a.hidden = !si; n += si; });
      g.querySelectorAll('span').forEach(s => s.hidden = !!q);
      g.hidden = !n; hay += n;
      g.open = q ? n > 0 : (antes ? antes[i] : g.open);
    });
    if (!q) antes = null;
    nada.hidden = hay > 0;
  });

  const puntos = [...propio.querySelectorAll('a[href^="#"]')].map(a => [a, document.getElementById(a.getAttribute('href').slice(1))]).filter(p => p[1]);
  let actual = null, espera = false;
  const ver = () => { if (!actual || !actual.offsetParent) return; const a = actual.getBoundingClientRect(), b = arbol.getBoundingClientRect(); if (a.top < b.top + 40 || a.bottom > b.bottom - 40) arbol.scrollTop += a.top - b.top - b.height / 3; };
  const marcar = () => {
    espera = false; let m = propio.querySelector('.todo'), alto = -Infinity;
    const fin = innerHeight + scrollY >= document.documentElement.scrollHeight - 4;
    for (const [a, s] of puntos) { const y = s.getBoundingClientRect().top; if (y <= (fin ? innerHeight * .6 : 130) && y >= alto) { m = a; alto = y; } }
    // Al final de la página puede haber varias secciones a la vista: vale la que se eligió
    const elegida = fin && puntos.find(([a, s]) => a.hash === location.hash && s.getBoundingClientRect().top >= 0);
    if (elegida) m = elegida[0];
    if (m === actual) return;
    if (actual) actual.removeAttribute('aria-current');
    actual = m; m.setAttribute('aria-current', 'true'); if (!filtro.value) ver();
  };
  addEventListener('scroll', () => { if (!espera) { espera = true; requestAnimationFrame(marcar); } }, { passive: true });
  addEventListener('hashchange', marcar);
  marcar();
})();
