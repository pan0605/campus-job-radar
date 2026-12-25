# -*- coding: utf-8 -*-
"""生成自包含通用岗位筛选工作台 HTML（无个人硬编码）。"""
import argparse
import csv
import datetime
import html
import json
import os
import sys

HEADER = ["公司", "岗位名称", "公司层级", "行业/方向", "主方向", "地点", "区域", "匹配度", "等级",
          "届别门槛", "截止/时效", "薪资", "关键匹配技能", "匹配理由", "投递建议", "来源", "可信度",
          "来源链接", "跟进勾选", "是否约面", "跟进备注", "打叉时间"]

HTML = r"""<!DOCTYPE html>
<html lang="zh-CN">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width,initial-scale=1">
<title>__TITLE__</title>
<style>
:root{--bg:#f6f8fb;--card:#fff;--ink:#152033;--muted:#637287;--line:#e3e9f2;--brand:#2563eb;--brand2:#eef4ff;--ok:#0f9d58;--bad:#dc2626;--warn:#b45309;--soft:#f1f5f9}
*{box-sizing:border-box}body{margin:0;background:var(--bg);color:var(--ink);font:14px/1.55 -apple-system,"Segoe UI","Microsoft YaHei",sans-serif}
.wrap{max-width:1480px;margin:0 auto;padding:20px 24px 60px}
.hero{background:linear-gradient(135deg,#1e3a8a,#2563eb);color:#fff;border-radius:16px;padding:22px 26px;box-shadow:0 8px 24px #1e3a8a22}
.hero h1{margin:0;font-size:24px;letter-spacing:.3px}.hero h1 span{font-weight:400;opacity:.9;font-size:19px}
.hero .sub{margin-top:8px;opacity:.92;font-size:13px}.hero .meta{margin-top:10px;font-size:12px;opacity:.85}
.kpis{display:grid;grid-template-columns:repeat(4,1fr);gap:12px;margin:16px 0}
.kpi{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:14px 16px}
.kpi b{display:block;font-size:26px;line-height:1.2;color:var(--brand)}.kpi span{color:var(--muted);font-size:12px}
.card{background:var(--card);border:1px solid var(--line);border-radius:12px;padding:16px 18px;margin-bottom:14px}
.card h2{margin:0 0 10px;font-size:16px;display:flex;align-items:center;gap:8px}
.card h2 small{font-weight:400;color:var(--muted);font-size:12px}
.rules{display:grid;grid-template-columns:repeat(2,1fr);gap:10px}.rule{background:var(--soft);border-radius:10px;padding:10px 12px;font-size:13px}
.rule b{color:var(--brand)}
.bar{display:flex;flex-wrap:wrap;gap:8px;align-items:center}
.bar input[type=text]{flex:1;min-width:220px;padding:8px 12px;border:1px solid var(--line);border-radius:8px;font-size:13px}
select,button{padding:7px 10px;border:1px solid var(--line);border-radius:8px;background:#fff;color:var(--ink);cursor:pointer;font-size:13px}
button:hover,select:hover{border-color:var(--brand)}
button.on{background:var(--brand);color:#fff;border-color:var(--brand)}
button.primary{background:var(--brand);color:#fff;border-color:var(--brand)}
button.sm{padding:3px 7px;font-size:12px}
.tabs{display:flex;gap:6px;flex-wrap:wrap;margin:10px 0}
table{width:100%;border-collapse:collapse;font-size:13px}
th,td{padding:9px 8px;border-bottom:1px solid var(--line);text-align:left;vertical-align:middle}
th{background:#f8fafc;color:var(--muted);font-weight:600;white-space:nowrap;position:sticky;top:0}
tr:hover td{background:#fafcff}.num{font-weight:700;color:var(--brand)}
.tag{display:inline-block;padding:1px 7px;border-radius:99px;font-size:11px;white-space:nowrap}
.t-S{background:#fee2e2;color:#b91c1c}.t-A{background:#dbeafe;color:#1d4ed8}.t-B{background:#e0f2fe;color:#0369a1}.t-C{background:#f1f5f9;color:#64748b}
.c-实证在招{background:#dcfce7;color:#15803d}.c-官方渠道{background:#dbeafe;color:#1d4ed8}.c-时效存疑{background:#fef3c7;color:#b45309}.c-已过期{background:#f1f5f9;color:#64748b}
.c-可投{background:#dcfce7;color:#15803d}.c-可试{background:#fef3c7;color:#b45309}.c-不符{background:#fee2e2;color:#b91c1c}
a{color:var(--brand);text-decoration:none}a:hover{text-decoration:underline}
.chk{display:inline-flex;gap:3px;align-items:center}.chk button{padding:2px 6px;font-size:12px}
.chk button.yes{background:#dcfce7;color:#15803d;border-color:#86efac}.chk button.no{background:#fee2e2;color:#b91c1c;border-color:#fca5a5}
.chk button.ivon{background:#dbeafe;color:#1d4ed8;border-color:#93c5fd}
.detail td{background:#f8fafc;font-size:12px;color:#334155}
.grouphead{background:var(--brand2);color:var(--brand);font-weight:700;padding:8px 12px;border-radius:8px;margin:14px 0 8px}
.kanban{display:grid;grid-template-columns:repeat(4,1fr);gap:12px}
.kcol{background:#f1f5f9;border-radius:10px;padding:10px;min-height:180px}
.kcol h3{margin:0 0 8px;font-size:13px;color:var(--muted)}
.kcard{background:#fff;border:1px solid var(--line);border-radius:8px;padding:8px 10px;margin-bottom:8px;font-size:12px}
.foot{color:var(--muted);font-size:12px;line-height:1.7;margin-top:18px}
.note{padding:8px 12px;background:#fffbeb;border:1px solid #fde68a;border-radius:8px;color:#92400e;font-size:12px;margin-top:10px}
@media(max-width:900px){.kpis,.rules,.kanban{grid-template-columns:1fr 1fr}}
</style>
</head>
<body>
<div class="wrap">
<div class="hero">
  <h1>__TITLE__ <span>岗位筛选工作台</span></h1>
  <div class="sub" id="profileLine"></div>
  <div class="meta" id="metaLine"></div>
</div>
<div class="kpis" id="kpis"></div>
<div class="card"><h2>结论先行 · 硬约束与投递纪律 <small>按确认标签自动生成</small></h2><div class="rules" id="rules"></div></div>
<div class="card"><h2>我的跟进进度 <small>勾选 / 约面 / 备注保存在浏览器，可同步回 CSV</small></h2>
  <div class="kpis" id="followKpis" style="margin:0 0 10px"></div>
  <div class="bar">
    <button class="primary" id="syncCsv">同步状态到清单 CSV</button>
    <button id="importBtn">从清单 CSV 导入状态</button>
    <input type="file" id="importFile" accept=".csv,text/csv" hidden>
    <button id="clearMarks">清空所有标记</button>
  </div>
  <div class="note" id="hideNote"></div>
</div>
<div class="card"><h2>本月内截止 · 按截止日排序 <small>已过期自动降级，不计入本面板</small></h2><div id="dlPanel"></div></div>
<div class="card">
  <div class="bar">
    <input type="text" id="q" placeholder="搜索公司 / 岗位 / 技能 / 理由 / 城市">
    <select id="tier"><option value="">全部层级</option></select>
    <select id="ind"><option value="">全部方向</option></select>
    <select id="main"><option value="">全部主方向</option></select>
    <select id="region"><option value="">全部地区</option></select>
    <select id="grad"><option value="">全部届别门槛</option></select>
    <select id="grade"><option value="">全部等级</option><option>S</option><option>A</option><option>B</option><option>C</option></select>
    <select id="cred"><option value="">全部可信度</option><option>实证在招</option><option>官方渠道</option><option>时效存疑</option><option>已过期</option></select>
    <select id="sort"><option>按主方向优先（推荐）</option><option>按匹配度↓</option><option>按截止日期↑</option><option>按公司层级</option><option>按公司名称</option></select>
  </div>
  <div class="bar" style="margin-top:8px">
    <button id="fMain">只看主方向</button><button id="fElig">只看可投</button>
    <button id="fMarked">只看已标记</button><button id="fUnmarked">只看未标记</button>
    <button id="fIv">只看约面</button><button id="reset">重置筛选</button>
    <button id="expCsv">导出当前结果 CSV</button>
    <span id="countLine" style="color:var(--muted);font-size:12px"></span>
  </div>
  <div class="tabs"><button class="on" data-view="table">表格</button><button data-view="tier">按层级</button><button data-view="dir">按方向</button><button data-view="board">跟进看板</button></div>
  <div id="view"></div>
</div>
<div class="foot" id="footer"></div>
</div>
<script id="DATA" type="application/json">__DATA_JSON__</script>
<script>
const DATA = JSON.parse(document.getElementById('DATA').textContent);
const ROWS = DATA.rows, P = DATA.profile || {};
const KEY = 'cjr:' + (DATA.key || 'default');
const LS = localStorage.getItem(KEY);
let ST = LS ? JSON.parse(LS) : {};
let F = {q:'',tier:'',ind:'',main:'',region:'',grad:'',grade:'',cred:'',sort:0,
         mainOnly:false,eligOnly:false,markedOnly:false,unmarkedOnly:false,ivOnly:false,view:'table',open:{}};
const esc = s => String(s==null?'':s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const k = r => r['公司']+'||'+r['岗位名称']+'||'+r['地点'];
const st = r => ST[k(r)] || {};
function save(){ localStorage.setItem(KEY, JSON.stringify(ST)); }
function crossTs(r){ const s=(r['打叉时间']||'').trim(); if(!s) return null; const d=new Date(s.replace(' ','T')); return isNaN(d)?null:d.getTime(); }
function hidden(r){ const t=crossTs(r); return t!==null && Date.now()-t>=86400000; }
function inelig(r){ return (r['届别门槛']||'').includes('不符'); }
function eligible(r){ return ['实证在招','官方渠道'].includes(r['可信度']) && !inelig(r); }
function isMain(r){ const d=P.directions||[]; return d.length===0 || (d.includes(r['主方向']) && r['主方向']!=='其他方向'); }
function dlDate(r){ const m=String(r['截止/时效']||'').match(/(\d{4}-\d{2}-\d{2})/); return m?m[1]:''; }
function setMark(r,field,val){ const s=Object.assign({},st(r)); s[field]=s[field]===val?'':val; ST[k(r)]=s; save(); render(); }
function setNote(r,val){ const s=Object.assign({},st(r)); s.note=val; ST[k(r)]=s; save(); }
function toggleOpen(r){ F.open[k(r)]=!F.open[k(r)]; render(); }
function fill(id,vals){ const el=document.getElementById(id); const cur=el.value; el.innerHTML='<option value="">全部</option>'+vals.map(v=>'<option>'+esc(v)+'</option>').join(''); el.value=cur; }
function init(){
  ['公司层级','行业/方向','主方向','区域','届别门槛'].forEach((c,i)=>fill(['tier','ind','main','region','grad'][i],[...new Set(ROWS.map(r=>r[c]).filter(Boolean))].sort()));
  document.getElementById('profileLine').textContent=[P.school,P.major,P.grad_year?P.grad_year+'届':'',P.degree,P.availability?P.availability+'可到岗':''].filter(Boolean).join(' · ')||'按确认标签生成';
  document.getElementById('metaLine').textContent='数据更新至 '+(DATA.generated_at||'')+' ｜ 共 '+ROWS.length+' 个岗位 ｜ 主方向：'+(P.directions||[]).join(' / ');
  document.getElementById('footer').innerHTML=esc(DATA.footer||'');
  const h=ROWS.filter(hidden).length;
  document.getElementById('hideNote').textContent=h?('打叉满 24 小时已隐藏 '+h+' 条，清单 CSV 永久留痕'):'在清单 CSV 将「跟进勾选」填为 淘汰 时会补打叉时间，满 24 小时从工作台隐藏、CSV 留痕。';
  bind();
  render();
}
function bind(){
  ['q','tier','ind','main','region','grad','grade','cred','sort'].forEach(id=>{
    document.getElementById(id).addEventListener('input',e=>{F[id]=e.target.value;render();});
  });
  [['fMain','mainOnly'],['fElig','eligOnly'],['fMarked','markedOnly'],['fUnmarked','unmarkedOnly'],['fIv','ivOnly']].forEach(([id,key])=>{
    document.getElementById(id).addEventListener('click',()=>{F[key]=!F[key];document.getElementById(id).classList.toggle('on',F[key]);render();});
  });
  document.getElementById('reset').addEventListener('click',()=>{location.reload();});
  document.querySelectorAll('[data-view]').forEach(b=>b.addEventListener('click',()=>{
    F.view=b.dataset.view;document.querySelectorAll('[data-view]').forEach(x=>x.classList.toggle('on',x===b));render();
  }));
  document.getElementById('syncCsv').addEventListener('click',syncCsv);
  document.getElementById('importBtn').addEventListener('click',()=>document.getElementById('importFile').click());
  document.getElementById('importFile').addEventListener('change',importCsv);
  document.getElementById('expCsv').addEventListener('click',()=>download(filtered(),'岗位筛选结果.csv'));
  document.getElementById('clearMarks').addEventListener('click',()=>{if(confirm('清空所有跟进标记？')){ST={};save();render();}});
}
function filtered(){
  let a=ROWS.filter(r=>!hidden(r));
  const q=F.q.trim().toLowerCase();
  if(q) a=a.filter(r=>JSON.stringify(r).toLowerCase().includes(q));
  [['tier','公司层级'],['ind','行业/方向'],['main','主方向'],['region','区域'],['grad','届别门槛'],['grade','等级'],['cred','可信度']].forEach(([f,c])=>{if(F[f])a=a.filter(r=>r[c]===F[f]);});
  if(F.mainOnly)a=a.filter(isMain);
  if(F.eligOnly)a=a.filter(eligible);
  if(F.markedOnly)a=a.filter(r=>{const s=st(r);return s.pass||s.cross||s.iv||s.note;});
  if(F.unmarkedOnly)a=a.filter(r=>{const s=st(r);return !(s.pass||s.cross||s.iv||s.note);});
  if(F.ivOnly)a=a.filter(r=>st(r).iv);
  const so=+F.sort||0;
  const rank=r=>(isMain(r)?0:1)*1000-(+r['匹配度']||0);
  a.sort((x,y)=>{
    if(so===0) return rank(x)-rank(y);
    if(so===1) return (+y['匹配度']||0)-(+x['匹配度']||0);
    if(so===2) return (dlDate(x)||'9999').localeCompare(dlDate(y)||'9999');
    if(so===3) return String(x['公司层级']).localeCompare(String(y['公司层级']),'zh');
    return String(x['公司']).localeCompare(String(y['公司']),'zh');
  });
  return a;
}
function kpiBox(items){ return items.map(([n,l])=>'<div class="kpi"><b>'+n+'</b><span>'+esc(l)+'</span></div>').join(''); }
function controls(r){
  const s=st(r), iv=s.iv||'';
  return '<div class="chk">'+
    '<button class="sm '+(s.pass?'yes':'')+'" title="通过/已投" onclick="setMark(event,0)">✓</button>'+
    '<button class="sm '+(s.cross?'no':'')+'" title="淘汰" onclick="setMark(event,1)">✕</button>'+
    '<button class="sm '+(iv?'ivon':'')+'" title="约面三态" onclick="setMark(event,2)">'+(iv==='yes'?'已约':iv==='pending'?'待约':'约面')+'</button>'+
    '</div>';
}
window.setMark=(ev,which)=>{ev.stopPropagation();const r=ev.target.closest('[data-key]')._row;
  const s=Object.assign({},st(r));
  if(which===0)s.pass=s.pass?'':'1';
  if(which===1)s.cross=s.cross?'':'1';
  if(which===2)s.iv=s.iv===''?'pending':s.iv==='pending'?'yes':'';
  ST[k(r)]=s;save();render();};
function linkCell(r){
  const u=r['来源链接']||'';
  return '<a href="'+esc(u)+'" target="_blank" rel="noopener">投递直达 ↗</a> <button class="sm" onclick="copyLink(event)">复制链接</button>';
}
window.copyLink=ev=>{ev.stopPropagation();const u=ev.target.closest('[data-key]')._row['来源链接']||'';navigator.clipboard&&navigator.clipboard.writeText(u);alert('已复制：'+u);};
function rowHtml(r){
  const s=st(r), open=F.open[k(r)];
  const tr='<tr onclick="toggleOpen(event)" data-key="'+esc(k(r))+'">'+
    '<td>'+controls(r)+'</td><td><b>'+esc(r['公司'])+'</b></td><td>'+esc(r['岗位名称'])+'</td>'+
    '<td>'+esc(r['公司层级'])+'</td><td>'+esc(r['行业/方向'])+'</td><td>'+esc(r['地点'])+'</td>'+
    '<td class="num">'+esc(r['匹配度'])+' <span class="tag t-'+esc(r['等级'])+'">'+esc(r['等级'])+'</span></td>'+
    '<td><span class="tag '+(inelig(r)?'c-不符':(r['届别门槛']||'').includes('可试')?'c-可试':'c-可投')+'">'+esc(r['届别门槛'])+'</span></td>'+
    '<td>'+esc(r['截止/时效'])+'</td><td><span class="tag c-'+esc(r['可信度'])+'">'+esc(r['可信度'])+'</span><br><small style="color:var(--muted)">'+esc(r['来源']).slice(0,34)+'</small></td>'+
    '<td>'+linkCell(r)+'</td></tr>';
  if(!open) return tr;
  return tr+'<tr class="detail"><td colspan="11"><b>关键技能：</b>'+esc(r['关键匹配技能'])+'<br><b>匹配理由：</b>'+esc(r['匹配理由'])+
    '<br><b>投递建议：</b>'+esc(r['投递建议'])+'<br><b>薪资：</b>'+esc(r['薪资']||'未标注')+
    '<br><b>跟进备注：</b><input type="text" style="width:70%;padding:5px 8px;border:1px solid var(--line);border-radius:6px" value="'+esc(s.note||'')+'" onchange="setNote(event,0)" placeholder="记录 HR 反馈 / 面试时间 / 下一步">'+
    '<br><small>来源链接：'+esc(r['来源链接'])+'</small></td></tr>';
}
window.setNote=(ev)=>{const r=ev.target.closest('tr').previousElementSibling._row;setNote(r,ev.target.value);};
window.toggleOpen=ev=>{if(ev.target.closest('button,a,input'))return;const r=ev.target.closest('tr')._row;toggleOpen(r);};
function render(){
  const vis=ROWS.filter(r=>!hidden(r));
  const invest=vis.filter(eligible), good=invest.filter(r=>['实证在招','官方渠道'].includes(r['可信度']));
  const dl=vis.filter(r=>{const d=dlDate(r);return d&&d>=(DATA.generated_at||'').slice(0,10);}).sort((a,b)=>dlDate(a).localeCompare(dlDate(b)));
  document.getElementById('kpis').innerHTML=kpiBox([[vis.filter(isMain).length,'主方向岗位'],[invest.length,'可投岗位'],[dl.length,'本月内/待截止'],[vis.filter(r=>r['可信度']==='时效存疑').length,'需二次核验']]);
  const ss=ST,cnt=f=>Object.values(ss).filter(f).length;
  document.getElementById('followKpis').innerHTML=kpiBox([
    [cnt(s=>s.pass),'✓ 通过 / 已投'],[cnt(s=>s.iv==='yes'||s.iv==='pending'),'约面中'],
    [cnt(s=>s.cross),'✕ 淘汰'],[vis.filter(r=>!ss[k(r)]||!(ss[k(r)].pass||ss[k(r)].cross||ss[k(r)].iv||ss[k(r)].note)).length,'未处理']]);
  const rules=[
    ['① 届别是先决门槛。',P.grad_year?('按简历确认的 '+P.grad_year+' 届 '+esc(P.degree||'')+' 生成；严格限其他届别/学历的岗位标为不符，别硬投网申系统。'):'按勾选标签判定届别；不符岗位已标注，别硬投。'],
    ['② 时间与地点。',[P.availability?P.availability+'可到岗':'到岗时间未标注',P.months?P.months+' 个月':'时长未标注',P.days_per_week?P.days_per_week+' 天/周':'',(P.cities||[]).slice(0,3).join('/')].filter(Boolean).join('；')+'。'],
    ['③ 主方向与排除。','主方向：'+((P.directions||[]).join(' / ')||'未限定')+'；排除：'+((P.exclude||[]).slice(0,6).join(' / ')||'无')+'。'],
    ['④ 优先投递（按匹配度动态生成）。',(good.length?good.slice().sort((a,b)=>(+b['匹配度'])-(+a['匹配度'])).slice(0,3).map(r=>r['公司']+'（'+r['岗位名称']+'）').join('；'):'暂无实证在招岗位，先核验时效存疑项')+'。']
  ];
  document.getElementById('rules').innerHTML=rules.map(([b,t])=>'<div class="rule"><b>'+b+'</b> '+t+'</div>').join('');
  document.getElementById('dlPanel').innerHTML=dl.length?dl.slice(0,8).map(r=>'<div data-key="'+esc(k(r))+'" style="padding:6px 0;border-bottom:1px solid var(--line)">'+esc(r['截止/时效'])+' ｜ <b>'+esc(r['公司'])+'</b> · '+esc(r['岗位名称'])+' ｜ '+linkCell(r)+'</div>').join(''):'<span style="color:var(--muted)">暂无明确截止日的在招岗位</span>';
  document.getElementById('dlPanel').querySelectorAll('[data-key]').forEach(el=>{el._row=ROWS.find(r=>k(r)===el.dataset.key);});
  const a=filtered();
  document.getElementById('countLine').textContent='显示 '+a.length+' / '+vis.length+' 条';
  const view=document.getElementById('view');
  if(F.view==='table'){
    view.innerHTML='<table><thead><tr><th>跟进</th><th>公司</th><th>岗位名称</th><th>层级</th><th>行业/方向</th><th>地点</th><th>匹配度</th><th>届别门槛</th><th>截止/时效</th><th>来源 / 可信度</th><th>投递链接</th></tr></thead><tbody>'+a.map(rowHtml).join('')+'</tbody></table>';
  } else if(F.view==='board'){
    const cols=[['未处理',r=>{const s=st(r);return !(s.pass||s.cross||s.iv);}],['通过 / 已投',r=>st(r).pass],['约面',r=>st(r).iv],['淘汰',r=>st(r).cross]];
    view.innerHTML='<div class="kanban">'+cols.map(([name,fn])=>'<div class="kcol"><h3>'+name+'（'+a.filter(fn).length+'）</h3>'+a.filter(fn).map(r=>'<div class="kcard" data-key="'+esc(k(r))+'"><b>'+esc(r['公司'])+'</b><br>'+esc(r['岗位名称'])+'<br><span class="tag t-'+esc(r['等级'])+'">'+esc(r['等级'])+'</span> '+esc(r['地点'])+'<br>'+controls(r)+' '+linkCell(r)+'</div>').join('')+'</div>').join('')+'</div>';
  } else {
    const field=F.view==='tier'?'公司层级':'主方向';
    const groups={};a.forEach(r=>{(groups[r[field]||'未标注']=groups[r[field]||'未标注']||[]).push(r);});
    view.innerHTML=Object.keys(groups).sort().map(g=>'<div class="grouphead">'+esc(g)+'（'+groups[g].length+'）</div><table><thead><tr><th>跟进</th><th>公司</th><th>岗位名称</th><th>地点</th><th>匹配度</th><th>届别门槛</th><th>截止/时效</th><th>来源 / 可信度</th><th>投递链接</th></tr></thead><tbody>'+groups[g].map(r=>'<tr data-key="'+esc(k(r))+'">'+controls(r)+'<td><b>'+esc(r['公司'])+'</b></td><td>'+esc(r['岗位名称'])+'</td><td>'+esc(r['地点'])+'</td><td class="num">'+esc(r['匹配度'])+' <span class="tag t-'+esc(r['等级'])+'">'+esc(r['等级'])+'</span></td><td>'+esc(r['届别门槛'])+'</td><td>'+esc(r['截止/时效'])+'</td><td><span class="tag c-'+esc(r['可信度'])+'">'+esc(r['可信度'])+'</span></td><td>'+linkCell(r)+'</td></tr>').join('')+'</tbody></table>').join('');
  }
  view.querySelectorAll('[data-key]').forEach(el=>{el._row=ROWS.find(r=>k(r)===el.dataset.key);});
}
function csvCell(v){ const s=String(v==null?'':v); return /[",\n]/.test(s)?'"'+s.replace(/"/g,'""')+'"':s; }
function download(rows,name){
  const head=Object.keys(ROWS[0]||{});
  const lines=[head.join(',')].concat(rows.map(r=>head.map(c=>csvCell(r[c]||(ST[k(r)]||{})[c]||'')).join(',')));
  const blob=new Blob(['\ufeff'+lines.join('\r\n')],{type:'text/csv;charset=utf-8'});
  const a=document.createElement('a');a.href=URL.createObjectURL(blob);a.download=name;a.click();setTimeout(()=>URL.revokeObjectURL(a.href),2000);
}
function syncCsv(){
  const rows=ROWS.map(r=>{const o=Object.assign({},r);const s=ST[k(r)]||{};
    o['跟进勾选']=s.pass?'通过':s.cross?'淘汰':'';o['是否约面']=s.iv==='yes'?'已约面':s.iv==='pending'?'待约':'';o['跟进备注']=s.note||'';
    o['打叉时间']=s.cross?((r['打叉时间']||new Date().toISOString().slice(0,16).replace('T',' '))):(r['打叉时间']||'');return o;});
  download(rows,'岗位清单.csv');
}
function parseCsv(text){
  const lines=[];let cur=[],val='',q=false;
  for(let i=0;i<text.length;i++){const c=text[i];
    if(q){ if(c==='"'){ if(text[i+1]==='"'){val+='"';i++;} else q=false; } else val+=c; }
    else if(c==='"')q=true; else if(c===','){cur.push(val);val='';} else if(c==='\n'||c==='\r'){ if(c==='\r'&&text[i+1]==='\n')i++; cur.push(val);lines.push(cur);cur=[];val=''; } else val+=c;
  }
  if(val||cur.length){cur.push(val);lines.push(cur);}
  return lines;
}
function importCsv(ev){
  const f=ev.target.files[0];if(!f)return;
  const rd=new FileReader();rd.onload=()=>{
    const lines=parseCsv(rd.result.replace(/^\ufeff/,''));
    const idx=lines[0].map(s=>s.trim());
    const get=(r,name)=>{const i=idx.indexOf(name);return i<0?'':(r[i]||'').trim();};
    let n=0;
    lines.slice(1).forEach(r=>{
      if(!r.length||!get(r,'公司'))return;
      const key=get(r,'公司')+'||'+get(r,'岗位名称')+'||'+get(r,'地点');
      if(!(key in ST))return;
      const s=Object.assign({},ST[key]);
      const mark=get(r,'跟进勾选'), iv=get(r,'是否约面'), note=get(r,'跟进备注'), ct=get(r,'打叉时间');
      if(mark==='通过')s.pass='1'; else if(mark==='淘汰')s.cross='1'; else {s.pass='';s.cross='';}
      s.iv=iv==='已约面'?'yes':iv==='待约'?'pending':'';
      s.note=note;if(ct)s.crossTime=ct;n++;
    });
    ST=Object.assign({},ST);save();render();alert('已从 CSV 回填 '+n+' 条标记');
  };rd.readAsText(f,'utf-8');ev.target.value='';
}
init();
</script>
</body>
</html>
"""


