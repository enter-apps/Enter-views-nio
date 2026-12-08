/* Visão geral de Subsídios calculada a partir da API (/api/subsidios): tudo é agregado no navegador, sobre os casos elegíveis
   que passam pelos filtros (período, escritório, UF, objeto, subobjeto, operador) e pela seleção feita na legenda do gráfico. */
window.NioSubG = function (API, st, H) {
  const C = API.casos, N = C.id_processo.length;
  const MN = ['jan', 'fev', 'mar', 'abr', 'mai', 'jun', 'jul', 'ago', 'set', 'out', 'nov', 'dez'];
  const fmt = n => n.toLocaleString('pt-BR');
  const f1 = v => v.toLocaleString('pt-BR', { minimumFractionDigits: 1, maximumFractionDigits: 1 });
  const pct = (a, b) => (b ? a / b * 100 : 0).toLocaleString('pt-BR', { minimumFractionDigits: 1, maximumFractionDigits: 1 }) + '%';
  const nice = t => { t = (t || '').trim().toLowerCase(); return t.charAt(0).toUpperCase() + t.slice(1); };
  const nomeOp = t => (t || '').toLowerCase().replace(/(^|\s)(\S)/g, (m, a, b) => a + b.toUpperCase()).replace(/\s(D[aeo]s?|E)(?=\s)/g, m => m.toLowerCase());
  const nomeEsc = t => (t || '').replace(/^escrit[óo]rio\s+/i, '').replace(/^enter\s+/i, '').toLowerCase().replace(/(^|\s)(\S)/g, (m, a, b) => a + b.toUpperCase());
  const sl = v => (v == null ? '' : String(v).slice(0, 10));
  const hojeIso = new Intl.DateTimeFormat('en-CA', { timeZone: 'America/Sao_Paulo' }).format(new Date());
  const mesHoje = hojeIso.slice(0, 7);
  const lim30 = new Date(Date.now() - 30 * 864e5).toISOString().slice(0, 10);
  const arr = v => { if (Array.isArray(v)) return v; if (typeof v === 'string') { try { return JSON.parse(v); } catch (e) { return []; } } return []; };
  const mean = a => (a.length ? a.reduce((x, y) => x + y, 0) / a.length : 0);
  const median = a => { if (!a.length) return 0; const s = a.slice().sort((x, y) => x - y), m = s.length >> 1; return s.length % 2 ? s[m] : (s[m - 1] + s[m]) / 2; };
  const mlabel = k => MN[+k.slice(5, 7) - 1] + '/' + k.slice(2, 4);

  // ---------- filtros ----------
  const F = st.f || {};
  const dims = [
    ['per', 'Período', i => sl(C.data_entrada[i]).slice(0, 7) || null, 'Todo o histórico', mlabel],
    ['esc', 'Escritório', i => C.celula[i] || null, 'Todos', nomeEsc],
    ['uf', 'UF', i => C.uf[i] || null, 'Todas', x => x],
    ['obj', 'Objeto', i => C.objeto[i] || null, 'Todos', nice],
    ['sub', 'Subobjeto', i => C.sub_objeto[i] || null, 'Todos', nice],
    ['op', 'Operador', i => C.operador[i] || null, 'Todos', nomeOp]
  ];
  const elig = [];
  for (let i = 0; i < N; i++) if (C.elegivel[i]) elig.push(i);
  const filtros = dims.map(d => {
    const cnt = {};
    elig.forEach(i => { const v = d[2](i); const k = v == null ? '∅' : v; cnt[k] = (cnt[k] || 0) + 1; });
    let keys = Object.keys(cnt);
    keys = d[0] === 'per' ? keys.sort().reverse() : keys.sort((a, b) => cnt[b] - cnt[a]);
    const cur = F[d[0]] || '';
    const opts = [{ v: '', label: d[3], sel: cur === '' }].concat(keys.map(k => ({ v: k, label: (k === '∅' ? (d[0] === 'per' ? 'Sem data' : 'Sem informação') : d[4](k)) + ' · ' + fmt(cnt[k]), sel: cur === k })));
    return { l: d[1], opts: opts, change: e => { const f = Object.assign({}, st.f || {}); f[d[0]] = e.target.value; H.set({ f: f, sel: [], cpp: 'all' }); }, dis: false };
  });
  const idx = elig.filter(i => dims.every(d => { const c = F[d[0]]; if (!c) return true; const v = d[2](i); return (v == null ? '∅' : v) === c; }));
  const filtrado = dims.some(d => F[d[0]]);

  // ---------- segmentos ----------
  const dispP = i => C.principal_status[i] === 'disponibilizado';
  const sitOf = i => {
    const ps = C.principal_status[i], cs = C.compl_status[i];
    if (C.categoria[i] === 'sem_registro') return 'sem';
    if (ps === 'disponibilizado') return cs === 'disponibilizado' ? 'pc' : cs === 'pendente' ? 'pcs' : 'p';
    if (!ps && cs === 'disponibilizado') return 'pc';
    const g = ps || cs;
    return g === 'pendente' ? 'ad' : g === 'indisponivel' ? 'ind' : 'can';
  };
  const SIT0 = [['p', 'Só principal disponibilizado', '#1A7200'], ['pc', 'Principal e complementar disponibilizados', '#32E000'], ['pcs', 'Principal dispon. · complementar solicitado', '#FDE737'], ['ad', 'A disponibilizar', '#F4436C'], ['ind', 'Indisponível', '#192B1C'], ['can', 'Só cancelado', '#D6E3D8'], ['sem', 'Status não encontrado (elegível, fora da base de subsídios)', '#A7AC98']];
  const CRC = ['#1A7200', '#32E000', '#C3FF05', '#192B1C', 'rgba(26,114,0,.45)', '#FDE737', '#93DACF', '#A7AC98', '#D6E3D8', '#FF7676', '#F4436C', '#000000'];
  const causas = {};
  idx.forEach(i => { if (dispP(i) && C.causa_real[i]) { const k = C.causa_real[i].trim(); causas[k] = (causas[k] || 0) + 1; } });
  const topC = Object.keys(causas).sort((a, b) => causas[b] - causas[a]).slice(0, 12);
  const ccOf = t => { t = (t || '').toUpperCase(); if (!t) return 'x'; if (t.indexOf('TEM RAZ') >= 0 && t.indexOf('N') !== 0 && t.indexOf('AUTOR TEM') === 0) return 'a'; if (t.indexOf('ROBUST') >= 0) return 'b'; if (t.indexOf('INSUFIC') >= 0) return 'c'; return 'x'; };
  const code = i => {
    if (st.seg === 'cr') { if (!dispP(i)) return 's'; const k = (C.causa_real[i] || '').trim(), p = topC.indexOf(k); return p >= 0 ? String(p + 1) : 'x'; }
    if (st.seg === 'cc') return dispP(i) ? ccOf(C.conclusao[i]) : 's';
    return sitOf(i);
  };
  const SEGL = st.seg === 'cr' ? topC.map((_, k) => String(k + 1)).concat(['s', 'o']) : st.seg === 'cc' ? ['a', 'b', 'c', 's', 'o'] : SIT0.map(s => s[0]);
  const CCN = { a: ['Autor tem razão', '#F4436C'], b: ['Autor não tem razão · provas robustas', '#1A7200'], c: ['Autor não tem razão · provas insuficientes', '#32E000'] };
  const SIT = st.seg === 'sit' ? SIT0 : SEGL.map(k => k === 'o' ? ['o', 'Outros (segmentos abaixo de 5% da coluna)', '#D6E3D8'] : k === 's' ? ['s', 'Sem principal disponibilizado', '#A7AC98'] : st.seg === 'cr' ? [k, nice(topC[+k - 1]), CRC[+k - 1]] : [k, CCN[k][0], CCN[k][1]]);

  // ---------- colunas do gráfico (período × segmento) ----------
  const dataBase = i => st.base === 'ent' ? sl(C.data_entrada[i]) : sl(C.principal_disponibilizado_em[i]);
  const keyOf = d => {
    if (!d) return null;
    if (st.gran === 'qz') return d.slice(0, 7) + (+d.slice(8, 10) <= 15 ? 'a' : 'b');
    if (st.gran === 'mes') return d.slice(0, 7);
    return d.slice(0, 4) + 'T' + Math.ceil(+d.slice(5, 7) / 3);
  };
  const colObj = {}, semData = {}; const ordem = [];
  idx.forEach(i => {
    const k = keyOf(dataBase(i)), c = code(i);
    const tgt = k ? (colObj[k] = colObj[k] || (ordem.push(k), {})) : semData;
    tgt[c] = (tgt[c] || 0) + 1;
  });
  ordem.sort();
  const anos = new Set(ordem.map(k => k.slice(0, 4)));
  const kLab = k => {
    const y = anos.size > 1 ? '/' + k.slice(2, 4) : '';
    if (st.gran === 'qz') return MN[+k.slice(5, 7) - 1] + (k.slice(7) === 'a' ? ' 1ª' : ' 2ª') + y;
    if (st.gran === 'mes') return MN[+k.slice(5, 7) - 1] + y;
    return k.slice(5) + 'º tri' + y;
  };
  const merged = new Set();
  const toArr = c => {
    if (st.seg === 'sit') return SEGL.map(k => c[k] || 0);
    const tot = Object.keys(c).reduce((a, k) => a + c[k], 0), out = SEGL.map(() => 0), last = SEGL.length - 1;
    Object.keys(c).forEach(k => {
      const p = SEGL.indexOf(k), pequeno = tot && c[k] / tot < 0.05 && k !== 's';
      if (k === 'x' || p < 0 || pequeno) { out[last] += c[k]; if (k !== 'x') merged.add(k); } else out[p] += c[k];
    });
    return out;
  };
  const mesAtual = keyOf(mesHoje + '-15') && (st.gran === 'qz' ? mesHoje + (+hojeIso.slice(8, 10) <= 15 ? 'a' : 'b') : keyOf(hojeIso));
  const MS = ordem.map(k => [kLab(k) + (k === mesAtual ? '*' : ''), toArr(colObj[k])]);
  MS.push([st.base === 'ent' ? 'sem data' : 'sem disponib.', toArr(semData)]);

  // ---------- seleção na legenda ----------
  const sel = st.sel || [];
  const caso = i => { if (!sel.length) return true; const c = code(i); return sel.indexOf(c) >= 0 || (sel.indexOf('o') >= 0 && (c === 'x' || merged.has(c))); };
  const S = idx.filter(caso);

  // ---------- indicadores ----------
  const soma = k => S.reduce((a, i) => a + (C[k][i] || 0), 0);
  const pendP = soma('sp_pend'), pendC = soma('sc_pend');
  const comDisp = S.filter(i => dispP(i) || C.compl_status[i] === 'disponibilizado');
  const dpv = S.filter(i => dispP(i) && C.dias_principal_du[i] != null).map(i => C.dias_principal_du[i]);
  const cicl = []; S.forEach(i => arr(C.dias_operador_du[i]).forEach(v => { if (v != null) cicl.push(v); }));
  const baseB = S.filter(i => dispP(i) && sl(C.principal_disponibilizado_em[i]) && sl(C.principal_disponibilizado_em[i]) <= lim30);
  const comPed = baseB.filter(i => (C.n_compl_validos[i] || 0) >= 1);
  // séries mensais (só meses fechados)
  const serie = (itens, mesDe, val) => {
    const m = {}; itens.forEach(i => { const k = mesDe(i); if (!k || k >= mesHoje) return; (m[k] = m[k] || []).push(val(i)); });
    const ks = Object.keys(m).sort().slice(-9); return ks.map(k => [k, m[k]]);
  };
  const trend = (sr, agg, unidade, menorMelhor) => {
    if (sr.length < 2) return null;
    const a = agg(sr[sr.length - 1][1]), b = agg(sr[sr.length - 2][1]), d = a - b;
    const bom = menorMelhor ? d <= 0 : d >= 0;
    const tx = unidade === 'pp' ? f1(Math.abs(d)) + ' p.p.' : f1(Math.abs(d)) + ' dias úteis';
    return { txt: (d < 0 ? '▼ −' : '▲ +') + tx + ' ' + MN[+sr[sr.length - 1][0].slice(5, 7) - 1] + ' vs ' + MN[+sr[sr.length - 2][0].slice(5, 7) - 1], bom: bom, vals: sr.map(x => agg(x[1])) };
  };
  const ts = c => 'font-size:11px;font-weight:700;margin-top:2px;color:' + c;
  const nt = ts('#A7AC98');
  const mk = (tr, sufixo) => tr ? { hasSpark: true, spark: H.ser(tr.vals), trend: tr.txt + ' · ' + sufixo, tstyle: ts(tr.bom ? '#32E000' : '#C3FF05') } : { hasSpark: false, trend: 'série mensal indisponível para este recorte', tstyle: nt };
  const sr1 = serie(S, i => sl(C.data_entrada[i]).slice(0, 7), i => (dispP(i) || C.compl_status[i] === 'disponibilizado') ? 1 : 0);
  const sr2 = serie(S.filter(i => dispP(i) && C.dias_principal_du[i] != null), i => sl(C.principal_disponibilizado_em[i]).slice(0, 7), i => C.dias_principal_du[i]);
  const sr3 = serie(S.filter(i => arr(C.dias_operador_du[i]).some(v => v != null)), i => (sl(C.compl_disponibilizado_em[i]) || sl(C.compl_primeira_em[i])).slice(0, 7), i => mean(arr(C.dias_operador_du[i]).filter(v => v != null)));
  const sr4 = serie(baseB, i => sl(C.principal_disponibilizado_em[i]).slice(0, 7), i => (C.n_compl_validos[i] || 0) >= 1 ? 1 : 0);
  const kp = [
    { value: fmt(pendP + pendC), sub: fmt(pendP) + ' principais · ' + fmt(pendC) + ' complementares', hasSpark: false, trend: 'posição atual · não há série histórica', tstyle: nt },
    Object.assign({ value: fmt(comDisp.length), sub: pct(comDisp.length, S.length) + (sel.length || filtrado ? ' dos casos do recorte' : ' dos casos elegíveis') }, mk(trend(sr1, a => mean(a) * 100, 'pp', false), 'por mês de entrada do caso')),
    Object.assign({ value: dpv.length ? f1(mean(dpv)) + ' dias úteis' : '—', sub: 'mediana de ' + f1(median(dpv)) + ' dias úteis · ' + fmt(dpv.length) + ' subsídios' }, mk(trend(sr2, mean, 'd', true), 'por mês de disponibilização')),
    Object.assign({ label: 'Tempo médio · subsídio complementar', value: cicl.length ? f1(mean(cicl)) + ' dias úteis' : '—', sub: 'da nova solicitação à disponibilização · ' + fmt(cicl.length) + ' complementares', tip: 'Média de dias úteis entre o cadastro do pedido de complementar e a disponibilização do subsídio complementar, em cada complementar já disponibilizado.' }, mk(trend(sr3, mean, 'd', true), 'por mês de disponibilização')),
    Object.assign({ value: baseB.length ? pct(comPed.length, baseB.length) : '—', sub: fmt(comPed.length) + ' de ' + fmt(baseB.length) + ' principais disponibilizados há 30 dias ou mais' }, mk(trend(sr4, a => mean(a) * 100, 'pp', false), 'por mês de disponibilização do principal'))
  ];
  // faixas de prazo (dias úteis)
  const FX = [['Até 2 dias úteis', 0, 2], ['De 3 a 7 dias úteis', 3, 7], ['De 8 a 15 dias úteis', 8, 15], ['De 16 a 30 dias úteis', 16, 30], ['Mais de 30 dias úteis', 31, 1e9]];
  const fv = FX.map(f => dpv.filter(v => v >= f[1] && v <= f[2]).length), fvt = fv.reduce((a, v) => a + v, 0), fvm = Math.max.apply(null, fv.concat([1]));
  const faixas = FX.map((x, i) => ({ label: x[0], n: fmt(fv[i]), p: fvt ? pct(fv[i], fvt) : '0,0%', bar: 'height:100%;border-radius:6px;width:' + (fv[i] / fvm * 100) + '%;background:' + (i === 4 ? '#192B1C' : '#1A7200') }));
  const faixaSub = fvt ? 'Metade dos subsídios chega em até ' + f1(median(dpv)) + ' dias úteis, mas ' + pct(fv[4], fvt) + ' levam mais de 30.' : 'Sem subsídio principal disponibilizado neste recorte.';

  // status por tipo (subsídios)
  const CS = { disp: ['Disponibilizado', '#1A7200', '#fff'], pend: ['Pendente', '#F4436C', '#192B1C'], ind: ['Indisponível', '#192B1C', '#fff'], canc: ['Cancelado', '#D6E3D8', '#192B1C'] };
  const mkS = (t, p) => { const v = ['disp', 'pend', 'ind', 'canc'].map(k => [k, soma(p + '_' + k)]), tot0 = v.reduce((a, x) => a + x[1], 0), tot = tot0 || 1; return { t: t, total: fmt(tot0), segs: v.map(x => ({ title: CS[x[0]][0] + ': ' + fmt(x[1]), n: x[1] / tot > 0.04 ? fmt(x[1]) : '', style: 'height:100%;display:flex;align-items:center;justify-content:center;font-size:11.5px;font-weight:800;background:' + CS[x[0]][1] + ';color:' + CS[x[0]][2] + ';width:' + Math.max(x[1] / tot * 100, 0.7) + '%' })) }; };
  const status = [mkS('Principal', 'sp'), mkS('Complementar', 'sc')];
  const legStatus = Object.keys(CS).map(k => ({ label: CS[k][0], dot: 'background:' + CS[k][1] }));
  const indis = soma('sp_ind') + soma('sc_ind');
  const statusSub = fmt(pendP + pendC) + ' pendentes e ' + fmt(indis) + ' indisponíveis' + (sel.length || filtrado ? ' no recorte.' : '. Os indisponíveis merecem atenção.');

  // ---------- complementares por escritório / operador ----------
  const grp = st.cpg || 'esc';
  const CP = { esc: {}, op: {} };
  baseB.forEach(i => {
    const m = sl(C.principal_disponibilizado_em[i]).slice(0, 7), n = C.n_compl_validos[i] || 0, j = n >= 2 ? 2 : n;
    const g = { esc: nomeEsc(C.celula[i]).toUpperCase() || 'SEM ESCRITÓRIO', op: (C.operador[i] || 'Sem operador').toUpperCase() };
    ['esc', 'op'].forEach(k => { const o = (CP[k][g[k]] = CP[k][g[k]] || {}); (o[m] = o[m] || [0, 0, 0])[j]++; });
  });
  const meses = Array.from(new Set(baseB.map(i => sl(C.principal_disponibilizado_em[i]).slice(0, 7)))).sort();
  const PER = [['all', 'Todo o período']].concat(meses.map(m => [m, MN[+m.slice(5, 7) - 1]]));

  // ---------- jornada (SLA) ----------
  const grupos = [['so_principal', 'Só principal'], ['1_complementar', '1 complementar'], ['2mais_complementares', '2 ou mais complementares']];
  const cv = (itens, f) => itens.map(f).filter(v => v != null);
  const SLAG = grupos.map(g => {
    const it = S.filter(i => C.categoria[i] === g[0] && dispP(i)), np = cv(it, i => C.dias_principal_du[i]);
    const cic = (campo, n) => cv(it, i => arr(C[campo][i])[n]);
    const stg = [['p', 'Cadastro → disponibilização', mean(np), median(np), fmt(np.length)]];
    const add = (k, rot, v) => stg.push([k, rot, mean(v), median(v), fmt(v.length)]);
    if (g[0] === '1_complementar') { add('e', 'Escritório', cic('dias_escritorio_du', 0)); add('o', 'Operador', cic('dias_operador_du', 0)); }
    if (g[0] === '2mais_complementares') { add('e', 'Escritório · 1º ciclo', cic('dias_escritorio_du', 0)); add('o', 'Operador · 1º ciclo', cic('dias_operador_du', 0)); add('e', 'Escritório · 2º ciclo', cic('dias_escritorio_du', 1)); add('o', 'Operador · 2º ciclo', cic('dias_operador_du', 1)); }
    return { nome: g[1], n: fmt(it.length) + ' casos', st: stg };
  });
  const CYC = [];
  SLAG.slice(1).forEach(g => { for (let k = 1; k + 1 < g.st.length; k += 2) CYC.push([g.st[k][2], g.st[k][3], g.st[k + 1][2], g.st[k + 1][3]]); });
  const g1 = SLAG[1].st;
  // série mensal do 1º ciclo de complemento (mês da nova solicitação): escritório × operador
  const serM = campo => { const m = {}; S.forEach(i => { const v = arr(C[campo][i])[0], k = sl(C.compl_primeira_em[i]).slice(0, 7); if (v == null || !k) return; (m[k] = m[k] || []).push(v); }); return m; };
  const sE = serM('dias_escritorio_du'), sO = serM('dias_operador_du');
  const kM = Object.keys(sE).filter(k => sO[k]).sort().slice(-6);
  const SERM = { MES: kM.map(k => MN[+k.slice(5, 7) - 1] + (k >= mesHoje ? '*' : '')), n: kM.map(k => sE[k].length),
    avg: { e: kM.map(k => mean(sE[k])), o: kM.map(k => mean(sO[k])) }, med: { e: kM.map(k => median(sE[k])), o: kM.map(k => median(sO[k])) } };

  const nElegiveis = fmt(S.length) + (S.length !== elig.length ? ' de ' + fmt(elig.length) : '');
  const vp = S.reduce((a, i) => a + (+C.valor_pago[i] || 0), 0);
  const vpTxt = vp > 0 ? ' Valor pago nos casos do recorte: R$ ' + Math.round(vp).toLocaleString('pt-BR') + '.' : '';
  const nSem = S.filter(i => C.categoria[i] === 'sem_registro').length;
  const nDisp = S.filter(dispP).length;
  const segNome = st.seg === 'sit' ? 'Situação do subsídio' : st.seg === 'cr' ? 'Causa real' : 'Conclusão da análise';
  const segResumo = (st.seg === 'sit'
    ? pct(nDisp, S.length) + ' dos casos já têm o subsídio principal disponibilizado. ' + fmt(pendP) + ' aguardam disponibilização e ' + fmt(nSem) + ' têm status não encontrado (elegíveis fora da base de subsídios).'
    : segNome + ' do subsídio principal disponibilizado. Segmentos abaixo de 5% de cada coluna ficam agrupados em "Outros"; casos sem principal disponibilizado aparecem à parte.') + vpTxt;
  const sitTitulo = (st.base === 'ent' ? 'entrada do caso' : 'disponibilização do principal') + ' (' + (st.gran === 'qz' ? 'quinzena' : st.gran === 'mes' ? 'mês' : 'trimestre') + ')';
  const semTxt = (st.base === 'ent' ? 'Período pela data de cadastro do caso; casos sem data aparecem na última coluna. ' : 'Período pela data de disponibilização do primeiro subsídio principal; casos sem principal disponibilizado aparecem na última coluna. ') + 'Período em andamento (*) é parcial.';
  const titulo = 'Em ' + fmt(S.length) + ' casos, ' + pct(nDisp, S.length) + ' já têm subsídio principal disponibilizado' + (cicl.length && dpv.length ? '. O complemento leva ' + f1(mean(cicl)) + ' dias úteis desde a nova solicitação, contra ' + f1(mean(dpv)) + ' do principal.' : '.');

  return {
    SIT: SIT, MS: MS, CP: CP, PER: PER, SLAG: SLAG, CYC: CYC, SERM: SERM, e1: g1[1] ? [g1[1][2], g1[1][3]] : [0, 0], o1: g1[2] ? [g1[2][2], g1[2][3]] : [0, 0],
    n1: g1[1] ? g1[1][4] : '0', kpis: kp,
    out: { filtros: filtros, nElegiveis: nElegiveis, faixas: faixas, faixaSub: faixaSub, mediaTxt: dpv.length ? f1(mean(dpv)) + ' dias úteis' : '—', medianaTxt: dpv.length ? f1(median(dpv)) + ' dias úteis' : '—',
      status: status, statusSub: statusSub, legStatus: legStatus, segNome: segNome, segResumo: segResumo, sitTitulo: sitTitulo, semData: semTxt, avisoIlus: false, geralTitulo: titulo,
      nEleg: fmt(elig.length), nPrincDatas: fmt(dpv.length) }
  };
};
