"""Loopback-only resident service. Token required for effects; no ambient browser authority."""
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
import json
import os
from pathlib import Path
import secrets
import threading
import time
from urllib.parse import urlsplit
from .runtime import Gremlin

PAGE = '''<!doctype html><html><head><meta charset="utf-8"><title>PIE · thought gremlin</title>
<style>body{background:#10151a;color:#dce6ec;font:16px system-ui;max-width:1100px;margin:40px auto;padding:20px}
h1{font-weight:500}small{color:#90a4ae}article{background:#19222b;border:1px solid #32434f;border-radius:12px;padding:20px;margin:18px 0}
pre{white-space:pre-wrap;max-height:400px;overflow:auto}canvas{width:100%;height:180px}b{color:#67ddbd}</style></head>
<body><small>PIE_development · resident build v0.1</small><h1>Thought gremlin</h1>
<p><a href="/habitat" style="color:#67ddbd">Enter the gremlin's habitat →</a></p>
<article id="status">Connecting…</article><article><canvas id="plot" width="1000" height="180"></canvas>
<small>Six activity modes · rolling model-time history</small></article><article><h3>Situation & source returns</h3><pre id="tasks"></pre></article>
<small>Read-only view. Activity, paired traces and connectivity continue without this page. This build has typed task ingress; free-text intent recovery remains open.</small>
<script>async function update(){try{let s=await(await fetch('/state')).json();
document.getElementById('status').textContent=`${s.error||'RUNNING'} · model time ${s.field.t.toFixed(2)} · ${s.field.steps} integration steps · boot ${s.generation}`;
document.getElementById('tasks').textContent=JSON.stringify({tasks:s.tasks,selection:s.last_selection,observations:s.observations},null,2);
let c=document.getElementById('plot'),x=c.getContext('2d'),h=s.history;x.clearRect(0,0,c.width,c.height);
if(h.length>1){let vals=h.flatMap(v=>v.activity),lo=Math.min(...vals),hi=Math.max(...vals),colors=['#67ddbd','#e6b86c','#c393ed','#7caedb','#ed9393','#c0cf72'];
for(let j=0;j<6;j++){x.beginPath();x.strokeStyle=colors[j];h.forEach((v,i)=>{let px=i/(h.length-1)*c.width,py=165-(v.activity[j]-lo)/(hi-lo||1)*150;i?x.lineTo(px,py):x.moveTo(px,py)});x.stroke()}}}
catch(e){document.getElementById('status').textContent='Disconnected · '+e.message}}update();setInterval(update,1500);</script></body></html>'''

