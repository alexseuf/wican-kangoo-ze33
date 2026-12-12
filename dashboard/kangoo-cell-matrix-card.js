class KangooCellMatrixCard extends HTMLElement {
  constructor(){super();this.attachShadow({mode:'open'});this._nodes=[];}
  setConfig(config){
    if(!Array.isArray(config.entities)||config.entities.length!==96||!config.ecu_entity)throw new Error('96 Zellentitäten und ECU-Status erforderlich');
    this.config=config;
    this.shadowRoot.innerHTML=`<style>
      :host{display:block} ha-card{padding:16px;box-sizing:border-box}
      h2{font-size:20px;font-weight:500;margin:0 0 8px} .status{color:var(--secondary-text-color);font-size:13px;margin:0 0 12px}
      .summary{display:grid;grid-template-columns:repeat(auto-fit,minmax(120px,1fr));gap:8px;margin-bottom:14px}
      .stat{padding:10px;border:1px solid var(--divider-color);border-radius:8px;min-width:0}
      .stat small{display:block;color:var(--secondary-text-color)} .stat strong{font-size:21px;font-weight:600;display:block;margin:4px 0}
      .stat span{font-size:12px;color:var(--secondary-text-color)}
      .matrix{display:grid;grid-template-columns:repeat(12,minmax(0,1fr));gap:5px}
      .cell{min-width:0;border:1px solid transparent;border-radius:6px;min-height:53px;padding:5px 1px;box-sizing:border-box;text-align:center;display:flex;flex-direction:column;justify-content:center;gap:3px;font-variant-numeric:tabular-nums}
      .cell span{font-size:11px;opacity:.85}.cell b{font-size:clamp(11px,1.3vw,15px);font-weight:600;white-space:nowrap}
      .legend{display:flex;align-items:center;gap:8px;flex-wrap:wrap;font-size:12px;color:var(--secondary-text-color);margin:12px 0 0}
      .gradient{width:120px;height:10px;border-radius:5px;background:linear-gradient(90deg,#81b7f4,#a4d8a2,#f4a1a1)}.dot{width:10px;height:10px;background:#a0a0a0;border-radius:3px;display:inline-block}
      .note{font-size:12px;color:var(--secondary-text-color);margin-top:8px}
      @media(max-width:1050px){.matrix{grid-template-columns:repeat(8,minmax(0,1fr))}}
      @media(max-width:600px){ha-card{padding:10px}.matrix{grid-template-columns:repeat(6,minmax(0,1fr))}.cell{min-height:48px}.cell b{font-size:12px}}
      @media(max-width:370px){.matrix{grid-template-columns:repeat(4,minmax(0,1fr))}}
    </style><ha-card><h2>Zellspannungsmatrix</h2><div class="status"></div><div class="summary"></div><div class="matrix"></div><div class="legend"><span>Minimum</span><span class="gradient"></span><span>Maximum</span><span class="dot"></span><span>Nicht verfügbar</span></div><div class="note">Relative Farbskala bei vollständigen 96 Zellwerten; keine Grenzwertbewertung. Empfangsalter maximal 120 s.</div></ha-card>`;
    this._nodes=[];const grid=this.shadowRoot.querySelector('.matrix');
    for(let i=0;i<96;i++){const node=document.createElement('div');node.className='cell';const label=document.createElement('span');label.textContent='Zelle '+String(i+1).padStart(3,'0');const value=document.createElement('b');value.textContent='—';node.append(label,value);grid.append(node);this._nodes.push({node,value});}
    this._stats=[];const summary=this.shadowRoot.querySelector('.summary');for(const name of ['Minimum','Maximum','Differenz','Summe Zellspannungen']){const el=document.createElement('div');el.className='stat';const label=document.createElement('small');label.textContent=name;const val=document.createElement('strong');const sub=document.createElement('span');el.append(label,val,sub);summary.append(el);this._stats.push({val,sub});}
    this.renderValues();
  }
  set hass(hass){this._hass=hass;this.renderValues();}
  connectedCallback(){this._timer=setInterval(()=>this.renderValues(),10000);}
  disconnectedCallback(){clearInterval(this._timer);}
  getCardSize(){return 10;}
  getGridOptions(){return {columns:12,rows:'auto',min_columns:6,min_rows:3};}
  renderValues(){
    if(!this.config||!this._nodes.length)return;
    const h=this._hass;const now=Date.now();const online=h?.states[this.config.ecu_entity]?.state==='on';
    const values=this.config.entities.map(id=>{const s=h?.states[id];const v=Number(s?.state);const age=now-Date.parse(s?.last_reported||s?.last_updated||'');return online&&s&&Number.isFinite(v)&&v>=2&&v<=5&&age>=0&&age<=120000?v:null;});
    const valid=values.filter(v=>v!==null);const complete=valid.length===96;const lo=complete?Math.min(...valid):null;const hi=complete?Math.max(...valid):null;
    const st=this.shadowRoot.querySelector('.status');st.textContent=valid.length+' / 96 Zellspannungen verfügbar'+(!online?' · Fahrzeugdaten nicht aktiv':!complete?' · Datensatz unvollständig':' · Datensatz vollständig');
    const fmt=v=>v.toFixed(3)+' V';const stats=complete?[[fmt(lo),'Zelle '+String(values.indexOf(lo)+1).padStart(3,'0')],[fmt(hi),'Zelle '+String(values.indexOf(hi)+1).padStart(3,'0')],[Math.round((hi-lo)*1000)+' mV','Max. − Min.'],[valid.reduce((a,b)=>a+b,0).toFixed(3)+' V','Aus Einzelwerten berechnet']]:[['—',''],['—',''],['—',''],['—','']];
    this._stats.forEach((s,i)=>{s.val.textContent=stats[i][0];s.sub.textContent=stats[i][1];});
    this._nodes.forEach(({node,value},i)=>{const v=values[i];value.textContent=v===null?'—':v.toFixed(3)+' V';node.style.background=v===null?'var(--secondary-background-color, #e0e0e0)':!complete||hi===lo?'#a4d8a2':`hsl(${v<=(lo+hi)/2?210-180*(v-lo)/(hi-lo):120-240*((v-lo)/(hi-lo)-0.5)},65%,76%)`;node.style.color=v===null?'var(--secondary-text-color)':'#17202a';node.style.borderColor=complete&&lo!==hi&&v===lo?'#1976d2':complete&&lo!==hi&&v===hi?'#c62828':'transparent';node.title='Zelle '+(i+1)+': '+(v===null?'kein aktueller Messwert':fmt(v));});
  }
}
if(!customElements.get('kangoo-cell-matrix-card'))customElements.define('kangoo-cell-matrix-card',KangooCellMatrixCard);
window.customCards=window.customCards||[];window.customCards.push({type:'kangoo-cell-matrix-card',name:'Kangoo Zellspannungsmatrix',description:'96 Einzelzellspannungen mit relativer Farbskala'});
