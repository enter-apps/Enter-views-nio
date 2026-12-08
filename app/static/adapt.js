/* Converte o snapshot colunar da API no formato de linha que o dashboard espera. */
window.NioAdapt = function (D, M) {
  const C = D.cols, N = D.n, U = Date.UTC;
  const norm = s => String(s || '').normalize('NFD').replace(/[̀-ͯ]/g, '').toLowerCase().trim();
  const idx = new Map(); for (let i = 0; i < M.names.length; i++) idx.set(norm(M.names[i]) + '|' + M.ufOf(i), i);
  const ms = s => { if (!s) return null; const [y, m, d] = s.slice(0, 10).split('-').map(Number); return U(y, m - 1, d); };
  const nm = i => M.names[i] + ' (' + M.ufOf(i) + ')';
  // macro grupo: vem da alegação do extrator nio_subobjetos; sem extração utilizável, cai no sub_objeto da base (mapa abaixo): 1 interrupção, 2 impossib. cancelamento, 4 negativação, 8 valores/serviços, 16 bloqueio indevido, 32 não reconhecimento/fraude, 64 ligações
  const SM = {'INTERRUPCAO':1,'INSTABILIDADE':1,'VELOCIDADE INFERIOR':1,'CANCELAMENTO NAO REALIZADO':2,'COBRANCA APOS CANCELAMENTO':2,'DEBITO NAO RECONHECIDO':32,'PAGAMENTO NAO RECONHECIDO':8,'CONTRATACAO NAO RECONHECIDA':32,
    'VALOR DIVERGENTE':8,'NEGATIVACAO APOS PAGAMENTO':4,'NEGATIVACAO APOS CANCELAMENTO':4,'AUSENCIA DE POSITIVACAO':4,'ALEGACAO DE NEGATIVACAO':4,'CONTESTACAO DE PERMANENCIA':16,'CANCELAMENTO NAO SOLICITADO':16,
    'MUDANCA NAO REALIZADA':8,'INCONSISTENCIA NA PORTABILIDADE':8,'ALTERACAO DE DATA DE VENCIMENTO':8,'INSTALACAO NAO REALIZADA':8,'INCONSISTENCIA DE INFORMACAO':8,'SEM VIABILIDADE TECNICA':8,'SERVICO DIGITAL':8,'FATURA NAO RECEBIDA':8,
    'DESVIO DE VENDA':32,'LINK FALSO':32,'BOLETO FALSO':32,'EXCESSO DE LIGACOES':64};
  const STL = {Ativo: 'Ativo', Encerrado: 'Encerrado', AEncerrar: 'A encerrar', AgSolicitacaoEncerramento: 'Ag. Solicitação'};
  // fato gerador: <01/12/2024 | 01/12/24 a 28/02/25 | trimestres a partir de 01/03/2025 | sem data válida
  const FG0 = U(2024, 11, 1), FG1 = U(2025, 2, 1), TODAY = Date.now();
  const fgOf = t => { if (t == null || t < U(2000, 0, 1) || t > TODAY) return 'Sem data válida'; if (t < FG0) return '< 01/12/2024'; if (t < FG1) return '01/12/24 a 28/02/25';
    const d = new Date(t), mi = (d.getUTCFullYear() - 2025) * 12 + d.getUTCMonth() - 2, q = Math.floor(mi / 3), st = new Date(U(2025, 2 + q * 3, 1)), end = new Date(U(2025, 2 + q * 3 + 2, 1));
    const MN = ['jan','fev','mar','abr','mai','jun','jul','ago','set','out','nov','dez'], yy = x => String(x.getUTCFullYear()).slice(2);
    // trimestres começam em março: rótulo pelo intervalo de meses (ex.: dez/25–fev/26), sem confundir com trimestre do calendário
    return st.getUTCFullYear() === end.getUTCFullYear() ? MN[st.getUTCMonth()] + '–' + MN[end.getUTCMonth()] + '/' + yy(end) : MN[st.getUTCMonth()] + '/' + yy(st) + '–' + MN[end.getUTCMonth()] + '/' + yy(end); };
  // regiões do RJ (mesma lógica do desenho)
  const RJS = t => new Set(t.split('|')), BX = RJS('Nova Iguaçu|Duque de Caxias|São João de Meriti|Belford Roxo|Magé|Itaguaí|Nilópolis|Queimados|Mesquita|Japeri|Seropédica|Guapimirim|Paracambi');
  const RJG = {'Grande Niterói':RJS('Niterói|São Gonçalo|Itaboraí|Maricá|Tanguá'),'Região dos Lagos':RJS('Araruama|Armação dos Búzios|Arraial do Cabo|Cabo Frio|Iguaba Grande|Saquarema|São Pedro da Aldeia|Rio das Ostras|Casimiro de Abreu'),
    'Serrana (RJ)':RJS('Petrópolis|Teresópolis|Nova Friburgo|São José do Vale do Rio Preto|Sumidouro|Carmo|Cantagalo|Bom Jardim|Cordeiro|Duas Barras|Macuco|Santa Maria Madalena|São Sebastião do Alto|Trajano de Moraes|Areal|Paraíba do Sul|Sapucaia|Três Rios|Cachoeiras de Macacu'),
    'Sul Fluminense':RJS('Volta Redonda|Barra Mansa|Resende|Angra dos Reis|Paraty|Itatiaia|Porto Real|Quatis|Piraí|Barra do Piraí|Valença|Rio Claro|Mangaratiba|Pinheiral|Vassouras|Mendes|Miguel Pereira|Paty do Alferes|Engenheiro Paulo de Frontin|Rio das Flores|Comendador Levy Gasparian'),
    'Norte e Noroeste (RJ)':RJS('Campos dos Goytacazes|Macaé|São João da Barra|São Francisco de Itabapoana|Carapebus|Conceição de Macabu|Quissamã|Cardoso Moreira|Italva|Itaperuna|Bom Jesus do Itabapoana|Natividade|Porciúncula|Santo Antônio de Pádua|Miracema|Cambuci|Aperibé|Laje do Muriaé|Itaocara|São Fidélis|Varre-Sai')};
  const rjReg = n => { if (n === 'Rio de Janeiro') return 'Capital do RJ'; for (const k in RJG) if (RJG[k].has(n)) return k; return 'Interior do RJ'; };
  const jk = new Map(), jc = new Map(), out = new Array(N);
  for (let i = 0; i < N; i++) {
    const d = ms(C.data_entrada[i]), v = C.valor_causa[i] > 0 ? C.valor_causa[i] : null, sub = C.sub_objeto[i] || 'Sem subobjeto';
    const uf = C.uf[i] || '', cs = C.cep_status[i] || 'sem_documento', cuf = cs === 'sem_documento' ? '' : (C.uf_cep[i] || '');
    const band = !(v > 0) ? 0 : v <= 5000 ? 1 : v <= 10000 ? 2 : v <= 20000 ? 3 : v <= 40000 ? 4 : 5;
    const mun = (cs === 'ok' && C.municipio[i] && cuf) ? idx.get(norm(C.municipio[i]) + '|' + cuf) : undefined;
    const com = C.comarca[i] ? idx.get(norm(C.comarca[i]) + '|' + uf) : undefined, cmi = com == null ? null : com;
    const g = C.risco[i] && C.risco[i] !== 'n' ? C.risco[i] : null;
    const bx = mun != null && cuf === 'RJ' && BX.has(M.names[mun]);
    const reg = (cs !== 'ok' || mun == null) ? 'Não encontrado' : bx ? 'Baixada Fluminense' : cuf === 'RJ' ? rjReg(M.names[mun]) : cuf;
    const r = { d, uf, v, band, fg: fgOf(ms(C.data_fato_gerador[i])), causa: C.causa_real[i] || 'SUBSÍDIOS PENDENTE', sub, mask: (C.tem_alegacao && C.tem_alegacao[i]) ? (C.alegacao_mask[i] || 0) : (SM[norm(sub).toUpperCase()] || 0), sob: (C.sob_mask && C.sob_mask[i]) || 0, ta: !!(C.tem_alegacao && C.tem_alegacao[i]),
      cuf, cs, mun: mun == null ? undefined : mun, cmi, g, enc: C.status[i] === 'Encerrado', reg, cel: C.celula[i], st: STL[C.status[i]] || C.status[i],
      cnj: C.cnj ? C.cnj[i] : null, cmr: (C.comarca[i] || '').trim(), jr: (C.juiz[i] || '').trim(), dc: d, dd: ms(C.data_distribuicao[i]), el: C.elegivel[i], adv: C.adverso_escritorio[i] || 'Não identificado', ex: !!(C.tem_extracao && C.tem_extracao[i]), ped: (C.ped_mask && C.ped_mask[i]) || 0, ass: (C.ass_mask && C.ass_mask[i]) || 0, cnj: C.cnj[i] };
    if (cmi != null) { r.cmn = nm(cmi); const j = C.juiz[i];
      if (j) { const key = cmi + '|' + j; let k = jk.get(key); if (k == null) { k = jc.get(cmi) || 0; jc.set(cmi, k + 1); jk.set(key, k); }
        r.jid = cmi * 16 + Math.min(15, k); r.jn = j + ' · ' + r.cmn; } }
    out[i] = r;
  }
  // comarcas mais frequentes (9) + "Outras comarcas"
  const c = new Map(); out.forEach(r => { if (r.cmn) c.set(r.cmn, (c.get(r.cmn) || 0) + 1); });
  const top = new Set([...c.entries()].sort((a, b) => b[1] - a[1]).slice(0, 9).map(e => e[0]));
  out.forEach(r => { r.regk = r.reg; r.cmk = r.cmn ? (top.has(r.cmn) ? r.cmn : 'Outras comarcas') : 'Outras comarcas'; });
  return out;
};