HABITAT_PAGE = r'''<!doctype html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>Gremlin habitat · PIE</title><style>
:root{color-scheme:dark;--ink:#dfe8ee;--muted:#94a6b4;--line:#293e4d;--mint:#8be3bc;--amber:#f8c478;--blue:#77b8ee}
*{box-sizing:border-box}body{margin:0;background:#0b1118;color:var(--ink);font:15px system-ui,sans-serif}main{max-width:1280px;margin:auto;padding:32px 28px}header{display:flex;justify-content:space-between;gap:20px;align-items:center}h1{font-weight:550;font-size:32px;margin:5px 0}h2{font-size:17px;font-weight:550;margin:0 0 14px}.eyebrow{color:var(--mint);letter-spacing:2px;font-size:11px;text-transform:uppercase}.muted,small{color:var(--muted)}a{color:var(--muted)}.live{font-size:12px;color:var(--mint);border:1px solid #375a4c;padding:8px 12px;border-radius:20px}.layout{display:grid;grid-template-columns:minmax(0,3fr) minmax(250px,1fr);gap:18px;margin-top:24px}.panel{background:#121e28;border:1px solid var(--line);border-radius:16px;padding:22px;overflow:hidden}.scene{padding:0;background:radial-gradient(ellipse at 50% 70%,#233c44,#111c29 70%)}.scene svg{display:block;width:100%;height:auto}.controls{display:flex;gap:8px;flex-wrap:wrap;margin:14px 0}.controls button{background:#1b2c38;border:1px solid #3a5263;border-radius:8px;color:var(--ink);padding:10px 13px;cursor:pointer;font:inherit;font-size:13px}.controls button:hover{border-color:var(--mint);background:#294337}button:disabled{opacity:.5;cursor:wait}.meter{margin:15px 0}.meter label{display:flex;justify-content:space-between;font-size:13px}.track{height:7px;border-radius:8px;background:#223544;margin-top:8px;overflow:hidden}.fill{height:100%;transition:width .3s;background:var(--mint)}.score{display:grid;grid-template-columns:75px 1fr 46px;gap:9px;align-items:center;margin:11px 0;font-size:12px}.score .track{margin:0;height:5px}.score.selected{color:var(--mint)}.bottom{display:grid;grid-template-columns:1fr 1fr;gap:18px;margin-top:18px}canvas{display:block;width:100%;height:160px}.log{width:100%;border-collapse:collapse;font-size:12px;font-variant-numeric:tabular-nums}.log th{text-align:left;color:var(--muted);font-weight:400}.log td,.log th{padding:9px 6px;border-bottom:1px solid #253744}.scroll{max-height:310px;overflow:auto}.action{font-size:24px;color:var(--mint);text-transform:capitalize;margin:3px 0 10px}.tag{font-size:11px;color:var(--muted);margin-top:15px}.positive{color:var(--mint)}.negative{color:var(--amber)}#fan.blown{animation:spin .65s linear infinite;transform-box:fill-box;transform-origin:center}@keyframes spin{to{transform:rotate(360deg)}}.device{stroke:#405969;transition:stroke .25s,filter .25s}.device.on{stroke:#8be3bc;filter:drop-shadow(0 0 7px #8be3bc66)}.flow{stroke-dasharray:9 9;animation:flow 1s linear infinite}@keyframes flow{to{stroke-dashoffset:-36}}.blink{animation:pulse 2s ease-in-out infinite}@keyframes pulse{50%{opacity:.45}}#message{min-height:20px;color:var(--amber);font-size:13px}.caption{display:flex;justify-content:space-between;padding:16px 22px;border-top:1px solid var(--line);gap:20px;font-size:12px;color:var(--muted)}@media(max-width:850px){.layout,.bottom{grid-template-columns:1fr}main{padding:20px 14px}.scene{order:0}.panel{padding:17px}.scene{padding:0}header{align-items:start}.live{white-space:nowrap}.log{font-size:11px}}
</style></head><body><main><header><div><div class="eyebrow">PIE · a world with consequences</div><h1>The gremlin has a habitat.</h1><div class="muted">Same field. Real simulated costs. Something to meddle with.</div></div><div><div class="live" id="live">Connecting</div><p style="text-align:right;font-size:12px"><a href="/">Source desk ↗</a></p></div></header>
<div class="layout"><section class="panel scene"><svg viewBox="0 0 900 490" role="img" aria-label="Gremlin habitat with a water tank, plant, battery, heater, fan and solar collector">
<defs><linearGradient id="glass" x2="0" y2="1"><stop stop-color="#21394b"/><stop offset="1" stop-color="#162831"/></linearGradient><linearGradient id="watergrad" x2="0" y2="1"><stop stop-color="#73c6fa"/><stop offset="1" stop-color="#3479a3"/></linearGradient><radialGradient id="warm"><stop stop-color="#ffbf6b" stop-opacity=".45"/><stop offset="1" stop-color="#ffbf6b" stop-opacity="0"/></radialGradient><clipPath id="tankclip"><rect x="91" y="217" width="100" height="152" rx="12"/></clipPath></defs>
<path d="M60 395 L840 395 M70 399 L830 448 M830 399 L70 448 M450 395 L450 458" stroke="#2d4756" fill="none"/>
<rect x="50" y="80" width="800" height="316" rx="34" fill="url(#glass)" stroke="#3c5868" stroke-width="2"/>
<path d="M75 96 Q450 25 825 96" fill="none" stroke="#4e6a7d" stroke-width="3"/><path d="M75 114 Q450 47 825 114" fill="none" stroke="#2e4759"/>
<circle id="sun" cx="107" cy="51" r="18" fill="#f8cc7b"/><text x="137" y="56" fill="#b0c1cc" font-size="12" id="weather">Outside</text>
<g id="dev-charge" class="device"><path d="M352 88 L389 29 L526 29 L551 88 Z" fill="#203d57" stroke-width="2"/><path d="M393 32 L372 84 M429 31 L416 85 M466 31 L463 85 M501 31 L513 84 M374 61 L537 61" fill="none" stroke-width="1"/><text x="446" y="18" fill="#a9c0cf" text-anchor="middle" font-size="12">COLLECT</text></g>
<g id="dev-pump" class="device"><rect x="86" y="211" width="110" height="166" rx="18" fill="#112735" stroke-width="2"/><g clip-path="url(#tankclip)"><rect id="tankwater" x="91" y="270" width="100" height="105" fill="url(#watergrad)" opacity=".75"/></g><path d="M104 224 L104 359 M179 224 L179 359" opacity=".45"/><text x="141" y="199" text-anchor="middle" fill="#a7c9df" font-size="12">WATER</text><path d="M198 352 H267 V330 H343" fill="none" stroke-width="9"/><path id="waterpipe" d="M198 352 H267 V330 H343" fill="none" stroke="#75c4ee" stroke-width="3" opacity=".35"/><circle cx="266" cy="351" r="12" fill="#2a4151" stroke-width="2"/></g>
<g id="dev-repair" class="device"><path d="M249 355 L261 359 L256 370" fill="none" stroke-width="3"/><path id="drip" d="M253 378 Q243 394 253 397 Q264 394 253 378" fill="#75c4ee" stroke="none"/></g>
<g id="plant"><path d="M334 322 L351 377 H425 L442 322 Z" fill="#63716b" stroke="#9aa89a"/><path d="M388 322 V239 M387 289 Q350 251 335 278 Q350 301 387 296 M388 268 Q416 231 439 251 Q430 281 388 279 M388 252 Q365 216 386 205 Q407 226 388 252" fill="#7bab7e" stroke="#9fc9a0" stroke-width="2"/></g>
<ellipse id="heatglow" cx="690" cy="321" rx="140" ry="105" fill="url(#warm)" opacity="0"/>
<g id="dev-heat" class="device"><rect x="662" y="290" width="90" height="78" rx="12" fill="#342c29" stroke-width="2"/><path id="heaterbars" d="M680 308 V351 M698 308 V351 M716 308 V351 M734 308 V351" stroke="#9f7160" stroke-width="4"/><text x="705" y="386" fill="#b7b9b6" text-anchor="middle" font-size="12">HEAT</text></g>
<g id="dev-vent" class="device"><rect x="689" y="116" width="76" height="76" rx="15" fill="#162731" stroke-width="2"/><g id="fan"><path d="M727 151 Q691 124 710 128 Q738 126 727 151 Q763 124 754 146 Q748 167 727 151 Q750 186 729 179 Q706 173 727 151 Q692 177 700 156 Q702 139 727 151" fill="#69939c"/><circle cx="727" cy="151" r="6" fill="#a1cad0"/></g></g>
<g id="battery"><rect x="774" y="288" width="50" height="83" rx="8" fill="#102a28" stroke="#47796a" stroke-width="2"/><rect x="786" y="282" width="25" height="6" rx="2" fill="#47796a"/><rect id="batteryfill" x="782" y="310" width="34" height="52" rx="3" fill="#89d9b2"/><path d="M798 307 L788 331 H800 L793 352 L810 325 H799 Z" fill="#173d32"/></g>
<g id="gremlin"><ellipse cx="548" cy="380" rx="47" ry="9" fill="#08121c" opacity=".65"/><path d="M518 292 L490 269 L507 319 Q490 372 531 378 H565 Q601 367 582 319 L601 267 L572 292 Q547 276 518 292" fill="#9b91bd" stroke="#c2bbdc" stroke-width="2"/><path d="M522 369 L512 387 H534 M562 370 L574 387 H551" stroke="#c2bbdc" stroke-width="6" fill="none" stroke-linecap="round"/><ellipse cx="532" cy="321" rx="9" ry="12" fill="#152434"/><ellipse cx="566" cy="321" rx="9" ry="12" fill="#152434"/><circle class="blink" cx="533" cy="319" r="4" fill="#a2f4c5"/><circle class="blink" cx="567" cy="319" r="4" fill="#a2f4c5"/><path d="M535 346 Q548 356 561 344" stroke="#324057" stroke-width="2" fill="none"/><circle cx="548" cy="363" r="5" fill="#a2f4c5"/></g>
<text x="450" y="148" text-anchor="middle" fill="#96b2c1" font-size="11" letter-spacing="2">A SMALL, PERSISTENT WORLD</text><text x="450" y="176" text-anchor="middle" fill="#e4ecf0" font-size="21" id="sceneaction">Waiting for the gremlin</text>
<text x="65" y="465" fill="#7d99a9" font-size="11">Field-driven selection → actuator → changed world → consequence pressure</text>
</svg><div class="caption"><span id="worldclock">Habitat not started</span><span id="identity">Resident identity</span></div></section>
<aside class="panel"><div class="eyebrow">Learning through interaction</div><div class="action" id="action">—</div><div class="muted" id="next">One action every 3 model seconds</div><div id="meters"></div><h2 style="margin-top:25px">The six choices</h2><div id="scores"></div><div class="tag" id="choice-reason">Measured responses, exploration and ongoing field salience.</div></aside></div>
<div class="controls"><button data-cmd="start">Start habitat</button><button data-cmd="cold">Cold snap</button><button data-cmd="hot">Heatwave</button><button data-cmd="clouds">Cloud cover</button><button data-cmd="leak">Spring a leak</button><button data-cmd="clear">Clear weather</button><button id="pause" data-cmd="pause">Pause habitat</button></div><div id="message"></div>
<div class="bottom"><section class="panel"><h2>Body and resources</h2><canvas id="resources" width="900" height="200"></canvas><small>Energy · water · temperature (temperature plotted on a 0–40 °C display scale)</small></section><section class="panel"><h2>Its ongoing activity</h2><canvas id="field" width="900" height="200"></canvas><small id="fieldscale">Six field modes · local vertical scale</small></section></div>
<section class="panel" style="margin-top:18px"><h2>What it has recovered</h2><div id="recovery-summary" class="muted">No learned returns yet.</div><div class="scroll"><table class="log"><thead><tr><th>Port / device</th><th>Observed returns</th><th>Prediction at current context: Δ energy · Δ °C · Δ water · Δ leak</th><th>Support</th></tr></thead><tbody id="models"></tbody></table></div><p id="innovation" class="tag"></p><details><summary>Probe contrasts and unresolved returns</summary><pre id="recovery-evidence" style="white-space:pre-wrap;max-height:280px;overflow:auto"></pre></details><p class="tag">Device names are shown for you. The learner receives numbered ports, four sensor readings and a measured distress readout. Predictions come from actual interventions, with predecessor history retained. Unread is not zero. A surprising outcome prompts comparison; it is not automatically charged to the action.</p></section>
<section class="panel" style="margin-top:18px"><h2>What actually happened</h2><div id="last" class="muted">A completed action will leave its measured return here.</div><div class="scroll" style="margin-top:15px"><table class="log"><thead><tr><th>Time</th><th>Action</th><th>Δ energy</th><th>Δ °C</th><th>Δ water</th><th>Outcome*</th><th>Prediction mismatch</th></tr></thead><tbody id="returns"></tbody></table></div><p class="tag">* Outcome = decrease in the declared habitat-deficit cost. It can be negative. The body rules, sensor/action bindings and cost are explicit engineering choices. The original paired-trace field equations continue unchanged.</p></section><p class="muted" style="font-size:12px">The habitat and the gremlin continue while this page is closed. Pausing the habitat leaves its underlying field running. Source proposals remain at the <a href="/">source desk</a>.</p></main>
<script>const TOKEN=__HABITAT_TOKEN__;let latest=null;const $=id=>document.getElementById(id),colors=['#8be3bc','#77b8ee','#f8c478','#c393ed','#ed9393','#c0cf72'];const fmt=(v,n=1)=>Number(v).toFixed(n),sign=v=>(v>=0?'+':'')+fmt(v);function plot(id,series,lo,hi){const c=$(id),x=c.getContext('2d');x.clearRect(0,0,c.width,c.height);x.strokeStyle='#2c4050';for(let k=1;k<4;k++){let y=k*c.height/4;x.beginPath();x.moveTo(0,y);x.lineTo(c.width,y);x.stroke()}series.forEach((line,j)=>{if(line.length<2)return;x.strokeStyle=colors[j];x.lineWidth=2;x.beginPath();line.forEach((v,i)=>{let px=i/(line.length-1)*c.width,py=c.height-12-(v-lo)/(hi-lo||1)*(c.height-24);i?x.lineTo(px,py):x.moveTo(px,py)});x.stroke()})}
function textCell(row,value,cl=''){let c=document.createElement('td');c.textContent=value;c.className=cl;row.append(c)}
async function command(name){$('message').textContent='';try{const r=await fetch('/habitat/command',{method:'POST',headers:{'Content-Type':'application/json','Authorization':'Bearer '+TOKEN},body:JSON.stringify({command:name})});const v=await r.json();if(!r.ok)throw Error(v.error||r.status);await update()}catch(e){$('message').textContent=e.message}}
document.querySelectorAll('[data-cmd]').forEach(b=>b.onclick=()=>command(b.dataset.cmd));
async function update(){try{const r=await fetch('/state');if(!r.ok)throw Error(r.status);const s=await r.json(),h=s.habitat;latest=s;$('live').textContent=s.error?'FAULT · '+s.error:'RESIDENT RUNNING · boot '+s.generation;$('identity').textContent=s.identity.slice(0,12)+' · field '+fmt(s.field.t)+' s';document.querySelector('[data-cmd="start"]').hidden=!!h;
let history=s.history||[],vals=history.flatMap(v=>v.activity),lo=vals.length?Math.min(...vals):0,hi=vals.length?Math.max(...vals):1;plot('field',Array.from({length:6},(_,j)=>history.map(v=>v.activity[j])),lo,hi);$('fieldscale').textContent='Six field modes · local scale '+lo.toPrecision(4)+' to '+hi.toPrecision(4);
if(!h)return;$('action').textContent=h.paused?'Paused':h.active;$('sceneaction').textContent=h.paused?'Habitat paused':({charge:'Collecting energy',heat:'Running the heater',vent:'Opening the vent',pump:'Pumping water',repair:'Repairing the leak',rest:'Leaving things alone'}[h.active]);$('next').textContent=h.decisions+' decisions · '+fmt(h.remaining)+' s left in action';$('worldclock').textContent='Habitat '+fmt(h.t)+' s · '+(h.paused?'paused':'live');$('weather').textContent='Outside '+fmt(h.ambient)+' °C · sunlight '+fmt(h.sun*100,0)+'%';$('sun').style.opacity=.15+.85*h.sun;
$('meters').replaceChildren();[['Energy',h.energy,100,'#8be3bc',fmt(h.energy)+' / 100'],['Water',h.water,100,'#77b8ee',fmt(h.water)+' / 100'],['Temperature',h.temperature,40,'#f8c478',fmt(h.temperature)+' °C'],['Leak',h.leak,1.5,'#c393ed',fmt(h.leak,2)+' / s']].forEach(([name,v,max,color,label])=>{let d=document.createElement('div');d.className='meter';let l=document.createElement('label'),a=document.createElement('span'),b=document.createElement('span');a.textContent=name;b.textContent=label;l.append(a,b);let tr=document.createElement('div'),f=document.createElement('div');tr.className='track';f.className='fill';f.style.width=Math.max(0,Math.min(100,v/max*100))+'%';f.style.background=color;tr.append(f);d.append(l,tr);$('meters').append(d)});
const recovery=s.recovery,choice=h.pending?.recovery_decision||recovery?.last_choice,scores=choice?.candidates?.map(c=>c.score)||h.scores;$('scores').replaceChildren();let min=Math.min(...scores),max=Math.max(...scores);h.actions.forEach((a,i)=>{let row=document.createElement('div');row.className='score'+(a===h.active?' selected':'');let label=document.createElement('span'),tr=document.createElement('div'),f=document.createElement('div'),n=document.createElement('span');label.textContent=a;tr.className='track';f.className='fill';f.style.width=(10+90*(scores[i]-min)/(max-min||1))+'%';f.style.opacity=a===h.active?1:.35;tr.append(f);n.textContent=fmt(scores[i],3);row.append(label,tr,n);$('scores').append(row)});$('choice-reason').textContent=choice?'Selection: '+choice.reason.replaceAll('_',' ')+' · scores combine learned response, exploration and field salience.':'Legacy action completing; new model starts without oracle evidence.';
if(recovery){$('recovery-summary').textContent=recovery.samples+' admitted returns · '+recovery.unexplained+' unexplained · '+recovery.recent_contrasts.length+' recent probe contrasts · '+recovery.revisions.length+' recent relation revisions';$('models').replaceChildren();(choice?.candidates||[]).forEach(c=>{let row=document.createElement('tr'),m=c.model;textCell(row,c.port+' / '+h.actions[c.port]);textCell(row,m.count);textCell(row,m.delta?m.delta.map((v,i)=>sign(v)+' ± '+fmt(m.uncertainty[i],3)).join(' · '):'unread');textCell(row,m.status+' · rank '+m.rank+'/'+(m.rank+m.nullity));$('models').append(row)});let v=recovery.last_return;$('innovation').textContent=v?'Last measured return: '+v.status+' · '+v.model_write+' · total outcome '+sign(v.actual_outcome)+' · conditional expected gain '+(v.conditional_expected_gain===null?'unresolved':sign(v.conditional_expected_gain))+'. '+(v.obligation||''):'';$('recovery-evidence').textContent=JSON.stringify({contrasts:recovery.recent_contrasts,residue:recovery.recent_residue,revisions:recovery.revisions},null,2)}
['charge','heat','vent','pump','repair'].forEach(a=>$('dev-'+a).classList.toggle('on',a===h.active&&!h.paused));$('fan').classList.toggle('blown',h.active==='vent'&&!h.paused);$('waterpipe').classList.toggle('flow',h.active==='pump'&&!h.paused);$('waterpipe').style.opacity=h.active==='pump'?1:.3;$('heatglow').style.opacity=h.active==='heat'&&!h.paused?.8:0;$('heaterbars').style.stroke=h.active==='heat'?'#f5bd78':'#9f7160';$('tankwater').setAttribute('y',369-152*h.water/100);$('tankwater').setAttribute('height',152*h.water/100);$('batteryfill').setAttribute('y',363-66*h.energy/100);$('batteryfill').setAttribute('height',66*h.energy/100);$('drip').style.opacity=Math.min(1,h.leak/.4);$('plant').style.opacity=.4+.6*Math.min(1,h.water/40);$('pause').textContent=h.paused?'Resume habitat':'Pause habitat';$('pause').dataset.cmd=h.paused?'resume':'pause';plot('resources',[h.history.map(v=>v.energy),h.history.map(v=>v.water),h.history.map(v=>v.temperature/40*100)],0,100);
$('returns').replaceChildren();h.returns.slice(-30).reverse().forEach(v=>{let row=document.createElement('tr');textCell(row,fmt(v.finished));textCell(row,v.action);v.delta.slice(0,3).forEach(n=>textCell(row,sign(n)));textCell(row,sign(v.outcome),v.outcome>=0?'positive':'negative');textCell(row,v.prediction_residual?Math.max(...v.prediction_residual.map(Math.abs)).toExponential(1):'unread');$('returns').append(row)});let last=h.returns.at(-1);if(last)$('last').textContent=last.action+' returned: energy '+sign(last.delta[0])+', temperature '+sign(last.delta[1])+' °C, water '+sign(last.delta[2])+'.';
}catch(e){$('live').textContent='DISCONNECTED';$('message').textContent=e.message}}update();setInterval(update,1000);</script></body></html>'''

