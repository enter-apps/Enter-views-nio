/* Motor mínimo: roda o template do dashboard (data-for / data-if / {{caminho}}) e re-renderiza quando o estado muda. */
class DCLogic {
  constructor(p) { this.props = p || {}; this.state = {}; }
  setState(o) { Object.assign(this.state, typeof o === 'function' ? o(this.state) : o); if (this.__sched) this.__sched(); }
}
window.DCLogic = DCLogic;
(function () {
  const EV = { onclick: 'click', onchange: null, onwheel: 'wheel', onmousedown: 'mousedown', onmousemove: 'mousemove', onmouseup: 'mouseup', onmouseleave: 'mouseleave' };
  const BOOL = new Set(['disabled', 'checked', 'selected']);
  const get = (scope, path) => { let v = scope; for (const k of path.split('.')) { if (v == null) return undefined; v = v[k]; } return v; };
  const interp = (txt, scope) => txt.replace(/\{\{\s*([\w.]+)\s*\}\}/g, (_, p) => { const v = get(scope, p); return v == null || v === false ? '' : String(v); });
  const WHOLE = /^\{\{\s*([\w.]+)\s*\}\}$/;

  function build(nodes, scope, parent) {
    for (const n of nodes) {
      if (n.nodeType === 3) { parent.appendChild(document.createTextNode(n.nodeValue.indexOf('{{') < 0 ? n.nodeValue : interp(n.nodeValue, scope))); continue; }
      if (n.nodeType !== 1) continue;
      const ln = n.localName;
      if (ln === 'template') {
        const kids = n.content && n.content.childNodes.length ? n.content.childNodes : n.childNodes;
        if (n.hasAttribute('data-for')) {
          const list = get(scope, n.getAttribute('data-for')) || [], as = n.getAttribute('data-as');
          for (const it of list) { const sc = Object.create(scope); sc[as] = it; build(kids, sc, parent); }
        } else if (n.hasAttribute('data-if')) {
          if (get(scope, n.getAttribute('data-if'))) build(kids, scope, parent);
        }
        continue;
      }
      const el = document.createElementNS(n.namespaceURI, n.localName);
      for (const a of Array.from(n.attributes)) {
        const nm = a.name, val = a.value;
        if (nm in EV || nm === 'onchange') {
          const m = WHOLE.exec(val), fn = m && get(scope, m[1]);
          if (typeof fn === 'function') { (el.__h = el.__h || {})[nm] = fn; }
          continue;
        }
        if (val.indexOf('{{') < 0) { el.setAttribute(a.name, val); continue; }
        const m = WHOLE.exec(val);
        if (m) {
          const v = get(scope, m[1]);
          if (BOOL.has(nm)) { if (v) el.setAttribute(nm, ''); else el.removeAttribute(nm); }
          else if (v == null || v === false) el.removeAttribute(nm);
          else el.setAttribute(nm, String(v));
        } else el.setAttribute(nm, interp(val, scope));
      }
      build(n.childNodes, scope, el);
      bind(el);
      parent.appendChild(el);
    }
  }
  function bind(el) {
    if (!el.__h) return;
    const L = el.__l = el.__l || {};
    for (const k in el.__h) {
      if (L[k]) continue; L[k] = 1;
      let ev = EV[k]; if (ev == null) ev = el.tagName === 'SELECT' ? 'change' : 'input';
      el.addEventListener(ev, e => { const h = el.__h && el.__h[k]; if (h) h(e); }, ev === 'wheel' ? { passive: false } : false);
    }
  }
  function same(a, b) { return a.nodeType === b.nodeType && a.nodeName === b.nodeName && a.namespaceURI === b.namespaceURI; }
  function patchEl(live, neu) {
    for (const a of Array.from(live.attributes)) if (!neu.hasAttribute(a.name)) live.removeAttribute(a.name);
    for (const a of Array.from(neu.attributes)) if (live.getAttribute(a.name) !== a.value) live.setAttribute(a.name, a.value);
    live.__h = neu.__h; bind(live);
    const t = live.tagName;
    if (t === 'INPUT' || t === 'SELECT' || t === 'OPTION' || t === 'TEXTAREA') {
      if (t === 'OPTION') live.selected = neu.hasAttribute('selected');
      if (t === 'INPUT' && live.type !== 'file' && live.value !== (neu.getAttribute('value') || '') && document.activeElement !== live) live.value = neu.getAttribute('value') || '';
      else if (t === 'INPUT' && document.activeElement === live) { /* não atrapalha digitação */ }
    }
    patchKids(live, neu);
    if (t === 'SELECT') { const sel = Array.from(neu.options).findIndex(o => o.hasAttribute('selected')); if (sel >= 0) live.selectedIndex = sel; }
  }
  function patchKids(live, neu) {
    const a = live.childNodes, b = neu.childNodes;
    while (a.length > b.length) live.removeChild(live.lastChild);
    let i = 0;
    while (neu.firstChild) {
      const nn = neu.firstChild, ln = a[i];
      if (!ln) { live.appendChild(nn); i++; continue; }
      if (!same(ln, nn)) { live.replaceChild(nn, ln); i++; continue; }
      if (nn.nodeType === 3) { if (ln.nodeValue !== nn.nodeValue) ln.nodeValue = nn.nodeValue; neu.removeChild(nn); }
      else if (nn.nodeType === 1) { patchEl(ln, nn); neu.removeChild(nn); }
      else neu.removeChild(nn);
      i++;
    }
  }
  window.DCMount = function (root, tplHtml, comp) {
    const host = document.createElement('template'); host.innerHTML = tplHtml;
    const nodes = host.content.childNodes;
    let queued = false;
    const draw = () => {
      queued = false;
      const vals = comp.renderVals(); vals.updatedAt = (window.__META__ && window.__META__.updatedAt) || '';
      const frag = document.createElement('div');
      build(nodes, vals, frag);
      patchKids(root, frag);
    };
    comp.__sched = () => { if (!queued) { queued = true; requestAnimationFrame(draw); } };
    draw();
  };
})();
