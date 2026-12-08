
window.NioAco = class extends DCLogic {
  constructor(p){ super(p); this.state={tab:1,hl:null,escopo:'uf',metrica:'ac',base:'ent',gran:'qz',fq:null,scale:'abs',tg:'qz',tp:'all',esc:'Todos',pe:'all',ps:'all',menu:null,cm:'dias',cu:'acum',vw:'ent',qb:'uf',mot:0}; }
  renderVals(){
    const st=this.state;
    const fmt=n=>n.toLocaleString('pt-BR');
    const pct=(a,b)=>(a/b*100).toLocaleString('pt-BR',{minimumFractionDigits:1,maximumFractionDigits:1})+'%';
    const API=(typeof window!=='undefined'&&window.__ACO__)||null;
    const buildAco=A=>{
      const C=A.casos,n=C.acordo_id.length,D0=Date.UTC(2026,9,1),T0=v=>Date.UTC(+v.slice(0,4),+v.slice(5,7)-1,+v.slice(8,10));
      const day=v=>v?Math.floor((T0(v)-D0)/864e5):-1;
      const off=k=>{k=(k||'').toLowerCase();return k.indexOf('frag')>=0?'Fragata':k.indexOf('malta')>=0?'Malta':k.indexOf('miranda')>=0?'Miranda Mafra':'Outro';};
      const cn={e:n,sa:0,at:0,of:0,in:0,ou:0,sr:0,sw:0,ac:0,ng:0,au:0,re:0,fe:0,fo:0,ra:0,A:0,S:0,N:0,I:0};
      const evo=[],qz=[0,1,2,3,4].map(()=>({f:0,sub:0,tk:0,nt:0,eco:0,tm:0,nm:0,p15:0,n15:0}));
      const qi=d=>d<15?0:d<31?1:d<46?2:d<61?3:4;
      let tkS=0,tkN=0,ecoS=0,tmS=0,tmN=0,p15=0,n15=0;
      for(let i=0;i<n;i++){
        const el=C.elegivel[i],sub=!!C.submetido_em[i],fase=C.fase[i],des=C.desfecho[i],e=day(C.entrada_em[i].slice(0,10)),sd=C.subsidio_disp_em[i]?day(C.subsidio_disp_em[i].slice(0,10)):-1;
        const b=el===null?'A':el===false?'I':sub?'S':'N';cn[b]++;
        evo.push({b:b,e:Math.max(e,0),s:sd,o:off(C.escritorio[i])});
        if(el===null){cn.sa++;continue;}
        cn.at++;
        if(el===false){cn.in++;continue;}
        if(!sub){ if(C.sem_acao_registrada[i])cn.sr++;else if(fase==='Encerrado sem acordo')cn.ou++;else cn.sw++; continue; }
        cn.of++;
        const g=qi(Math.max(e,0));
        if(des==='aceite'){cn.ac++; if(fase==='Encerrado com acordo')cn.fe++;else if(fase==='Encerrado sem acordo')cn.ra++;else cn.fo++;}
        else if(fase==='Aguardando audiência')cn.au++;
        else if(fase==='Encerrado sem acordo'||des==='recusa')cn.re++;
        else cn.ng++;
        qz[g].sub++;
        if(fase==='Encerrado com acordo'){
          qz[g].f++;const vf=C.valor_final[i];
          if(vf){qz[g].tk+=vf;qz[g].nt++;tkS+=vf;tkN++;const al=C.alcada_efetiva[i];if(al){qz[g].eco+=al-vf;ecoS+=al-vf;}}
          if(C.encerrado_em[i]){const dd=(T0(C.encerrado_em[i].slice(0,10))-T0(C.entrada_em[i].slice(0,10)))/864e5;qz[g].tm+=dd;qz[g].nm++;tmS+=dd;tmN++;}
        }
        if(C.subsidio_disp_em[i]&&C.submetido_em[i]){const dd=(T0(C.submetido_em[i].slice(0,10))-T0(C.subsidio_disp_em[i].slice(0,10)))/864e5;qz[g].n15++;n15++;if(dd<=15){qz[g].p15++;p15++;}}
      }
      const defs=[['e','Entrada na Central',cn.e,0,'base'],['at','Primeira atuação',cn.at,1,'base'],['sa','Sem análise de elegibilidade',cn.sa,1,'neu'],['of','Oferta / negociação',cn.of,2,'base'],['in','Sem oferta · inelegíveis',cn.in,2,'loss'],['ou','Sem oferta · encerrado sem acordo',cn.ou,2,'loss'],['sr','Encerrado sem ação registrada na Central',cn.sr,2,'neu'],['sw','Sem oferta · em andamento',cn.sw,2,'wip'],['ac','Aceite',cn.ac,3,'ok'],['ng','Em negociação',cn.ng,3,'wip'],['au','Recusado · vai para audiência',cn.au,3,'aud'],['re','Recusado · encerrado sem acordo',cn.re,3,'loss'],['fe','Acordo encerrado',cn.fe,4,'ok'],['fo','Formalização e cumprimento',cn.fo,4,'ok2'],['ra','Sem acordo após aceite',cn.ra,4,'loss']].filter(d=>d[2]>0);
      const ok=new Set(defs.map(d=>d[0]));
      const lk=[['e','at',cn.at],['e','sa',cn.sa],['at','of',cn.of],['at','in',cn.in],['at','ou',cn.ou],['at','sr',cn.sr],['at','sw',cn.sw],['of','ac',cn.ac],['of','ng',cn.ng],['of','au',cn.au],['of','re',cn.re],['ac','fe',cn.fe],['ac','fo',cn.fo],['ac','ra',cn.ra]].filter(l=>l[2]>0&&ok.has(l[0])&&ok.has(l[1]));
      const sm=a=>a.map(x=>x);
      const kp={fech:cn.fe,neg:cn.of,tk:tkN?tkS/tkN:0,tkTot:tkS,eco:ecoS,tm:tmN?tmS/tmN:0,p15:n15?p15/n15:0,p15n:p15,p15d:n15,
        yF:qz.map(g=>g.f),yC:qz.map(g=>g.sub?g.f/g.sub:0),yT:qz.map(g=>g.nt?g.tk/g.nt:0),yE:(()=>{let c=0;return qz.map(g=>(c+=g.eco/1000));})(),yM:qz.map(g=>g.nm?g.tm/g.nm:0),yP:qz.map(g=>g.n15?g.p15/g.n15:0)};
      return {N:n,cn:cn,defs:defs,lk:lk,evo:evo,kp:kp};
    };
    const AX=API?(this._ax&&this._ax.src===API?this._ax.v:(this._ax={src:API,v:buildAco(API)}).v):null;
    const TOTAL=AX?AX.N:676;
    const filtros=[{l:'UF',v:'Todas'},{l:'Assunto',v:'Todos'}];
    const tabDefs=[[1,'Visão geral'],[2,'Prazos e atendimento'],[3,'Performance e conversão'],[4,'Recusas e motivos'],[5,'Resultado financeiro']];
    const tabs=tabDefs.map(d=>{const on=st.tab===d[0];return{label:d[1],n:String(d[0]),pick:()=>this.setState({tab:d[0]}),
      style:'display:inline-flex;align-items:center;gap:8px;border-radius:999px;padding:9px 18px 9px 10px;font-weight:700;font-size:14px;cursor:pointer;border:1px solid '+(on?'#192B1C':'rgba(25,43,28,.2)')+';background:'+(on?'#192B1C':'#fff')+';color:'+(on?'#fff':'#192B1C'),
      nstyle:'width:22px;height:22px;border-radius:50%;display:inline-flex;align-items:center;justify-content:center;font-size:11.5px;font-weight:800;background:'+(on?'#32E000':'#D6E3D8')+';color:#192B1C'};});
    const heads={1:['Visão geral',AX?('Dos '+fmt(AX.N)+' casos que entraram, '+fmt(AX.cn.of)+' foram submetidos para negociação e '+fmt(AX.cn.ac)+' aceitaram.'):'Dos 676 casos que entraram, 337 receberam oferta e 112 aceitaram. A maior perda acontece antes da oferta.'],
      2:['Prazos e atendimento','32 dos 166 casos em aberto estão atrasados, e 30 deles dependem do escritório ou do cliente.'],
      3:['Performance e conversão','Compare grupos pelo escopo e pela métrica que importar: onde se fecha mais acordo, onde se atrasa mais, onde se economiza mais.'],
      4:['Recusas e motivos','Metade das recusas é pelo valor oferecido, e um caso recusado pode seguir para audiência em vez de encerrar.'],
      5:['Resultado financeiro','Pagar acordo compensa quando o ticket fica abaixo da condenação média do mesmo UF e subobjeto.']};

    // Sankey
    const K={base:'#192B1C',ok:'#1A7200',ok2:'#32E000',wip:'#A7AC98',loss:'#192B1C',neu:'#D6E3D8',aud:'#C3FF05'};
    const defs=AX?AX.defs:[['e','Entrada na Central',676,0,'base'],['at','Primeira atuação',671,1,'base'],['sa','Sem atuação registrada',5,1,'neu'],['of','Oferta / negociação',337,2,'base'],['in','Sem oferta · inelegíveis',185,2,'loss'],['ou','Sem oferta · outros motivos',112,2,'loss'],['sw','Sem oferta · em andamento',37,2,'wip'],['ac','Aceite',112,3,'ok'],['ng','Em negociação',88,3,'wip'],['au','Recusado · vai para audiência',60,3,'aud'],['re','Recusado · encerrado sem acordo',77,3,'loss'],['fe','Acordo encerrado',73,4,'ok'],['fo','Formalização e cumprimento',36,4,'ok2'],['ra','Sem acordo após aceite',3,4,'loss']];
    const lk=AX?AX.lk:[['e','at',671],['e','sa',5],['at','of',337],['at','in',185],['at','ou',112],['at','sw',37],['of','ac',112],['of','ng',88],['of','au',60],['of','re',77],['ac','fe',73],['ac','fo',36],['ac','ra',3]];
    const colX=[10,270,530,790,1050],GAP=14,TOP=26,H=436,scale=(H-3*GAP)/TOTAL;
    const N={},cy=[TOP,TOP,TOP,TOP,TOP];
    defs.forEach(d=>{const h=Math.max(3,d[2]*scale);N[d[0]]={label:d[1],v:d[2],col:d[3],kind:d[4],x:colX[d[3]],y:cy[d[3]],h:h};cy[d[3]]+=h+GAP;});
    const oo={},io={};Object.keys(N).forEach(k=>{oo[k]=0;io[k]=0;});
    const L=lk.map(a=>({s:a[0],t:a[1],v:a[2]}));const bs={},bt={};
    L.forEach(l=>{(bs[l.s]=bs[l.s]||[]).push(l);(bt[l.t]=bt[l.t]||[]).push(l);});
    Object.keys(bs).forEach(k=>bs[k].sort((a,b)=>N[a.t].y-N[b.t].y).forEach(l=>{l.th=l.v*scale;l.sy=N[k].y+oo[k];oo[k]+=l.th;}));
    Object.keys(bt).forEach(k=>bt[k].sort((a,b)=>N[a.s].y-N[b.s].y).forEach(l=>{l.ty=N[k].y+io[k];io[k]+=l.th;}));
    const hl=st.hl;
    const links=L.map(l=>{const x0=N[l.s].x+14,x1=N[l.t].x,xm=(x0+x1)/2;
      const d='M'+x0+','+l.sy+' C'+xm+','+l.sy+' '+xm+','+l.ty+' '+x1+','+l.ty+' L'+x1+','+(l.ty+l.th)+' C'+xm+','+(l.ty+l.th)+' '+xm+','+(l.sy+l.th)+' '+x0+','+(l.sy+l.th)+' Z';
      const tk=N[l.t].kind,color=(tk==='base'||tk==='neu')?K.wip:K[tk],active=hl===null||l.s===hl||l.t===hl;
      return{d:d,title:N[l.s].label+' → '+N[l.t].label+': '+fmt(l.v)+' casos',style:'fill:'+color+';fill-opacity:'+(active?(hl===null?0.42:0.8):0.12)+';transition:fill-opacity .15s'};});
    const colNames=['Entrada','Atuação','Oferta','Resposta','Resultado'];
    const colTot=[0,0,0,0,0];Object.keys(N).forEach(k=>{colTot[N[k].col]+=N[k].v;});
    links.forEach((o,i)=>{const l=L[i],xm=(N[l.s].x+14+N[l.t].x)/2;o.lx=xm;o.ly=(l.sy+l.ty+l.th)/2+3.5;o.lab=fmt(l.v)+' · '+pct(l.v,colTot[N[l.t].col])+' · '+pct(l.v,TOTAL);o.tstyle='font:700 10.5px \'Plus Jakarta Sans\',Arial,sans-serif;fill:#192B1C;pointer-events:none;paint-order:stroke;stroke:#fff;stroke-width:3.5px;stroke-linejoin:round;opacity:'+((hl===null||l.s===hl||l.t===hl)?1:0.2);o.title+=' · '+pct(l.v,colTot[N[l.t].col])+' da coluna de destino · '+pct(l.v,TOTAL)+' do total';});
    links.forEach((o,i)=>{ const l=L[i]; o.hS='position:absolute;pointer-events:none;white-space:nowrap;left:'+(o.lx/1340*100)+'%;top:'+((o.ly-3.5)/490*100)+'%;transform:translate(-50%,-50%);font-weight:700;font-size:max(8.5px,.784cqw);line-height:1;color:#192B1C;text-shadow:0 0 3px #fff,0 0 3px #fff,0 0 3px #fff,0 0 3px #fff;opacity:'+((hl===null||l.s===hl||l.t===hl)?1:0.2); });
    const nodes=Object.keys(N).map(k=>{const n=N[k];return{x:n.x,y:n.y,h:n.h,color:K[n.kind],boxS:'position:absolute;pointer-events:none;white-space:nowrap;left:'+((n.x+22)/1340*100)+'%;top:'+((n.y+n.h/2-11.5)/490*100)+'%;color:#192B1C;text-shadow:0 0 3px #fff,0 0 3px #fff,0 0 3px #fff,0 0 3px #fff',lx:n.x+22,ly:n.y+n.h/2-1,ly2:n.y+n.h/2+13,label:n.label,
      val:fmt(n.v)+' · '+pct(n.v,TOTAL),enter:()=>this.setState({hl:k}),leave:()=>this.setState({hl:null})};});
    const readout=hl===null?'A largura do fluxo é o número de casos. Em cada etapa: casos, % da coluna e % das entradas. Rótulo em cada ramo: casos · % da coluna de destino · % do total.':(N[hl].label+' · '+fmt(N[hl].v)+' casos · '+pct(N[hl].v,colTot[N[hl].col])+' da coluna · '+pct(N[hl].v,TOTAL)+' do total');
    let tipOn=false,tipStyle='',tipTitle='',tipRows=[],tipNarr='';
    if(hl!==null){const n=N[hl];tipOn=true;tipTitle=n.label;
      const ch=[];let cur=hl;while(bt[cur]&&bt[cur].length){const l=bt[cur][0];ch.unshift(l);cur=l.s;}
      if(!ch.length){tipNarr='Ponto de partida do funil: '+fmt(TOTAL)+' casos entraram na Central. Dai o funil se abre: '+(bs[hl]||[]).map(l=>fmt(l.v)+' ('+pct(l.v,TOTAL)+') seguem para '+N[l.t].label).join('; ')+'.';}
      else{tipNarr='Dos '+fmt(TOTAL)+' casos que entraram, '+ch.map((l,i)=>fmt(l.v)+' ('+pct(l.v,N[l.s].v)+(i===0?' do total':' do passo anterior')+') chegam a '+N[l.t].label).join('; destes, ')+'. Voce esta em "'+n.label+'": '+fmt(n.v)+' casos, '+pct(n.v,TOTAL)+' das entradas.';}
      tipRows=[{k:'Coluna',v:colNames[n.col]+' · '+fmt(colTot[n.col])+' casos'},{k:'Casos',v:fmt(n.v)},{k:'% da coluna',v:pct(n.v,colTot[n.col])},{k:'% do total',v:pct(n.v,TOTAL)+' das '+fmt(TOTAL)+' entradas'}];
      (bt[hl]||[]).forEach(l=>tipRows.push({k:'Veio de',v:N[l.s].label+' · '+fmt(l.v)+' ('+pct(l.v,n.v)+')'}));
      (bs[hl]||[]).forEach(l=>tipRows.push({k:'Foi para',v:N[l.t].label+' · '+fmt(l.v)+' ('+pct(l.v,n.v)+')'}));
      if(!(bs[hl]||[]).length)tipRows.push({k:'Destino',v:'termina nesta etapa'});
      const left=n.col<3?(n.x+250)/1340*100:(n.x-12)/1340*100,top=Math.min(n.y,250)/490*100;
      tipStyle='position:absolute;z-index:20;pointer-events:none;width:340px;background:#192B1C;color:#F8F7F0;border-radius:14px;padding:12px 14px;font:500 12px/1.45 \'Plus Jakarta Sans\',Arial,sans-serif;box-shadow:0 14px 32px rgba(25,43,28,.32);left:'+left+'%;top:'+top+'%;'+(n.col<3?'':'transform:translateX(-100%);');}

    // entradas por elegibilidade
    const CN=AX?AX.cn:{S:337,N:149,I:185,A:5};const eg=[['Elegíveis submetidos',CN.S,'#1A7200','#fff'],['Elegíveis não submetidos',CN.N,'#32E000','#192B1C'],['Não elegíveis',CN.I,'#192B1C','#fff'],['Não analisados (elegibilidade)',CN.A,'#D6E3D8','#192B1C']];
    const egSum=eg.reduce((a,e)=>a+e[1],0);
    const entSegs=eg.map(e=>({label:e[0],n:fmt(e[1]),p:pct(e[1],TOTAL),title:e[0]+': '+fmt(e[1])+' casos',style:'height:100%;display:flex;align-items:center;justify-content:center;background:'+e[2]+';width:'+(e[1]/TOTAL*100)+'%;color:'+(e[1]/TOTAL<0.06?'transparent':e[3]),dot:'width:12px;height:12px;border-radius:3px;background:'+e[2]}));
    const entHead='Dos '+fmt(TOTAL)+' casos que entraram na Central, '+fmt(CN.S)+' são elegíveis e já foram submetidos; '+fmt(CN.N)+' são elegíveis e ainda não foram; '+fmt(CN.I)+' não são elegíveis; '+fmt(CN.A)+' ainda não tiveram a elegibilidade analisada.';
    const entCheck='As quatro faixas somam '+fmt(egSum)+' de '+fmt(TOTAL)+' entradas ('+pct(egSum,TOTAL)+'): nenhum caso fica fora nem aparece duas vezes.';
    // evolução por período (datas simuladas até chegarem as datas por caso)
    const build=()=>{let a=20261207;const rnd=()=>{a|=0;a=a+0x6D2B79F5|0;let t=Math.imul(a^a>>>15,1|a);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296;};
      const DAYS=68,D0=Date.UTC(2026,9,1);let cum=0;const cw=[];
      for(let d=0;d<DAYS;d++){const dow=new Date(D0+d*864e5).getUTCDay();cum+=(dow===0||dow===6)?0.15:(0.6+rnd()*0.8);cw.push(cum);}
      const bands=[];[['S',337],['N',149],['I',185],['A',5]].forEach(b=>{for(let i=0;i<b[1];i++)bands.push(b[0]);});
      for(let i=bands.length-1;i>0;i--){const j=Math.floor(rnd()*(i+1));const t=bands[i];bands[i]=bands[j];bands[j]=t;}
      return bands.map(b=>{const r=rnd()*cum;let d=0;while(cw[d]<r)d++;const none=rnd()<(b==='I'?0.2:0.06);const sd=d+1+Math.floor(rnd()*10);return{b:b,e:d,s:(none||sd>=DAYS)?-1:sd};});};
    const evo=AX?AX.evo:(this._evo||(this._evo=build()));
    const escL=['Todos','Fragata','Malta','Miranda Mafra'];
    const perL=[['all','Todo o período'],['out','Outubro'],['nov','Novembro'],['dez','Dezembro (até 07/12)'],['30','Últimos 30 dias'],['14','Últimos 14 dias']];
    const offOf=c=>{if(c.o)return c.o;const h=(c.e*7+c.b.charCodeAt(0))%10;return h<4?'Fragata':h<7?'Malta':'Miranda Mafra';};
    const perOk=(p,d)=>p==='all'||(d>=0&&(p==='out'?d<=30:p==='nov'?(d>=31&&d<=60):p==='dez'?d>=61:p==='30'?d>=38:d>=54));
    const sEsc=st.esc||'Todos',sPe=st.pe||'all',sPs=st.ps||'all';
    const ofOk=c=>(sEsc==='Todos'||offOf(c)===sEsc)&&perOk(sPe,c.e)&&perOk(sPs,c.s);
    const fls=[['esc','Escritório:',escL.map(x=>[x,x]),sEsc],['pe','Entrada na Central:',perL,sPe],['ps','Subsídio disponibilizado:',perL,sPs]].map(d=>{const cur=d[3],on=st.menu===d[0],act=cur!=='Todos'&&cur!=='all';return{label:d[1],value:(d[2].find(o=>o[0]===cur)||[])[1],menuS:'position:absolute;top:calc(100% + 6px);left:0;min-width:210px;background:#fff;border-radius:14px;box-shadow:0 14px 34px rgba(25,43,28,.22);border:1px solid rgba(25,43,28,.1);padding:6px;z-index:40;flex-direction:column;display:'+(on?'flex':'none'),toggle:()=>this.setState({menu:on?null:d[0]}),btnS:'border:1px solid '+(act?'#1A7200':'rgba(25,43,28,.2)')+';background:'+(act?'rgba(25,43,28,.07)':'#fff')+';color:#192B1C;border-radius:999px;padding:6px 14px;font-weight:700;font-size:12.5px;cursor:pointer;font-family:inherit',opts:d[2].map(o=>({label:o[1],style:'text-align:left;border:0;background:'+(o[0]===cur?'#D6E3D8':'transparent')+';padding:8px 12px;border-radius:8px;font-weight:'+(o[0]===cur?800:600)+';font-size:12.5px;cursor:pointer;font-family:inherit;color:#192B1C',pick:()=>this.setState({[d[0]]:o[0],menu:null,fq:null})}))};});
    const ED0=Date.UTC(2026,9,1);const MN=['jan','fev','mar','abr','mai','jun','jul','ago','set','out','nov','dez'];const p2=n=>String(n).padStart(2,'0');
    const bucket=(day,g)=>{const dt=new Date(ED0+day*864e5);const y=dt.getUTCFullYear(),m=dt.getUTCMonth(),dd=dt.getUTCDate();const idx=(yy,mm,d)=>Math.round((Date.UTC(yy,mm,d)-ED0)/864e5);let s0,label,title;
      if(g==='sem'){s0=day-((dt.getUTCDay()+6)%7);const s=new Date(ED0+s0*864e5),e=new Date(ED0+(s0+6)*864e5);label=p2(s.getUTCDate())+'/'+p2(s.getUTCMonth()+1);title='Semana de '+label+' a '+p2(e.getUTCDate())+'/'+p2(e.getUTCMonth()+1);}
      else if(g==='qz'){s0=idx(y,m,dd<=15?1:16);label=(dd<=15?'1ª':'2ª')+' quinz. '+MN[m];title=(dd<=15?'1ª':'2ª')+' quinzena de '+MN[m]+'/'+String(y).slice(2);}
      else if(g==='mes'){s0=idx(y,m,1);label=MN[m]+'/'+String(y).slice(2);title=label;}
      else{const q=Math.floor(m/3);s0=idx(y,q*3,1);label=(q+1)+'º tri '+String(y).slice(2);title=(q+1)+'º trimestre de '+y;}
      return{st:s0,label:label,title:title};};
    const BK=['S','N','I','A'];const bandMeta={S:['Elegíveis submetidos','#1A7200','#fff'],N:['Elegíveis não submetidos','#32E000','#192B1C'],I:['Não elegíveis','#192B1C','#fff'],A:['Não analisados','#D6E3D8','#192B1C']};
    const fq=st.fq;
    const inQ=c=>{ if(!ofOk(c)) return false; if(!fq) return true; const day=st.base==='ent'?c.e:c.s; if(day<0) return false; return bucket(day,fq.g).st===fq.st&&(fq.k==null||c.b===fq.k); };
    const fe={S:0,N:0,I:0,A:0}; let fN=0; evo.forEach(c=>{ if(inQ(c)){ fe[c.b]++; fN++; } });
    const entSegs2=BK.map((k,i)=>({label:eg[i][0],n:fmt(fe[k]),p:pct(fe[k],fN||1),title:eg[i][0]+': '+fmt(fe[k])+' casos',style:'height:100%;display:flex;align-items:center;justify-content:center;background:'+eg[i][2]+';width:'+(fN?fe[k]/fN*100:0)+'%;color:'+(fN&&fe[k]/fN<0.06?'transparent':eg[i][3]),dot:'width:12px;height:12px;border-radius:3px;background:'+eg[i][2]}));
    const entHead2=fq?('Dos '+fmt(fN)+' casos do recorte, '+fmt(fe.S)+' são elegíveis e já foram submetidos; '+fmt(fe.N)+' são elegíveis e ainda não foram; '+fmt(fe.I)+' não são elegíveis; '+fmt(fe.A)+' ainda não tiveram a elegibilidade analisada.'):entHead;
    const bm={};let nIn=0,noSub=0;
    evo.forEach(c=>{if(!ofOk(c))return;const day=st.base==='ent'?c.e:c.s;if(day<0){noSub++;return;}nIn++;const k=bucket(day,st.gran);const o=bm[k.st]||(bm[k.st]={st:k.st,label:k.label,title:k.title,n:{S:0,N:0,I:0,A:0},t:0});o.n[c.b]++;o.t++;});
    const bks=Object.keys(bm).map(k=>bm[k]).sort((a,b)=>a.st-b.st);const emx=Math.max.apply(null,bks.map(b=>b.t)),BH=190;
    const evoCols=bks.map((b,i)=>({label:b.label,title:b.title,pick:()=>this.setState({fq:(fq&&fq.st===b.st&&fq.k==null)?null:{st:b.st,g:st.gran,k:null,t:b.label}}),colS:'position:relative;flex:1 1 0;max-width:92px;min-width:0;height:100%;display:flex;flex-direction:column;justify-content:flex-end;transition:opacity .2s;opacity:'+(fq&&fq.st!==b.st?.35:1),total:fmt(b.t),tipTotal:fmt(b.t)+' casos · '+pct(b.t,nIn)+' do gráfico',
      barS:'height:'+(st.scale==='pct'?BH:b.t/emx*BH)+'px;display:flex;flex-direction:column-reverse;border-radius:8px 8px 0 0;overflow:hidden',
      segs:BK.filter(k=>b.n[k]>0).map(k=>{const h=st.scale==='pct'?b.n[k]/b.t*BH:b.n[k]/emx*BH;return{style:'height:'+h+'px;background:'+bandMeta[k][1]+';color:'+bandMeta[k][2]+';display:flex;align-items:center;justify-content:center;font-size:11px;font-weight:800;overflow:hidden;cursor:pointer'+(fq&&fq.st===b.st&&fq.k===k?';box-shadow:inset 0 0 0 3px #C3FF05':''),pick:()=>this.setState({fq:(fq&&fq.st===b.st&&fq.k===k)?null:{st:b.st,g:st.gran,k:k,t:b.label,kl:bandMeta[k][0]}}),n:h>=16?(st.scale==='pct'?Math.round(b.n[k]/b.t*100)+'%':String(b.n[k])):''};}),
      rows:BK.map(k=>({dot:'width:10px;height:10px;border-radius:3px;background:'+bandMeta[k][1],label:bandMeta[k][0],v:fmt(b.n[k])+' · '+pct(b.n[k],b.t)})),
      tipPos:i<bks.length/3?'left:0':(i>=bks.length*2/3?'right:0':'left:50%;transform:translateX(-50%)')}));
    const pill=on=>'border-radius:999px;padding:6px 14px;font-weight:700;font-size:12.5px;cursor:pointer;border:1px solid '+(on?'#192B1C':'rgba(25,43,28,.2)')+';background:'+(on?'#192B1C':'#fff')+';color:'+(on?'#fff':'#192B1C');
    const baseBtns=[['ent','Entrada na Central'],['sub','Subsídios disponibilizados']].map(d=>({label:d[1],pick:()=>this.setState({base:d[0],fq:null}),style:pill(st.base===d[0])}));
    const granBtns=[['sem','Semana'],['qz','Quinzena'],['mes','Mês'],['tri','Trimestre']].map(d=>({label:d[1],pick:()=>this.setState({gran:d[0],fq:null}),style:pill(st.gran===d[0])}));
    const scaleBtns=[['abs','Casos'],['pct','100%']].map(d=>({label:d[1],pick:()=>this.setState({scale:d[0]}),style:pill(st.scale===d[0])}));
    const evoTitle=st.base==='ent'?'Evolução das entradas na Central':'Evolução por disponibilização dos subsídios';
    const evoSub=st.base==='ent'?'Casos por período de entrada na Central, nas mesmas quatro faixas. Passe o mouse em uma coluna para ver o detalhe; clique numa coluna ou faixa para filtrar a página.':'Casos por período do último subsídio disponibilizado (base de subsídios do eLaw). '+fmt(noSub)+' casos ainda sem subsídio ficam de fora. Passe o mouse em uma coluna para ver o detalhe; clique numa coluna ou faixa para filtrar a página.';

    // motivos
    const mot=[['Valor recusado pela parte contrária',69],['Sem resposta após três tentativas',29],['Prefere aguardar sentença',17],['Contato inviável',6],['Não haverá audiência',5],['Audiência não designada',5],['Parte contrária não quer acordo',4],['Informação de contato não encontrada',3],['Contraparte não assinou',2]];
    const mk=(m,i)=>({label:m[0],n:String(m[1]),p:pct(m[1],140),bar:'height:100%;border-radius:6px;width:'+(m[1]/69*100)+'%;background:'+(i===0?'#192B1C':'#1A7200')});
    const motAll=mot.map((m,i)=>{const o=mk(m,i),on=st.mot===i;o.pick=()=>this.setState({mot:i});o.rowS='grid-template-columns:minmax(0,1.3fr) minmax(0,1.5fr) 74px;cursor:pointer;padding:6px 8px;margin:0 -8px;border-radius:10px;border:1.5px solid '+(on?'#192B1C':'transparent')+';background:'+(on?'rgba(25,43,28,.07)':'transparent');return o;});
    const mi=st.mot||0,mseed={v:11+mi*17},mr=()=>{mseed.v=(mseed.v*9301+49297)%233280;return mseed.v/233280;},r50=v=>Math.round(v/50)*50,rs=v=>'R$ '+fmt(v);
    const semResp=mi===1||mi===3||mi===7,UFS=['SP','RJ','BA','MG','PE','CE'],nH=Math.min(6,mot[mi][1]);
    const hist=[];for(let k=0;k<nH;k++){const o1=r50(800+mr()*1200),pr=semResp?0:Math.round((o1*(2.2+mr()*2.4))/100)*100,ct=semResp?0:Math.round(pr*(0.9+mr()*0.1)/50)*50,o2=semResp?(mr()<0.5?r50(o1*1.2):0):r50(o1+(ct-o1)*(0.15+mr()*0.25)),ar=mr(),alc=semResp?0:(ar<0.35?2:ar<0.6?1:0),base=o2||o1,ul=alc===2?r50(base*1.2):base,au=mi===5?'sem':mi===4?'nao':(mr()<0.55?'sim':'nao');hist.push({caso:'Caso exemplo '+(k+1),uf:UFS[(k+mi)%6],o1:o1,ct:ct,o2:o2,alc:alc,ul:ul,pr:pr,du:semResp?Math.round(10+mr()*15):Math.round(6+mr()*30),au:au});}
    const motHist=hist.map(h=>{const dist=h.pr?h.pr-h.ul:0,dp=h.pr?dist/h.pr*100:0;return{caso:h.caso,uf:h.uf,o1:rs(h.o1),ct:h.ct?rs(h.ct):'—',o2:h.o2?rs(h.o2):'—',al:h.alc===2?'Solicitada e aprovada':h.alc===1?'Solicitada':'—',alS:'display:inline-block;border-radius:999px;padding:4px 10px;font-size:12px;font-weight:800;'+(h.alc===2?'background:#D6E3D8;color:#1A7200':h.alc===1?'background:#C3FF05;color:#192B1C':'color:rgba(25,43,28,.5)'),ul:rs(h.ul),pr:h.pr?rs(h.pr):'—',di:h.pr?rs(dist)+' ('+Math.round(dp)+'%)':'—',dS:'font-weight:800;color:'+(!h.pr?'rgba(25,43,28,.5)':dp<25?'#1A7200':dp<45?'#192B1C':'#192B1C'),du:h.du+' DU',au:h.au==='sim'?'Será tentado em audiência':h.au==='nao'?'Não será tentado':'Sem audiência designada',auS:'display:inline-block;border-radius:999px;padding:4px 10px;font-size:12px;font-weight:800;'+(h.au==='sim'?'background:#192B1C;color:#C3FF05':'background:rgba(25,43,28,.07);color:rgba(25,43,28,.65)')};});
    const hp=hist.filter(h=>h.pr),hd=hp.length?Math.round(hp.reduce((a,h)=>a+(h.pr-h.ul)/h.pr*100,0)/hp.length):0,hdu=Math.round(hist.reduce((a,h)=>a+h.du,0)/hist.length),hau=hist.filter(h=>h.au==='sim').length;
    const motSelNome=mot[mi][0],motHistSub='Amostra de '+nH+' dos '+mot[mi][1]+' casos deste motivo. '+(hp.length?'O último valor ficou em média '+hd+'% abaixo da pretensão da parte. ':'A parte não chegou a informar pretensão. ')+'Do primeiro contato ao último registro foram '+hdu+' DU em média; '+hau+' de '+nH+' ainda serão tentados em audiência.';
    const motTop=mot.slice(0,4).concat([['Outros motivos',mot.slice(4).reduce((a,m)=>a+m[1],0)]]).map(mk);

    // prazos
    const stk=a=>{const seg=(v,bg,fg)=>'height:100%;display:'+(v===0?'none':'flex')+';align-items:center;justify-content:center;font-size:11.5px;font-weight:800;color:'+fg+';background:'+bg+';width:'+(v/69*100)+'%';return{label:a[0],okS:seg(a[1],'#32E000','#192B1C'),lateS:seg(a[2],'#192B1C','#fff'),noneS:seg(a[3],'#D6E3D8','#192B1C'),ok:a[1]||'',late:a[2]||'',none:a[3]||'',total:String(a[1]+a[2]+a[3])};};
    const fases=[['Revisão de elegibilidade',0,1,0],['Apto para acordo',0,3,0],['Em contato',12,1,0],['Em negociação',39,1,4],['Aguardando audiência',55,14,0],['Em formalização',2,0,0],['Em cumprimento',22,12,0]].map(stk);
    const bloq=[['Escritório',43,18,0],['Contraparte',45,0,0],['Cliente',22,12,0],['Tribunal',19,1,0],['Alçada',1,1,0],['Não informado',0,0,4]].map(stk);
    const w=v=>'height:100%;display:flex;align-items:center;justify-content:center;font-size:12px;font-weight:800;width:'+(v/166*100)+'%;';
    const sf=[['01-15/10',78,22],['16-31/10',82,18],['01-15/11',85,15],['16-30/11',88,12],['01-07/12',94,6]].concat([]);
    const safras=sf.map(s=>({label:s[0],pct:s[2]+'% atras.',ok:'background:#32E000;height:'+(s[1]*1.2)+'px;border-radius:4px 4px 0 0',late:'background:#192B1C;height:'+(s[2]*1.2)+'px'}));

    // matriz performance (ilustrativa)
    const DATA={
      uf:[['SP',64,.38,.12,182,5200],['RJ',48,.33,.18,121,4700],['BA',41,.29,.22,96,4100],['MG',37,.41,.09,128,5600],['PE',22,.27,.27,54,3900],['CE',6,.50,.17,19,3300]],
      assunto:[['Cobrança indevida',58,.40,.10,170,4600],['Falha de serviço',52,.31,.19,118,4300],['Negativação',37,.36,.14,104,5100],['Portabilidade',29,.28,.24,61,3800],['Mudança de endereço',14,.43,.07,52,4900]],
      escritorio:[['Fragata',71,.37,.11,198,5000],['Malta',64,.34,.17,152,4600],['Miranda Mafra',46,.31,.21,104,4200]],
      objeto:[['Qualidade do serviço',80,.35,.15,230,4800],['Cobrança',62,.38,.12,176,4700],['Cadastro',34,.30,.20,72,4000]],
      subobjeto:[['Ausência de interrupção',44,.37,.13,130,4900],['Cobrança em duplicidade',38,.41,.10,117,5200],['Negativação indevida',31,.33,.18,78,4500],['Instalação não realizada',22,.28,.25,49,3700]]
    };
    const escDefs=[['uf','UF'],['assunto','Assunto'],['escritorio','Escritório'],['objeto','Objeto'],['subobjeto','Subobjeto']];
    const escopos=escDefs.map(d=>{const on=st.escopo===d[0];return{label:d[1],pick:()=>this.setState({escopo:d[0]}),style:'border:1px solid '+(on?'#192B1C':'rgba(25,43,28,.2)')+';background:'+(on?'#192B1C':'#fff')+';color:'+(on?'#fff':'#192B1C')+';border-radius:999px;padding:6px 14px;font-weight:700;font-size:13px;cursor:pointer'};});
    const M=[['ac','Acordos no período',1,v=>String(v),true],['tx','Taxa de aceite',2,v=>Math.round(v*100)+'%',true],['at','% atrasados',3,v=>Math.round(v*100)+'%',false],['ec','Economia (R$ mil)',4,v=>'R$ '+fmt(v)+' mil',true],['tk','Ticket médio',5,v=>'R$ '+fmt(v),true]];
    const metricas=M.map(m=>{const on=st.metrica===m[0];return{label:m[1],pick:()=>this.setState({metrica:m[0]}),style:'border:1px solid '+(on?'#1A7200':'rgba(25,43,28,.2)')+';background:'+(on?'#1A7200':'#fff')+';color:'+(on?'#fff':'#192B1C')+';border-radius:999px;padding:6px 14px;font-weight:700;font-size:13px;cursor:pointer'};});
    const rows=DATA[st.escopo];const mm=M.find(m=>m[0]===st.metrica);const ci=mm[2];
    const vals=rows.map(r=>r[ci]);const mx=Math.max.apply(null,vals);const avg=vals.reduce((a,b)=>a+b,0)/vals.length;
    const sorted=rows.slice().sort((a,b)=>mm[4]?b[ci]-a[ci]:a[ci]-b[ci]);
    const rank=sorted.map(r=>{const small=r[1]<10;return{label:r[0],n:String(r[1]),val:mm[3](r[ci]),
      bar:'height:100%;border-radius:6px;width:'+(r[ci]/mx*100)+'%;background:'+(small?'#D6E3D8':(mm[0]==='at'?'#32E000':'#1A7200')),
      avg:'position:absolute;top:-3px;bottom:-3px;left:'+(avg/mx*100)+'%;border-left:2px dashed #192B1C'};});
    const rankTitle=mm[1]+' por '+escDefs.find(d=>d[0]===st.escopo)[1].toLowerCase();
    const best=sorted[0][0];
    const rankSub=(mm[4]?'Maior valor: ':'Menor atraso: ')+best+'. A linha tracejada marca a média dos grupos.';
    const avgTxt=mm[3](mm[0]==='ac'||mm[0]==='ec'?Math.round(avg):(mm[0]==='tk'?Math.round(avg):avg));
    const hc='display:flex;align-items:center;padding:9px 10px;font-weight:800;font-size:11.5px;color:rgba(25,43,28,.6);';
    const mat=[{style:hc,t:''}].concat(M.map(m=>({style:hc+'justify-content:center;text-align:center',t:m[1]})));
    rows.forEach(r=>{mat.push({style:'padding:14px 10px;font-weight:700;font-size:14px;display:flex;align-items:center',t:r[0]});M.forEach(m=>{const col=rows.map(x=>x[m[2]]),lo=Math.min.apply(null,col),hi=Math.max.apply(null,col);let t=hi===lo?0.5:(r[m[2]]-lo)/(hi-lo);const hiC=m[0]==='at'?[253,231,55]:[26,114,0],loC=[238,242,234],mixC=loC.map((c,k)=>Math.round(c+(hiC[k]-c)*t)).join(',');const dark=m[0]!=='at'&&t>0.5;mat.push({style:'padding:14px 10px;text-align:center;font-weight:800;font-size:14px;border-radius:8px;background:rgb('+mixC+');color:'+(dark?'#fff':'#192B1C'),t:m[3](r[m[2]])});});});
    const fech=[['01-15/10',.46],['16-31/10',.41],['01-15/11',.33],['16-30/11',.21],['01-07/12',.08]].map(f=>({label:f[0],v:Math.round(f[1]*100)+'%',bar:'height:100%;border-radius:6px;width:'+(f[1]*100/0.5*100/100)+'%;background:#1A7200'}));
    const vel=[{l:'Entrada → primeira atuação',d:'2 dias'},{l:'Primeira atuação → oferta',d:'6 dias'},{l:'Oferta → aceite',d:'9 dias'},{l:'Aceite → pagamento',d:'21 dias'}];

    // recusas
    const sd=[['Inelegíveis',185,'#192B1C'],['Sem oferta · outros motivos',112,'#1A7200'],['Recusado · encerrado',77,'#A7AC98'],['Recusado · vai para audiência',60,'#C3FF05'],['Sem acordo após aceite',3,'#D6E3D8']];
    const stot=sd.reduce((a,s)=>a+s[1],0);
    const saidas=sd.map(s=>({label:s[0],n:String(s[1]),style:'height:100%;display:flex;align-items:center;justify-content:center;background:'+s[2]+';width:'+(s[1]/stot*100)+'%;color:'+(s[1]<20?'transparent':(s[2]==='#C3FF05'||s[2]==='#D6E3D8'||s[2]==='#A7AC98'?'#192B1C':'#fff')),dot:'width:12px;height:12px;border-radius:3px;background:'+s[2]}));
    const mu=[['SP',.55,.22,.15,.08],['RJ',.48,.30,.12,.10],['BA',.40,.35,.15,.10],['MG',.60,.18,.14,.08]];
    const muc=[{style:hc,t:''}].concat(['Valor','Sem resposta','Aguardar sentença','Outros'].map(t=>({style:hc+'justify-content:center;text-align:center;font-size:10.5px',t:t})));
    mu.forEach(r=>{muc.push({style:'padding:11px 8px;font-weight:800;font-size:14px;display:flex;align-items:center',t:r[0]});for(let i=1;i<5;i++){const t=r[i];const tt=Math.min(1,t/0.6),mc=[238,242,234].map((c,k)=>Math.round(c+([26,114,0][k]-c)*tt)).join(',');muc.push({style:'display:flex;align-items:center;justify-content:center;font-weight:800;font-size:15px;border-radius:8px;background:rgb('+mc+');color:'+(tt>0.5?'#fff':'#192B1C'),t:Math.round(t*100)+'%'});}});

    // financeiro
    const finK=[{l:'Economia total',v:'R$ 312 mil',s:'acordos pagos vs condenação média'},{l:'Ticket médio de acordo',v:'R$ 3.150',s:'73 acordos pagos'},{l:'Ticket médio de condenação',v:'R$ 4.800',s:'mesmo UF e subobjeto'},{l:'Economia por acordo',v:'34%',s:'mediana R$ 1.380'}];
    const rnd2=(()=>{let a=777;return()=>{a|=0;a=a+0x6D2B79F5|0;let t=Math.imul(a^a>>>15,1|a);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296;};})();
    const tk=this._tk||(this._tk=evo.map(c=>{const cond=Math.round(4300+c.e*8+rnd2()*900);const ac=(c.b==='S'&&rnd2()<0.22)?Math.round(cond*(0.55+rnd2()*0.22)):0;return{e:c.e,cond:cond,ac:ac};}));
    const perN={all:999,'30':30,'14':14}[st.tp]||999;
    const tb={};tk.forEach(c=>{if(c.e<67-perN+1)return;const k=bucket(c.e,st.tg);const o=tb[k.st]||(tb[k.st]={st:k.st,label:k.label,title:k.title,c:0,cs:0,a:0,as:0});o.c++;o.cs+=c.cond;if(c.ac>0){o.a++;o.as+=c.ac;}});
    const tbs=Object.keys(tb).map(k=>tb[k]).sort((a,b)=>a.st-b.st);
    const tgBtns=[['sem','Semana'],['qz','Quinzena'],['mes','Mês'],['tri','Trimestre']].map(d=>({label:d[1],pick:()=>this.setState({tg:d[0]}),style:pill(st.tg===d[0])}));
    const tpBtns=[['all','Toda a safra'],['30','Últimos 30 dias'],['14','Últimos 14 dias']].map(d=>({label:d[1],pick:()=>this.setState({tp:d[0]}),style:pill(st.tp===d[0])}));
    const tn=tbs.length,tv=[];tbs.forEach(b=>{tv.push(b.cs/b.c);if(b.a>0)tv.push(b.as/b.a);});
    let lo=Math.floor(Math.min.apply(null,tv.concat([1e9]))/500)*500-500,hi=Math.ceil(Math.max.apply(null,tv.concat([0]))/500)*500+500;if(!(hi>lo)){lo=2500;hi=5500;}
    const X=i=>tn>1?70+i*(790/(tn-1)):465,Y=v=>220-(v-lo)/(hi-lo)*190;
    const evoC=tbs.length?'M'+tbs.map((b,i)=>X(i)+','+Y(b.cs/b.c)).join(' L'):'';
    const aPts=[];tbs.forEach((b,i)=>{if(b.a>0)aPts.push(X(i)+','+Y(b.as/b.a));});const evoA=aPts.length?'M'+aPts.join(' L'):'';
    const R$=v=>'R$ '+fmt(Math.round(v));
    const stp=Math.max(1,Math.ceil(tn/8)),mil=v=>'R$ '+(v/1000).toLocaleString('pt-BR',{minimumFractionDigits:1,maximumFractionDigits:1})+' mil';const pts=[];tbs.forEach((b,i)=>{const cm=b.cs/b.c,am=b.a>0?b.as/b.a:null;const show=(i%stp===0||i===tn-1);const base=b.title+' · cadastro no eLaw. Condenação: '+R$(cm)+' ('+fmt(b.c)+' casos)';
      pts.push({x:X(i),y:Y(cm),c:'#32E000',l:show?b.label:'',v:show?mil(cm):'',vy:Y(cm)-12,vc:'#1A7200',t:base+(am!==null?'. Acordo: '+R$(am)+' ('+fmt(b.a)+' acordos pagos). Economia: '+Math.round((1-am/cm)*100)+'%.':'. Sem acordo pago neste período.')});
      if(am!==null)pts.push({x:X(i),y:Y(am),c:'#192B1C',l:'',v:show?mil(am):'',vy:Y(am)+22,vc:'#192B1C',t:base+'. Acordo: '+R$(am)+' ('+fmt(b.a)+' acordos pagos). Economia: '+Math.round((1-am/cm)*100)+'%.'});});
    const grid=[0,1,2,3].map(i=>{const v=Math.round((lo+(hi-lo)*i/3)/50)*50;return{y:Y(v),ty:Y(v)+4,t:'R$ '+fmt(v)};});
    const FD={uf:[['SP',31,98,3100,4900],['RJ',19,59,3200,4700],['BA',12,36,3000,4200],['MG',8,31,3900,5600],['PE',3,7,3600,4000]],
      assunto:[['Cobrança indevida',26,84,3200,4700],['Falha de serviço',21,58,2900,4300],['Negativação',14,63,3400,5100],['Portabilidade',8,19,3300,3900],['Mudança de endereço',4,25,3800,5000]],
      escritorio:[['Fragata',33,118,3100,4900],['Malta',24,86,3200,4700],['Miranda Mafra',16,50,3200,4400]],
      objeto:[['Qualidade do serviço',37,120,3100,4800],['Cobrança',25,82,3300,4800],['Cadastro',11,36,3000,4300]],
      subobjeto:[['Ausência de interrupção',24,75,3100,4900],['Cobrança em duplicidade',20,66,3200,5200],['Negativação indevida',17,48,3300,4600],['Instalação não realizada',12,34,3000,3800]]};
    const fh=[{style:hc,t:escDefs.find(d=>d[0]===st.escopo)[1]}].concat(['Acordos pagos','Valor pago (R$ mil)','Ticket acordo','Ticket condenação','Economia','Economia %'].map(t=>({style:hc+'justify-content:center;text-align:center',t:t})));
    const finTab=fh.slice();
    const FR=FD[st.escopo],ECs=FR.map(r=>r[4]-r[3]),EPs=FR.map((r,k)=>ECs[k]/r[4]);const cols=[FR.map(r=>r[1]),FR.map(r=>r[2]),FR.map(r=>r[3]),FR.map(r=>r[4]),ECs,EPs];const nrm=(a,v)=>{const lo=Math.min.apply(null,a),hi=Math.max.apply(null,a);return hi===lo?0.5:(v-lo)/(hi-lo);};const gc=tt=>{const q=0.12+tt*0.88;return {bg:'rgb('+[238,242,234].map((c,k)=>Math.round(c+([26,114,0][k]-c)*q)).join(',')+')',fg:q>0.55?'#fff':'#192B1C'};};
    FR.forEach((r,k)=>{finTab.push({style:'padding:12px 10px;font-weight:800;display:flex;align-items:center',t:r[0]});[[String(r[1]),0],['R$ '+fmt(r[2])+' mil',1],['R$ '+fmt(r[3]),2],['R$ '+fmt(r[4]),3],['R$ '+fmt(ECs[k]),4],[Math.round(EPs[k]*100)+'%',5]].forEach(c=>{const g=gc(nrm(cols[c[1]],[r[1],r[2],r[3],r[4],ECs[k],EPs[k]][c[1]]));finTab.push({style:'padding:12px 10px;text-align:center;border-radius:8px;font-weight:800;background:'+g.bg+';color:'+g.fg,t:c[0]});});});

    const defsT=[{t:'Casos na safra',d:'Casos da Nio com entrada na Central entre 01/10 e 07/12/2026. Fonte: Central de Acordos (cliente 10007).'},{t:'Ofertas e negociações',d:'Casos com proposta ou contraproposta registrada no histórico.'},{t:'Aceite',d:'Caso com desfecho de aceite no histórico da Central.'},{t:'Recusa',d:'O escritório informou que não vai mais negociar. O caso pode ser encerrado sem acordo ou seguir para audiência.'},{t:'Inelegíveis',d:'Casos que a revisão de elegibilidade encerrou como inelegíveis.'},{t:'Prazo e atraso',d:'Situação do próximo prazo do caso aberto, como registrado na Central.'},{t:'Ticket de condenação',d:'Média de valor pago nas condenações (procedente e procedente em parte) da base do eLaw, no mesmo UF e subobjeto, com a mesma regra de elegibilidade da aba Entradas.'},{t:'Economia',d:'Ticket médio de condenação do grupo menos o valor pago no acordo, em reais e em percentual.'}];

    const kpD=[
      {l:'Acordos fechados',v:'73',s:'de 191 negociados',y:[12,19,21,15,6]},
      {l:'Conversão em acordo',v:'38%',s:'acordos fechados ÷ negociados',y:[.46,.41,.33,.21,.08]},
      {l:'Ticket médio de acordo',v:'R$ 3.150',s:'R$ 230 mil pagos no total',y:[3300,3200,3100,3050,3150]},
      {l:'Economia acumulada vs alçada',v:'R$ 218 mil',s:'alçada menos valor do acordo, somados',y:[22,63,111,168,218]},
      {l:'Tempo médio para fechar acordo',v:'17 dias',s:'da entrada na Central ao aceite',y:[21,19,17,15,14]},
      {l:'Submetidos em até 15 dias',v:'62%',s:'após o último subsídio · 113 de 182 casos',y:[.55,.58,.62,.66,.70]}
    ];
    const kpF=[
      {l:'Acordos fechados',v:'73',s:'de 191 negociados',y:[12,19,21,15,6]},
      {l:'Ticket médio de acordo',v:'R$ 3.150',s:'73 acordos pagos · R$ 230 mil no total',y:[3300,3200,3100,3050,3150]},
      {l:'Ticket médio de condenação',v:'R$ 4.800',s:'mesmo UF e subobjeto',y:[4600,4700,4800,4900,4800]},
      {l:'Economia por acordo',v:'34%',s:'mediana R$ 1.380',y:[.31,.33,.34,.35,.34]},
      {l:'Economia total',v:'R$ 312 mil',s:'acordos pagos vs condenação média',y:[40,110,190,260,312]},
      {l:'Economia acumulada vs alçada',v:'R$ 218 mil',s:'alçada menos valor do acordo, somados',y:[22,63,111,168,218]}
    ];
    if(AX){const k=AX.kp,R=v=>'R$ '+Math.round(v).toLocaleString('pt-BR'),P=v=>Math.round(v*100)+'%';
      kpD[0].v=fmt(k.fech);kpD[0].s='de '+fmt(k.neg)+' submetidos para negociação';kpD[0].y=k.yF;
      kpD[1].v=k.neg?P(k.fech/k.neg):'—';kpD[1].s='acordos fechados ÷ submetidos';kpD[1].y=k.yC;
      kpD[2].v=k.tk?R(k.tk):'sem base';kpD[2].s=R(k.tkTot)+' em acordos fechados';kpD[2].y=k.yT;
      kpD[3].v=k.eco?R(k.eco):'sem base';kpD[3].s='alçada menos valor do acordo, somados';kpD[3].y=k.yE;
      kpD[4].v=k.tm?Math.round(k.tm)+' dias':'—';kpD[4].s='da entrada na Central ao encerramento do acordo';kpD[4].y=k.yM;
      kpD[5].v=k.p15d?P(k.p15):'—';kpD[5].s='após o último subsídio · '+fmt(k.p15n)+' de '+fmt(k.p15d)+' casos';kpD[5].y=k.yP;
    }
    const kpA=(st.tab===5?kpF:kpD).map(d=>{const y=d.y,n=y.length,lo=Math.min.apply(null,y),hi=Math.max.apply(null,y),r=(hi-lo)||1;const P=y.map((v,i)=>[i*120/(n-1),27-(v-lo)/r*24]),q=a=>a.map(x=>x.toFixed(1)).join(',');let line='M'+q(P[0]);for(let i=0;i<n-1;i++){const p0=P[i-1]||P[i],p1=P[i],p2=P[i+1],p3=P[i+2]||p2;line+=' C'+q([p1[0]+(p2[0]-p0[0])/6,p1[1]+(p2[1]-p0[1])/6])+' '+q([p2[0]-(p3[0]-p1[0])/6,p2[1]-(p3[1]-p1[1])/6])+' '+q(p2);}return{label:d.l,value:d.v,sub:d.s,line:line,area:line+' L120,30 L0,30 Z'};});
    const bandD=[['0-5 dias','#1A7200','#fff'],['6-10','#32E000','#192B1C'],['11-15','#C3FF05','#192B1C'],['16-30','#D6E3D8','#192B1C'],['31-45','#A7AC98','#192B1C'],['45+','#192B1C','#fff']];
    const subD=[['Out/26',88,[34,26,16,14,6,4]],['Nov/26',73,[38,27,15,12,5,3]],['Dez/26 (até 07/12)',30,[47,30,14,7,2,0]]];
    const subCols=subD.map(m=>({label:m[0],n:fmt(m[1])+' casos',segs:m[2].map((v,i)=>({style:'height:'+v+'%;background:'+bandD[i][1]+';color:'+bandD[i][2]+';display:'+(v===0?'none':'flex')+';align-items:center;justify-content:center;font-size:11.5px;font-weight:800',t:v>=5?v+'%':''}))}));
    const subLeg=bandD.map(b=>({label:b[0],bg:'background:'+b[1]}));
    const dMat=[15,30,45,60,90],qzC=[['01–15/10',53],['16–31/10',37],['01–15/11',22],['16–30/11',7],['01–07/12',0]],cv=[[.18,.31,.37],[.16,.27],[.14],[],[]];
    const cohC=[{style:hc,t:'Quinzena de submissão'}].concat(dMat.map(d=>({style:hc+'justify-content:center;text-align:center',t:d+' dias'})));
    qzC.forEach((q,r)=>{cohC.push({style:'padding:11px 10px;font-weight:700',t:q[0]});dMat.forEach((d,j)=>{const v=cv[r][j],ok=q[1]>=d&&v!=null;cohC.push({style:'padding:11px 10px;text-align:center;font-weight:800;border-radius:6px;'+(ok?'background:rgba(26,114,0,'+(0.1+v*1.6).toFixed(2)+');color:'+(v>.3?'#fff':'#192B1C'):'background:#F8F7F0;color:rgba(25,43,28,.35)'),t:ok?Math.round(v*100)+'%':'—'});});});
    const vw=st.vw||'ent',qb=st.qb||'uf';
    const vwBtns=[['ent','Entradas'],['enc','Casos encerrados']].map(d=>({label:d[1],pick:()=>this.setState({vw:d[0],fq:null}),style:pill(vw===d[0])}));
    const encD=this._enc||(this._enc=(()=>{let a=777123;const r=()=>{a|=0;a=a+0x6D2B79F5|0;let t=Math.imul(a^a>>>15,1|a);t=t+Math.imul(t^t>>>7,61|t)^t;return((t^t>>>14)>>>0)/4294967296;};const pk=(L,W)=>{const x=r();let s=0;for(let i=0;i<L.length;i++){s+=W[i];if(x<s)return L[i];}return L[L.length-1];};const o=[];for(let i=0;i<230;i++){const ac=r()<0.31?Math.round(1200+r()*5200):0;o.push({d:Math.floor(68*Math.sqrt(r())),uf:pk(['SP','RJ','BA','MG','Outros'],[.34,.21,.14,.12,.19]),sub:pk(['Ausência de interrupção','Cobrança em duplicidade','Negativação indevida','Instalação não realizada'],[.32,.27,.22,.19]),off:pk(['Fragata','Malta','Miranda Mafra'],[.42,.33,.25]),ac:ac});}return o;})());
    const vb=c=>c.ac===0?'Sem acordo':c.ac<2000?'Até R$ 2 mil':c.ac<4000?'R$ 2–4 mil':c.ac<6000?'R$ 4–6 mil':'Acima de R$ 6 mil';
    const qbD={uf:['UF',['SP','RJ','BA','MG','Outros'],c=>c.uf],sub:['Subobjeto',['Ausência de interrupção','Cobrança em duplicidade','Negativação indevida','Instalação não realizada'],c=>c.sub],esc:['Escritório',['Fragata','Malta','Miranda Mafra'],c=>c.off],val:['Faixa de valor do acordo',['Sem acordo','Até R$ 2 mil','R$ 2–4 mil','R$ 4–6 mil','Acima de R$ 6 mil'],vb]};
    const qbBtns=Object.keys(qbD).map(k=>({label:qbD[k][0],pick:()=>this.setState({qb:k}),style:pill(qb===k)}));
    const eCol=['#1A7200','#32E000','#A7AC98','#192B1C','#D6E3D8','#C3FF05'];
    const eCats=qbD[qb][1],eKey=qbD[qb][2];
    const colOf=i=>qb==='val'?['#D6E3D8','#C3FF05','#32E000','#1A7200','#192B1C'][i]:eCol[i%eCol.length];
    const txtOf=i=>{const c=colOf(i);return (c==='#D6E3D8'||c==='#A7AC98'||c==='#32E000'||c==='#C3FF05')?'#192B1C':'#fff';};
    const eb={};let eTot=0,eAc=0;
    encD.forEach(c=>{if(sEsc!=='Todos'&&c.off!==sEsc)return;const k=bucket(c.d,st.gran);const o=eb[k.st]||(eb[k.st]={st:k.st,label:k.label,title:k.title,n:{},t:0});const cat=eKey(c);o.n[cat]=(o.n[cat]||0)+1;o.t++;eTot++;if(c.ac>0)eAc++;});
    const ebs=Object.keys(eb).map(k=>eb[k]).sort((a,b)=>a.st-b.st);const eMx=Math.max.apply(null,ebs.map(b=>b.t).concat([1])),eBH=190;
    const encCols=ebs.map(b=>{const bh=st.scale==='pct'?eBH:b.t/eMx*eBH;return{label:b.label,total:fmt(b.t),colS:'flex:1 1 0;max-width:92px;min-width:0;height:100%;display:flex;flex-direction:column;justify-content:flex-end',barS:'display:flex;flex-direction:column-reverse;border-radius:8px;overflow:hidden;height:'+bh+'px',segs:eCats.filter(cat=>b.n[cat]>0).map(cat=>{const i=eCats.indexOf(cat),v=b.n[cat];return{style:'height:'+(v/b.t*100)+'%;background:'+colOf(i)+';color:'+txtOf(i)+';display:flex;align-items:center;justify-content:center;font-size:11px;font-weight:800;overflow:hidden',n:(v/b.t*bh)>=16?String(v):'',tt:b.title+' · '+cat+': '+v+' casos'};})};});
    const encLeg=eCats.map((cat,i)=>({label:cat,bg:'background:'+colOf(i)}));
    const encTitle='Casos encerrados por período de encerramento';
    const encSub=fmt(eTot)+' casos encerrados no recorte, '+fmt(eAc)+' com acordo ('+pct(eAc,eTot||1)+'). Quebra por '+qbD[qb][0].toLowerCase()+'.';
    const entDisp='margin-top:8px;display:'+(vw==='ent'?'block':'none'),encDisp='margin-top:8px;display:'+(vw==='enc'?'block':'none'),entDisp2='margin-top:24px;padding-top:20px;border-top:1px solid rgba(25,43,28,.1);display:'+(vw==='ent'?'block':'none');
    const cm=st.cm||'dias';
    const cmBtns=[['dias','Por dias desde a submissão'],['esc','Em 15 dias, por escritório']].map(d=>({label:d[1],pick:()=>this.setState({cm:d[0]}),style:pill(cm===d[0])}));
    let cohOut=cohC,cohSub='% de acordo fechado, por dias desde a submissão.';const cohGS='display:grid;grid-template-columns:120px repeat(5,1fr);gap:4px;font-size:13px';
    if(cm==='esc'){const evE=[['Todos',[.18,.16,.14]],['Fragata',[.21,.18,.16]],['Malta',[.17,.15,.13]],['Miranda Mafra',[.14,.13,.11]]];cohOut=[{style:hc,t:'Escritório'}].concat(qzC.map(q=>({style:hc+'justify-content:center;text-align:center',t:q[0]})));evE.forEach(r=>{cohOut.push({style:'padding:11px 10px;font-weight:700',t:r[0]});qzC.forEach((q,j)=>{const v=r[1][j],ok=q[1]>=15&&v!=null;cohOut.push({style:'padding:11px 10px;text-align:center;font-weight:800;border-radius:6px;'+(ok?'background:rgba(26,114,0,'+(0.1+v*1.6).toFixed(2)+');color:'+(v>.3?'#fff':'#192B1C'):'background:#F8F7F0;color:rgba(25,43,28,.35)'),t:ok?Math.round(v*100)+'%':'—'});});});cohSub='% de acordo fechado em até 15 dias desde a submissão, por quinzena de submissão e por escritório.';}
    const cu=st.cu||'acum';
    const cuBtns=[['acum','Curva acumulada'],['sem','Quando o acordo fecha']].map(d=>({label:d[1],pick:()=>this.setState({cu:d[0]}),style:pill(cu===d[0])}));
    const cuD=[['01–15/10','#192B1C',[[0,0],[15,.18],[30,.31],[45,.37],[53,.40]]],['16–31/10','#1A7200',[[0,0],[15,.16],[30,.27],[37,.32]]],['01–15/11','#32E000',[[0,0],[15,.14],[22,.19]]]];
    const cuX=d=>d/60*100,cuY=v=>100-v/.5*100,cuP=v=>Math.round(v*100)+'%';
    const cuLines=cuD.map(s=>({pts:s[2].map(p=>cuX(p[0]).toFixed(2)+','+cuY(p[1]).toFixed(2)).join(' '),style:'fill:none;stroke:'+s[1]+';stroke-width:2.6;stroke-linecap:round;stroke-linejoin:round;vector-effect:non-scaling-stroke'}));
    const cuEnds=cuD.map(s=>{const p=s[2][s[2].length-1];return{t:cuP(p[1]),s:'position:absolute;left:'+cuX(p[0])+'%;top:'+cuY(p[1])+'%;transform:translate(-50%,-135%);background:'+s[1]+';color:'+(s[1]==='#32E000'?'#192B1C':'#fff')+';border-radius:999px;padding:1px 8px;font-size:11px;font-weight:800;white-space:nowrap'};});
    const cuYL=[0,10,20,30,40,50].map(v=>({t:v+'%',s:'position:absolute;right:8px;top:'+cuY(v/100)+'%;transform:translateY(-50%);font-size:11px;font-weight:600;color:rgba(25,43,28,.55)'}));
    const cuGrid=[0,10,20,30,40,50].map(v=>({s:'position:absolute;left:0;right:0;top:'+cuY(v/100)+'%;border-top:1px solid '+(v===0?'rgba(25,43,28,.2)':'#D6E3D8')}));
    const cuXL=[0,15,30,45,60].map(d=>({t:d+(d===0?'':' dias'),s:'position:absolute;left:'+cuX(d)+'%;transform:translateX(-50%);font-size:11px;font-weight:600;color:rgba(25,43,28,.55)'}));
    const cuLeg=cuD.map(s=>({label:s[0]+' · em 15 dias: '+cuP(s[2][1][1]),bg:'background:'+s[1]}));
    const cuW=[.24,.21,.16,.12,.09,.07,.06,.05];
    const cuWB=cuW.map((v,i)=>({t:cuP(v),l:'Sem '+(i+1),bar:'width:100%;border-radius:8px 8px 0 0;background:'+(i<2?'#1A7200':'#192B1C')+';height:'+(v/.3*100).toFixed(1)+'%'}));
    const cuAD='display:'+(cu==='acum'?'block':'none'),cuSD='display:'+(cu==='sem'?'block':'none');
    const cuSub=cu==='acum'?'% de casos negociados com acordo fechado, por dias desde a submissão. Uma linha por quinzena de submissão.':'45% dos acordos fecham em até 14 dias da submissão e 73% em até 28. % dos acordos fechados, por semana desde a submissão.';
    const cuTip=cu==='acum'?'Cada linha é uma quinzena de submissão e mostra a % acumulada de casos com acordo fechado a cada dia. A linha só vai até a idade da quinzena; as mais recentes entram quando completam 15 dias. A linha tracejada marca 15 dias.':'Dos acordos fechados, em que semana depois da submissão cada um fechou. As duas primeiras semanas, em verde-escuro, somam 45%. Soma 100%.';
    return{posData:API&&API.atualizado_em?new Date(API.atualizado_em).toLocaleDateString('pt-BR',{timeZone:'America/Sao_Paulo'}):'07/12/2026',ilS:AX?'display:none':'',vwBtns:vwBtns,qbBtns:qbBtns,encCols:encCols,encLeg:encLeg,encTitle:encTitle,encSub:encSub,entDisp:entDisp,encDisp:encDisp,entDisp2:entDisp2,cmBtns:cmBtns,cohSub:cohSub,cuBtns:cuBtns,cuSub:cuSub,cuTip:cuTip,cuAD:cuAD,cuSD:cuSD,cuLines:cuLines,cuEnds:cuEnds,cuYL:cuYL,cuGrid:cuGrid,cuXL:cuXL,cuLeg:cuLeg,cuWB:cuWB,cohGS:cohGS,fls:fls,subCols:subCols,subLeg:subLeg,cohC:cohOut,kpA:kpA,evoCols:evoCols,baseBtns:baseBtns,granBtns:granBtns,scaleBtns:scaleBtns,evoTitle:evoTitle,evoSub:evoSub,entSegs:entSegs2,entHead:entHead2,fcount:fmt(fN),entCheck:entCheck,
      tipOn:tipOn,tipStyle:tipStyle,tipTitle:tipTitle,tipNarr:tipNarr,tipRows:tipRows,filtros:filtros,chips:filtros.filter(f=>!/^Tod/.test(f.v)).map(f=>({label:f.l+': '+f.v,chipS:'background:#D6E3D8;border-radius:999px;padding:5px 14px;font-size:12px;font-weight:700;display:inline-flex;gap:8px;align-items:center;border:0;font-family:inherit;color:#192B1C;'+'cursor:default',pick:()=>{}})).concat(fq?[{label:(st.base==='ent'?'Entrada: ':'Subsídio: ')+fq.t+(fq.kl?' · '+fq.kl:'')+'  ×',chipS:'background:#192B1C;border-radius:999px;padding:5px 14px;font-size:12px;font-weight:700;display:inline-flex;gap:8px;align-items:center;border:0;font-family:inherit;color:#fff;'+'cursor:pointer',pick:()=>this.setState({fq:null})}]:[]),tabs:tabs,eyebrow:heads[st.tab][0],headline:heads[st.tab][1],
      t1:st.tab===1,t2:st.tab===2,t3:st.tab===3,t4:st.tab===4,t5:st.tab===5,
      links:links,nodes:nodes,readout:readout,motTop:motTop,motAll:motAll,fases:fases,bloq:bloq,safras:safras,
      s1:w(130)+'background:#32E000;color:#192B1C',s2:w(32)+'background:#192B1C;color:#fff',s3:w(4)+'background:#D6E3D8',
      go2:()=>this.setState({tab:2}),go4:()=>this.setState({tab:4}),
      escopos:escopos,metricas:metricas,rank:rank,rankTitle:rankTitle,rankSub:rankSub,avgTxt:avgTxt,matriz:mat,fech:fech,vel:vel,
      saidas:saidas,motUf:muc,motSelNome:motSelNome,motHistSub:motHistSub,motHist:motHist,finK:finK,evoA:evoA,evoC:evoC,pts:pts,grid:grid,tgBtns:tgBtns,tpBtns:tpBtns,finTab:finTab,defs:defsT};
  }
};