# The same dashboard can read the frozen v1 or the context-aware successor.
HABITAT_PAGE=HABITAT_PAGE.replace("<h2>What it has recovered</h2>",
    '<h2>What it has recovered</h2><p id="context-plan" class="muted"></p><p id="context-support" class="tag"></p>',1)
HABITAT_PAGE=HABITAT_PAGE.replace("$('returns').replaceChildren();",r'''
if(s.recovery?.version===2){const cr=s.recovery,p=cr.last_plan;
$('context-plan').textContent=p?'Current sequence hypothesis: '+p.sequence.map(i=>h.actions[i]).join(' → ')+' · predicted final distress '+(p.cost===null?'unread':fmt(p.cost,3))+'.':'';
$('context-support').textContent='Learned forecast, not simulator foresight. Each unchecked port is revisited after about '+cr.max_revisit+' decisions. Current ages: '+cr.coverage_age.join(', ')+'. Range projections use observed values; they are not declared physical limits.';
$('recovery-summary').textContent=cr.samples+' retained observations · '+cr.unexplained+' active prediction questions · '+cr.retained_innovation_count+' retained unexplained returns';
if(cr.last_return){const v=cr.last_return;$('innovation').textContent='Latest single-action outcome: '+sign(v.actual_outcome)+' · '+v.status+' · '+v.model_write+'. Planned gain: '+(v.conditional_expected_gain===null?'unresolved':sign(v.conditional_expected_gain))+' over '+(v.value_horizon_actions||1)+' action(s). Those are different horizons.'}
$('recovery-evidence').textContent=JSON.stringify({plan:cr.last_plan,contextReturns:cr.context_returns,obligations:cr.predictive_obligations,rangeProjection:cr.last_return?.range_projection,import:cr.import_record},null,2)}
$('returns').replaceChildren();''',1)


