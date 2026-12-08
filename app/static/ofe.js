

window.NioOfe = class extends DCLogic {
  constructor(p){ super(p); this.state={est:'possivel',mot:'todos'}; }
  renderVals(){
    const st=this.state;
    const D=(typeof window!=='undefined'&&window.__OFE__)||{advogados:[],serie:[],dossies:[],contagem:{},atualizado_em:null};
    const fmt=n=>n==null?'–':n.toLocaleString('pt-BR');
    const money=v=>v==null?'–':v>=1e6?'R$ '+(v/1e6).toLocaleString('pt-BR',{maximumFractionDigits:1})+' mi':'R$ '+Math.round(v/1000).toLocaleString('pt-BR')+' mil';
    const dt=v=>v?v.slice(8,10)+'/'+v.slice(5,7)+'/'+v.slice(0,4):'–';
    const mon=['jan','fev','mar','abr','mai','jun','jul','ago','set','out','nov','dez'];
    const A=D.advogados||[],cnt=D.contagem||{};
    const MOT={enter_volume:'Volume na Enter (90 dias)',nio_volume:'Volume na Nio (90 dias)',cases_per_author:'Vários processos por autor',growth_30d:'Crescimento em 30 dias',irregularities:'Irregularidades'};
    const IRR={fractioning:'Fracionamento',outside_uf:'Fora da UF da OAB',peak:'Pico de distribuição'};
    const ETA=[['possivel','Possível ofensor','passa na regra de indícios'],['aguardando_analise','Em análise da Enter','oficializado, sem dossiê'],['aguardando_nio','Aguardando a Nio','dossiê anexado'],['documentado','Documentado','aceito pela Nio']];
    const SIT={possivel:['Possível ofensor','#D6E3D8','#192B1C'],aguardando_analise:['Em análise da Enter','#C3FF05','#192B1C'],aguardando_nio:['Aguardando a Nio','#32E000','#192B1C'],documentado:['Documentado','#192B1C','#C3FF05'],retirado:['Retirado','#EEF3EE','rgba(25,43,28,.6)']};
    const pill=k=>{const s=SIT[k]||SIT.possivel;return 'display:inline-block;background:'+s[1]+';color:'+s[2]+';border-radius:999px;padding:5px 11px;font-size:12px;font-weight:800'};
    const oabT=a=>{const o=(a.oabs||[])[0];return o?('OAB '+o.number+(o.uf?' · '+o.uf:'')):'sem OAB'};
    const kp=[
      {label:'Advogados documentados',value:fmt(cnt.documentado||0),sub:'aceitos pela Nio'},
      {label:'Processos ativos com ofensor',value:fmt(D.ativos_com_ofensor||0),sub:'dos advogados documentados'},
      {label:'Aguardando a Nio',value:fmt(cnt.aguardando_nio||0),sub:'dossiê anexado, sem aceite'},
      {label:'Possíveis ofensores',value:fmt(cnt.possivel||0),sub:'passam na regra de indícios'}];
    // série mensal
    const S=D.serie||[],mx=Math.max(10,...S.map(p=>p.total)),H=250,Y0=270,bw=40,gap=(946-bw*Math.max(S.length,1))/Math.max(S.length,1);
    const yy=v=>Y0-v/mx*H, xx=i=>44+gap/2+i*(bw+gap);
    const mBars=[],mDots=[];const mxD=Math.max(1,...S.map(p=>p.advogados_documentados));
    S.forEach((p,i)=>{let base=Y0;[['documentado','url(#bgD)'],['possivel','#1A7200'],['demais','#D6E3D8']].forEach(([k,f])=>{const h=p[k]/mx*H;if(h>0){base-=h;mBars.push({x:xx(i),y:base,w:bw,h:h,r:3,f:f,t:p.mes+' · '+k+': '+p[k]})}});
      mDots.push({x:xx(i)+bw/2,y:Y0-p.advogados_documentados/mxD*(H*0.9),t:p.mes+' · advogados documentados: '+p.advogados_documentados,l:mon[+p.mes.slice(5,7)-1]+'/'+p.mes.slice(2,4)})});
    const mGrid=[0,.25,.5,.75,1].map(f=>({y:Y0-f*H,ty:Y0-f*H+4,t:fmt(Math.round(mx*f))}));
    const mLine=mDots.map(d=>d.x+','+d.y).join(' ');
    // etapas
    const etapas=ETA.map(([k,l,s])=>({label:l,n:fmt(cnt[k]||0),sub:s,pick:()=>this.setState({est:k}),style:'text-align:left;cursor:pointer;color:#fff;border-radius:18px;padding:18px 20px;border:1px solid '+(st.est===k?'#C3FF05':'rgba(214,227,216,.2)')+';background:'+(st.est===k?'linear-gradient(160deg,rgba(195,255,5,.22),rgba(50,224,0,.08))':'rgba(255,255,255,.05)')}));
    // candidatos
    const motBtns=[['todos','Todos']].concat(Object.keys(MOT).map(k=>[k,MOT[k]])).map(([k,l])=>({label:l,pick:()=>this.setState({mot:k}),style:'border-radius:999px;padding:8px 16px;font:700 13px "Plus Jakarta Sans",Arial,sans-serif;cursor:pointer;border:1px solid '+(st.mot===k?'#32E000':'rgba(25,43,28,.2)')+';background:'+(st.mot===k?'#32E000':'#fff')+';color:#192B1C'}));
    const pool=A.filter(a=>a.estagio===st.est&&(st.mot==='todos'||(a.motivos||[]).indexOf(st.mot)>=0));
    const cand=pool.slice(0,60).map(a=>{const k=a.kpis||{},p=k.processes||{},ch=p.changePct;
      const chips=(a.motivos||[]).map(m=>({t:MOT[m]||m,style:'background:#EEF3EE;border:1px solid #D6E3D8;border-radius:999px;padding:3px 9px;font-size:11.5px;font-weight:700'})).concat((a.irregularidades||[]).map(i=>({t:(IRR[i.kind]||i.kind)+' ('+i.cases+')',style:'background:#192B1C;color:#C3FF05;border-radius:999px;padding:3px 9px;font-size:11.5px;font-weight:700'})));
      return {nome:a.nome||'(sem nome)',oab:oabT(a),p:fmt(p.last90d),dpt:ch==null?'sem base anterior':(ch>0?'+':'')+ch+'% vs 90d ant.',dp:'font-size:11.5px;font-weight:800;margin-top:2px;color:'+(ch>0?'#1A7200':'rgba(25,43,28,.5)'),
        tk:money((k.avgClaim||{}).last90d),soma:money((k.sumClaim||{}).last90d),pa:k.casesPerAuthor==null?'–':k.casesPerAuthor.toLocaleString('pt-BR'),aut:fmt(k.distinctAuthors),chips:chips}});
    const candVazio=cand.length===0;
    const candMsg=A.length===0?'Sem dados ainda: o ETL de ofensores ainda não rodou no app publicado.':'Nenhum advogado nesta etapa com este motivo.';
    const candRodape=pool.length>60?'Mostrando 60 de '+fmt(pool.length)+' (os de mais processos).':pool.length?fmt(pool.length)+' advogado(s).':'';
    // oficializados
    const ofiL=A.filter(a=>a.oficializacao).sort((x,y)=>(y.oficializacao.aceito_em||y.oficializacao.enviado_em||y.oficializacao.indicado_em||'').localeCompare(x.oficializacao.aceito_em||x.oficializacao.enviado_em||x.oficializacao.indicado_em||''));
    const ofi=ofiL.map(a=>{const o=a.oficializacao,s=SIT[a.estagio]||SIT.possivel;return {nome:a.nome,oab:oabT(a),sit:pill(a.estagio),sitt:s[0],ind:dt(o.indicado_em),env:dt(o.enviado_em),ace:dt(o.aceito_em||o.direto_em),ativos:a.casos_ativos==null?'–':fmt(a.casos_ativos)+' de '+fmt(a.casos_total)}});
    const byKey={};A.forEach(a=>byKey[a.lawyer_key]=a);
    const dos=(D.dossies||[]).map(d=>{const a=byKey[d.lawyer_key]||{};return {nome:a.nome||d.lawyer_key,oab:oabT(a),v:d.versao,arq:d.arquivo,nota:d.nota||'',em:dt((d.criado_em||'').slice(0,10)),tam:d.tamanho?(d.tamanho/1048576>=1?(d.tamanho/1048576).toLocaleString('pt-BR',{maximumFractionDigits:1})+' MB':Math.max(1,Math.round(d.tamanho/1024))+' KB'):'–',href:'/api/ofensores/dossies/'+d.id}});
    const upd=D.atualizado_em?new Date(D.atualizado_em):null;
    return {kp,mGrid,mBars,mLine,mDots,etapas,motBtns,cand,candVazio,candMsg,candRodape,ofi,ofiVazio:ofi.length===0,dos,dosVazio:dos.length===0,vazio:A.length===0,
      atualizado:upd?'Atualizado em '+upd.toLocaleDateString('pt-BR',{timeZone:'America/Sao_Paulo'}):'Sem carga ainda'};
  }
};
