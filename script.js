'use strict';
const $ = id => document.getElementById(id);
const escapeHTML = val => String(val ?? '—').replace(/[&<>"']/g, c => ({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const dateText = stamp => new Date(stamp*1000).toLocaleString();
let snapshot = null, prefInitialized = false;
async function send(path, data={}) {
  try {
    const r = await fetch('/api/'+path,{method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify(data)});
    const result = await r.json();
    if (!r.ok) throw Error(result.error || 'Unable to complete request');
    $('toast').textContent = result.message || 'Changes saved successfully.';
    await refresh();
  } catch(e) { $('toast').textContent = e.message; }
}
function showSites() {
  if (!snapshot) return;
  const keyword = $('search').value.trim().toLowerCase(), filter = $('status').value;
  const rows = snapshot.sites.filter(site => {
    if (!(site.name+' '+site.url).toLowerCase().includes(keyword)) return false;
    const state = !site.enabled ? 'paused' : !site.last ? 'pending' : site.last.healthy ? 'healthy' : 'failed';
    return filter==='all' || state===filter;
  });
  $('targetsBody').innerHTML = rows.map(site => {
    const state = !site.enabled ? 'Paused' : !site.last ? 'Pending' : site.last.healthy ? 'Healthy' : 'Failing';
    const cls = state==='Healthy' ? 'ok' : state==='Failing' ? 'bad' : 'idle';
    const ssl = site.last?.tls_days;
    return `<tr><td><strong>${escapeHTML(site.name)}</strong><small>${escapeHTML(site.url)}</small><small>${escapeHTML(site.last?.ip || '')}</small></td><td><span class="chip ${cls}">${state}</span><small>${escapeHTML(site.last?.http_code ?? '')}</small></td><td>${site.uptime === null ? '—' : site.uptime+'%'}</td><td>${site.avg_ms ?? '—'} / ${site.p95_ms ?? '—'} ms</td><td>${ssl===null || ssl===undefined ? '—' : ssl+' days'}</td><td><span class="health">${site.score ?? '—'}</span>/100</td><td class="tools"><button data-action="toggle" data-id="${site.id}">${site.enabled?'Pause':'Resume'}</button><button data-action="delete" data-id="${site.id}">Remove</button></td></tr>`;
  }).join('') || '<tr><td colspan="7" class="empty">No matching websites</td></tr>';
}
function render(data) {
  snapshot=data;
  const sites=data.sites, checks=data.checks, active=sites.filter(s=>s.enabled), ready=active.filter(s=>s.last && s.last.healthy), bad=active.filter(s=>s.last && !s.last.healthy);
  $('sync').textContent = data.scanning ? '● Scan running' : '● Refreshed '+new Date(data.generated_at*1000).toLocaleTimeString();
  $('heroStatus').textContent = `${ready.length} reachable · ${bad.length} failing · ${active.length} active properties`;
  const values=[['Active sites',active.length,'Currently monitored'],['Healthy',ready.length,'Latest successful scan'],['Failing',bad.length,'Latest failed scan'],['Observations',checks.length,'Last seven days'],['Open incidents',data.incidents.filter(e=>!e.ended).length,'Based on checks']];
  $('stats').innerHTML=values.map(([name,v,sub])=>`<div class="stat"><span class="name">${name}</span><b>${v}</b><small>${sub}</small></div>`).join('');
  $('heat').innerHTML=Array.from({length:24},(_,hour)=> {
    const sample=checks.filter(c=>c.healthy && new Date(c.checked_at*1000).getHours()===hour);
    const avg=sample.length?Math.round(sample.reduce((a,c)=>a+c.latency_ms,0)/sample.length):null;
    const shade=avg===null?'#edf3f7':avg>data.preferences.slow_ms?'#f8d6ae':avg>data.preferences.slow_ms*.6?'#b3def0':'#d5f3e9';
    return `<div class="hour" style="background:${shade}"><strong>${String(hour).padStart(2,'0')}:00</strong>${avg===null?'—':avg+'ms'}</div>`;
  }).join('');
  const ranked=sites.filter(s=>s.avg_ms!==null).sort((a,b)=>a.avg_ms-b.avg_ms).slice(0,8);
  const max=Math.max(1,...ranked.map(s=>s.avg_ms));
  $('leaders').innerHTML=ranked.map(s=>`<div class="leader"><div class="leader-top"><span>${escapeHTML(s.name)}</span><b>${s.avg_ms} ms <small>(P95 ${s.p95_ms})</small></b></div><div class="track"><div class="fill" style="width:${Math.max(2,100*s.avg_ms/max)}%"></div></div></div>`).join('') || '<p class="empty">Waiting for successful website checks.</p>';
  showSites();
  $('incidentsList').innerHTML=data.incidents.slice(0,20).map(i=>`<div class="feed-item"><b>${escapeHTML(i.name)} · ${i.ended?'Recovered':'Still failing'}</b><p>${dateText(i.started)} → ${i.ended?dateText(i.ended):'Open'}</p></div>`).join('') || '<div class="empty">No incidents have been recorded.</div>';
  const signals=[];
  for(const site of sites) {
    if(!site.enabled || !site.last)continue;
    if(!site.last.healthy)signals.push([site.name,'HTTP check failed: '+(site.last.error||site.last.http_code)]);
    if(site.last.unusual)signals.push([site.name,'Unusual latency detected']);
    if(site.last.healthy && site.last.latency_ms>data.preferences.slow_ms)signals.push([site.name,'Response slower than threshold']);
    if(site.last.tls_days!==null && site.last.tls_days<30)signals.push([site.name,'HTTPS certificate expires in '+site.last.tls_days+' days']);
  }
  $('signals').innerHTML=signals.map(([site,issue])=>`<div class="feed-item"><b>${escapeHTML(site)}</b><p>${escapeHTML(issue)}</p></div>`).join('') || '<div class="empty">No active signals in the latest observations.</div>';
  if(!prefInitialized) {$('interval').value=data.preferences.interval; $('slow').value=data.preferences.slow_ms;prefInitialized=true;}
}
async function refresh(){try {const r=await fetch('/api/overview',{cache:'no-store'});if(!r.ok)throw Error('Backend error');render(await r.json());}catch(e){$('sync').textContent='● Connection lost';$('toast').textContent='Unable to reach Python monitor: '+e.message;}}
$('scanBtn').addEventListener('click',()=>send('scan'));
$('search').addEventListener('input',showSites);
$('status').addEventListener('change',showSites);
$('targetsBody').addEventListener('click',e=>{const button=e.target.closest('button[data-action]');if(!button)return;const id=Number(button.dataset.id);if(button.dataset.action==='delete'){if(confirm('Remove this website from monitoring?'))send('site/delete',{id});}else send('site/toggle',{id});});
$('addForm').addEventListener('submit',e=>{e.preventDefault();send('site',{name:$('siteName').value,url:$('siteUrl').value});});
$('settingsForm').addEventListener('submit',e=>{e.preventDefault();send('settings',{interval:$('interval').value,slow_ms:$('slow').value});});
refresh();setInterval(refresh,7000);