def serve(directory, source_root, port=28741, *, packet_bridge=None,
          packet_bridge_url=None, packet_bridge_token_file=None):
    if not 1024 <= port <= 65535:
        raise ValueError("invalid unprivileged port")
    directory=Path(directory).resolve()
    directory.mkdir(parents=True,exist_ok=True)
    # OS-held lock is released even after an unclean process death.
    lock_file=(directory/"resident.lock").open("a+b")
    lock_file.seek(0)
    if os.name == "nt":
        import msvcrt
        if lock_file.read(1)==b"":
            lock_file.write(b"0"); lock_file.flush()
        lock_file.seek(0)
        msvcrt.locking(lock_file.fileno(),msvcrt.LK_NBLCK,1)
    else:
        import fcntl
        fcntl.flock(lock_file,fcntl.LOCK_EX|fcntl.LOCK_NB)
    runtime=Gremlin(directory,source_root,packet_bridge=packet_bridge,
                    packet_bridge_url=packet_bridge_url,packet_bridge_token_file=packet_bridge_token_file)
    token=secrets.token_urlsafe(32)
    habitat_token=secrets.token_urlsafe(32)
    token_path=directory/"access_token.txt"
    token_path.write_text(token,encoding="utf-8")
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *_):
            pass
        def respond(self, code, value, html=False):
            body=value.encode() if html else json.dumps(value,allow_nan=False).encode()
            self.send_response(code)
            self.send_header("Content-Type","text/html; charset=utf-8" if html else "application/json")
            self.send_header("Content-Length",str(len(body)))
            self.send_header("Cache-Control","no-store")
            self.send_header("X-Content-Type-Options","nosniff")
            self.send_header("Content-Security-Policy","default-src 'self'; script-src 'unsafe-inline'; style-src 'unsafe-inline'; frame-ancestors 'none'")
            self.end_headers()
            self.wfile.write(body)
        def allowed_host(self):
            return self.headers.get("Host") in (f"127.0.0.1:{port}",f"localhost:{port}")
        def do_GET(self):
            if not self.allowed_host():
                return self.respond(403,{"error":"loopback host required"})
            path=urlsplit(self.path).path
            if path=="/":
                return self.respond(200,PAGE,True)
            if path=="/habitat":
                return self.respond(200,HABITAT_PAGE.replace("__HABITAT_TOKEN__",json.dumps(habitat_token)),True)
            if path=="/health":
                return self.respond(200,{"identity":runtime.identity,"pid":os.getpid(),"generation":runtime.generation,
                                        "error":runtime.error,"model_time":runtime.field.t,"cpu_seconds":time.process_time(),
                                        "schema":runtime.VERSION,"recovery_version":runtime.recovery.VERSION if runtime.recovery else None,
                                        "implementation":runtime.implementation})
            if path=="/state":
                return self.respond(200,runtime.snapshot())
            if path=="/packets":
                if self.headers.get("Origin") or self.headers.get("Authorization")!="Bearer "+token:
                    return self.respond(403,{"error":"local bearer token required for packet records"})
                return self.respond(200,runtime.packet_status())
            if path=="/recovery/null":
                with runtime.lock:
                    value=runtime.recovery.null_witness() if runtime.recovery else {"status":"UNREAD","reason":"No interaction recovery resident"}
                return self.respond(200,value)
            self.respond(404,{"error":"unknown endpoint"})
        def do_POST(self):
            path=urlsplit(self.path).path
            # A separate page capability admits only the finite simulated-world
            # command set. It grants no source, file, pressure or stop authority.
            if path=="/habitat/command":
                origins=(None,f"http://127.0.0.1:{port}",f"http://localhost:{port}")
                bearer=self.headers.get("Authorization")
                if (not self.allowed_host() or self.headers.get("Origin") not in origins or
                    bearer not in ("Bearer "+habitat_token,"Bearer "+token)):
                    return self.respond(403,{"error":"local habitat capability required"})
                try:
                    length=int(self.headers.get("Content-Length","0"))
                    if not 0<length<=512: raise ValueError("small command object required")
                    data=json.loads(self.rfile.read(length))
                    if not isinstance(data,dict) or set(data)!={"command"}: raise ValueError("command only")
                    runtime.habitat_command(data["command"])
                    return self.respond(200,{"accepted":True})
                except (ValueError,KeyError,TypeError) as exc:
                    return self.respond(400,{"error":str(exc)})
            if not self.allowed_host() or self.headers.get("Origin") or self.headers.get("Authorization")!="Bearer "+token:
                return self.respond(403,{"error":"local bearer token required; browser-origin effects refused"})
            try:
                length=int(self.headers.get("Content-Length","0"))
                if not 0<length<=128_000:
                    raise ValueError("body must be 1..128000 bytes")
                data=json.loads(self.rfile.read(length))
                if not isinstance(data,dict):
                    raise ValueError("object required")
                path=urlsplit(self.path).path
                if path=="/pressure":
                    runtime.pressure(data["vector"],data.get("origin","local caller"))
                elif path=="/task":
                    return self.respond(200,{"task_id":runtime.add_task(data)})
                elif path=="/observation":
                    runtime.observe(data)
                elif path=="/checkpoint":
                    runtime.checkpoint()
                elif path=="/packets/generate":
                    return self.respond(200,runtime.generate_packet(data))
                elif path=="/packets/continue":
                    return self.respond(200,runtime.continue_packet(data))
                elif path=="/stop":
                    self.respond(200,{"stopping":True,"identity":runtime.identity})
                    threading.Thread(target=server.shutdown,daemon=True).start()
                    return
                else:
                    return self.respond(404,{"error":"unknown endpoint"})
                self.respond(200,{"accepted":True})
            except (ValueError,KeyError,TypeError,OSError,RuntimeError) as exc:
                self.respond(400,{"error":str(exc)})
    try:
        server=ThreadingHTTPServer(("127.0.0.1",port),Handler)
        server.daemon_threads=True
        (directory/"service.json").write_text(json.dumps({"pid":os.getpid(),"url":f"http://127.0.0.1:{port}",
            "identity":runtime.identity,"generation":runtime.generation,"source_root":str(runtime.root)},indent=2),encoding="utf-8")
        runtime.start()
        print(json.dumps({"started":True,"pid":os.getpid(),"port":port,"identity":runtime.identity}),flush=True)
        server.serve_forever(poll_interval=.1)
    finally:
        runtime.close()
        if "server" in locals():
            server.server_close()
        lock_file.close()

