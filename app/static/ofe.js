
window.NioOfe = class extends DCLogic {
  constructor(p){ super(p); this.state={sel:'',grp:'',q:'',pdf:'',upKey:'',upNome:'',upOab:'',upUf:'',upTipo:'nova',upNota:'',upFile:null,upMsg:'',upBusy:false,delId:'',dcF:'ie',dcAll:false,dcOpen:'',upQ:'',concN:60,cxN:5,serieM:'proc',candAll:false,cx:null,redeV:'nio',flt:{},rfOpen:false,zm:{k:1,x:450,y:280},mktF:'all',dcSort:'d',dcDir:'desc',asNio:(()=>{try{return localStorage.getItem('nio_visao')==='nio'}catch(e){return false}})()}; }
  renderVals(){
    const st=this.state;
    const D=(typeof window!=='undefined'&&window.__OFE__)||{advogados:[],serie:[],contagem:{},concentracao:null,rede:null};
    const A=D.advogados||[],cnt=D.contagem||{},C=D.concentracao||{},R=D.rede||{nodes:[],edges:[]},T=C.totais||{};
    const fmt=n=>n==null?'–':n.toLocaleString('pt-BR');
    const money=v=>v==null?'–':v>=1e6?'R$ '+(v/1e6).toLocaleString('pt-BR',{maximumFractionDigits:1})+' mi':'R$ '+Math.round(v/1000).toLocaleString('pt-BR')+' mil';
    const pctTxt=p=>p==null?'':(p>0?'+':'')+p+'%';
    const mon=['jan','fev','mar','abr','mai','jun','jul','ago','set','out','nov','dez'];
    const MOT={enter_volume:'volume na Enter',nio_volume:'volume na Nio',cases_per_author:'casos por autor',growth_30d:'cresceu em 30 dias',irregularities:'irregularidades'};
    const IRR={fractioning:'Fracionamento',outside_uf:'Fora da UF da OAB',peak:'Pico de distribuição'};
    const oabT=(o)=>o&&o.number?(o.number+(o.uf?' · '+o.uf:'')):'sem OAB';
    const byKey={};A.forEach(a=>byKey[a.lawyer_key]=a);
    // ---------- filtros das redes (multisseleção: "ou" dentro do grupo, "e" entre grupos) ----------
    const FL=Object.assign({perfil:[],volNio:[],irr:[],irrMin:0,conj:0,op:[],nOp:0,volMkt:[],per:'90'},st.flt||{});
    const _tg=(typeof window!=='undefined'&&window.__TEIA__)||null,teiaBy={};((_tg&&_tg.nos)||[]).forEach(n=>{if(n.tipo==='advogado')teiaBy[n.key]=n;});
    const degBy={};(R.edges||[]).forEach(e=>{degBy[e.a]=(degBy[e.a]||0)+1;degBy[e.b]=(degBy[e.b]||0)+1;});
    const _grp0=e=>e==='documentado'||e==='aguardando_nio'?'d':(e==='possivel'||e==='aguardando_analise')?'p':'n';
    const VNIO=[['0','Menos de 5',0,4],['1','5 a 14',5,14],['2','15 a 29',15,29],['3','30 ou mais',30,1e9]];
    const VMKT=[['0','Menos de 10',0,9],['1','10 a 29',10,29],['2','30 a 99',30,99],['3','100 ou mais',100,1e9]];
    const _inB=(B,sel,v)=>!sel.length||B.some(b=>sel.includes(b[0])&&v>=b[2]&&v<=b[3]);
    const _irrOf=a=>((a&&a.irregularidades)||[]).map(x=>x.label);
    const _mkTot=t=>t?Object.values(t.casos||{}).reduce((x,y)=>x+y,0):0;
    const per12=FL.per==='12'&&FL.volNio.length>0,mktActive=FL.op.length>0||FL.nOp>0||FL.volMkt.length>0||per12;
    const fltOk=(key,n)=>{
      const a=byKey[key],t=teiaBy[key];
      if(FL.perfil.length&&!FL.perfil.includes(_grp0((a&&a.estagio)||(n&&n.estagio))))return false;
      const v90=a&&a.kpis&&a.kpis.processes&&a.kpis.processes.last90d!=null?a.kpis.processes.last90d:(n&&n.cases90d)||0;
      const vN=FL.per==='12'?((t&&t.casos&&t.casos.nio)||0):v90;
      if(FL.per==='12'&&FL.volNio.length&&!t)return false;
      if(!_inB(VNIO,FL.volNio,vN))return false;
      const ir=_irrOf(a);
      if(FL.irrMin&&ir.length<FL.irrMin)return false;
      if(FL.irr.length&&!FL.irr.some(r=>ir.includes(r)))return false;
      if(FL.conj&&(degBy[key]||0)<FL.conj)return false;
      if(mktActive){
        if(!t)return false;
        if(FL.op.length&&!FL.op.some(o=>t.operadoras.includes(o)))return false;
        if(FL.nOp&&t.operadoras.length<FL.nOp)return false;
        if(!_inB(VMKT,FL.volMkt,_mkTot(t)))return false;
      }
      return true;
    };
    if(mktActive&&!_tg&&!window.__TEIA_LOAD__){window.__TEIA_LOAD__=1;fetch('/api/ofensores/teia',{credentials:'same-origin'}).then(r=>r.ok?r.json():null).then(j=>{window.__TEIA__=j||{vazio:true};this.setState({teiaN:Date.now()});}).catch(()=>{window.__TEIA__={vazio:true};window.__TEIA_LOAD__=0;});}
    const _setF=(patch)=>this.setState({flt:Object.assign({},FL,patch)});
    const _tgl=(k,v)=>_setF({[k]:FL[k].includes(v)?FL[k].filter(x=>x!==v):FL[k].concat([v])});
    const _chip=on=>"border-radius:999px;padding:4px 11px;font:700 11.5px 'Plus Jakarta Sans',Arial,sans-serif;cursor:pointer;border:1px solid "+(on?'#C3FF05':'rgba(214,227,216,.3)')+";background:"+(on?'#C3FF05':'transparent')+";color:"+(on?'#192B1C':'#D6E3D8');
    const _ruleCount={};A.forEach(a=>_irrOf(a).forEach(r=>{_ruleCount[r]=(_ruleCount[r]||0)+1;}));
    const _rules=Object.keys(_ruleCount).sort((x,y)=>_ruleCount[y]-_ruleCount[x]);
    const rfGroups=[
      {t:'Perfil',chips:[['d','Oficializado'],['p','Possível ofensor'],['n','Sem indícios']].map(c=>({label:c[1],style:_chip(FL.perfil.includes(c[0])),pick:()=>_tgl('perfil',c[0])}))},
      {t:'Volume na Nio',chips:[['90','90 dias'],['12','12 meses']].map(c=>{const on=FL.per===c[0];return{label:c[1],style:"border-radius:999px;padding:4px 11px;font:800 11.5px 'Plus Jakarta Sans',Arial,sans-serif;cursor:pointer;border:1px solid "+(on?'#C3FF05':'rgba(214,227,216,.3)')+";background:"+(on?'rgba(195,255,5,.22)':'transparent')+";color:"+(on?'#C3FF05':'#D6E3D8')+";box-shadow:"+(on?'inset 0 0 0 1px #C3FF05':'none'),pick:()=>_setF({per:c[0]})};}).concat(VNIO.map(b=>({label:b[1],style:_chip(FL.volNio.includes(b[0])),pick:()=>_tgl('volNio',b[0])})))},
      {t:'Irregularidades',chips:[
        {label:'Qualquer',style:_chip(FL.irrMin===1),pick:()=>_setF({irrMin:FL.irrMin===1?0:1})},
        {label:'2+ regras',style:_chip(FL.irrMin===2),pick:()=>_setF({irrMin:FL.irrMin===2?0:2})},
        {label:'3+ regras',style:_chip(FL.irrMin===3),pick:()=>_setF({irrMin:FL.irrMin===3?0:3})}
      ].concat(_rules.map(r=>({label:r+' · '+_ruleCount[r],style:_chip(FL.irr.includes(r)),pick:()=>_tgl('irr',r)})))},
      {t:'Rede',chips:[[1,'Com outros advogados'],[3,'3+ conexões']].map(c=>({label:c[1],style:_chip(FL.conj===c[0]),pick:()=>_setF({conj:FL.conj===c[0]?0:c[0]})}))},
      {t:'Operadoras',chips:[
        {label:'2+ operadoras',style:_chip(FL.nOp===2),pick:()=>_setF({nOp:FL.nOp===2?0:2})},
        {label:'3+ operadoras',style:_chip(FL.nOp===3),pick:()=>_setF({nOp:FL.nOp===3?0:3})},
        {label:'As 4',style:_chip(FL.nOp===4),pick:()=>_setF({nOp:FL.nOp===4?0:4})}
      ].concat([['claro','Claro'],['vivo','Vivo'],['tim','TIM']].map(c=>({label:c[1],style:_chip(FL.op.includes(c[0])),pick:()=>_tgl('op',c[0])})))},
      {t:'Volume mercado',chips:VMKT.map(b=>({label:b[1],style:_chip(FL.volMkt.includes(b[0])),pick:()=>_tgl('volMkt',b[0])}))}
    ];
    const rfN=(FL.perfil.length?1:0)+(FL.volNio.length?1:0)+(FL.irrMin||FL.irr.length?1:0)+(FL.conj?1:0)+(FL.op.length||FL.nOp?1:0)+(FL.volMkt.length?1:0);
    const rfOpen=!!st.rfOpen,rfOpenStyle=rfOpen?'':'display:none';
    const rfLabel='Filtros'+(rfN?' · '+rfN:''),rfToggle=()=>this.setState({rfOpen:!st.rfOpen});
    const rfClearOn=rfN>0,rfClear=()=>this.setState({flt:{}});
    const rfBtnStyle="border-radius:999px;padding:8px 16px;font:800 13px 'Plus Jakarta Sans',Arial,sans-serif;cursor:pointer;border:1px solid "+(rfN||rfOpen?'#C3FF05':'rgba(214,227,216,.4)')+";background:"+(rfN?'#C3FF05':'transparent')+";color:"+(rfN?'#192B1C':'#fff');
    const F=st.sel&&byKey[st.sel]?st.sel:'',FA=F?byKey[F]:null,fltOn=!!FA;
    // grupo na rede: d = oficializado / aguardando a Nio; p = possível ofensor; n = sem indícios
    const grpOf=e=>e==='documentado'||e==='aguardando_nio'?'d':(e==='possivel'||e==='aguardando_analise')?'p':'n';
    const PILL={documentado:'Oficializado',aguardando_nio:'Aguardando a Nio',aguardando_analise:'Possível ofensor',possivel:'Possível ofensor',sem_indicio:'Advogado sem indícios',retirado:'Advogado sem indícios'};
    const G={d:{n:'Oficializado',f:'url(#gD)',halo:1,sk:'#C3FF05'},p:{n:'Possível ofensor',f:'url(#gP)',halo:.25,sk:'#32E000'},n:{n:'Sem indícios',f:'url(#gN)',halo:0,sk:'#D6E3D8'}};
    const pillBg={d:'#C3FF05',p:'#1A7200',n:'#D6E3D8'},dotc={d:'#C3FF05',p:'#1A7200',n:'#D6E3D8'};
    // ---------- cabeçalho ----------
    const p90=T.processos_90d,p90a=T.processos_90d_ant,ch90=p90a?Math.round((p90-p90a)/p90a*100):null;
    const _fp=FA?((FA.kpis||{}).processes||{}):null,_fdoc=FA&&(FA.estagio==='documentado'||FA.estagio==='aguardando_nio');
    const kp=FA?[{label:'Advogado filtrado',value:'1',sub:'com caso na Nio'},{label:'Possível ofensor',value:FA.possivel?'1':'0',sub:FA.possivel?'passa na regra de indícios':'não passa na regra de indícios'},{label:'Oficializado',value:_fdoc?'1':'0',sub:_fdoc?'com dossiê da Enter':'sem dossiê'},{label:'Casos ativos do advogado',value:fmt(FA.casos_ativos||0),sub:'de '+fmt(FA.casos_total||0)+' casos'},{label:'Processos em 90 dias',value:fmt(_fp.last90d||0),sub:_fp.changePct==null?'sem base anterior':pctTxt(_fp.changePct)+' contra os 90 anteriores'}]:[{label:'Advogados na carteira',value:fmt(T.carteira),sub:'com caso na Nio'},{label:'Possíveis ofensores',value:fmt(T.possiveis),sub:'passam na regra de indícios'},{label:'Ofensores oficializados',value:fmt(cnt.documentado||0),sub:'com aceite da Nio'},{label:'Casos ativos com ofensores',value:fmt(D.ativos_com_ofensor||0),sub:'dos advogados oficializados'},{label:'Processos em 90 dias',value:fmt(p90),sub:ch90==null?'sem base anterior':pctTxt(ch90)+' contra os 90 anteriores'}];
    // ---------- 1. processos por mês de distribuição ----------
    const S=D.serie||[];
    const _advM=st.serieM==='adv'&&S.some(p=>p.advogados);
    const _rows=S.map(p=>{const g=_advM?(p.advogados||{}):null;return{l:mon[+p.mes.slice(5,7)-1]+'/'+p.mes.slice(2,4),d:g?g.documentado:p.documentado,p:g?g.possivel:p.possivel,o:g?g.demais:p.demais,t:g?g.total:p.total,a:p.advogados_documentados};});
    const _un=_advM?' advogados':' processos';
    const serieTit=_advM?'Advogados distintos por mês de distribuição':'Processos por mês de distribuição';
    const serieSub=_advM?'Cada barra conta os advogados distintos com ao menos um processo distribuído no mês, cada um na categoria mais forte. A classificação de hoje vale para os meses passados.':'Cada barra é o mês de distribuição do processo (data de distribuição no e-law, não a de cadastro) contra a Nio, nos últimos 12 meses, separados pelo tipo do advogado.';
    const serieBtns=[['proc','Processos'],['adv','Advogados']].map(b=>{const on=(_advM?'adv':'proc')===b[0];return{label:b[1],pick:()=>this.setState({serieM:b[0]}),style:'border-radius:999px;padding:6px 14px;font:800 12px Arial,sans-serif;cursor:pointer;border:1px solid '+(on?'#192B1C':'rgba(25,43,28,.2)')+';background:'+(on?'#192B1C':'#fff')+';color:'+(on?'#C3FF05':'#192B1C')};});
    const _mx=Math.max(8,..._rows.map(r=>r.t)),_ma=Math.max(1,..._rows.map(r=>r.a));
    const _top=Math.ceil(_mx*1.08/4)*4,_ta=Math.max(4,Math.ceil(_ma/4)*4);
    const _dot=c=>'width:9px;height:9px;border-radius:50%;background:'+c+';display:inline-block;flex:none';
    const _hasD=_ma>0&&_rows.some(r=>r.d>0);
    const _cat=[['d','Advogado oficializado','#32E000'],['p','Possível ofensor','#1A7200'],['o','Demais advogados','#D6E3D8']].filter(c=>c[0]!=='d'||_hasD);
    const mgrid=[0,.25,.5,.75,1].map(f=>({style:'position:absolute;left:0;right:0;bottom:'+(f*100)+'%;height:1px;background:#D6E3D8',lstyle:'position:absolute;left:-44px;width:38px;text-align:right;bottom:'+(f*100)+'%;transform:translateY(50%);font-size:11px;font-weight:600;color:rgba(25,43,28,.55)',left:String(Math.round(_top*f)),rstyle:(_hasD?'':'display:none;')+'position:absolute;right:-48px;width:40px;bottom:'+(f*100)+'%;transform:translateY(50%);font-size:11px;font-weight:700;color:#1A7200',right:String(Math.round(_ta*f))}));
    const cols=_rows.map(r=>({label:r.l,tot:String(r.t),
      stackStyle:'width:100%;max-width:56px;height:'+(r.t/_top*100)+'%;display:flex;flex-direction:column-reverse;border-radius:6px 6px 0 0;overflow:hidden;background:#D6E3D8',
      segs:_cat.map(([k,n,c])=>({lbl:(r[k]/_top*300>=16?String(r[k]):''),style:'flex:'+r[k]+' 0 0;background:'+c+';min-height:'+(r[k]?'2px':'0')+';display:flex;align-items:center;justify-content:center;overflow:hidden;font-size:10.5px;font-weight:800;color:'+(k==='p'?'#fff':'#192B1C')})),
      totStyle:'position:absolute;bottom:calc('+(r.t/_top*100)+'% + 4px);font-size:11px;font-weight:700;color:rgba(25,43,28,.75)',
      dotStyle:(_hasD?'':'display:none;')+'position:absolute;bottom:calc('+(r.a/_ta*100)+'% - 5px);left:50%;margin-left:-5px;width:10px;height:10px;border-radius:50%;background:#32E000;border:2px solid #fff;box-shadow:0 1px 4px rgba(25,43,28,.35)',
      tipStyle:'left:50%;margin-left:-118px;top:-6px',tipTitle:r.l,tipSub:r.t+_un,
      tipRows:_cat.map(([k,n,c])=>({dot:_dot(c),label:n,val:r[k]+' ('+(r.t?Math.round(r[k]/r.t*100):0)+'%)'})).concat(_hasD?[{dot:_dot('#32E000'),label:'Advogados oficializados',val:String(r.a)}]:[])}));
    const legend=_cat.map(([k,n,c])=>({dot:_dot(c),label:n})).concat(_hasD?[{dot:_dot('#32E000'),label:'Advogados oficializados (pontos, eixo à direita)'}]:[]);
    // ---------- 2. funil ----------
    const fn=FA?[['Advogado filtrado',1],['Passa na regra de volume',FA.possivel?1:0],['Oficializado',_fdoc?1:0]]:[['Advogados na carteira',T.carteira||0],['Passam na regra de volume',T.possiveis||0],['Oficializados',cnt.documentado||0]];
    const funil=fn.map((f,i)=>{const w=fn[0][1]?Math.max(f[1]/fn[0][1]*100,f[1]?2:0):0;return{label:f[0],n:fmt(f[1]),pct:i?(fn[i-1][1]?(f[1]/fn[i-1][1]*100).toLocaleString('pt-BR',{maximumFractionDigits:0}):'0')+'% da etapa anterior':'base atual',bar:'height:12px;border-radius:6px;width:'+w.toFixed(1)+'%;background:'+(i===0?'#A7AC98':i===1?'#1A7200':'#32E000')};});
    // ---------- 3. rede ----------
    const N=R.nodes||[];
    const hash=s=>{let h=7;for(const ch of String(s))h=(h*31+ch.charCodeAt(0))%100003;return h;};
    const CX=450,CY=280,rings={d:[70,125],p:[190,245],n:[262,292]};
    const byG={d:[],p:[],n:[]};N.forEach(n=>byG[grpOf(n.estagio)].push(n));
    const pos={};['d','p','n'].forEach((g,gi)=>{const arr=byG[g];arr.forEach((n,i)=>{const ang=(i/Math.max(arr.length,1))*Math.PI*2+gi*0.7+((hash(n.key)%100)/100-.5)*.35;const r=rings[g][0]+((hash(n.key+'r')%100)/100)*(rings[g][1]-rings[g][0]);pos[n.key]={x:CX+Math.cos(ang)*r*1.4,y:CY+Math.sin(ang)*r*.86};});});
    {const ks=Object.keys(pos);if(ks.length){const mx=ks.reduce((a,k)=>a+pos[k].x,0)/ks.length-CX,my=ks.reduce((a,k)=>a+pos[k].y,0)/ks.length-CY;ks.forEach(k=>{pos[k].x-=mx;pos[k].y-=my;});}}
    const nodeOf={};N.forEach(n=>nodeOf[n.key]=n);
    const grp=st.grp||'all';
    const vis=n=>(grp==='all'||grpOf(n.estagio)===grp)&&fltOk(n.key,n);
    const deg={};(R.edges||[]).forEach(e=>{deg[e.a]=(deg[e.a]||0)+e.shared;deg[e.b]=(deg[e.b]||0)+e.shared;});
    const first=(byG.d.slice().sort((a,b)=>b.cases90d-a.cases90d)[0])||(N.slice().sort((a,b)=>b.cases90d-a.cases90d)[0]);
    const selK=st.sel&&(nodeOf[st.sel]||byKey[st.sel])?st.sel:(first?first.key:'');
    const netEdges=(R.edges||[]).filter(e=>pos[e.a]&&pos[e.b]&&vis(nodeOf[e.a])&&vis(nodeOf[e.b])).map((e,i,arr)=>{const a=pos[e.a],b=pos[e.b],hl=selK&&(e.a===selK||e.b===selK);return{dl:(i/Math.max(arr.length,1)*4).toFixed(2),x1:a.x.toFixed(1),y1:a.y.toFixed(1),x2:b.x.toFixed(1),y2:b.y.toFixed(1),c:hl?'#C3FF05':'#32E000',w:(e.strong?2.4:1.1).toFixed(1),o:hl?'.95':selK?'.14':'.32'};});
    const _mesAtual=new Date().toLocaleDateString('pt-BR',{month:'long'});
    const netNodes=N.map(n=>{const P=pos[n.key],g=grpOf(n.estagio),gg=G[g],r=6+Math.sqrt(n.cases90d)*3,on=vis(n),sel=n.key===selK;
      const rec=!!(byKey[n.key]&&byKey[n.key].recente)&&g==='p';
      return{x:P.x.toFixed(1),y:P.y.toFixed(1),r:r.toFixed(1),hr:(r*2.6).toFixed(1),pr:(r+5).toFixed(1),ps:(rec&&on)?'':'display:none',ho:on?String(gg.halo):'0',f:gg.f,sk:sel?'#FFFFFF':gg.sk,sw:sel?'3':'1.2',op:on?'1':'.12',t:(n.name||'(sem nome)')+' · '+(PILL[n.estagio]||gg.n)+' · '+n.cases90d+' casos na Nio em 90 dias'+(rec?' · atingiu o gatilho em '+_mesAtual:''),pick:()=>{if(this._moved)return;this.setState({sel:n.key});}};});
    const cn=g=>N.filter(n=>grpOf(n.estagio)===g).length;
    const _tCart=T.carteira||N.length,_tD=(cnt.documentado||0)+(cnt.aguardando_nio||0),_tP=T.possiveis||cn('p'),_tN=Math.max(0,_tCart-_tP);
    const netNote='Contagens de toda a carteira, iguais aos cards. A teia desenha os '+fmt(N.length)+' advogados de maior volume, mais os oficializados. Anel pulsante: atingiu o gatilho neste mês.';
    const netBtns=[['all','Todos',_tCart],['d','Oficializados',_tD],['p','Possíveis ofensores',_tP],['n','Sem indícios',_tN]].map(b=>{const on=grp===b[0];return{label:b[1]+' · '+fmt(b[2]),pick:()=>this.setState({grp:b[0]}),style:'border-radius:999px;padding:8px 16px;font:700 13px \'Plus Jakarta Sans\',Arial,sans-serif;cursor:pointer;border:1px solid '+(on?'#C3FF05':'rgba(214,227,216,.3)')+';background:'+(on?'#C3FF05':'transparent')+';color:'+(on?'#192B1C':'#D6E3D8')};});
    // ---------- painel do advogado ----------
    const SN=nodeOf[selK]||{},SA=byKey[selK]||{};
    const sEst=SA.estagio||SN.estagio||'sem_indicio',sg=grpOf(sEst);
    const sOab=(SA.oabs&&SA.oabs[0])||{number:SN.oab,uf:SN.uf};
    const selPill='display:inline-block;margin-top:10px;border-radius:999px;padding:5px 12px;font-size:11.5px;font-weight:800;background:'+pillBg[sg]+';color:'+(sg==='p'?'#fff':'#192B1C');
    const K=SA.kpis||null;
    const dst=d=>'font-size:11px;font-weight:800;margin-top:2px;min-height:14px;color:'+(d>0?'#C3FF05':'#D6E3D8');
    const kbox=hl=>'background:rgba(255,255,255,.07);border:1px solid '+(hl?'#C3FF05':'rgba(214,227,216,.14)')+';border-radius:12px;padding:10px 10px 8px;min-width:0';
    const selKpis=K?[
      {l:'Processos',v:fmt((K.processes||{}).last90d),d:pctTxt((K.processes||{}).changePct),hl:(K.processes||{}).last90d>=15,c:(K.processes||{}).changePct},
      {l:'Ticket médio',v:money((K.avgClaim||{}).last90d),d:pctTxt((K.avgClaim||{}).changePct),c:(K.avgClaim||{}).changePct},
      {l:'Soma das causas',v:money((K.sumClaim||{}).last90d),d:pctTxt((K.sumClaim||{}).changePct),c:(K.sumClaim||{}).changePct},
      {l:'Casos por autor',v:K.casesPerAuthor==null?'–':K.casesPerAuthor.toLocaleString('pt-BR'),d:'',hl:K.casesPerAuthor>=2},
      {l:'Autores distintos',v:fmt(K.distinctAuthors),d:''},
      {l:'Autores com vários',v:fmt(K.authorsWithMultiple),d:''}].map(k=>({l:k.l,v:k.v,d:k.d,box:kbox(k.hl),dst:dst(k.c)})):[];
    const sIrr=(SA.irregularidades||[]);
    const selIrr=sIrr.map(x=>({l:x.label||IRR[x.kind]||x.kind,c:x.cases+(x.cases===1?' caso':' casos'),bar:'height:100%;border-radius:999px;background:linear-gradient(90deg,#32E000,#C3FF05);width:'+Math.min(100,Math.round(x.cases/Math.max(1,SA.casos_total||x.cases)*100))+'%'}));
    const selIrrNone=selIrr.length===0;
    const links=(R.edges||[]).filter(e=>e.a===selK||e.b===selK).sort((a,b)=>b.shared-a.shared);
    const selLinkN=links.length+(links.length===1?' advogado':' advogados');
    const selLinks=links.slice(0,5).map(e=>{const o=nodeOf[e.a===selK?e.b:e.a]||{};return{name:o.name||'(sem nome)',n:e.shared+' em comum',dot:'width:9px;height:9px;border-radius:50%;flex:none;background:'+dotc[grpOf(o.estagio)],pick:()=>this.setState({sel:o.key})}});
    const selC90=fmt(SN.cases90d!=null?SN.cases90d:K?(K.processes||{}).last90d:null),selTot=SA&&SA.casos_total!=null?fmt(SA.casos_total):'—';
    // ---------- 3+. concentração ----------
    const CR0=C.rows||[],CR=FA?[CR0.find(r=>r.lawyer_key===F)||{lawyer_key:F,nome:FA.nome,oabs:FA.oabs,ativos:FA.casos_ativos||0,encerrados:Math.max(0,(FA.casos_total||0)-(FA.casos_ativos||0)),pct:0,pct_acum:0,casos_acum:FA.casos_ativos||0,extintos:0,improcedentes:0,extintos_pct:null,improcedentes_pct:null}]:CR0,_mxc=Math.max(1,...CR.map(r=>r.ativos+r.encerrados));
    const conc=CR.slice(0,st.concN||60).map(r=>{const w=((r.ativos+r.encerrados)/_mxc*100).toFixed(1);
      const _ds=(D.dossies||[]).filter(d=>d.lawyer_key===r.lawyer_key),_dd=_ds.find(d=>/^Versão nova/.test(d.nota||''))||_ds[0];
      return{name:r.nome||'(sem nome)',pickRow:()=>{this.setState({sel:r.lawyer_key,grp:'all',dcAll:false,dcOpen:''});setTimeout(()=>{const e=document.getElementById('ofe-flt')||document.getElementById('ofe-top');if(e&&e.scrollIntoView)e.scrollIntoView({behavior:'smooth',block:'center'});},120);},hasDos:!!_dd,openDos:(ev)=>{if(ev&&ev.stopPropagation)ev.stopPropagation();this.setState({pdf:String(_dd.id)});setTimeout(()=>{const e=document.getElementById('dossies');if(e&&e.scrollIntoView)e.scrollIntoView({behavior:'smooth',block:'start'});},80);},dot:r.documentado?'width:10px;height:10px;border-radius:50%;background:#32E000;flex:none':'width:10px;height:10px;border-radius:50%;border:2px solid #A7AC98;box-sizing:border-box;flex:none',
        stack:'display:flex;height:100%;border-radius:6px;overflow:hidden;width:'+w+'%;min-width:6px',sa:'background:#32E000;flex:'+r.ativos+' 1 0',sc:'background:#1A7200;flex:'+r.encerrados+' 1 0',a:String(r.ativos),c:String(r.encerrados),
        ext:fmt(r.extintos),extp:r.extintos_pct==null?'–':r.extintos_pct.toLocaleString('pt-BR',{maximumFractionDigits:0})+'%',imp:fmt(r.improcedentes),impp:r.improcedentes_pct==null?'–':r.improcedentes_pct.toLocaleString('pt-BR',{maximumFractionDigits:0})+'%',
        tip:r.ativos+' ativos · '+r.encerrados+' encerrados · '+r.pct.toLocaleString('pt-BR')+'% dos casos ativos da Nio',tipAcc:'Acumulado: '+r.casos_acum+' casos · '+r.pct_acum.toLocaleString('pt-BR')+'%'}});
    const concMoreOn=CR.length>(st.concN||60),concMoreLabel='Mostrar mais ('+fmt(CR.length-(st.concN||60))+' restantes)';
    const concMore=()=>this.setState({concN:(st.concN||60)+120});
    const concScroll=e=>{const t=e.target;if(t&&t.scrollTop+t.clientHeight>=t.scrollHeight-160&&CR.length>(st.concN||60))this.setState({concN:(st.concN||60)+120});};
    const concCount=fmt(CR.length);
    const concAtivos=FA?fmt(CR[0].ativos):fmt(C.ativos_ofensores),concPct=FA?((C.ativos_nio?CR[0].ativos/C.ativos_nio*100:0).toLocaleString('pt-BR',{maximumFractionDigits:1})+'%'):(C.pct==null?'–':C.pct.toLocaleString('pt-BR')+'%');
    // ---------- 4. candidatos a dossiê ----------
    const dlt=p=>'font-size:11.5px;font-weight:800;margin-top:2px;color:'+(p>0?'#1A7200':'rgba(25,43,28,.5)');
    const _cs=st.cs||{k:'c90',d:-1};
    const _cv={nome:a=>(a.nome||'').toLowerCase(),c90:a=>((a.kpis||{}).processes||{}).last90d,tot:a=>a.casos_total,tk:a=>((a.kpis||{}).avgClaim||{}).last90d,sm:a=>((a.kpis||{}).sumClaim||{}).last90d,pa:a=>(a.kpis||{}).casesPerAuthor,au:a=>(a.kpis||{}).distinctAuthors,mu:a=>(a.kpis||{}).authorsWithMultiple};
    const candAll=A.filter(a=>a.estagio==='possivel'||a.estagio==='aguardando_analise').sort((a,b)=>{const x=_cv[_cs.k](a),y=_cv[_cs.k](b);if(x==null&&y==null)return 0;if(x==null)return 1;if(y==null)return -1;return (x<y?-1:x>y?1:0)*_cs.d;});
    const _csBtn=(k,l,al)=>{const on=_cs.k===k;return{label:l+(on?(_cs.d<0?' ↓':' ↑'):''),style:"background:transparent;border:0;padding:0;cursor:pointer;font:inherit;color:inherit;text-transform:inherit;letter-spacing:inherit;text-decoration:"+(on?'underline':'none')+";font-weight:"+(on?'800':'inherit'),title:'Ordenar por '+l,pick:()=>this.setState({cs:{k:k,d:on?-_cs.d:(k==='nome'?1:-1)}})};};
    const candHead=[{al:'',btns:[_csBtn('nome','Advogado')]},{al:'text-align:right',btns:[_csBtn('c90','Processos 90d'),_csBtn('tot','/ total')]},{al:'text-align:right',btns:[_csBtn('tk','Ticket médio')]},{al:'text-align:right',btns:[_csBtn('sm','Soma das causas')]},{al:'text-align:right',btns:[_csBtn('pa','Casos por autor')]},{al:'text-align:right',btns:[_csBtn('au','Autores')]},{al:'text-align:right',btns:[_csBtn('mu','Com 2 ou mais')]},{al:'',btns:[{label:'Situação',style:'background:transparent;border:0;padding:0;font:inherit;color:inherit;text-transform:inherit;letter-spacing:inherit;cursor:default',title:'',pick:()=>{}}]}];
    const candAllN=candAll.length;
    const cand=(st.candAll?candAll:candAll.slice(0,8)).map(a=>{const k=a.kpis||{},p=k.processes||{},t=k.avgClaim||{},s=k.sumClaim||{};const on=a.lawyer_key===selK&&!!st.sel;
      return{pick:()=>{this.setState({sel:a.lawyer_key,grp:'all',dcAll:false,dcOpen:'',cxN:5});},rowSt:'grid-template-columns:2.2fr .9fr .9fr .9fr .8fr .8fr .8fr 1.3fr;cursor:pointer;'+(on?'background:#EEF9E2;box-shadow:inset 3px 0 0 #32E000;':''),name:a.nome||'(sem nome)',oab:'OAB '+oabT((a.oabs||[])[0]),fo:(D.pode_subir&&!st.asNio&&a.fora_elaw>0)?'−'+fmt(a.fora_elaw)+' só na JAPI, fora da contagem':'',p:fmt(p.last90d),pt:fmt(a.casos_total),dp:dlt(p.changePct),dpt:p.changePct==null?'sem base anterior':pctTxt(p.changePct)+' vs 90d ant.',tk:money(t.last90d),dt:dlt(t.changePct),dtt:pctTxt(t.changePct),sm:money(s.last90d),ds:dlt(s.changePct),dst:pctTxt(s.changePct),pa:k.casesPerAuthor==null?'–':k.casesPerAuthor.toLocaleString('pt-BR'),au:fmt(k.distinctAuthors),mu:fmt(k.authorsWithMultiple),
        sit:'display:inline-block;border-radius:999px;padding:4px 11px;font-size:11.5px;font-weight:800;background:#1A7200;color:#fff',sitt:'Possível ofensor',why:(a.motivos||[]).slice(0,2).map(m=>MOT[m]||m).join(' · ')||'irregularidades'};});
    const candMoreOn=candAllN>8,candMoreLabel=st.candAll?'Mostrar menos':'Mostrar todos ('+candAllN+')',candMore=()=>this.setState({candAll:!st.candAll});
    // ---------- casos do advogado selecionado (irregularidades do Superhuman primeiro) ----------
    if(st.sel&&selK&&this._cxK!==selK){this._cxK=selK;const kk=selK;setTimeout(()=>{this.setState({cx:null});},0);fetch('/api/ofensores/casos?key='+encodeURIComponent(kk)+(D.escopo==='todos'?'&escopo=todos':'')).then(r=>r.ok?r.json():[]).then(rows=>{if(this._cxK===kk)this.setState({cx:{key:kk,rows:rows}});}).catch(()=>{if(this._cxK===kk)this.setState({cx:{key:kk,rows:[]}});});}
    const cxAll=(st.cx&&st.cx.key===selK)?st.cx.rows:null;
    const cxOn=!!st.sel&&!!selK&&!!(SA.lawyer_key||SN.key)&&cxAll!==null&&cxAll.length>0;
    const cxLoading=!!st.sel&&!!selK&&cxAll===null;
    const cxComIrr=cxAll?cxAll.filter(x=>x.irr&&x.irr.length).length:0;
    const cxN=st.cxN||5;
    const _fd=d=>d?d.slice(8,10)+'/'+d.slice(5,7)+'/'+d.slice(0,4):'–';
    const cxRows=(cxAll||[]).slice(0,cxN).map(x=>({cnj:x.cnj,d:_fd(x.d),uf:x.uf||'–',irr:(x.irr||[]).length?x.irr.join(' · '):'Sem irregularidade apontada',irrSt:'font-size:11.5px;margin-top:2px;'+((x.irr||[]).length?'font-weight:700;color:#FFB4A0':'color:#D6E3D8;opacity:.7'),dv:x.dv?(x.dv==='sem_no_elaw'?'e-law sem advogado':x.dv==='oab_diferente'?'e-law: OAB diferente ('+(x.ea||'')+')':'e-law: '+(x.ea||'outro advogado')):'',lk:'https://www.app.getenter.ai/cases/'+encodeURIComponent(x.cnj)+'?customer=nio&tab=irregularity-audit'}));
    const cxDiv=cxAll?cxAll.filter(x=>x.dv).length:0;
    const cxTitle=(SN.name||SA.nome||'')+' · '+(cxAll?cxAll.length:0)+' processos'+(cxComIrr?' · '+cxComIrr+' com irregularidade':'')+(cxDiv?' · '+cxDiv+' com cadastro divergente no e-law':'');
    const cxMoreOn=!!cxAll&&cxAll.length>cxN,cxMoreLabel='Mostrar mais 10 · '+Math.min(cxN,cxAll?cxAll.length:0)+' de '+(cxAll?cxAll.length:0);
    const cxMore=()=>this.setState({cxN:cxN+10}),cxAllBtn=()=>this.setState({cxN:cxAll.length});
    const cxCsv=()=>{window.location.href='/api/ofensores/casos.csv?key='+encodeURIComponent(selK)+(D.escopo==='todos'?'&escopo=todos':'');};
    // ---------- busca ----------
    const nz=t=>String(t||'').toLowerCase().normalize('NFD').replace(/[̀-ͯ]/g,'');
    const q=st.q.trim(),qd=q.replace(/\D/g,''),byOab=qd.length>0&&!/[a-zà-ú]{3,}/i.test(q),toks=nz(q).split(/\s+/).filter(Boolean);
    const pool={};N.forEach(n=>pool[n.key]={key:n.key,name:n.name,oab:n.oab,uf:n.uf,est:n.estagio,c:n.cases90d});
    A.forEach(a=>{if(!pool[a.lawyer_key]){const o=(a.oabs||[])[0]||{};pool[a.lawyer_key]={key:a.lawyer_key,name:a.nome,oab:o.number,uf:o.uf,est:a.estagio,c:((a.kpis||{}).processes||{}).last90d||0};}});
    const qm=!q?[]:Object.values(pool).filter(l=>byOab?String(l.oab||'').replace(/\D/g,'').includes(qd):toks.every(t=>nz(l.name).includes(t))).sort((a,b)=>b.c-a.c).slice(0,6);
    const qRes=qm.map(l=>({name:l.name||'(sem nome)',oab:oabT({number:l.oab,uf:l.uf}),stage:PILL[l.est]||'Advogado sem indícios',dot:'width:9px;height:9px;border-radius:50%;flex:none;background:'+dotc[grpOf(l.est)],pick:()=>this.setState({sel:l.key,q:'',grp:'all'})}));
    const qHas=!!q,qNone=!!q&&qRes.length===0;
    const setQ=e=>this.setState({q:e.target.value}),clearQ=()=>this.setState({q:''});
    // ---------- repositório de dossiês (carga manual) ----------
    const kb=n=>n==null?'':n>=1048576?(n/1048576).toLocaleString('pt-BR',{maximumFractionDigits:1})+' MB':Math.max(1,Math.round(n/1024))+' KB';
    const dt=v=>v?v.slice(8,10)+'/'+v.slice(5,7)+'/'+v.slice(0,4):'–';
    
    // ---------- casos por resultado da sentença ----------
    const DF=D.desfechos||[];
    const OUTL={improcedente:'Improcedente',extincao_sem_resolucao:'Extinto sem mérito',procedente:'Procedente',parcialmente_procedente:'Parcialmente procedente',homologacao_de_acordo:'Acordo homologado'};
    const OUTC={improcedente:'background:#D6E3D8;color:#1A7200',extincao_sem_resolucao:'background:#D6E3D8;color:#1A7200',procedente:'background:#FDE3EA;color:#B3003A',parcialmente_procedente:'background:#FDE3EA;color:#B3003A',homologacao_de_acordo:'background:#EDEBDD;color:#192B1C'};
    const dcSelK=st.sel&&byKey[st.sel]?st.sel:'';
    const dcScope=new Set(dcSelK?[dcSelK]:A.filter(a=>grp==='all'||grpOf(a.estagio)===grp).map(a=>a.lawyer_key));
    const dcIn=DF.filter(r=>r.keys.some(k=>dcScope.has(k)));
    const dcDef={ie:r=>r.r==='improcedente'||r.r==='extincao_sem_resolucao',imp:r=>r.r==='improcedente',ext:r=>r.r==='extincao_sem_resolucao',pro:r=>r.r==='procedente'||r.r==='parcialmente_procedente',all:()=>true};
    const dcN=k=>dcIn.filter(dcDef[k]).length;
    const dcChips=[['ie','Improcedentes e extintos'],['imp','Improcedentes'],['ext','Extintos'],['pro','Procedentes'],['all','Todos os resultados']].map(c=>{const on=(st.dcF||'ie')===c[0];return{label:c[1]+' · '+dcN(c[0]),pick:()=>this.setState({dcF:c[0],dcAll:false,dcOpen:''}),style:'border-radius:999px;padding:7px 14px;font:700 12.5px Arial,sans-serif;cursor:pointer;border:1px solid '+(on?'#192B1C':'rgba(25,43,28,.2)')+';background:'+(on?'#192B1C':'#fff')+';color:'+(on?'#C3FF05':'#192B1C')};});
    const _dsk=st.dcSort||'d',_dsd=(st.dcDir||'desc')==='asc'?1:-1;
    const dcAllRows=dcIn.filter(dcDef[st.dcF||'ie']).map((r,i)=>[r,i]).sort((a,b)=>{const x=_dsk==='v'?a[0].v:a[0].d,y=_dsk==='v'?b[0].v:b[0].d;if(x==null&&y==null)return a[1]-b[1];if(x==null)return 1;if(y==null)return -1;return x<y?-_dsd:x>y?_dsd:a[1]-b[1];}).map(a=>a[0]);
    const dcSortBy=k=>()=>this.setState(k===(st.dcSort||'d')?{dcDir:(st.dcDir||'desc')==='desc'?'asc':'desc'}:{dcSort:k,dcDir:'desc'});
    const dcSortD=dcSortBy('d'),dcSortV=dcSortBy('v');
    const _arrow=k=>_dsk===k?((st.dcDir||'desc')==='desc'?' ▼':' ▲'):' ↕';
    const dcSortDLabel='Sentença'+_arrow('d'),dcSortVLabel='Valor da causa'+_arrow('v');
    const dcSortStyle=k=>'border:0;background:transparent;cursor:pointer;font:inherit;letter-spacing:inherit;text-transform:inherit;color:'+(_dsk===k?'#192B1C':'inherit')+';padding:0;font-weight:'+(_dsk===k?'800':'inherit');
    const dcSortDStyle=dcSortStyle('d'),dcSortVStyle=dcSortStyle('v')+';text-align:right';
    const dcRows=(st.dcAll?dcAllRows:dcAllRows.slice(0,8)).map(r=>{const open=st.dcOpen===r.cnj;const ns=r.keys.filter(k=>dcScope.has(k)).map(k=>(byKey[k]||{}).nome||k);
      return{cnj:r.cnj,adv:(ns[0]||'')+(ns.length>1?' +'+(ns.length-1):''),res:OUTL[r.r]||r.r,resStyle:'display:inline-block;border-radius:999px;padding:3px 10px;font:800 11.5px Arial,sans-serif;'+(OUTC[r.r]||''),
        data:r.d?r.d.slice(8,10)+'/'+r.d.slice(5,7)+'/'+r.d.slice(0,4):'–',valor:r.v==null?'–':'R$ '+r.v.toLocaleString('pt-BR',{minimumFractionDigits:2,maximumFractionDigits:2}),
        toggle:()=>this.setState({dcOpen:open?'':r.cnj}),caret:open?'▾':'▸',open,trecho:r.t?'“'+r.t+'”':(r.r==='improcedente'||r.r==='extincao_sem_resolucao'?'Sem trecho da sentença na base.':'O trecho da sentença só está disponível para improcedência e extinção.')};});
    const dcTot=(a,b)=>dcIn.filter(r=>r.r===a).length;
    const dcTitle=dcN('imp')+' improcedentes · '+dcN('ext')+' extintos'+(dcN('pro')?' · '+dcN('pro')+' procedentes':'');
    const dcScopeTxt=dcSelK?('Casos de '+((byKey[dcSelK]||{}).nome||dcSelK)+', o advogado selecionado na rede.'):('Casos dos advogados do filtro da rede: '+(grp==='d'?'oficializados':grp==='p'?'possíveis ofensores':grp==='n'?'sem indícios':'todos')+'.');
    const dcClear=()=>this.setState({sel:'',dcAll:false,dcOpen:''});
    const dcMore=()=>this.setState({dcAll:!st.dcAll});
    const dcMoreOn=dcAllRows.length>8,dcMoreLabel=st.dcAll?'Mostrar menos':'Mostrar todos ('+dcAllRows.length+')';
    const dcVazio=dcAllRows.length===0,dcSelOn=!!dcSelK;
    // ---------- envio de dossiê (só Enter) ----------
    const PODE=!!D.pode_subir&&!st.asNio,NOVO='__novo';
    const verBtn=on=>'border:0;cursor:pointer;border-radius:999px;padding:7px 14px;font:800 12.5px Arial,sans-serif;'+(on?'background:#32E000;color:#192B1C':'background:transparent;color:#D6E3D8');
    const _apiQ=D.escopo==='todos'?'?escopo=todos':'';
    const setEsc=async todos=>{try{const d=await fetch('/api/ofensores'+(todos?'?escopo=todos':''),{credentials:'same-origin'});if(d.ok){window.__OFE__=await d.json();this._cxK='';this.setState({cx:null,sel:'',grp:'all',tick:(st.tick||0)+1});}}catch(e){}};
    const setVisao=nio=>()=>{try{localStorage.setItem('nio_visao',nio?'nio':'enter')}catch(e){};if(nio&&D.escopo==='todos')setEsc(false);this.setState({asNio:nio,upMsg:''})};
    const _fo=C.fora_elaw||{casos:0,advogados:0},escTodos=D.escopo==='todos',escOn=!!D.pode_subir&&!st.asNio&&(_fo.casos>0||escTodos);
    const escToggle=()=>setEsc(!escTodos),escFora=fmt(_fo.casos),escAdv=fmt(_fo.advogados);
    const escLbl=escTodos?'Contando também os '+escFora+' casos que só existem na JAPI':'Só casos que estão no e-law';
    const escBtn=escTodos?'Voltar a contar só o e-law':'Contar também os '+escFora+' casos só da JAPI';
    const visToggle=!!D.pode_subir,visEnter=setVisao(false),visNio=setVisao(true),visEnterStyle=verBtn(!st.asNio),visNioStyle=verBtn(st.asNio);
    const _ups=A.filter(a=>a.estagio!=='retirado').sort((x,y)=>(x.nome||'').localeCompare(y.nome||'','pt-BR'));
    const _norm=t=>String(t||'').toLowerCase().normalize('NFD').replace(/[\u0300-\u036f]/g,'');
    const upQ=st.upQ||'',_nq=_norm(upQ).trim(),_dq=_nq.replace(/\D/g,'');
    const _hit=a=>!_nq||_norm(a.nome||a.lawyer_key).includes(_nq)||(_dq&&(a.oabs||[]).some(o=>String(o.number||'').includes(_dq)));
    const upRes=!_nq?[]:[..._ups.filter(_hit).slice(0,8).map(a=>({label:a.nome||a.lawyer_key,sub:'OAB '+oabT((a.oabs||[])[0])+(a.estagio==='documentado'?' · oficializado':' · ainda não oficializado'),pick:()=>this.setState({upKey:a.lawyer_key,upQ:'',upMsg:''})})),{label:'Cadastrar «'+upQ.trim()+'» como novo advogado',sub:'informe a OAB em seguida',pick:()=>this.setState({upKey:NOVO,upNome:upQ.trim(),upQ:'',upMsg:''})}];
    const upResOn=upRes.length>0,upSearchOn=!st.upKey,upPicked=!!st.upKey;
    const _pa=(_ups.find(a=>a.lawyer_key===st.upKey)||{});
    const upPickedLabel=st.upKey===NOVO?'Novo advogado':((_pa.nome||st.upKey)+' · OAB '+oabT((_pa.oabs||[])[0]));
    const upClear=()=>this.setState({upKey:'',upQ:'',upNome:'',upOab:'',upUf:'',upMsg:''});
    const upSetQ=e=>this.setState({upQ:e.target.value,upMsg:''});
    const upNovo=st.upKey===NOVO;
    const _inp="border:1px solid #D6E3D8;border-radius:10px;padding:9px 12px;font:600 13px 'Plus Jakarta Sans',Arial,sans-serif;color:#192B1C;background:#fff;outline:0;min-width:0";
    const upInpStyle=_inp,upSelStyle=_inp+';width:100%';
    const setUp=k=>e=>this.setState({[k]:e.target.value,upMsg:''});
    const upSetKey=setUp('upKey'),upSetTipo=setUp('upTipo'),upSetNota=setUp('upNota'),upSetNome=setUp('upNome'),upSetOab=setUp('upOab'),upSetUf=setUp('upUf');
    const upSetFile=e=>{const f=(e.target.files||[])[0]||null;this.setState({upFile:f,upMsg:''});};
    const upFileName=st.upFile?st.upFile.name+' · '+kb(st.upFile.size):'Nenhum arquivo escolhido';
    const upDisabled=st.upBusy;
    const upLabel=st.upBusy?'Enviando…':'Enviar dossiê';
    const upMsg=st.upMsg,upMsgOn=!!st.upMsg;
    const upSend=async()=>{
      if(st.upBusy)return;
      let oab,uf,nome='';
      if(st.upKey===NOVO){oab=st.upOab.trim();uf=st.upUf.trim();nome=st.upNome.trim();if(!nome||!oab)return this.setState({upMsg:'Informe nome e OAB do advogado.'});}
      else if(st.upKey){const a=byKey[st.upKey]||{},o=(a.oabs||[])[0]||{};oab=o.number||'';uf=o.uf||'';if(!oab)return this.setState({upMsg:'Esse advogado não tem OAB cadastrada; use "Outro advogado (novo)".'});}
      else return this.setState({upMsg:'Escolha o advogado.'});
      if(!st.upFile)return this.setState({upMsg:'Escolha o arquivo PDF.'});
      this.setState({upBusy:true,upMsg:''});
      try{
        const q=new URLSearchParams({oab,uf,arquivo:st.upFile.name,tipo:st.upTipo,nota:st.upNota,nome});
        const r=await fetch('/api/ofensores/dossies?'+q.toString(),{method:'PUT',body:st.upFile,credentials:'same-origin',headers:{'Content-Type':'application/pdf'}});
        if(!r.ok){let t='';try{t=(await r.json()).detail||'';}catch(e){}throw new Error(t||('erro '+r.status));}
        const novo=await r.json();
        const d=await fetch('/api/ofensores'+_apiQ,{credentials:'same-origin'});
        if(d.ok)window.__OFE__=await d.json();
        this.setState({upBusy:false,upFile:null,upNota:'',upNome:'',upOab:'',upUf:'',upKey:'',pdf:String(novo.id),upMsg:'Dossiê enviado. O advogado já consta como oficializado.'});
      }catch(e){this.setState({upBusy:false,upMsg:'Não foi possível enviar: '+e.message});}
    };
    const delAsk=id=>()=>this.setState({delId:String(id)});
    const delCancel=()=>this.setState({delId:''});
    const delDo=id=>async()=>{
      try{const r=await fetch('/api/ofensores/dossies/'+id,{method:'DELETE',credentials:'same-origin'});if(!r.ok)throw new Error('erro '+r.status);
        const d=await fetch('/api/ofensores'+_apiQ,{credentials:'same-origin'});if(d.ok)window.__OFE__=await d.json();
        this.setState({delId:'',pdf:st.pdf===String(id)?'':st.pdf,upMsg:'Dossiê removido.'});}
      catch(e){this.setState({delId:'',upMsg:'Não foi possível remover: '+e.message});}
    };
    const _pdf=st.pdf;
    const dos=(D.dossies||[]).map(d=>{const a=byKey[d.lawyer_key]||{};const on=String(d.id)===_pdf;return{nome:a.nome||d.lawyer_key,oab:'OAB '+oabT((a.oabs||[])[0]),v:'v'+d.versao,arq:d.arquivo,tam:kb(d.tamanho),nota:d.nota||'',href:'/api/ofensores/dossies/'+d.id,ver:()=>this.setState({pdf:on?'':String(d.id)}),pode:PODE,askDel:delAsk(d.id),confDel:String(d.id)===st.delId,noConfDel:PODE&&String(d.id)!==st.delId,doDel:delDo(d.id),cancelDel:delCancel,verLabel:on?'Fechar':'Visualizar',verStyle:'border-radius:999px;padding:6px 14px;font:700 12.5px \'Plus Jakarta Sans\',Arial,sans-serif;cursor:pointer;border:1px solid '+(on?'#192B1C':'#1A7200')+';background:'+(on?'#192B1C':'#fff')+';color:'+(on?'#C3FF05':'#1A7200')};});
    const _sd=(D.dossies||[]).find(d=>String(d.id)===_pdf),_sa=_sd?(byKey[_sd.lawyer_key]||{}):{};
    const pdfOn=!!_sd,pdfSrc=_sd?'/api/ofensores/dossies/'+_sd.id+'?inline=1':'',pdfTitle=_sd?((_sa.nome||_sd.lawyer_key)+' · versão '+_sd.versao):'',pdfDown=_sd?'/api/ofensores/dossies/'+_sd.id:'#',fechaPdf=()=>this.setState({pdf:''});
    // ---------- 3b. Teia 2: mercado telecom ----------
    const TG=(typeof window!=='undefined'&&window.__TEIA__)||null,mktOn=st.redeV==='mercado';
    const OPC={nio:'#32E000',claro:'#D6E3D8',vivo:'#D6E3D8',tim:'#D6E3D8'},OPN={nio:'Nio',claro:'Claro',vivo:'Vivo',tim:'TIM'};
    const PERF={documentado:['url(#mD)',1,'#C3FF05'],oficializado:['url(#mD)',1,'#C3FF05'],possivel:['url(#mP)',.25,'#32E000'],outro:['url(#mN)',0,'#D6E3D8']};
    const _nodesT=(TG&&TG.nos)||[],_advT=_nodesT.filter(n=>n.tipo==='advogado'),_opsT=_nodesT.filter(n=>n.tipo==='operadora');
    const mktF=st.mktF||'all';
    const _mOn=n=>fltOk(n.key,n)&&(mktF==='all'||(mktF==='multi'?n.operadoras.length>1:mktF==='nio'?n.operadoras.length===1:n.operadoras.includes(mktF)));
    const _posT={},_byIdT={};_nodesT.forEach(n=>{_posT[n.id]={x:n.px*900,y:n.py*560};_byIdT[n.id]=n;});
    const _selT=st.sel||'';
    const _eT=mktOn&&TG?(TG.arestas||[]).filter(e=>_posT[e.s]&&_posT[e.t]&&_byIdT[e.s]&&_mOn(_byIdT[e.s])):[];
    const mktEdges=_eT.map((e,i,arr)=>{const a=_byIdT[e.s],op=e.t.slice(3),hl=_selT&&a.key===_selT,nio=op==='nio';return{dl:(i/Math.max(arr.length,1)*4).toFixed(2),x1:_posT[e.s].x.toFixed(1),y1:_posT[e.s].y.toFixed(1),x2:_posT[e.t].x.toFixed(1),y2:_posT[e.t].y.toFixed(1),c:nio?'#32E000':'#D6E3D8',w:(hl?2.6:Math.min(2.2,.5+Math.sqrt(e.w)*.12)).toFixed(1),o:hl?'.95':_selT?'.08':(nio?'.4':'.22')};});
    const mktNodes=mktOn&&TG?_advT.map(n=>{const sel=n.key===_selT,on=_mOn(n),tot=Object.values(n.casos).reduce((a,b)=>a+b,0),g=PERF[n.perfil]||PERF.outro,r=n.size*(sel?1.35:1);
      return{x:(n.px*900).toFixed(1),y:(n.py*560).toFixed(1),r:r.toFixed(1),hr:(r*2.6).toFixed(1),ho:on?String(g[1]):'0',f:g[0],sk:sel?'#FFFFFF':g[2],sw:sel?'3':'1.2',op:on?'1':'.12',
        t:(n.nome||'(sem nome)')+' · '+n.operadoras.map(o=>OPN[o]+' '+n.casos[o]).join(' · ')+' · '+tot+' casos',pick:()=>{if(this._moved)return;this.setState({sel:n.key});}};}):[];
    const mktOps=mktOn&&TG?_opsT.map(o=>{const nio=o.op==='nio';return{x:(o.px*900).toFixed(1),y:(o.py*560).toFixed(1),r:o.size.toFixed(1),hr:(o.size*2.4).toFixed(1),halo:nio?'url(#mHalo)':'url(#mHaloO)',f:nio?'url(#mD)':'url(#mO)',sk:nio?'#C3FF05':'#D6E3D8',label:o.nome,fs:nio?'15':'13',tc:'#192B1C',t:o.nome+' · '+fmt(o.casos)+' casos de '+fmt(o.advogados)+' advogados do recorte'};}):[];
    const _cntT=f=>_advT.filter(n=>f==='all'?true:f==='multi'?n.operadoras.length>1:f==='nio'?n.operadoras.length===1:n.operadoras.includes(f)).length;
    const mktBtns=[['all','Todos'],['multi','Atuam em mais de uma operadora'],['nio','Só na Nio'],['claro','Claro'],['vivo','Vivo'],['tim','TIM']].map(b=>{const on=mktF===b[0];return{label:b[1]+' · '+fmt(_cntT(b[0])),pick:()=>this.setState({mktF:b[0]}),style:'border-radius:999px;padding:8px 16px;font:700 13px \'Plus Jakarta Sans\',Arial,sans-serif;cursor:pointer;border:1px solid '+(on?'#C3FF05':'rgba(214,227,216,.3)')+';background:'+(on?'#C3FF05':'transparent')+';color:'+(on?'#192B1C':'#D6E3D8')};});
    const _pr=(TG&&TG.progresso)||{};
    const mktNote=TG&&TG.janela?('Janela: '+TG.janela.inicio.split('-').reverse().join('/')+' até hoje, 1º grau, polo autor. Casos da Nio vêm das bases da Enter e do e-law; os das outras operadoras, do monitoramento de tribunais. Ligação com outra operadora só a partir de '+((TG.limiar||{}).min_casos_mercado||10)+' casos.'+(_pr.periodos&&!_pr.completo?' Carga em andamento: '+_pr.completos+' de '+_pr.periodos+' períodos já buscados, os números do mercado ainda crescem.':'')):'';
    const rfShown=mktOn?_advT.filter(_mOn).length:(R.nodes||[]).filter(vis).length,rfTotal=mktOn?_advT.length:(R.nodes||[]).length,rfCount=rfN||grp!=='all'||mktF!=='all'?(rfShown+' de '+rfTotal+' advogados'):(rfTotal+' advogados'),rfWait=mktActive&&!_tg&&mktOn===false?'Carregando o mercado…':'';
    const mktEmpty=mktOn&&!_advT.length,mktEmptyTxt=TG===null?'Carregando a teia do mercado…':(TG&&TG.vazio?'A teia do mercado ainda não foi gerada. Ela é montada pela carga semanal.':'Sem advogados na teia do mercado.');
    const mktSelA=_advT.find(n=>n.key===_selT),mktSelOn=mktOn&&!!mktSelA;
    const mktSelRows=mktSelA?mktSelA.operadoras.map(o=>({l:OPN[o],c:mktSelA.casos[o]+(mktSelA.casos[o]===1?' caso':' casos'),dot:'width:9px;height:9px;border-radius:50%;background:'+OPC[o]+';display:inline-block',bar:'height:100%;border-radius:999px;background:'+OPC[o]+';width:'+Math.round(mktSelA.casos[mktSelA.operadoras[0]]?mktSelA.casos[o]/mktSelA.casos[mktSelA.operadoras[0]]*100:0)+'%'})):[];
    const mktSelNote=mktSelA?(mktSelA.operadoras.length>1?'Atua em '+mktSelA.operadoras.length+' operadoras: '+mktSelA.operadoras.map(o=>OPN[o]).join(', ')+'.':'Só aparece contra a Nio nesta janela (ou abaixo do limite nas demais).'):'';
    const redeBtns=[['nio','Rede entre advogados'],['mercado','Mercado telecom']].map(b=>{const on=(mktOn?'mercado':'nio')===b[0];return{label:b[1],pick:()=>{this.setState({redeV:b[0]});if(b[0]==='mercado'&&!window.__TEIA__&&!window.__TEIA_LOAD__){window.__TEIA_LOAD__=1;fetch('/api/ofensores/teia',{credentials:'same-origin'}).then(r=>r.ok?r.json():null).then(j=>{window.__TEIA__=j||{vazio:true};this.setState({teiaN:Date.now()});}).catch(()=>{window.__TEIA__={vazio:true};window.__TEIA_LOAD__=0;this.setState({teiaN:Date.now()});});}},style:'border-radius:999px;padding:7px 15px;font:800 12px Arial,sans-serif;cursor:pointer;border:1px solid '+(on?'#C3FF05':'rgba(214,227,216,.3)')+';background:'+(on?'#C3FF05':'transparent')+';color:'+(on?'#192B1C':'#D6E3D8')};});
    const netDisp=mktOn?'display:none':'',mktDisp=mktOn?'':'display:none',netSvgStyle='display:block;width:100%;height:auto;margin:auto 0;'+(mktOn?'display:none':''),mktSvgStyle='display:block;width:100%;height:auto;margin:auto 0;'+(mktEmpty?'display:none':'');
    // ---------- zoom e arrasto da rede (as duas visões) ----------
    const ZM=st.zm||{k:1,x:450,y:280},ZW=900/ZM.k,ZH=560/ZM.k;
    const _cl=z=>{const k=Math.min(8,Math.max(1,z.k)),w=900/k,hh=560/k;return{k,x:Math.min(900-w/2,Math.max(w/2,z.x)),y:Math.min(560-hh/2,Math.max(hh/2,z.y))};};
    const netVb=(ZM.x-ZW/2).toFixed(1)+' '+(ZM.y-ZH/2).toFixed(1)+' '+ZW.toFixed(1)+' '+ZH.toFixed(1);
    const zmTo=(f)=>this.setState({zm:_cl(f(ZM))});
    const zoomIn=()=>zmTo(z=>({...z,k:z.k*1.5})),zoomOut=()=>zmTo(z=>({...z,k:z.k/1.5})),zoomReset=()=>this.setState({zm:{k:1,x:450,y:280}});
    const _pt=(ev)=>{const r=ev.currentTarget.getBoundingClientRect();return{fx:(ev.clientX-r.left)/r.width,fy:(ev.clientY-r.top)/r.height,w:r.width,h:r.height};};
    const zoomWheel=(ev)=>{ev.preventDefault();const p=_pt(ev),f=ev.deltaY<0?1.25:1/1.25,nk=Math.min(8,Math.max(1,ZM.k*f));if(nk===ZM.k)return;
      const ox=ZM.x-ZW/2+p.fx*ZW,oy=ZM.y-ZH/2+p.fy*ZH,nw=900/nk,nh=560/nk;this.setState({zm:_cl({k:nk,x:ox-p.fx*nw+nw/2,y:oy-p.fy*nh+nh/2})});};
    const panDown=(ev)=>{this._drag={cx:ev.clientX,cy:ev.clientY,z:ZM,moved:false};};
    const panMove=(ev)=>{const d=this._drag;if(!d)return;const dx=ev.clientX-d.cx,dy=ev.clientY-d.cy;if(!d.moved&&Math.abs(dx)+Math.abs(dy)<5)return;d.moved=true;this._moved=true;
      if(this._raf)return;const r=ev.currentTarget.getBoundingClientRect(),w0=900/d.z.k,h0=560/d.z.k;this._raf=requestAnimationFrame(()=>{this._raf=0;this.setState({zm:_cl({k:d.z.k,x:d.z.x-dx/r.width*w0,y:d.z.y-dy/r.height*h0})});});};
    const panEnd=()=>{this._drag=null;setTimeout(()=>{this._moved=false;},0);};
    const zoomOn=ZM.k>1.001,zoomTxt=Math.round(ZM.k*100)+'%',zoomSvgCursor=';'+(ZM.k>1.001?'cursor:grab;':'');
    const upd=D.atualizado_em?new Date(D.atualizado_em):null;
    const fltName=FA?(FA.nome||F):'',fltStage=FA?(PILL[FA.estagio]||''):'',fltClear=()=>this.setState({sel:'',dcAll:false,dcOpen:''}),fltInNet=!!(FA&&nodeOf[F]),fltNote=FA?('Painel filtrado por este advogado.'+(fltInNet?' A teia mostra ele em destaque entre os demais, com as ligações de coautoria.':' Ele não está entre os advogados desenhados na teia.')+' A série mensal e a tendência da Nio continuam com todos os advogados.'):'';
    return{escOn,escTodos,escLbl,escBtn,escToggle,escAdv,candHead,selTot,rfOpen,rfOpenStyle,rfLabel,rfToggle,rfGroups,rfClearOn,rfClear,rfBtnStyle,rfCount,rfWait,netVb,zoomIn,zoomOut,zoomReset,zoomWheel,panDown,panMove,panEnd,zoomTxt,zoomSvgCursor,redeBtns,netDisp,mktDisp,netSvgStyle,mktSvgStyle,mktEdges,mktNodes,mktOps,mktBtns,mktNote,mktEmpty,mktEmptyTxt,mktSelOn,mktSelRows,mktSelNote,serieTit,serieSub,serieBtns,cxOn,cxLoading,cxRows,cxTitle,cxMoreOn,cxMoreLabel,cxMore,cxAllBtn,cxCsv,candMoreOn,candMoreLabel,candMore,fltOn,fltName,fltStage,fltClear,fltNote,netNote,concMoreOn,concMoreLabel,concMore,concScroll,concCount,dcSortD,dcSortV,dcSortDLabel,dcSortVLabel,dcSortDStyle,dcSortVStyle,upRes,upResOn,upSearchOn,upPicked,upPickedLabel,upClear,upSetQ,upQ,visToggle,visEnter,visNio,visEnterStyle,visNioStyle,q:st.q,setQ,clearQ,qHas,qNone,qRes,conc,concAtivos,concPct,cols,mgrid,legend,kp,funil,netEdges,netNodes,netBtns,selPill,selStage:PILL[sEst]||'Advogado sem indícios',selName:SN.name||SA.nome||'(sem nome)',selOab:'OAB '+oabT(sOab),selC90,selKpis,selIrr,selIrrNone,selLinkN,selLinks,cand,dcChips,dcRows,dcTitle,dcScopeTxt,dcClear,dcMore,dcMoreOn,dcMoreLabel,dcVazio,dcSelOn,dos,PODE,upNovo,upInpStyle,upSelStyle,upSetKey,upSetTipo,upSetNota,upSetNome,upSetOab,upSetUf,upSetFile,upFileName,upDisabled,upLabel,upMsg,upMsgOn,upSend,upNota:st.upNota,upNome:st.upNome,upOab:st.upOab,upUf:st.upUf,upTipoNova:st.upTipo==='nova',upTipoAntiga:st.upTipo!=='nova',pdfOn,pdfSrc,pdfTitle,pdfDown,fechaPdf,dosVazio:dos.length===0,vazio:N.length===0&&A.length===0,
      atualizado:upd?'Posição de '+upd.toLocaleDateString('pt-BR',{timeZone:'America/Sao_Paulo'}):'Sem carga ainda'};
  }
};