def main():
    ap = argparse.ArgumentParser(description="生成自包含岗位工作台 HTML")
    ap.add_argument("--csv", required=True)
    ap.add_argument("--profile", required=True)
    ap.add_argument("--out", required=True)
    a = ap.parse_args()
    with open(a.profile, encoding="utf-8") as f:
        profile = json.load(f)
    with open(a.csv, encoding="utf-8-sig", newline="") as f:
        rows = list(csv.DictReader(f))
    title = (profile.get("display_name") or "我的").strip()
    attribution = "数据来源：校招宝（https://xiaozhaobao.com.cn）"
    has_xzb = any("xiaozhaobao.com.cn/job/" in (r.get("来源链接") or "") for r in rows)
    footer = (
        "数据来源：截至 {date} 公开招聘检索。可信度四级：实证在招（检索到具体 JD 与发布/截止日期）、"
        "官方渠道（企业官网常驻入口，需实时核验）、时效存疑（第三方转载或发布超 120 天，投递前请到企业官网二次核验）、"
        "已过期（截止日已过，仅作下一批关注）。薪资、届别、截止日以企业官方页面为准；任何要求缴费、扣证件、异地培训的都是诈骗。"
        "勾选/约面/备注保存在本机浏览器，点「同步状态到清单 CSV」导出全量含状态列的文件；在 Excel 改完用「从清单 CSV 导入状态」回填。"
        "匹配度是综合判断，不是企业官方评价。"
    ).format(date=datetime.date.today().isoformat())
    if has_xzb:
        footer += " 其中校招宝来源岗位：" + attribution + "，来源链接原样保留。"
    payload = {
        "rows": rows, "profile": profile,
        "generated_at": datetime.datetime.now().strftime("%Y-%m-%d %H:%M"),
        "key": title + ":" + os.path.basename(a.csv),
        "footer": footer,
    }
    data_json = json.dumps(payload, ensure_ascii=False).replace("</", "<\\/")
    out = HTML.replace("__TITLE__", html.escape(title)).replace("__DATA_JSON__", data_json)
    os.makedirs(os.path.dirname(os.path.abspath(a.out)), exist_ok=True)
    with open(a.out, "w", encoding="utf-8") as f:
        f.write(out)
    print(f"WORKBENCH {a.out}: {len(rows)} rows, {len(out)} chars")
    return 0


if __name__ == "__main__":
    sys.exit(main())
