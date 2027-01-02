"""Private, dependency-free Mihomo subscription builder."""
import base64
import copy
import csv
import concurrent.futures
import html
import hashlib
import hmac
import io
import ipaddress
import json
import os
import re
import secrets
import socket
import threading
import time
import urllib.parse
import urllib.request
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer
from pathlib import Path

ROOT = Path(os.environ.get('CFOPT_DATA_DIR', str(Path(__file__).resolve().parent)))
LOCK = threading.RLock()
CACHE = {}
USAGE_LOCK = threading.RLock()
USAGE_CACHE = {}
USAGE_RETRY_AFTER = {}
USAGE_CACHE_SECONDS = 3600
USAGE_RETRY_SECONDS = 300
DEFAULT_RULE_URL = 'https://raw.githubusercontent.com/GuardSkill/CFOpt/main/CFOpt_Subconverter_lite_cmliussss.ini'
DEFAULT_PUBLIC_URL = 'http://localhost:19090'
DEFAULT_DOMAIN_CANDIDATE_URL = 'https://raw.githubusercontent.com/cmliu/CF-Pages-BestCF/main/cf_domains.txt'
DEFAULT_PROXYIP_URL = 'https://raw.githubusercontent.com/GuardSkill/CFOpt/main/proxyip-best.txt'
CHAIN_ROUTES = {'DE': ['IE', 'AT'], 'GB': ['IE'], **{c: [c] for c in ('HK', 'JP', 'KR', 'SG', 'TW', 'US')}}
FLAGS = {c: ''.join(chr(127397 + ord(x)) for x in c) for c in ('DE', 'GB', 'IE', 'AT', 'HK', 'JP', 'KR', 'SG', 'TW', 'US')}
COUNTRIES = [('JP', '日本'), ('HN', '洪都拉斯'), ('US', '美国'), ('HK', '中国香港'), ('TW', '中国台湾'), ('SG', '新加坡'), ('KR', '韩国'), ('DE', '德国'), ('GB', '英国'), ('NL', '荷兰'), ('FR', '法国'), ('CA', '加拿大'), ('AU', '澳大利亚'), ('MY', '马来西亚'), ('TH', '泰国'), ('VN', '越南'), ('IN', '印度'), ('AE', '阿联酋'), ('CH', '瑞士'), ('SE', '瑞典'), ('BR', '巴西'), ('CN', '中国'), ('IT', '意大利'), ('ES', '西班牙'), ('RU', '俄罗斯'), ('TR', '土耳其'), ('PL', '波兰'), ('UA', '乌克兰'), ('FI', '芬兰'), ('NO', '挪威'), ('DK', '丹麦'), ('IE', '爱尔兰'), ('AT', '奥地利'), ('CZ', '捷克'), ('RO', '罗马尼亚'), ('IL', '以色列'), ('SA', '沙特'), ('ID', '印尼'), ('PH', '菲律宾'), ('NZ', '新西兰'), ('AR', '阿根廷'), ('MX', '墨西哥'), ('CL', '智利'), ('ZA', '南非'), ('EG', '埃及'), ('NG', '尼日利亚'), ('KZ', '哈萨克斯坦'), ('MN', '蒙古')]
CLASSIC_GROUPS = [
    ('Proxy', 'all', 'https://raw.githubusercontent.com/blackmatrix7/ios_rule_script/master/icon/qure/color/Proxy.png'),
    ('OpenAI', 'proxy-direct-all', 'https://raw.githubusercontent.com/HotKids/Rules/master/Quantumult/X/Images/Color/ChatGPT.png'),
    ('Netflix', 'proxy-direct-all', 'https://raw.githubusercontent.com/HotKids/Rules/master/Quantumult/X/Images/Icons/Netflix.png'),
    ('DisneyPlus', 'proxy-direct-all', 'https://raw.githubusercontent.com/HotKids/Rules/master/Quantumult/X/Images/Icons/Disney+.png'),
    ('TWMedia', 'tw', 'https://raw.githubusercontent.com/HatScripts/circle-flags/refs/heads/gh-pages/flags/tw.svg'),
    ('Bilibili', 'direct', 'https://raw.githubusercontent.com/HotKids/Rules/master/Quantumult/X/Images/Icons/Bilibili.png'),
    ('Linkedin', 'direct', 'https://icons.getbootstrap.com/assets/icons/linkedin.svg'),
    ('Youtube', 'proxy-all', 'https://raw.githubusercontent.com/HotKids/Rules/master/Quantumult/X/Images/Icons/YouTube.png'),
    ('GlobalTV', 'proxy-all', 'https://raw.githubusercontent.com/HotKids/Rules/master/Quantumult/X/Images/Streaming.png'),
    ('Telegram', 'proxy-direct-all', 'https://raw.githubusercontent.com/HotKids/Rules/master/Quantumult/X/Images/Icons/Telegram.png'),
    ('Steam', 'direct', 'https://raw.githubusercontent.com/blackmatrix7/ios_rule_script/master/icon/color/steam.png'),
    ('Epic', 'direct', 'https://raw.githubusercontent.com/blackmatrix7/ios_rule_script/master/Quantumult/X/Images/Task/epic.png'),
    ('Apple', 'direct', 'https://raw.githubusercontent.com/HotKids/Rules/master/Quantumult/X/Images/Icons/Apple.png'),
    ('Others', 'proxy', 'https://raw.githubusercontent.com/blackmatrix7/ios_rule_script/master/icon/qure/color/Final.png'),
]
ADMIN_CSS = r'''
*{box-sizing:border-box}
:root{--bg:#f5f7fb;--paper:white;--ink:#182437;--mute:#62718a;--line:#e0e6ef;--tint:#f6f8fc;--blue:#315bda;--soft:#ebf0ff;--green:#087862;--mint:#e4f8f0;--warn:#985605;--amber:#fff5e2;--red:#c5314e;--rail:228px;--gap:clamp(20px,3.4vw,62px);scroll-padding-top:90px}
:root.dark{color-scheme:dark;--bg:#10151f;--paper:#182130;--ink:#ebf1fc;--mute:#acb9d0;--line:#303e52;--tint:#1d293b;--blue:#96b3ff;--soft:#243963;--green:#60e2bd;--mint:#103c39;--warn:#ffca7b;--amber:#40311d;--red:#ff95a5}
body{margin:0;background:var(--bg);color:var(--ink);font:14px/1.6 "Segoe UI","Microsoft YaHei UI",system-ui,sans-serif;overflow-wrap:anywhere}
main{max-width:1310px;margin:auto;padding:28px var(--gap) 70px}
.shell{margin-left:var(--rail)}
a{color:var(--blue);text-decoration:none}
svg{width:18px;height:18px;flex:none;vertical-align:middle}
nav{display:flex;flex-direction:column;gap:5px;padding:0 16px 24px;background:var(--paper);border-right:1px solid var(--line);width:var(--rail);position:fixed;inset:0 auto 0 0;overflow:auto;z-index:5}
.brand{height:74px;flex:none;display:flex;align-items:center;gap:10px;font-size:22px;letter-spacing:-.7px;font-weight:750;padding:0 10px;color:var(--ink)}
.brand svg{width:34px;height:34px}
nav a,.navtitle{display:flex;align-items:center;gap:12px;color:var(--mute);font-weight:550;border-radius:9px;padding:10px 13px}
nav a:hover{background:var(--tint);color:var(--ink)}
nav a.active,nav a.current{background:var(--soft);color:var(--blue);font-weight:650}
nav a.current:after{content:"";margin-left:auto;width:6px;height:6px;background:var(--blue);border-radius:50%}
.navtitle{font-size:12px;letter-spacing:1px;margin-top:14px;padding-bottom:5px}
nav hr{width:100%;border:0;border-top:1px solid var(--line);margin:17px 0 0}
.bar,.actions,.head,.node-header,.inline,.linkrow,.mark,.metric,.pool-row{display:flex;align-items:center;gap:12px}
.bar,.head,.node-header,.pool-row{justify-content:space-between}
.bar{background:var(--paper);position:sticky;top:0;z-index:3;border-bottom:1px solid var(--line);min-height:68px;padding:10px var(--gap)}
.crumb{color:var(--mute);font-size:13px;display:flex;gap:12px;align-items:center}.crumb b{color:var(--ink)}
.crumb svg{width:14px}
h1{font-size:26px;letter-spacing:-.5px;line-height:1.35;margin:0}
h3{font-size:14px;margin:20px 0 6px}
p{color:var(--mute);margin:10px 0}p:empty{display:none}
.head p{margin:6px 0 0;font-size:13px}
button,select,input,textarea{font:inherit;color:inherit;min-width:0}
button{display:inline-flex;align-items:center;justify-content:center;gap:7px;background:#315bda;border:1px solid transparent;color:white;font-weight:600;font-size:13px;border-radius:8px;padding:9px 16px;cursor:pointer;line-height:1.5;transition:background .14s;white-space:nowrap}
button:hover{background:#2447bd}button:disabled{opacity:.6;cursor:wait}
button.secondary,.toggle,.eye,button[data-copy],.plain{background:var(--paper);border-color:var(--line);color:var(--ink)}
button.secondary:hover,.toggle:hover,.eye:hover,button[data-copy]:hover,.plain:hover{color:var(--blue);background:var(--soft)}
.plain,.eye{width:38px;height:38px;padding:0;flex:none}
button[data-copy]{color:var(--blue);background:var(--soft);border-color:transparent}
button[data-copy]:hover{border-color:var(--blue)}
button svg{width:16px;height:16px}
#menu,#shade{display:none}
#dirty{font-size:12px;color:var(--warn)}
.pill{font-size:12px;font-weight:600;color:var(--mute);background:var(--tint);border-radius:20px;padding:5px 11px;display:inline-flex;align-items:center;gap:7px;white-space:nowrap}
.pill:before{content:"";width:7px;height:7px;border-radius:50%;background:currentColor}
.good{color:var(--green);background:var(--mint)}.warning{color:var(--warn);background:var(--amber)}
.metrics{display:grid;grid-template-columns:repeat(4,minmax(0,1fr));gap:16px;margin:22px 0}
fieldset,details,.metric{min-width:0;background:var(--paper);border:1px solid var(--line);border-radius:14px;margin:20px 0;padding:23px;box-shadow:0 2px 5px #1c396504}
.metric{margin:0;gap:15px;padding:20px}
.metric span{font-weight:680;font-size:28px;line-height:1.25;display:block;font-variant-numeric:tabular-nums;letter-spacing:-.7px;margin-top:3px}
.mark{justify-content:center;color:var(--blue);background:var(--soft);border-radius:13px;width:44px;height:44px;flex:none}
.mark svg{width:23px;height:23px}
.metric:nth-child(2) .mark{background:var(--mint);color:var(--green)}
.metric:nth-child(3) .mark{background:#9363fc1a;color:#9664ea}
.metric:nth-child(4) .mark{background:var(--amber);color:var(--warn)}
legend{float:left;width:100%;display:flex;gap:10px;align-items:center;padding:0;font-weight:650;font-size:17px;margin:0 0 15px}
legend+*{clear:both}
legend svg{color:var(--blue);width:20px;height:20px}
small{color:var(--mute);font-size:13px;display:block;font-weight:400}
fieldset>small,details>small{margin:8px 0 12px}
label{display:block;min-width:0;margin:14px 0;font-size:13px;color:var(--ink);font-weight:550}
input:not([type=checkbox]),select,textarea{width:100%;display:block;margin:6px 0 0;background:var(--paper);border:1px solid var(--line);border-radius:8px;padding:10px 12px;font-weight:400;font-size:14px;line-height:1.45}
textarea{font-family:Consolas,monospace;resize:vertical}
input:hover,select:hover,textarea:hover{border-color:var(--mute)}
:focus-visible{outline:3px solid #7194ff55;outline-offset:2px}
input:focus,textarea:focus,select:focus{border-color:var(--blue)}
input[type=checkbox]{appearance:none;display:inline-block;vertical-align:middle;width:35px;height:20px;background:var(--mute);border-radius:11px;padding:3px;cursor:pointer;margin:0 7px 0 0}
input[type=checkbox]:after{content:"";background:white;display:block;width:14px;height:14px;border-radius:100%;transition:transform .16s}
input:checked{background:#315bda}input:checked:after{transform:translateX(15px)}
.linkrow{padding:13px 0;border-top:1px solid var(--line)}
.linkrow label{display:flex;align-items:center;gap:14px;margin:0;flex:1}
.linkrow b{font-size:14px;font-weight:600;width:120px;flex:none}
.linkrow input[readonly]{font:13px/1.5 Consolas,monospace;margin:0;color:var(--mute);background:var(--tint);flex:1}
#export-links .linkrow b{width:30%}
#subscriptions>small,#custom-link>small{margin:4px 0 0}
.notice{border-radius:9px;padding:10px 14px;font-size:13px;margin-bottom:0}
fieldset fieldset,.node-card{padding:17px;background:var(--tint);border-radius:10px;border:1px solid var(--line);margin:14px 0}
.grid,fieldset fieldset:not(#quota),#quota,.columns{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:8px 18px}
#quota,.thirds{grid-template-columns:repeat(3,minmax(0,1fr))}
.wide,#quota>*:not(label){grid-column:1/-1}
.grid label,fieldset fieldset label,.columns label{margin:6px 0}
.node-header{flex-wrap:wrap}.node-header strong{margin-right:auto}
.node-header button{font-size:12px;padding:6px 12px}
.node-header button.secondary{color:var(--red);background:transparent;border:0}
.node-card.fold .grid{display:none}
.node-card .grid{margin-top:14px}
summary{font-size:15px;font-weight:600;cursor:pointer}
details[open] summary{margin-bottom:15px}
table{width:100%;border-collapse:collapse;font-size:13px;font-variant-numeric:tabular-nums}
td,th{padding:9px 10px;border-bottom:1px solid var(--line);text-align:left}
th{background:var(--tint);color:var(--mute);font-size:12px;font-weight:600}
td label,td input:not([type=checkbox]){margin:0}
#hosts table{table-layout:fixed}#hosts th:first-child{width:70px}#hosts th:nth-child(2){width:44%}
#hosts td input{font-size:13px}
#entry-stats table{min-width:500px}
.pool-list{display:grid;grid-template-columns:repeat(auto-fit,minmax(min(220px,100%),1fr));gap:9px;margin-top:16px}
.pool-row{padding:12px;border:1px solid var(--line);border-radius:8px;font-size:13px}
.pool-row b{color:var(--blue);white-space:nowrap}
#status-message{background:var(--tint);padding:14px;border-radius:10px}
#toast{position:fixed;bottom:24px;left:50%;transform:translateX(-50%);background:#182741;color:white;max-width:92vw;width:max-content;border-radius:10px;padding:13px 20px;box-shadow:0 6px 30px #0002;z-index:7}
#toast:empty,[hidden]{display:none!important}
.busy{opacity:.65;pointer-events:none}
@media(max-width:1150px){:root{--rail:200px;--gap:22px}.metric{padding:15px;gap:10px}.mark{width:36px;height:36px}.metrics{gap:10px}.metric small{font-size:12px}.metric span{font-size:24px}}
@media(max-width:980px){.shell{margin:0}nav{display:none;width:250px}.open nav{display:flex}.open #shade{display:block;position:fixed;inset:0;z-index:4;background:#07152c66}#menu{display:inline-flex}.crumb{margin-right:auto}}
@media(max-width:740px){:root{--gap:14px;scroll-padding-top:78px}.bar{min-height:59px;gap:8px}.crumb{font-size:0;gap:0}.crumb svg,.crumb b,#dirty{display:none}.crumb:after{content:"CFOpt";font-size:17px;font-weight:700;color:var(--ink)}.actions{gap:7px}.actions button{padding:9px 10px}.actions .plain{padding:0}main{padding-top:20px}.head{align-items:flex-start}.head p{font-size:12px}.head h1{font-size:22px}.pill{font-size:11px}.metrics{grid-template-columns:repeat(2,minmax(0,1fr));margin:16px 0}.metric{padding:12px;gap:9px}.metric span{font-size:22px}.mark{width:32px;height:32px}.mark svg{width:18px;height:18px}fieldset,details{padding:16px;margin:15px 0}legend{font-size:16px}.linkrow{flex-wrap:wrap;gap:8px;position:relative}.linkrow label{display:block;flex:1 1 100%}.linkrow b{display:block;width:100%;margin:6px 0 12px}.linkrow .eye,.linkrow [data-copy]{position:absolute;top:8px;right:0;height:32px;font-size:12px;padding:5px 10px}.linkrow .eye{right:100px;width:32px}#export-links .linkrow b{width:calc(100% - 130px)}.grid,fieldset fieldset:not(#quota),#quota,.columns{grid-template-columns:1fr;gap:2px}.node-card,fieldset fieldset{padding:12px}.node-header{gap:6px}.node-header strong{flex-basis:100%}#hosts tr{display:grid;grid-template-columns:54px 1fr 1fr;border-bottom:1px solid var(--line);padding:12px 0;gap:8px}#hosts tr:first-child{display:none}#hosts td{border:0;padding:0;align-self:center}#hosts td:nth-child(2){grid-column:2/4}#hosts td:nth-child(3){grid-column:2}#hosts td:nth-child(3):before{content:"账户 ID"}#hosts td:last-child:before{content:"权重"}td,th{padding:7px 4px}details{overflow:auto}#export-links .linkrow button[data-copy]{width:90px}}
@media(prefers-reduced-motion:reduce){*{transition:none!important}}

#ranks form{display:flex;gap:12px;align-items:center;flex-wrap:wrap}
#ranks details{box-shadow:none;padding:15px;margin:14px 0 0}
#ranks table{min-width:370px}
#ranks summary{font-size:14px}
#ranks form small{flex:1;min-width:min(100%,230px)}
#advanced textarea{background:var(--tint);line-height:1.75}
#custom-csv>.grid{grid-template-columns:minmax(110px,1fr) 3fr}
@media(max-width:740px){#custom-csv>.grid{grid-template-columns:1fr}.node-card .grid{margin-top:12px}}
'''
ADMIN_JS = r"""let run=0; async function loadStatus(){const id=++run;const msg=document.getElementById('status-message');if(!msg)return;msg.textContent='正在验证节点、规则和优选入口…';try{const r=await fetch(msg.dataset.endpoint||('/admin/status?isp='+encodeURIComponent(document.getElementById('stats-isp')?.value||'')),{cache:'no-store'});if(!r.ok)throw Error();const s=await r.json();if(id!==run)return;const set=(id,value)=>{const e=document.getElementById(id);if(e)e.textContent=value};set('metric-nodes',s.nodes);set('metric-chains',s.chain_nodes||0);set('metric-rules',s.rules);set('metric-groups',Object.keys(s.pool_counts||{}).length);const stats=document.getElementById('entry-stats');
if(stats&&s.entry_stats){
stats.replaceChildren();
const title=document.createElement('p');
title.textContent='普通入口 ≥ '+s.speed_floor+' MB/s，各地区保底 '+s.min_entries+' 个，排除零速。Peak 独立保留。香港出口 · '+(s.hk_verified?'已匹配验证名单':'使用测速榜');
const table=document.createElement('table');
const line=(values,tag)=>{const tr=table.insertRow();for(const v of values){const cell=document.createElement(tag);cell.textContent=v;tr.append(cell)}};
line(['来源','地区','去重后','过滤','复测补充','保留'],'th');
for(const e of s.entry_stats)line([e.source,e.region,e.raw,e.dropped,e.added,e.kept],'td');
const hosts=document.createElement('p');hosts.textContent='域名分配 · '+Object.entries(s.host_counts).map(([h,n])=>h+' × '+n).join(' / ');
if(s.jp_ws)title.textContent+=' · 日本 WS 可用 '+s.jp_ws.verified+' 个 / '+s.jp_ws.prefixes+' 个网段 / '+s.jp_ws.age+' 分钟前';
stats.append(title,table,hosts);}
const box=document.getElementById('pool-counts');if(box){box.replaceChildren();for(const [name,count] of Object.entries(s.pool_counts||{})){const row=document.createElement('div');row.className='pool-row';const label=document.createElement('span');label.textContent=name;const n=document.createElement('b');n.textContent=count+' 节点';row.append(label,n);box.append(row);}}if(s.selected_entries){
const health=s.candidate_health;
if(health?.feeds){
 let panel=document.getElementById('feed-status');
 if(!panel){panel=document.createElement('div');panel.id='feed-status';panel.className='pool-list';msg.after(panel)}
 panel.replaceChildren();
 for(const [key,title] of Object.entries({ips:'直连 IP',domains:'直连域名',cleanip:'CleanIP',vvhan:'VVHan'})){
  const f=health.feeds[key],e=document.createElement('div');e.className='pool-row';
  e.textContent=title+' · '+(f.ok?f.count+' 个':'本轮无有效候选')+(f.age==null?'':' · '+f.age+' 分钟前')+(health.age>=25?' · 同步延迟':'');
  panel.append(e)
 }
}
msg.textContent='已生成 '+s.nodes+' 个节点 · '+s.selected_entries.map(x=>x.region+' '+x.count+' 个').join(' · ')+' · '+(s.rules_stale?'规则使用上次成功快照':'GitHub 规则已生效');}else{msg.textContent=(s.dynamic_usage?'账户用量加权已生效':'用量不可用或过期，使用基础权重')+' · '+(s.rules_stale?'规则使用上次成功快照':'GitHub 规则已生效')+' · '+(s.proxyip_stale?'ProxyIP 使用旧快照':'ProxyIP 已加载')+(s.empty_groups?.length?' · 空池：'+s.empty_groups.join('、'):' · 所有策略池有节点');}}catch(_){if(id!==run)return;msg.textContent='生成验证失败，请检查基础节点、CSV 与规则来源；旧配置没有被替换。';}}
document.getElementById('stats-isp')?.addEventListener('change',loadStatus);document.getElementById('refresh-status')?.addEventListener('click',loadStatus);loadStatus();
const nodeList=document.getElementById('custom-node-list');
if(nodeList){
 const sync=()=>{const cards=[...nodeList.querySelectorAll('[data-node-card]')]; cards.forEach((card,i)=>card.querySelectorAll('[name]').forEach(input=>{input.name=input.name.replace(/_(?:NEW|[0-9]+)$/,'_'+i)})); document.querySelector('[name=custom_node_count]').value=cards.length; document.getElementById('custom-node-add').disabled=cards.length>=64;};
 document.getElementById('custom-node-add').addEventListener('click',()=>{nodeList.append(document.getElementById('custom-node-template').content.cloneNode(true));sync();nodeList.lastElementChild.querySelector('[name*="display_name"]').focus();});
 nodeList.addEventListener('click',e=>{const button=e.target.closest('[data-node-remove]');if(button&&nodeList.querySelectorAll('[data-node-card]').length>1){button.closest('[data-node-card]').remove();sync();}});
 sync();
}
const standaloneList=document.getElementById('standalone-node-list');
if(standaloneList){
 const syncStandalone=()=>{const cards=[...standaloneList.querySelectorAll('[data-standalone-card]')]; cards.forEach((card,i)=>card.querySelectorAll('[name]').forEach(input=>{input.name=input.name.replace(/_(?:NEW|[0-9]+)$/,'_'+i)})); document.querySelector('[name=custom_standalone_count]').value=cards.length; document.getElementById('standalone-node-add').disabled=cards.length>=64;};
 document.getElementById('standalone-node-add').addEventListener('click',()=>{standaloneList.append(document.getElementById('standalone-node-template').content.cloneNode(true));syncStandalone();standaloneList.lastElementChild.querySelector('[name*="name_"]').focus();});
 standaloneList.addEventListener('click',e=>{const button=e.target.closest('[data-standalone-remove]');if(button){button.closest('[data-standalone-card]').remove();syncStandalone();}});
 const setVal=(card,key,val)=>{const el=card.querySelector('[name^="custom_standalone_'+key+'_"]');if(!el)return;if(el.type==='checkbox'){el.checked=!!val;}else{el.value=(val===undefined||val===null)?'':String(val);}};
 const decodeB64=(s)=>{s=s.trim().replace(/-/g,'+').replace(/_/g,'/');while(s.length%4)s+='=';const bin=atob(s);const bytes=Uint8Array.from(bin,c=>c.charCodeAt(0));return new TextDecoder('utf-8').decode(bytes);};
 const normNet=(n)=>{n=(n||'tcp').toLowerCase();if(n==='http')return 'h2';if(n==='raw')return 'tcp';return n;};
 const parseVless=(link)=>{const u=new URL(link);const q=u.searchParams;const security=(q.get('security')||'none').toLowerCase();return {protocol:'vless',name:decodeURIComponent(u.hash.slice(1)||q.get('remarks')||'VLESS'),server:u.hostname,port:u.port||443,uuid:decodeURIComponent(u.username),servername:q.get('sni')||q.get('peer')||u.hostname,path:q.get('path')||q.get('serviceName')||'',host:q.get('host')||'',network:normNet(q.get('type')||'tcp'),tls:security!=='none',cipher:'',alter_id:0,alpn:q.get('alpn')||'',fingerprint:q.get('fp')||'chrome',public_key:q.get('pbk')||'',short_id:q.get('sid')||''};};
 const parseVmess=(link)=>{const raw=link.slice('vmess://'.length).trim();if(raw.includes('@')){const u=new URL(link);const q=u.searchParams;return {protocol:'vmess',name:decodeURIComponent(u.hash.slice(1)||'VMess'),server:u.hostname,port:u.port||443,uuid:decodeURIComponent(u.username),servername:q.get('sni')||u.hostname,path:q.get('path')||'',host:q.get('host')||'',network:normNet(q.get('type')||'tcp'),tls:(q.get('security')||'').toLowerCase()==='tls',cipher:q.get('encryption')||'auto',alter_id:0,alpn:q.get('alpn')||'',fingerprint:q.get('fp')||'chrome',public_key:'',short_id:''};}const o=JSON.parse(decodeB64(raw));return {protocol:'vmess',name:o.ps||'VMess',server:o.add,port:o.port||443,uuid:o.id,servername:o.sni||o.host||o.add,path:o.path||'',host:o.host||'',network:normNet(o.net||'tcp'),tls:String(o.tls||'').toLowerCase()==='tls'||o.tls===true,cipher:o.scy||'auto',alter_id:o.aid||0,alpn:o.alpn||'',fingerprint:o.fp||'chrome',public_key:'',short_id:''};};
 document.getElementById('standalone-import-btn').addEventListener('click',()=>{const box=document.getElementById('standalone-import-links');const result=document.getElementById('standalone-import-result');const lines=(box.value||'').split(/\r?\n/).map(x=>x.trim()).filter(Boolean);let ok=0;const errs=[];for(const link of lines){try{let n;if(link.startsWith('vless://'))n=parseVless(link);else if(link.startsWith('vmess://'))n=parseVmess(link);else throw Error('不支持的链接');if(!n.server||!n.uuid)throw Error('缺少服务器或 UUID');if(standaloneList.querySelectorAll('[data-standalone-card]').length>=64)throw Error('最多 64 个节点');standaloneList.append(document.getElementById('standalone-node-template').content.cloneNode(true));const card=standaloneList.lastElementChild;setVal(card,'name',n.name);setVal(card,'protocol',n.protocol);setVal(card,'network',n.network);setVal(card,'server',n.server);setVal(card,'port',n.port);setVal(card,'uuid',n.uuid);setVal(card,'servername',n.servername);setVal(card,'path',n.path);setVal(card,'host',n.host);setVal(card,'cipher',n.cipher);setVal(card,'alter_id',n.alter_id);setVal(card,'alpn',n.alpn);setVal(card,'fingerprint',n.fingerprint);setVal(card,'public_key',n.public_key);setVal(card,'short_id',n.short_id);setVal(card,'tls',n.tls);setVal(card,'enabled',true);setVal(card,'skip',false);syncStandalone();ok++;fetch('/admin/geo?host='+encodeURIComponent(n.server)).then(r=>r.json()).then(g=>{if(!g||!g.country)return;const sel=card.querySelector('[name^=custom_standalone_country_]');if(!sel)return;if(![...sel.options].some(o=>o.value===g.country)){const o=document.createElement('option');o.value=g.country;o.textContent=g.country;sel.appendChild(o);}if(!sel.value)sel.value=g.country;}).catch(()=>{});}catch(err){errs.push('第 '+(ok+errs.length+1)+' 行 '+err.message);}}result.textContent='已导入 '+ok+' 个节点'+(errs.length?'，失败 '+errs.length+' 个：'+errs.join('；'):'');if(ok)box.value='';});
 syncStandalone();
}
;(()=>{
'use strict';
const $=(s,p=document)=>p.querySelector(s), all=(s,p=document)=>Array.from(p.querySelectorAll(s));
const paths={
cloud:'M6 18a4 4 0 0 1 0-8 6 6 0 0 1 11.6-1.5A4.8 4.8 0 0 1 18 18H6Z M9 13h6m-3-3v6',
server:'M3 3h18v7H3z M3 14h18v7H3z M7 6.5h1M7 17.5h1',
link:'M10 13a5 5 0 0 0 7 0l3-3a5 5 0 0 0-7-7l-2 2M14 11a5 5 0 0 0-7 0l-3 3a5 5 0 0 0 7 7l2-2',
layers:'m12 3 10 5-10 5L2 8zM2 12l10 5 10-5M2 16l10 5 10-5',
nodes:'M9 3h6v5H9zM3 16h6v5H3zM15 16h6v5h-6zM12 8v4M6 16v-4h12v4',
rules:'M4 5h4v4H4zM4 15h4v4H4zM12 7h8M12 17h8',
globe:'M22 12a10 10 0 1 1-20 0 10 10 0 1 1 20 0M2 12h20M12 2q-9 10 0 20 9-10 0-20',
monitor:'M2 12h5l3-8 4 16 3-8h5',
code:'m7 7-5 5 5 5M17 7l5 5-5 5M14 4l-4 16',
csv:'M4 3h16v18H4zM4 9h16M4 15h16M10 9v12',
save:'M4 3h12l5 5v13H3V3zM8 3v6h8V3M8 21v-7h8v7',
moon:'M21 13A9 9 0 1 1 11 3a8 8 0 0 0 10 10z',
menu:'M3 5h18M3 12h18M3 19h18',next:'m9 6 6 6-6 6',
eye:'M2 12Q12-4 22 12 12 28 2 12M15 12a3 3 0 1 1-6 0 3 3 0 1 1 6 0',
hide:'M3 3l18 18M5 8l-3 4q6 9 14 6M9 6q7-2 13 6l-3 4',
copy:'M9 9h12v12H9zM5 15H3V3h12v2',
out:'M14 3h7v7M21 3 10 14M10 4H3v17h17v-7',
refresh:'M20 5v6h-6M4 19v-6h6M20 10a8 8 0 0 0-15-3M4 14a8 8 0 0 0 15 3'};
function el(tag,cls,txt){const e=document.createElement(tag);if(cls)e.className=cls;if(txt)e.textContent=txt;return e}
function icon(key){const e=document.createElementNS('http://www.w3.org/2000/svg','svg');
e.setAttribute('viewBox','0 0 24 24');e.setAttribute('aria-hidden','true');
const p=document.createElementNS(e.namespaceURI,'path');
Object.entries({d:paths[key],fill:'none',stroke:'currentColor','stroke-width':1.75,'stroke-linecap':'round','stroke-linejoin':'round'}).forEach(([k,v])=>p.setAttribute(k,v));e.append(p);return e}
function button(key,label,cls='plain'){const b=el('button',cls);b.type='button';b.title=label;b.setAttribute('aria-label',label);b.append(icon(key));return b}
const nav=$('nav'),custom=!!$('#custom-link'),form=$('[name=mode][value=form], [name=mode][value=custom]').form,body=document.body;
const main=el('main'),shell=el('div','shell'),bar=el('header','bar'),head=el('div','head'),heading=el('div');
const toast=el('div');toast.id='toast';toast.setAttribute('role','status');
let timer;
function tell(message){toast.textContent=message;clearTimeout(timer);timer=setTimeout(()=>toast.textContent='',4500)}
const shade=el('div');shade.id='shade';
for(const child of Array.from(body.children))if(child!==nav && child.tagName!=='SCRIPT')main.append(child);
body.append(shade,shell,toast);shell.append(bar,main);
document.documentElement.lang='zh-CN';
const menu=button('menu','打开导航');menu.id='menu';
function drawer(open){body.classList.toggle('open',open);menu.setAttribute('aria-expanded',String(open));if(open)$('a.active',nav).focus()}
menu.onclick=()=>drawer(true);shade.onclick=()=>drawer(false);
document.addEventListener('keydown',e=>{if(e.key==='Escape'){drawer(false);menu.focus()}});
const theme=button('moon','切换浅色或深色模式');
function themeMode(dark){document.documentElement.classList.toggle('dark',dark);theme.setAttribute('aria-pressed',String(dark))}
try{themeMode(localStorage.getItem('cfopt.theme')==='dark')}catch{}
theme.onclick=()=>{themeMode(!document.documentElement.classList.contains('dark'));try{localStorage.setItem('cfopt.theme',theme.getAttribute('aria-pressed')==='true'?'dark':'light')}catch{}};
const actions=el('div','actions'),dirty=el('span'),save=button('save','验证并保存配置','primary');dirty.id='dirty';
const crumb=el('div','crumb','订阅管理');crumb.append(icon('next'),el('b','',custom?'自建节点':'EdgeTunnel'));
save.append('验证并保存');actions.append(dirty,theme,save);bar.append(menu,crumb,actions);
const title=$('h1'),intro=custom?title.nextElementSibling:$('.metrics').nextElementSibling;
$('.eyebrow')?.remove();title.textContent=custom?'自建节点订阅':'EdgeTunnel 订阅';
intro.textContent=custom?'按出口实测优选 CDN 入口，独立节点直接加入订阅。':'配置节点、出口与分流规则。保存后，在客户端更新订阅即可生效。';
const state=el('a','pill','验证中');state.href='#diagnostics';heading.append(title,intro);head.append(heading,state);main.prepend(head);
all('.metric').forEach((card,i)=>{const mark=el('div','mark'),info=el('div');mark.append(icon(['nodes',custom?'globe':'link','rules','layers'][i]));info.append(...card.children);card.append(mark,info)});
const sections=[];
function section(id,name,key){
 const target=document.getElementById(id);if(!target)return;
 const a=el('a','',name);a.href='#'+id;a.prepend(icon(key));nav.append(a);sections.push([target,a]);
 const legend=$(':scope>legend',target);if(legend)legend.prepend(icon(key));
 if(target.tagName==='DETAILS')a.addEventListener('click',()=>target.open=true);
}
const brand=el('a','brand','CFOpt');brand.href='#';const logo=icon('layers');logo.style.cssText='background:#315bda;color:white;border-radius:10px;padding:6px';brand.prepend(logo);
const tabs=all('a',nav).slice(0,2);tabs[0].prepend(icon('cloud'));tabs[1].prepend(icon('server'));
nav.replaceChildren(brand,el('div','navtitle','订阅管理'),...tabs,el('hr'),el('div','navtitle','当前页面'));
if(custom){
 section('custom-link','订阅地址','link');
 const ranks=all('main>details'),probe=$('input[value=probe]')?.form;
 if(probe||ranks.length){
  const area=el('fieldset');area.id='ranks';area.append(el('legend','','入口实测'));
  $('#custom-link').after(area);
  if(probe){area.append(probe);const b=$('button',probe);b.className='secondary';b.prepend(icon('refresh'))}
  area.append(...ranks);section('ranks','入口实测','monitor');
 }
 section('base-nodes','CDN 基础节点','cloud');section('standalone-nodes','独立节点','server');
 section('custom-csv','优选 CSV','csv');section('custom-rules','分流与文件名','rules');section('export-links','导出链接','out');
}else{
 $('[name=usage_url]').closest('fieldset').id='usage';
 $('[name=quota_total_requests]').closest('fieldset').id='quota';
 $('main>details').id='advanced';
 section('subscriptions','订阅地址','link');section('routing','节点与规则','rules');
 section('proxyip','国家 ProxyIP','globe');section('hosts','Host 与权重','nodes');section('sources','优选 CSV','csv');section('usage','用量与识别','monitor');section('advanced','高级 JSON','code');
 const cols=el('div','columns thirds');const names=all('input[name^=filename_]').map(e=>e.parentNode);names[0].before(cols);cols.append(...names);
 const warning=$('#subscriptions p[style]');if(warning){warning.removeAttribute('style');warning.className='notice warning'}
 all('#hosts td input').forEach((input,i)=>input.setAttribute('aria-label',['启用','域名','账户 ID','基础权重'][i%4]+' '+(Math.floor(i/4)+1)));
}
section('diagnostics','生成验证','monitor');
nav.addEventListener('click',()=>drawer(false));
function highlight(){let active=sections[0];for(const pair of sections)if(pair[0].getBoundingClientRect().top<150)active=pair;
if(innerHeight+scrollY>=document.documentElement.scrollHeight-3)active=sections.at(-1);
sections.forEach(pair=>pair[1].classList.toggle('current',pair===active))}
let frame=false;addEventListener('scroll',()=>{if(!frame){frame=true;requestAnimationFrame(()=>{frame=false;highlight()})}},{passive:true});highlight();
all('[data-copy]').forEach(b=>{
 const input=document.getElementById(b.dataset.copy),label=input.parentNode,wrap=el('div','linkrow');
 const name=label.firstChild;name.replaceWith(el('b','',name.textContent));
 const eye=button('eye','显示完整链接','eye');input.type='password';input.autocomplete='off';
 eye.onclick=()=>{const show=input.type==='password';input.type=show?'text':'password';eye.replaceChildren(icon(show?'hide':'eye'));eye.title=show?'隐藏完整链接':'显示完整链接';eye.setAttribute('aria-label',eye.title)};
 label.before(wrap);wrap.append(label,eye,b);b.prepend(icon('copy'));
});
const result=$('#copy-result');if(result){result.hidden=true;new MutationObserver(()=>tell(result.textContent)).observe(result,{childList:true})}
const msg=$('#status-message');
function status(){const txt=msg.textContent,fail=txt.includes('验证失败'),pending=txt.startsWith('正在')||txt.startsWith('等待'),caution=/使用上次|不可用|空池|旧快照/.test(txt);
 state.textContent=pending?'验证中':fail?'验证失败':caution?'查看提示':'已生成';state.className='pill '+(pending?'':fail||caution?'warning':'good');
 $('#refresh-status').disabled=pending;
 if(fail){$('#pool-counts').replaceChildren();$('#entry-stats')?.replaceChildren();$('#feed-status')?.replaceChildren()}
 if(pending||fail)all('.metric span[id]').forEach(n=>n.textContent='—')}
new MutationObserver(status).observe(msg,{childList:true});status();
$('#refresh-status').prepend(icon('refresh'));
const changes=new Set();
function changed(f){changes.add(f);dirty.textContent='有未保存的修改';save.lastChild.textContent=changes.has(form)?'保存修改':'验证并保存'}
for(const f of document.forms)f.addEventListener('input',e=>{if(e.target.name)changed(f)});
const advanced=$('#advanced form');
if(advanced){
 const format=el('button','secondary','格式化 JSON');format.type='button';
 const area=$('textarea',advanced);
 format.onclick=()=>{try{area.value=JSON.stringify(JSON.parse(area.value),null,2);changed(advanced);save.lastChild.textContent='保存 JSON';tell('已格式化，尚未保存。')}catch{tell('JSON 格式有误，请检查括号和逗号。')}};
 $('p',advanced).append(' ',format);
}
if(advanced)advanced.addEventListener('input',()=>{save.lastChild.textContent='保存 JSON'});
save.onclick=()=>{if(advanced&&changes.has(advanced)&&!changes.has(form))advanced.requestSubmit();else form.requestSubmit()};
function cardUI(card,closed){
 const header=$('.node-header',card);if(!header||$('.toggle',header))return;
 const toggle=el('button','toggle');toggle.type='button';header.insertBefore(toggle,header.lastElementChild);
 const badge=el('span');toggle.before(badge);
 function sync(){const enabled=$('[name*="_enabled_"]',card)?.checked;badge.className='pill '+(enabled?'good':'');badge.textContent=enabled?'已启用':'已停用'}
 function fold(v){card.classList.toggle('fold',v);toggle.textContent=v?'展开编辑':'收起';toggle.setAttribute('aria-expanded',String(!v))}
 toggle.onclick=()=>fold(!card.classList.contains('fold'));fold(closed);sync();card.addEventListener('change',sync);
 card.addEventListener('invalid',()=>fold(false),true);
}
all('#custom-node-list,#standalone-node-list').forEach(list=>{
 all('.node-card',list).forEach(card=>cardUI(card,true));
 new MutationObserver(items=>{for(const item of items)for(const card of item.addedNodes)if(card.nodeType===1)cardUI(card,false);changed(form)}).observe(list,{childList:true});
});
document.addEventListener('click',e=>{
 const remove=e.target.closest('[data-node-remove],[data-standalone-remove]');if(!remove)return;
 if(remove.hasAttribute('data-node-remove')&&all('#custom-node-list .node-card').length<=1){tell('至少保留一个基础节点，可关闭启用开关。');e.stopPropagation();return}
 if(!confirm('移除这台节点？保存配置后生效。'))e.stopPropagation();
},true);
addEventListener('beforeunload',e=>{if(changes.size){e.preventDefault();e.returnValue=''}});
let saving=false;
for(const f of document.forms)f.addEventListener('submit',async e=>{
 e.preventDefault();if(saving)return;
 if(f.elements.mode?.value==='probe'){
  const b=$('button',f);b.disabled=true;
  try{
   const response=await fetch(f.action,{method:'POST',body:new URLSearchParams(new FormData(f)),redirect:'error'});
   tell(response.status===202?'已请求复测已保存的出口，几分钟后刷新查看。':'无法开始复测，请刷新后重试。');
  }catch{tell('网络连接中断，请检查复测状态。')}
  finally{b.disabled=false}return;
 }
 if([...changes].some(other=>other!==f)&&!confirm(f===form?'仅保存表单，放弃高级 JSON 中的修改？':'仅保存高级 JSON，放弃表单中的修改？'))return;
 const data=new URLSearchParams(new FormData(f));
 if(new Blob([data.toString()]).size>65536){tell('配置超过 64 KB，请精简后再保存。');return}
 saving=true;main.inert=true;save.disabled=true;save.lastChild.textContent='正在验证…';
 try{
  const response=await fetch(f.action,{method:'POST',body:data,credentials:'same-origin',redirect:'error'});
  if(!response.ok){tell(response.status===403?'页面凭据失效，请刷新后重试。':'未保存，请检查配置内容和远程来源。');return}
  changes.clear();dirty.textContent='';
  try{sessionStorage.setItem('cfopt.saved','1')}catch{}
  location.reload();
 }catch{tell('网络连接中断，请检查保存结果。')}
 finally{saving=false;main.inert=false;save.disabled=false;save.lastChild.textContent='验证并保存'}
});
try{if(sessionStorage.getItem('cfopt.saved')){sessionStorage.removeItem('cfopt.saved');tell('已保存。请在客户端更新订阅。')}}catch{}
})();



document.querySelectorAll('[data-copy]').forEach(b=>b.addEventListener('click',async()=>{
 const input=document.getElementById(b.dataset.copy);
 let ok=false;
 try{if(navigator.clipboard&&isSecureContext){await navigator.clipboard.writeText(input.value);ok=true}}catch{}
 if(!ok){
  const tmp=document.createElement('textarea');tmp.value=input.value;
  tmp.style.cssText='position:fixed;top:0;left:0;opacity:0';document.body.append(tmp);
  tmp.select();try{ok=document.execCommand('copy')}catch{}tmp.remove();b.focus();
 }
 if(!ok){if(input.type==='password')b.previousElementSibling.click();input.select()}
 document.getElementById('copy-result').textContent=ok?'已复制完整地址':'已选中地址，请手动复制';
}));
"""


def proxyip_pool(c):
    url = c.get('proxyip_url', DEFAULT_PROXYIP_URL)
    limit = int(c.get('proxyip_per_country', 10))
    if not 1 <= limit <= 50:
        raise ValueError('ProxyIP count must be 1–50')
    snapshot = ROOT / ('proxyip-' + hashlib.sha256(url.encode()).hexdigest() + '.json')
    stale = False
    try:
        pool = {}
        for line in fetch(url, 300).decode('utf-8-sig').splitlines():
            if '#' not in line or line.startswith('#'):
                continue
            address, code = (s.strip() for s in line.rsplit('#', 1))
            code = code.upper()
            if code not in ('AT', 'AU', 'DE', 'GB', 'HK', 'IE', 'JP', 'KR', 'SG', 'TW', 'US'):
                continue
            try:
                parsed = urllib.parse.urlsplit('tcp://' + address)
                ip = ipaddress.ip_address(parsed.hostname)
                if not ip.is_global or not parsed.port or parsed.username or parsed.path:
                    continue
                canonical = ('[' + str(ip) + ']' if ip.version == 6 else str(ip)) + ':' + str(parsed.port)
            except ValueError:
                continue
            values = pool.setdefault(code, [])
            if canonical not in values and len(values) < (50 if code == 'HK' else limit):
                values.append(canonical)
        if not pool:
            raise ValueError('Empty ProxyIP pool')
        with LOCK:
            temp = snapshot.with_suffix('.tmp')
            temp.write_text(json.dumps(pool), encoding='utf-8')
            os.chmod(temp, 0o600)
            os.replace(temp, snapshot)
    except Exception:
        if not snapshot.exists():
            raise
        pool = {code: values[:50 if code == 'HK' else limit] for code, values in json.loads(snapshot.read_text()).items()}
        stale = True
    if 'HK' in pool:
        verified = [v for v in pool['HK'] if v in c.get('hk_proxyip_good', [])]
        pool['HK'] = (verified or pool['HK'])[:limit]
    return pool, stale


def random_ws_path(path):
    words = ('about', 'account', 'activity', 'album', 'api', 'app', 'archives',
             'article', 'blog', 'book', 'category', 'channel', 'collection',
             'content', 'course', 'data', 'directory', 'doc', 'document',
             'download', 'event', 'file', 'forum', 'friend', 'game', 'help',
             'home', 'image', 'index', 'info', 'items', 'library', 'list',
             'mall', 'media', 'member', 'mobile', 'movie', 'music', 'news',
             'novel', 'page', 'photos', 'play', 'read', 'search', 'service',
             'shop', 'static', 'story', 'support', 'trade', 'video', 'wiki')
    prefix = '/' + '/'.join(secrets.choice(words) for _ in range(1 + secrets.randbelow(3)))
    parsed = urllib.parse.urlsplit(path)
    suffix = parsed.path if parsed.path != '/' else ''
    return prefix + suffix + ('?' + parsed.query if parsed.query else '')


def add_chains(c, ordinary):
    if not c.get('proxyip_enabled', False):
        return ordinary, {'chain_nodes': 0, 'proxyip_stale': False, 'proxyip_countries': {}}
    pool, stale = proxyip_pool(c)
    nodes, counts = [], {}
    verified = any(' JP [' in n['name'] and ' WS] [CTC_CD]' in n['name'] for n in ordinary)
    jp_pool = pool.get('JP', [])
    quarantine = ROOT / 'jp-exit-quarantine.json'
    if verified and quarantine.exists():
        bad = json.loads(quarantine.read_text())
        if time.time() < bad['until']:
            jp_pool = [v for v in jp_pool if v not in bad['addresses']] or jp_pool
    jp_index = 0
    for original in ordinary:
        nodes.append(original)
        entry = country(original['name'])
        for exit_country in CHAIN_ROUTES.get(entry, []):
            addresses = pool.get(exit_country, [])
            if not addresses:
                continue
            if exit_country == 'JP' and ' WS] [CTC_CD]' in original['name']:
                addresses = [jp_pool[jp_index % len(jp_pool)]]
                jp_index += 1
            chain = copy.deepcopy(original)
            suffix = original['name'][original['name'].find('['):]
            chain['name'] = (f'{FLAGS[entry]} {entry} ↪ ' if entry == exit_country else f'{FLAGS[entry]} {entry} → {FLAGS[exit_country]} {exit_country} ') + suffix
            path = urllib.parse.urlsplit(original['ws-opts']['path'])
            # Insert BEFORE query, preserving ed=2560 and any other parameters.
            base = re.sub(r'/proxyip=[^/]*', '', path.path).rstrip('/')
            chain['ws-opts']['path'] = base + '/proxyip=' + ','.join(addresses) + ('?' + path.query if path.query else '')
            nodes.append(chain)
            key = entry + '→' + exit_country
            counts[key] = counts.get(key, 0) + 1
    return nodes, {'chain_nodes': len(nodes) - len(ordinary), 'ordinary_nodes': len(ordinary), 'chain_routes': counts, 'hk_verified': bool(set(c.get('hk_proxyip_good', [])) & set(pool.get('HK', []))), 'proxyip_stale': stale, 'proxyip_countries': {k: len(v) for k, v in pool.items()}}


def public_base_url(value):
    value = value.strip().rstrip('/')
    parsed = urllib.parse.urlsplit(value)
    if parsed.scheme not in ('http', 'https') or not parsed.hostname or parsed.username or parsed.password or parsed.query or parsed.fragment or parsed.path not in ('', '/'):
        raise ValueError('Use an HTTP(S) origin without path, credentials or query')
    parsed.port  # Validate port syntax/range.
    return urllib.parse.urlunsplit((parsed.scheme, parsed.netloc, '', '', ''))


def subscription_links(c):
    base = public_base_url(c.get('public_base_url', DEFAULT_PUBLIC_URL))
    token = urllib.parse.quote(c['subscription_token'], safe='')
    style = c.get('output_style', 'pools')
    return {name: f'{base}/admin/sub/{token}/{isp or "AUTO"}/{style}'
            for name, isp in [('自动/默认订阅', ''), ('移动订阅', 'CMCC'), ('电信订阅', 'CTC')]}


def custom_subscription_link(c):
    base = public_base_url(c.get('public_base_url', DEFAULT_PUBLIC_URL))
    token = urllib.parse.quote(c['subscription_token'], safe='')
    return f'{base}/admin/custom/sub/{token}'


def admin_form_token(c):
    key = str(c.get('subscription_token', '')).encode()
    message = ('CFOpt admin form v1:' + str(c.get('admin_password', ''))).encode()
    return hmac.new(key, message, hashlib.sha256).hexdigest()


def protect_admin_forms(page, c):
    hidden = '<input type="hidden" name="csrf_token" value="' + admin_form_token(c) + '">'
    return re.sub(r'(<form\b[^>]*>)', lambda match: match.group(1) + hidden, page)


def allowed_admin_write(c, fields, origin, host):
    supplied = fields.get('csrf_token', [''])[0]
    if supplied:
        return hmac.compare_digest(supplied, admin_form_token(c))
    return allowed_admin_origin(c, origin, host)


def allowed_admin_origin(c, origin, host):
    """Allow same-host writes and the explicitly configured public origin."""
    if not origin:
        return True
    try:
        parsed = urllib.parse.urlsplit(origin)
        if parsed.scheme not in ('http', 'https') or not parsed.netloc:
            return False
        request_host = str(host or '').lower()
        origins = {request_host}
        public = urllib.parse.urlsplit(public_base_url(c.get('public_base_url', DEFAULT_PUBLIC_URL)))
        origins.add(public.netloc.lower())
        for value in c.get('admin_allowed_origins', []):
            try:
                allowed = urllib.parse.urlsplit(public_base_url(value))
                origins.add(allowed.netloc.lower())
            except (ValueError, TypeError):
                continue
        if parsed.netloc.lower() in origins:
            return True
        # Some browsers/proxies omit the port in Origin. Treat the same
        # hostname as the direct admin origin; the admin endpoint still
        # requires Basic authentication.
        request_hostname = urllib.parse.urlsplit('//'+request_host).hostname
        return bool(request_hostname and parsed.hostname and parsed.hostname.lower() == request_hostname.lower())
    except (ValueError, TypeError):
        return False


def subscription_filename(c, isp=''):
    key = {'CMCC': 'cmcc', 'CTC': 'ctc'}.get(isp, 'default')
    value = c.get('subscription_filenames', {}).get(key, 'yuanclash.yaml').strip()
    if not value.lower().endswith(('.yaml', '.yml')) or not 1 <= len(value) <= 120 or re.search(r'[\\/:*?"<>|\x00-\x1f]', value):
        raise ValueError('Invalid subscription filename')
    return value


def compile_ini(text, read):
    section, entries = '', []
    for line in text.splitlines():
        line = line.strip()
        if not line or line.startswith((';', '#')):
            continue
        if line.startswith('['):
            section = line.lower()
        elif section == '[custom]' and '=' in line:
            key, value = line.split('=', 1)
            entries.append((key.strip(), value.strip()))
    definitions, specs, duplicates = {}, [], []
    for key, value in entries:
        if key == 'custom_proxy_group':
            parts = value.split('`')
            if len(parts) < 3 or parts[1] not in ('select', 'url-test', 'fallback', 'load-balance'):
                raise ValueError('Unsupported group definition')
            if parts[0] in definitions:
                duplicates.append(parts[0])
            else:
                # Match the existing subconverter output: the first definition
                # wins when an INI repeats the same policy-group name.
                definitions[parts[0]] = parts
        elif key == 'ruleset':
            policy, source = value.split(',', 1)
            specs.append((policy, source))
    if not definitions or not specs:
        raise ValueError('INI must define groups and rulesets')
    urls = list(dict.fromkeys(s for _, s in specs if not s.startswith('[]')))
    with concurrent.futures.ThreadPoolExecutor(max_workers=6) as pool:
        contents = dict(zip(urls, pool.map(read, urls)))
    rules = []
    valid = set(definitions) | {'DIRECT', 'REJECT'}
    allowed = {'DOMAIN', 'DOMAIN-SUFFIX', 'DOMAIN-KEYWORD', 'DOMAIN-REGEX', 'IP-CIDR', 'IP-CIDR6', 'GEOIP', 'GEOSITE', 'SRC-IP-CIDR', 'DST-PORT', 'SRC-PORT', 'PROCESS-NAME', 'PROCESS-PATH', 'NETWORK', 'MATCH', 'FINAL'}
    for policy, source in specs:
        if policy not in valid:
            raise ValueError('Unknown rule policy')
        lines = [source[2:]] if source.startswith('[]') else contents[source].splitlines()
        for line in lines:
            line = line.strip()
            if not line or line.startswith(('#', ';', '//')):
                continue
            parts = [p.strip() for p in line.split(',')]
            kind = parts[0].upper()
            if kind not in allowed:
                raise ValueError('Unsupported ruleset syntax')
            if kind in ('FINAL', 'MATCH'):
                rules.append('MATCH,' + policy)
            elif len(parts) >= 2:
                options = parts[2:]
                if any(p != 'no-resolve' for p in options):
                    raise ValueError('Unsupported ruleset options')
                rules.append(','.join([kind, parts[1], policy] + options))
            else:
                raise ValueError('Invalid rule')
    if not rules or not rules[-1].startswith('MATCH,'):
        raise ValueError('Missing final rule')
    return {'definitions': list(definitions.values()), 'rules': rules, 'duplicate_groups': duplicates,
            'ruleset_count': len(specs), 'policies': list(dict.fromkeys(policy for policy, _ in specs))}


def remote_routing(c, nodes):
    url = c['rule_template_url']
    ttl = max(60, min(86400, int(c.get('rule_cache_seconds', 300))))
    snapshot = ROOT / ('routing-' + hashlib.sha256(url.encode()).hexdigest() + '.json')
    stale = False
    try:
        routing = compile_ini(fetch(url, ttl).decode('utf-8-sig'), lambda u: fetch(u, ttl).decode('utf-8-sig'))
        # Validate regex before storing a complete last-known-good snapshot.
        checked_groups, _ = make_groups(routing['definitions'], nodes)
        group_counts(checked_groups, nodes)
        with LOCK:
            temp = snapshot.with_suffix('.tmp')
            temp.write_text(json.dumps(routing, ensure_ascii=False), encoding='utf-8')
            os.chmod(temp, 0o600)
            os.replace(temp, snapshot)
    except Exception:
        if not snapshot.exists():
            raise
        routing = json.loads(snapshot.read_text(encoding='utf-8'))
        stale = True
    groups, empty = make_groups(routing['definitions'], nodes)
    counts = group_counts(groups, nodes)
    return groups, routing['rules'], {'rule_template_url': url, 'rules_stale': stale, 'empty_groups': empty, 'duplicate_groups': routing.get('duplicate_groups', []), 'ruleset_count': routing.get('ruleset_count', 0), 'pool_counts': counts}


def group_counts(groups, nodes):
    by_name = {g['name']: g for g in groups}
    node_names = {n['name'] for n in nodes}
    def reachable(name, visited):
        if name in node_names:
            return {name}
        if name not in by_name:
            return set()
        if name in visited:
            raise ValueError('Group reference cycle')
        result = set()
        for ref in by_name[name]['proxies']:
            result |= reachable(ref, visited | {name})
        return result
    return {g['name']: len(reachable(g['name'], set())) for g in groups}


def make_groups(definitions, nodes):
    groups, empty = [], []
    valid = {p[0] for p in definitions} | {'DIRECT', 'REJECT'}
    for parts in definitions:
        name, kind, *fields = parts
        group = {'name': name, 'type': kind}
        selectors = fields
        if kind != 'select':
            if len(fields) < 3:
                raise ValueError('Missing test URL/interval')
            selectors, test_url, timer = fields[:-2], fields[-2], fields[-1]
            group['url'] = test_url
            timings = timer.split(',')
            group['interval'] = int(timings[0])
            if len(timings) > 2 and timings[2]:
                group['tolerance'] = int(timings[2])
        members = []
        for selector in selectors:
            if selector.startswith('[]'):
                ref = selector[2:]
                if ref not in valid:
                    raise ValueError('Unknown group reference')
                members.append(ref)
            else:
                pattern = re.compile(selector)
                members.extend(n['name'] for n in nodes if pattern.search(n['name']))
        if not members:
            empty.append(name)
        group['proxies'] = list(dict.fromkeys(members or ['REJECT']))
        groups.append(group)
    return groups, empty


def classic_routing(nodes):
    data = json.loads((ROOT / 'classic-routing.json').read_text(encoding='utf-8'))
    rules = data.get('rules')
    if not isinstance(rules, list) or not rules or not rules[-1].startswith('MATCH,'):
        raise ValueError('Invalid classic routing snapshot')
    names = [n['name'] for n in nodes]
    tw = [n['name'] for n in nodes if country(n['name']) == 'TW']
    groups = []
    for name, mode, icon in CLASSIC_GROUPS:
        choices = {'all': names, 'proxy-direct-all': ['Proxy', 'DIRECT', *names],
                   'tw': [*tw, 'Proxy'], 'direct': ['DIRECT', 'Proxy'],
                   'proxy-all': ['Proxy', *names], 'proxy': ['Proxy', 'DIRECT']}[mode]
        groups.append({'name': name, 'type': 'select', 'proxies': list(dict.fromkeys(choices)), 'icon': icon})
    valid = {g['name'] for g in groups} | {'DIRECT', 'REJECT'}
    split_rules = [rule.split(',') for rule in rules]
    if any(len(parts) < (2 if parts[0] == 'MATCH' else 3) for parts in split_rules):
        raise ValueError('Invalid classic rule')
    policies = [parts[1] if parts[0] == 'MATCH' else parts[2] for parts in split_rules]
    if any(policy not in valid for policy in policies):
        raise ValueError('Unknown classic routing policy')
    return groups, rules, {'rule_template_url': 'local classic snapshot', 'rules_stale': False,
                           'empty_groups': [], 'duplicate_groups': [], 'ruleset_count': 0,
                           'pool_counts': group_counts(groups, nodes), 'output_style': 'classic'}


def admin_page(c):
    def field(name, label, value='', kind='text'):
        return f'<label>{html.escape(label)}<input type="{kind}" name="{name}" value="{html.escape(str(value), quote=True)}"></label>'
    page = '<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1"><title>CFOpt 订阅管理</title><style>body{font:16px system-ui;max-width:1100px;margin:32px auto;padding:16px;background:#f4f6fa;color:#17243b}fieldset{background:white;border:1px solid #dae0e9;border-radius:12px;margin:20px 0;padding:20px}label{display:block;margin:12px 0}input:not([type=checkbox]){box-sizing:border-box;width:100%;padding:10px;border:1px solid #ccd3dd;border-radius:6px}table{width:100%}td{padding:4px}button{padding:12px 24px;background:#235ac6;color:white;border:0;border-radius:8px}small{color:#526079}</style><h1>CFOpt 订阅管理</h1><p>表单保存后在客户端更新订阅生效。空白行可添加 host 或 CSV。后台信息请勿截图公开。</p><form method="post" action="/admin"><input type="hidden" name="mode" value="form"><fieldset><legend>节点与远程路由规则</legend>'
    links = subscription_links(c) if c.get('subscription_token') else {}
    card = '<fieldset><legend>订阅地址（可直接导入 Clash Party）</legend>'
    for i, (label, link) in enumerate(links.items()):
        card += f'<label>{html.escape(label)}<input id="subscription-{i}" readonly value="{html.escape(link, quote=True)}"></label><button type="button" data-copy="subscription-{i}">复制地址</button> '
    card += '<p id="copy-result" role="status"></p><small>订阅 token 是访问凭据，请勿公开完整链接。</small>'
    if c.get('public_base_url', DEFAULT_PUBLIC_URL).startswith('http:'):
        card += '<p style="color:#a33">当前公网地址使用 HTTP，密码和订阅 token 无传输加密保护，建议启用 HTTPS。</p>'
    card += '</fieldset><script src="/admin.js" defer></script>'
    page = page.replace('<form method="post" action="/admin">', card + '<form method="post" action="/admin">', 1)
    page += field('public_base_url', '订阅域名（包含 http:// 或 https://，不带路径）', c.get('public_base_url', DEFAULT_PUBLIC_URL))
    style = c.get('output_style', 'pools')
    page += '<label>订阅分组样式<select name="output_style"><option value="classic"' + (' selected' if style == 'classic' else '') + '>经典应用分组</option><option value="pools"' + (' selected' if style == 'pools' else '') + '>CFOpt 业务与国家 Pool</option></select></label>'
    filenames = c.get('subscription_filenames', {})
    page += field('filename_default', '自动订阅文件名', filenames.get('default', 'yuanclash.yaml'))
    page += field('filename_cmcc', '移动订阅文件名', filenames.get('cmcc', '北京移动_yuanclash.yaml'))
    page += field('filename_ctc', '电信订阅文件名', filenames.get('ctc', '成都电信_yuanclash.yaml'))
    quota = c.get('request_quota_display', {})
    page += '<fieldset><legend>Clash Party 请求额度显示</legend><small>客户端只能显示流量单位；按下方比例将 UsagePanel 请求次数换算成 KB。默认 1000 次 = 1 KB，因此 70 万次显示为 700 KB。</small>'
    page += field('quota_total_requests', '面板不可用时的总请求次数', quota.get('total_requests', 700000), 'number')
    page += field('quota_requests_per_kib', '每 1 KB 代表的请求次数', quota.get('requests_per_kib', 1000), 'number')
    page += field('quota_expire', '显示到期时间（Unix 秒）', quota.get('expire', 4102329600), 'number') + '</fieldset>'
    page += field('node_uri', 'VLESS 节点 URI', c['node_uri'], 'password')
    checked = 'checked' if c.get('random_ws_path', False) else ''
    page += '<input type="hidden" name="random_ws_path_present" value="1">'
    page += f'<label><input type="checkbox" name="random_ws_path" {checked}> 随机 WS 路径（仅 EdgeTunnel 订阅）</label>'
    page += '<small>每次生成时，为每个节点增加 1～3 段随机目录，保留原路径、ProxyIP 和查询参数。节点名称不受影响。自建节点保持固定路径。</small>'
    page += field('rule_template_url', 'GitHub 路由模板 INI 地址（空白则使用原配置规则）', c.get('rule_template_url', ''))
    page += field('rule_cache_seconds', '规则缓存秒数（60–86400）', c.get('rule_cache_seconds', 300), 'number')
    page += '<small>INI、ruleset 与国家 Pool 按模板实时编译。下载失败保留上次完整成功快照。</small></fieldset><fieldset id="proxyip"><legend>国家 ProxyIP 链式节点</legend>'
    checked = 'checked' if c.get('proxyip_enabled', False) else ''
    page += f'<label><input type="checkbox" name="proxyip_enabled" {checked}> 生成指定国家 ProxyIP 节点</label>'
    page += field('proxyip_url', 'ProxyIP 池 HTTPS 地址', c.get('proxyip_url', DEFAULT_PROXYIP_URL))
    page += field('proxyip_per_country', '每个国家候选数量（1–50）', c.get('proxyip_per_country', 10), 'number')
    page += field('hk_proxyip_good', 'EdgeTunnel 已验证香港出口（HK_PROXYIP_GOOD，JSON 数组或逗号分隔，留空使用测速榜）', ','.join(c.get('hk_proxyip_good', [])))
    page += '<small>只使用验证名单与本轮香港候选的交集，无交集则回退测速榜。</small>'
    page += '<small>同国家 ↪；DE → IE/AT；GB → IE。入口 IP 是 CSV 测点结果，不代表出口国家。ProxyIP 列表写入 WS 路径，不仅是名称标记。候选池测速不等于所有业务解锁保证。</small></fieldset><fieldset id="hosts"><legend>Host 多选与账户关联</legend><small>基础权重 0.01–100，默认 1。相同用量时权重 2 约分配双倍节点。用量保护优先。</small><table><tr><th>启用</th><th>域名</th><th>UsagePanel 账户 ID</th><th>基础权重</th></tr>'
    hosts = c['hosts'] + [{'name': '', 'enabled': True}] * 3
    page += f'<input type="hidden" name="host_count" value="{len(hosts)}">'
    for i, h in enumerate(hosts):
        checked = 'checked' if h.get('enabled', True) else ''
        page += f'<tr><td><input type="checkbox" name="host_enabled_{i}" {checked}></td><td>' + field(f'host_name_{i}', '', h['name']) + '</td><td>' + field(f'host_account_{i}', '', h.get('usage_account', ''), 'number') + '</td><td>' + field(f'host_weight_{i}', '', h.get('weight', 1), 'number').replace('type="number"', 'type="number" min="0.01" max="100" step="any"') + '</td></tr>'
    page += '</table></fieldset><fieldset><legend>优选 CSV 与地区匹配</legend><small>运营商填 CMCC / CTC / CUCC；地区留空表示不限。地区为查询服务地名子串。</small>'
    sources = c['sources'] + [{'name': '', 'url': '', 'default': True}] * 2
    page += f'<input type="hidden" name="source_count" value="{len(sources)}">'
    for i, s in enumerate(sources):
        page += '<fieldset>'
        for key, label in [('name', '名称'), ('url', 'HTTPS CSV 地址'), ('isp', '运营商'), ('region', '地区')]:
            page += field(f'source_{key}_{i}', label, s.get(key, ''))
        checked = 'checked' if s.get('default', True) else ''
        page += f'<label><input type="checkbox" name="source_default_{i}" {checked}> 未识别时采用此列表</label></fieldset>'
    page += '</fieldset><fieldset><legend>用量与请求者识别</legend>'
    page += field('usage_url', '用量 API（含私密 token）', c['usage_url'], 'password')
    page += field('usage_panel_url', 'UsagePanel 地址', c.get('usage_panel', {}).get('url', ''))
    page += field('usage_panel_cookie', '管理员 Cookie（留空保留现有凭据）', '', 'password')
    page += field('disable_gap', '停用用量差距（0–1）', c.get('disable_gap', .35), 'number').replace('type="number" name="disable_gap"', 'type="number" step="0.01" name="disable_gap"')
    page += field('geo_url', '公网 IP 查询 API（会向该服务发送请求者 IP；空白禁用）', c.get('geo_url', ''))
    page += field('trusted_proxies', '可信 Tunnel 来源 IP（逗号分隔）', ','.join(c.get('trusted_proxies', [])))
    page += '</fieldset><button>验证并保存配置</button></form><details><summary>高级 JSON 编辑（含敏感配置）</summary><form method="post" action="/admin"><textarea name="config" style="width:100%;height:400px">' + html.escape(json.dumps({k: v for k, v in c.items() if k not in ('admin_password', 'subscription_token')}, ensure_ascii=False, indent=2)) + '</textarea><p><button>验证并保存 JSON</button></p></form></details>'
    page = re.sub(r'<style>.*?</style>', lambda _: '<style>' + ADMIN_CSS + '</style>', page, count=1, flags=re.S)
    page = page.replace('<h1>CFOpt 订阅管理</h1>', '<nav><a class="active" href="/admin">动态 EdgeTunnel</a><a href="/admin/custom">自建节点订阅</a><a href="#subscriptions">订阅地址</a><a href="#routing">节点与规则</a><a href="#proxyip">国家 ProxyIP</a><a href="#hosts">域名与用量</a><a href="#sources">优选 CSV</a><a href="#diagnostics">Pool 验证</a></nav><div class="eyebrow">PRIVATE NETWORK CONSOLE</div><h1>CFOpt 订阅管理</h1><div class="metrics"><div class="metric"><small>生成节点</small><span id="metric-nodes">—</span></div><div class="metric"><small>ProxyIP 链式节点</small><span id="metric-chains">—</span></div><div class="metric"><small>路由规则</small><span id="metric-rules">—</span></div><div class="metric"><small>策略组</small><span id="metric-groups">—</span></div></div>')
    page = page.replace('<fieldset><legend>订阅地址', '<fieldset id="subscriptions"><legend>订阅地址', 1).replace('<fieldset><legend>节点与远程', '<fieldset id="routing"><legend>节点与远程', 1).replace('<fieldset><legend>优选 CSV', '<fieldset id="sources"><legend>优选 CSV', 1)
    page += '<fieldset id="diagnostics"><legend>生成与 Pool 验证</legend><label>检查来源 <select id="stats-isp"><option value="">默认来源</option><option value="CTC">中国电信</option><option value="CMCC">中国移动</option><option value="CUCC">中国联通</option></select></label><div id="entry-stats" style="overflow:auto"></div><p id="status-message" role="status">等待检查</p><button id="refresh-status" type="button">重新验证</button><div class="status-box"><div id="pool-counts" class="pool-list"></div></div></fieldset>'
    return protect_admin_forms(page, c)


def custom_admin_page(c):
    settings = custom_defaults(c)
    def field(name, label, value='', kind='text', extra=''):
        return (f'<label>{html.escape(label)}<input type="{kind}" name="{name}" '
                f'value="{html.escape(str(value), quote=True)}" {extra}></label>')
    link = custom_subscription_link(c)
    page = ('<!doctype html><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">'
            '<title>自建节点订阅</title><style>' + ADMIN_CSS + '</style>'
            '<nav><a href="/admin">动态 EdgeTunnel</a><a class="active" href="/admin/custom">自建节点订阅</a>'
            '<a href="#custom-link">订阅地址</a><a href="#base-nodes">基础节点</a><a href="#standalone-nodes">独立节点</a><a href="#custom-csv">优选 CSV</a>'
            '<a href="#custom-rules">分流规则</a><a href="#diagnostics">生成验证</a></nav>'
            '<div class="eyebrow">PRIVATE NETWORK CONSOLE</div><h1>自建节点订阅</h1>'
            '<p>合并 CSV 与公开优选 IP，按实际代理延迟为各出口独立选择前 10 个 IP 入口和最多 5 个实测域名入口，不限制入口地区。</p>'
            '<div class="metrics"><div class="metric"><small>生成节点</small><span id="metric-nodes">—</span></div>'
            '<div class="metric"><small>候选地区</small><span>不限</span></div><div class="metric"><small>每个出口</small><span>10+5</span></div>'
            '<div class="metric"><small>策略组</small><span id="metric-groups">—</span></div></div>'
            '<fieldset id="custom-link"><legend>自建节点订阅地址</legend>'
            f'<label>可直接导入 Clash Party<input id="custom-subscription" readonly value="{html.escape(link, quote=True)}"></label>'
            '<button type="button" data-copy="custom-subscription">复制地址</button><p id="copy-result" role="status"></p>'
            '<small>固定槽位名称不会包含实时速度或 IP，CSV 更新后仍可保留 Clash 的手动选择。</small></fieldset>')
    if os.environ.get('CFOPT_PROBE_BIN'):
        page += ('<form method="post" action="/admin/custom"><input type="hidden" name="mode" value="probe">'
                 '<button>立即复测已保存的出口</button><small>后台运行约数分钟，完成后刷新本页查看排名，再更新客户端订阅。</small></form>')
    rankings = read_rankings()
    domain_rankings = read_domain_rankings()
    for base in settings['nodes']:
        if not base.get('enabled', True):
            continue
        snapshot = rankings.get(ranking_key(settings, base))
        if not snapshot or time.time() - snapshot['timestamp'] >= 7200:
            continue
        label = html.escape(channel_label(base))
        stamp = time.strftime('%H:%M', time.gmtime(snapshot['timestamp'] + 28800))
        page += (f'<details><summary>{label} · {stamp} 北京时间 · 查看两轮实测</summary>'
                 '<table><tr><th>编号</th><th>入口</th><th>第一轮</th><th>第二轮</th></tr>')
        for i, entry in enumerate(snapshot['entries']):
            marker = 'Peak ' if entry.get('peak') else ''
            page += f'<tr><td>{marker}{i:02d}</td><td>{html.escape(entry["region"])}</td>'
            for delay in entry['delays']:
                page += '<td>' + (f'{delay} ms' if delay else '超时') + '</td>'
            page += '</tr>'
        domain_snapshot = domain_rankings.get(ranking_key(settings, base), {})
        if time.time() - domain_snapshot.get('timestamp', 0) < 7200:
            for i, entry in enumerate(domain_snapshot.get('entries', [])):
                page += f'<tr><td>域名-{i:02d}</td><td>{html.escape(entry["server"])}</td>'
                for delay in entry['delays']:
                    page += '<td>' + (f'{delay} ms' if delay else '超时') + '</td>'
                page += '</tr>'
        page += '</table></details>'
    page += '<form method="post" action="/admin/custom"><input type="hidden" name="mode" value="custom">'
    page += '<fieldset id="base-nodes"><legend>基础 VLESS WS TLS 节点</legend><small>server 和 port 将由 CSV 优选入口替换，不需要填写。支持以后添加多个基础节点。</small>'
    nodes = settings['nodes']
    page += f'<input type="hidden" name="custom_node_count" value="{len(nodes)}">'
    page += '<datalist id="exit-countries">'
    for code, country_name in [('JP', '日本'), ('HN', '洪都拉斯'), ('US', '美国'), ('HK', '中国香港'), ('TW', '中国台湾'), ('SG', '新加坡'), ('KR', '韩国'), ('DE', '德国'), ('GB', '英国'), ('NL', '荷兰'), ('FR', '法国'), ('CA', '加拿大'), ('AU', '澳大利亚'), ('MY', '马来西亚'), ('TH', '泰国'), ('VN', '越南'), ('IN', '印度'), ('AE', '阿联酋'), ('CH', '瑞士'), ('SE', '瑞典'), ('BR', '巴西'), ('CN', '中国')]:
        page += f'<option value="{code}">{country_name}</option>'
    page += '</datalist>'

    def node_card(node, i):
        alias, code = channel_parts(node)
        checked = 'checked' if node.get('enabled', True) else ''
        verify = 'checked' if node.get('skip_cert_verify', False) else ''
        label = channel_label(node) if node.get('name') else '新出口'
        card = ('<section class="node-card" data-node-card><div class="node-header">'
                f'<strong>{html.escape(label)}</strong><button class="secondary" type="button" data-node-remove>移除</button></div>')
        card += f'<input type="hidden" name="custom_node_name_{i}" value="{html.escape(node.get("name", ""), quote=True)}">'
        card += '<div class="grid">'
        card += field(f'custom_node_display_name_{i}', '展示名称', alias)
        card += field(f'custom_node_exit_country_{i}', '出口国家/地区代码', code, extra='list="exit-countries" maxlength="2" pattern="[A-Za-z]{2}" placeholder="JP"')
        card += field(f'custom_node_uuid_{i}', 'UUID', node.get('uuid', ''))
        card += field(f'custom_node_servername_{i}', 'TLS SNI', node.get('servername', ''))
        card += field(f'custom_node_ws_host_{i}', 'WS Host（留空使用 SNI）', node.get('ws_host', ''))
        card += field(f'custom_node_fingerprint_{i}', '客户端指纹', node.get('client_fingerprint', 'chrome'))
        card += '<div class="wide">' + field(f'custom_node_path_{i}', 'WebSocket Path', node.get('path', '')) + '</div>'
        card += f'<label><input type="checkbox" name="custom_node_enabled_{i}" {checked}> 启用</label>'
        card += f'<label><input type="checkbox" name="custom_node_skip_{i}" {verify}> 跳过证书验证</label>'
        return card + '</div></section>'

    page += '<div id="custom-node-list">' + ''.join(node_card(node, i) for i, node in enumerate(nodes)) + '</div>'
    page += '<template id="custom-node-template">' + node_card({'name': '', 'enabled': True}, 'NEW') + '</template>'
    page += '<button type="button" class="secondary" id="custom-node-add">＋ 添加出口机器</button>'
    page += '<small class="hint">国家代码决定展示国旗，可填写任意两位 ISO 国家或地区代码。保存后后台重新测速。</small>'
    page += '</fieldset>'
    standalone = settings.get('standalone_nodes', [])
    page += f'<input type="hidden" name="custom_standalone_count" value="{len(standalone)}">'
    def select_field(name, label, value, options):
        opts = ''.join(f'<option value="{v}" {"selected" if str(value) == v else ""}>{html.escape(t)}</option>' for v, t in options)
        return f'<label>{html.escape(label)}<select name="{name}">{opts}</select></label>'
    def standalone_card(node, i):
        checked = 'checked' if node.get('enabled', True) else ''
        verify = 'checked' if node.get('skip_cert_verify', False) else ''
        tls_checked = 'checked' if node.get('tls', True) else ''
        label = channel_label(node) if node.get('name') else '新独立节点'
        code = str(node.get('exit_country', '') or '').upper()
        card = ('<section class="node-card" data-standalone-card><div class="node-header">'
                f'<strong>{html.escape(label)}</strong><button class="secondary" type="button" data-standalone-remove>移除</button></div>')
        card += '<div class="grid">'
        card += field(f'custom_standalone_name_{i}', '节点名称', node.get('name', ''))
        card += select_field(f'custom_standalone_country_{i}', '出口国家/地区（显示国旗+代码）', code, [('', '不显示')] + COUNTRIES)
        card += select_field(f'custom_standalone_protocol_{i}', '协议', node.get('protocol', 'vless'), [('vless', 'VLESS'), ('vmess', 'VMess')])
        card += select_field(f'custom_standalone_network_{i}', '传输方式', node.get('network', 'xhttp'), [('xhttp', 'xHTTP'), ('ws', 'WebSocket'), ('grpc', 'gRPC'), ('tcp', 'TCP'), ('h2', 'HTTP/2')])
        card += field(f'custom_standalone_server_{i}', '服务器 / 域名', node.get('server', ''))
        card += field(f'custom_standalone_port_{i}', '端口', node.get('port', 443), 'number', 'min="1" max="65535"')
        card += field(f'custom_standalone_uuid_{i}', 'UUID', node.get('uuid', ''))
        card += field(f'custom_standalone_servername_{i}', 'TLS SNI', node.get('servername', ''))
        card += field(f'custom_standalone_path_{i}', 'Path / Service Name', node.get('path', ''))
        card += field(f'custom_standalone_host_{i}', 'Host（留空用 SNI）', node.get('host', ''))
        card += field(f'custom_standalone_cipher_{i}', 'VMess 加密', node.get('cipher', 'auto'))
        card += field(f'custom_standalone_alter_id_{i}', 'VMess alterId', node.get('alter_id', 0), 'number', 'min="0"')
        card += field(f'custom_standalone_alpn_{i}', 'ALPN（逗号分隔）', ','.join(alpn_list(node.get('alpn'))))
        card += field(f'custom_standalone_fingerprint_{i}', '客户端指纹', node.get('client_fingerprint', 'chrome'))
        card += field(f'custom_standalone_public_key_{i}', 'REALITY 公钥（可选）', node.get('public_key', ''))
        card += field(f'custom_standalone_short_id_{i}', 'REALITY shortId（可选）', node.get('short_id', ''))
        card += f'<label><input type="checkbox" name="custom_standalone_tls_{i}" {tls_checked}> TLS</label>'
        card += f'<label><input type="checkbox" name="custom_standalone_enabled_{i}" {checked}> 启用</label>'
        card += f'<label><input type="checkbox" name="custom_standalone_skip_{i}" {verify}> 跳过证书验证</label>'
        return card + '</div></section>'
    page += ('<fieldset id="standalone-nodes"><legend>独立节点（VLESS / VMess 多协议）</legend>'
             '<small>不参与 CSV 测速/替换，按填写的服务器、端口、SNI、Path 原样写入订阅。支持 vless:// 与 vmess:// 链接导入。</small>')
    page += ('<label>从链接导入（每行一个 vless:// 或 vmess://）'
             '<textarea id="standalone-import-links" rows="3" placeholder="vless://uuid@host:443?security=tls&type=xhttp&sni=...&path=...#名称&#10;vmess://eyJ2IjoiMiIsInBzIjoi..."></textarea></label>'
             '<button type="button" class="secondary" id="standalone-import-btn">解析并添加</button>'
             '<p id="standalone-import-result" role="status"></p>')
    page += '<div id="standalone-node-list">' + ''.join(standalone_card(node, i) for i, node in enumerate(standalone)) + '</div>'
    page += '<template id="standalone-node-template">' + standalone_card({'name': '', 'enabled': True}, 'NEW') + '</template>'
    page += '<button type="button" class="secondary" id="standalone-node-add">＋ 添加独立节点</button>'
    page += '</fieldset><fieldset id="custom-csv"><legend>入口优选 CSV</legend>'
    page += '<small>不限地区，CSV 速度达标者优先入围，同时加入 CleanIP 与 VVHan 的公开候选。按 IP 和端口去重。安装探测内核后，按两轮实际代理延迟优选，晚间每 15 分钟、平时每小时复测。无有效快照时按 CSV 排序。</small>'
    page += field('custom_domain_url', '公共域名候选列表（HTTPS，可选）', settings['domain_candidate_url'])
    page += field('custom_speed_threshold', '速度阈值（MB/s）', settings['speed_threshold'], 'number', 'step="0.1" min="0"')
    sources = settings['sources'] + [{'name': '', 'url': ''}] * 2
    page += f'<input type="hidden" name="custom_source_count" value="{len(sources)}">'
    for i, source in enumerate(sources):
        page += '<div class="grid">' + field(f'custom_source_name_{i}', '列表名称', source.get('name', ''))
        page += field(f'custom_source_url_{i}', 'HTTPS CSV 地址', source.get('url', '')) + '</div>'
    page += '</fieldset><fieldset id="custom-rules"><legend>分流与文件名</legend>'
    page += field('custom_filename', '订阅文件名', settings['filename'])
    page += field('custom_rule_url', 'GitHub 路由模板 INI 地址', settings['rule_template_url'])
    page += field('custom_rule_cache', '规则缓存秒数（60–86400）', settings['rule_cache_seconds'], 'number')
    page += '<small>读取 INI 的域名/IP 分流规则，但不使用其中的国家匹配或自动测速 Pool。每个业务策略组都直接列出全部生成节点和 DIRECT，均为手动 select。</small>'
    page += '</fieldset><button>验证并保存自建节点配置</button></form>'
    page += ('<fieldset id="export-links"><legend>导出链接（本地客户端测试）</legend>'
             '<small>独立节点直接导出完整 URI；CDN 基础节点使用当前实测排名第一的入口（无实测快照时回退 CSV 首选）。</small>')
    enabled_standalone = [n for n in settings.get('standalone_nodes', []) if n.get('enabled', True)]
    if enabled_standalone:
        page += '<h3>独立节点</h3>'
        for i, node in enumerate(enabled_standalone):
            link = standalone_link(node)
            page += (f'<label>{html.escape(node["name"])}'
                     f'<input id="export-standalone-{i}" readonly value="{html.escape(link, quote=True)}"></label>'
                     f'<button type="button" data-copy="export-standalone-{i}">复制</button>')
    rankings_for_export = read_rankings()
    page += '<h3>CDN 基础节点（最优入口）</h3>'
    shown = False
    cdn_index = 0
    for base in settings.get('nodes', []):
        if not base.get('enabled', True):
            continue
        snapshot = rankings_for_export.get(ranking_key(settings, base), {})
        entries = snapshot.get('entries', []) if time.time() - snapshot.get('timestamp', 0) < 7200 else []
        if not entries:
            try:
                entries = custom_candidates(settings)[0][:1]
            except Exception:
                entries = []
        if not entries:
            page += f'<p>{html.escape(channel_label(base))}：暂无可用入口</p>'
            continue
        link = base_cdn_link(base, entries[0], channel_label(base))
        page += (f'<label>{html.escape(channel_label(base))} · 最优 {html.escape(str(entries[0]["server"]))}:{entries[0]["port"]}'
                 f'<input id="export-cdn-{cdn_index}" readonly value="{html.escape(link, quote=True)}"></label>'
                 f'<button type="button" data-copy="export-cdn-{cdn_index}">复制</button>')
        cdn_index += 1
        shown = True
    if not shown and not enabled_standalone:
        page += '<p>暂无启用的独立节点或 CDN 基础节点</p>'
    page += '</fieldset>'
    page += ('<fieldset id="diagnostics"><legend>生成验证</legend><p id="status-message" data-endpoint="/admin/custom/status" role="status">等待检查</p>'
             '<button id="refresh-status" type="button">重新验证</button><div class="status-box"><div id="pool-counts" class="pool-list"></div></div></fieldset>'
             '<script src="/admin.js" defer></script>')
    return protect_admin_forms(page, c)


def form_custom_config(c, fields):
    new = copy.deepcopy(c)
    value = lambda key: fields.get(key, [''])[0].strip()
    nodes = []
    count = int(value('custom_node_count'))
    if not 1 <= count <= 64:
        raise ValueError('Too many custom nodes')
    for i in range(count):
        name = value(f'custom_node_name_{i}')
        alias = value(f'custom_node_display_name_{i}')
        code = value(f'custom_node_exit_country_{i}').upper()
        if not name and not alias:
            continue
        name = name or (f'{alias}[{code}]' if code else alias)
        node = {'name': name, 'uuid': value(f'custom_node_uuid_{i}'),
                      'servername': value(f'custom_node_servername_{i}'),
                      'path': value(f'custom_node_path_{i}'),
                      'client_fingerprint': value(f'custom_node_fingerprint_{i}') or 'chrome',
                      'skip_cert_verify': f'custom_node_skip_{i}' in fields,
                      'enabled': f'custom_node_enabled_{i}' in fields}
        if f'custom_node_display_name_{i}' in fields:
            node['display_name'] = alias or name
            node['exit_country'] = code
        if value(f'custom_node_ws_host_{i}'):
            node['ws_host'] = value(f'custom_node_ws_host_{i}')
        nodes.append(node)
    sources = []
    count = int(value('custom_source_count'))
    if not 1 <= count <= 64:
        raise ValueError('Too many custom sources')
    for i in range(count):
        url = value(f'custom_source_url_{i}')
        if not url:
            continue
        sources.append({'name': value(f'custom_source_name_{i}'), 'url': url})
    standalone = []
    count = int(value('custom_standalone_count') or 0)
    if not 0 <= count <= 64:
        raise ValueError('Too many standalone nodes')
    for i in range(count):
        name = value(f'custom_standalone_name_{i}')
        server = value(f'custom_standalone_server_{i}')
        if not name and not server:
            continue
        standalone.append({'name': name, 'server': server, 'port': int(value(f'custom_standalone_port_{i}') or 443),
                           'exit_country': value(f'custom_standalone_country_{i}'),
                           'uuid': value(f'custom_standalone_uuid_{i}'),
                           'protocol': value(f'custom_standalone_protocol_{i}') or 'vless',
                           'network': value(f'custom_standalone_network_{i}') or 'xhttp',
                           'servername': value(f'custom_standalone_servername_{i}'),
                           'path': value(f'custom_standalone_path_{i}'),
                           'host': value(f'custom_standalone_host_{i}'),
                           'cipher': value(f'custom_standalone_cipher_{i}') or 'auto',
                           'alter_id': int(value(f'custom_standalone_alter_id_{i}') or 0),
                           'alpn': value(f'custom_standalone_alpn_{i}'),
                           'public_key': value(f'custom_standalone_public_key_{i}'),
                           'short_id': value(f'custom_standalone_short_id_{i}'),
                           'client_fingerprint': value(f'custom_standalone_fingerprint_{i}') or 'chrome',
                           'tls': f'custom_standalone_tls_{i}' in fields,
                           'skip_cert_verify': f'custom_standalone_skip_{i}' in fields,
                           'enabled': f'custom_standalone_enabled_{i}' in fields})
    new['custom_subscription'] = {
        'filename': value('custom_filename'), 'speed_threshold': float(value('custom_speed_threshold')),
        'domain_candidate_url': value('custom_domain_url') if 'custom_domain_url' in fields else DEFAULT_DOMAIN_CANDIDATE_URL,
        'rule_template_url': value('custom_rule_url'),
        'rule_cache_seconds': int(value('custom_rule_cache')), 'sources': sources, 'nodes': nodes,
        'standalone_nodes': standalone,
    }
    validate_custom_settings(new)
    return new


def form_config(c, fields):
    new = copy.deepcopy(c)
    if 'random_ws_path_present' in fields:
        new['random_ws_path'] = 'random_ws_path' in fields
    value = lambda k: fields.get(k, [''])[0].strip()
    new['public_base_url'] = public_base_url(fields.get('public_base_url', [c.get('public_base_url', DEFAULT_PUBLIC_URL)])[0])
    new['output_style'] = fields.get('output_style', [c.get('output_style', 'pools')])[0].strip()
    if new['output_style'] not in ('classic', 'pools'):
        raise ValueError('Unknown output style')
    existing_names = c.get('subscription_filenames', {})
    defaults = {'default': 'yuanclash.yaml', 'cmcc': '北京移动_yuanclash.yaml', 'ctc': '成都电信_yuanclash.yaml'}
    new['subscription_filenames'] = {key: fields.get('filename_' + key, [existing_names.get(key, defaults[key])])[0].strip() for key in defaults}
    for key in new['subscription_filenames']:
        subscription_filename(new, {'cmcc': 'CMCC', 'ctc': 'CTC'}.get(key, ''))
    previous_quota = c.get('request_quota_display', {})
    new['request_quota_display'] = {
        'total_requests': int(fields.get('quota_total_requests', [previous_quota.get('total_requests', 700000)])[0]),
        'requests_per_kib': int(fields.get('quota_requests_per_kib', [previous_quota.get('requests_per_kib', 1000)])[0]),
        'expire': int(fields.get('quota_expire', [previous_quota.get('expire', 4102329600)])[0]),
    }
    subscription_userinfo({**new, 'usage_panel': {}})
    if 'proxyip_url' in fields:
        new['proxyip_enabled'] = 'proxyip_enabled' in fields
        new['proxyip_url'] = value('proxyip_url')
        if 'hk_proxyip_good' in fields:
            raw = value('hk_proxyip_good')
            values = json.loads(raw) if raw.startswith('[') else raw.split(',')
            new['hk_proxyip_good'] = [v.strip() for v in values if v.strip()]
        new['proxyip_per_country'] = int(value('proxyip_per_country'))
        if not 1 <= new['proxyip_per_country'] <= 50:
            raise ValueError('ProxyIP count out of range')
    for key in ('node_uri', 'usage_url', 'rule_template_url', 'geo_url'):
        new[key] = value(key)
    new['rule_cache_seconds'] = int(value('rule_cache_seconds'))
    new['disable_gap'] = float(value('disable_gap'))
    if not 60 <= new['rule_cache_seconds'] <= 86400 or not 0 <= new['disable_gap'] <= 1:
        raise ValueError('Threshold out of range')
    new['trusted_proxies'] = [str(ipaddress.ip_address(p.strip())) for p in value('trusted_proxies').split(',') if p.strip()]
    panel = new.setdefault('usage_panel', {})
    panel['url'] = value('usage_panel_url')
    if value('usage_panel_cookie'):
        panel['admin_cookie'] = value('usage_panel_cookie')
    if not panel['url']:
        new.pop('usage_panel')
    new['hosts'], new['sources'] = [], []
    host_count, source_count = int(value('host_count')), int(value('source_count'))
    if not 1 <= host_count <= 64 or not 1 <= source_count <= 64:
        raise ValueError('Too many entries')
    for i in range(host_count):
        name = value(f'host_name_{i}')
        if not name:
            continue
        if not re.fullmatch(r'[a-zA-Z0-9.-]+', name) or name in [h['name'] for h in new['hosts']]:
            raise ValueError('Invalid/duplicate host')
        h = {'name': name, 'enabled': f'host_enabled_{i}' in fields}
        if value(f'host_account_{i}'):
            h['usage_account'] = int(value(f'host_account_{i}'))
        h['weight'] = float(fields.get(f'host_weight_{i}', [1])[0])
        if not 0.01 <= h['weight'] <= 100:
            raise ValueError('Host weight out of range')
        new['hosts'].append(h)
    for i in range(source_count):
        url = value(f'source_url_{i}')
        if not url:
            continue
        new['sources'].append({k: value(f'source_{k}_{i}') for k in ('name', 'url', 'isp', 'region')} | {'default': f'source_default_{i}' in fields})
    return new


def fetch(url, ttl=300, headers=None):
    parsed = urllib.parse.urlsplit(url)
    if parsed.scheme != 'https' or not parsed.hostname:
        raise ValueError('Sources must use HTTPS')
    cache_key = (url, hashlib.sha256(json.dumps(headers or {}, sort_keys=True).encode()).hexdigest())
    with LOCK:
        item = CACHE.get(cache_key)
        if item and time.time() - item[0] < ttl:
            return item[1]
    req = urllib.request.Request(url, headers={'User-Agent': 'CFOpt-Subscription/1.0', **(headers or {})})
    with urllib.request.urlopen(req, timeout=12) as r:
        data = r.read(4 * 1024 * 1024 + 1)
    if len(data) > 4 * 1024 * 1024:
        raise ValueError('Source too large')
    with LOCK:
        CACHE[cache_key] = (time.time(), data)
    return data


def config():
    with LOCK:
        return json.loads((ROOT / 'config.json').read_text())


def usage_json(url, headers=None, expected_type=dict):
    # Serialise refreshes so simultaneous subscriptions share one result.
    key = (url, hashlib.sha256(json.dumps(headers or {}, sort_keys=True).encode()).hexdigest())
    with USAGE_LOCK:
        now = time.monotonic()
        item = USAGE_CACHE.get(key)
        if item and now - item[0] < USAGE_CACHE_SECONDS:
            return copy.deepcopy(item[1])
        if now < USAGE_RETRY_AFTER.get(key, 0):
            raise ValueError('Usage refresh is in retry cooldown')
        try:
            # Only validated JSON enters the hour cache. Invalid HTML/JSON
            # must be fetched again after the five-minute cooldown.
            raw = fetch(url, 0, headers=headers) if headers else fetch(url, 0)
            data = json.loads(raw)
            if not isinstance(data, expected_type):
                raise ValueError('Invalid usage response')
            if isinstance(data, dict) and data.get('success') is False:
                raise ValueError('Usage provider reported failure')
        except Exception:
            USAGE_RETRY_AFTER[key] = time.monotonic() + USAGE_RETRY_SECONDS
            raise
        USAGE_CACHE[key] = (time.monotonic(), data)
        USAGE_RETRY_AFTER.pop(key, None)
        return copy.deepcopy(data)


def panel_accounts(c):
    panel = c.get('usage_panel')
    if not panel:
        return []
    # Public usage request performs the panel's normal throttled refresh; never force.
    usage_json(c['usage_url'])
    data = usage_json(panel['url'].rstrip('/') + '/admin/config.json',
                      headers={'Cookie': 'admin_token=' + panel['admin_cookie']}, expected_type=list)
    if not isinstance(data, list):
        raise ValueError('UsagePanel did not return account data')
    return data


def subscription_userinfo(c):
    display = c.get('request_quota_display', {})
    requests_per_kib = int(display.get('requests_per_kib', 1000))
    fallback_total = int(display.get('total_requests', 700000))
    expire = int(display.get('expire', 4102329600))
    if not 1 <= requests_per_kib <= 1000000 or fallback_total < 0 or expire < 0:
        raise ValueError('Invalid request quota display')
    used, total = 0, fallback_total
    try:
        wanted = {str(h['usage_account']) for h in c.get('hosts', []) if h.get('usage_account') is not None}
        accounts = [a for a in panel_accounts(c) if not wanted or str(a.get('ID')) in wanted]
        values = []
        for account in accounts:
            usage = account.get('Usage', {})
            account_used, account_total = int(usage['total']), int(usage['max'])
            if usage.get('success') and account_used >= 0 and account_total > 0:
                values.append((account_used, account_total))
        if values:
            used, total = sum(v[0] for v in values), sum(v[1] for v in values)
    except Exception:
        pass
    # Clash only supports byte traffic. Here one displayed KiB represents a
    # configurable number of requests; this is quota telemetry, not bandwidth.
    to_bytes = lambda requests: round(requests / requests_per_kib * 1024)
    return f'upload={to_bytes(used)}; download=0; total={to_bytes(total)}; expire={expire}'


def host_weights(c):
    usage = {}
    try:
        data = usage_json(c['usage_url'])
        # Explicit host keyed contract only; account totals are NOT host usage.
        for host, value in data.get('hosts', {}).items():
            if isinstance(value, dict):
                stamp = value.get('updated_at', data.get('updated_at', 0))
                if stamp > 1e12:
                    stamp /= 1000
                if not stamp or abs(time.time() - stamp) > USAGE_CACHE_SECONDS + 1800:
                    continue
                used, limit = float(value['used']), float(value['limit'])
                if used >= 0 and limit > 0:
                    usage[host] = used / limit
    except Exception:
        pass
    accounts = []
    try:
        accounts = panel_accounts(c)
    except Exception:
        pass
    by_id = {str(a.get('ID')): a for a in accounts}
    for host in c['hosts']:
        account = by_id.get(str(host.get('usage_account', '')))
        if not account:
            continue
        value = account.get('Usage', {})
        stamp = float(account.get('UpdateTime', 0)) / 1000
        try:
            used, limit = float(value['total']), float(value['max'])
            if value.get('success') and 0 <= time.time() - stamp <= USAGE_CACHE_SECONDS + 1800 and used >= 0 and limit > 0:
                usage[host['name']] = used / limit
        except (ValueError, KeyError, TypeError):
            continue
    hosts = [h for h in c['hosts'] if h.get('enabled', True)]
    if not hosts:
        raise ValueError('No enabled hosts')
    # Missing usage falls back to equal weight, not zero usage.
    minimum = min((usage[h['name']] for h in hosts if h['name'] in usage), default=0)
    result = []
    shares = {}
    for h in hosts:
        account_id = str(h.get('usage_account', ''))
        if account_id:
            shares[account_id] = shares.get(account_id, 0) + 1
    for h in hosts:
        ratio = usage.get(h['name'])
        weight = 1 if ratio is None else max(.05, 1 - ratio) ** 2
        if ratio is not None and (ratio >= .95 or ratio - minimum >= c.get('disable_gap', .35)):
            weight = 0
        if ratio is not None and h.get('usage_account'):
            weight /= shares[str(h['usage_account'])]
        factor = float(h.get('weight', 1))
        if not 0.01 <= factor <= 100:
            raise ValueError('Host weight out of range')
        result.append((h, weight * factor))
    if not any(w for _, w in result):
        raise ValueError('All hosts above usage threshold')
    return result, any(h['name'] in usage for h in hosts)


def country(name):
    m = re.search(r'\b(HK|TW|JP|KR|SG|US|DE|GB|IE|AT|PH|VN|MY|KZ|MN|NL)\b', name)
    return m.group(1) if m else ''


def endpoint(value):
    value = str(value or '').strip().lower().rstrip('.')
    try:
        return str(ipaddress.ip_address(value))
    except ValueError:
        try:
            ascii_name = value.encode('idna').decode('ascii')
        except UnicodeError as error:
            raise ValueError('Invalid endpoint') from error
        labels = ascii_name.split('.')
        if (len(ascii_name) > 253 or len(labels) < 2 or
                any(not re.fullmatch(r'[a-z0-9](?:[a-z0-9-]{0,61}[a-z0-9])?', label) for label in labels)):
            raise ValueError('Invalid endpoint')
        return ascii_name


def custom_defaults(c):
    configured = c.get('custom_subscription', {})
    sources = configured.get('sources')
    if sources is None:
        sources = [{'name': s.get('name', 'CSV'), 'url': s.get('url', '')}
                   for s in c.get('sources', []) if s.get('url')]
    return {
        'filename': configured.get('filename', '自建节点.yaml'),
        'speed_threshold': configured.get('speed_threshold', 10),
        'domain_candidate_url': configured.get('domain_candidate_url', DEFAULT_DOMAIN_CANDIDATE_URL),
        'rule_template_url': configured.get('rule_template_url', c.get('rule_template_url', DEFAULT_RULE_URL)),
        'rule_cache_seconds': configured.get('rule_cache_seconds', c.get('rule_cache_seconds', 300)),
        'sources': sources,
        'nodes': configured.get('nodes', []),
        'standalone_nodes': configured.get('standalone_nodes', []),
    }


def validate_custom_settings(c):
    settings = custom_defaults(c)
    filename = str(settings['filename']).strip()
    if (not filename.lower().endswith(('.yaml', '.yml')) or not 1 <= len(filename) <= 120 or
            re.search(r'[\\/:*?"<>|\x00-\x1f]', filename)):
        raise ValueError('Invalid custom subscription filename')
    threshold = float(settings['speed_threshold'])
    ttl = int(settings['rule_cache_seconds'])
    if not 0 <= threshold <= 100000 or not 60 <= ttl <= 86400:
        raise ValueError('Invalid custom selection settings')
    if not settings['rule_template_url']:
        raise ValueError('Custom rule URL required')
    domain_url = settings['domain_candidate_url']
    if domain_url and (urllib.parse.urlsplit(domain_url).scheme != 'https' or not urllib.parse.urlsplit(domain_url).hostname):
        raise ValueError('Invalid domain candidate URL')
    if not settings['sources'] or len(settings['sources']) > 64:
        raise ValueError('Custom CSV sources required')
    for source in settings['sources']:
        if not str(source.get('name', '')).strip() or not str(source.get('url', '')).strip():
            raise ValueError('Custom CSV name and URL required')
    enabled = [n for n in settings['nodes'] if n.get('enabled', True)]
    if not enabled or len(settings['nodes']) > 64:
        raise ValueError('At least one custom base node required')
    names, labels = set(), set()
    for node in enabled:
        name = str(node.get('name', '')).strip()
        uuid = str(node.get('uuid', '')).strip()
        sni = endpoint(node.get('servername', ''))
        path = str(node.get('path', '')).strip()
        if not name or len(name) > 80 or name in names or not re.fullmatch(r'[0-9a-fA-F-]{32,36}', uuid):
            raise ValueError('Invalid custom node name or UUID')
        if not path.startswith('/') or any(ord(ch) < 32 for ch in path):
            raise ValueError('Invalid custom WS path')
        alias, code = channel_parts(node)
        label = channel_label(node)
        if not alias.strip() or len(alias) > 80 or (code and not re.fullmatch(r'[A-Z]{2}', code)) or label in labels:
            raise ValueError('Invalid or duplicate display name and exit country')
        labels.add(label)
        names.add(name)
        if node.get('ws_host'):
            node['ws_host'] = endpoint(node['ws_host'])
        node['name'], node['uuid'], node['servername'], node['path'] = name, uuid, sni, path
    standalone = settings.get('standalone_nodes', [])
    if not isinstance(standalone, list) or len(standalone) > 64:
        raise ValueError('Too many standalone nodes')
    for node in standalone:
        name = str(node.get('name', '')).strip()
        uuid = str(node.get('uuid', '')).strip()
        sni = endpoint(node.get('servername', ''))
        server = endpoint(node.get('server', ''))
        path = str(node.get('path', '')).strip()
        protocol = str(node.get('protocol', 'vless') or 'vless').lower()
        network = str(node.get('network', 'xhttp') or 'xhttp').lower()
        try:
            port = int(node.get('port', 443))
        except (TypeError, ValueError):
            port = 0
        if protocol not in ('vless', 'vmess') or network not in ('xhttp', 'ws', 'grpc', 'tcp', 'h2'):
            raise ValueError('Invalid standalone node protocol or network')
        if not name or len(name) > 80 or name in names or not re.fullmatch(r'[0-9a-fA-F-]{32,36}', uuid):
            raise ValueError('Invalid standalone node name or UUID')
        if not 1 <= port <= 65535 or any(ord(ch) < 32 for ch in path) or (network in ('xhttp', 'ws', 'h2') and not path.startswith('/')):
            raise ValueError('Invalid standalone node port or path')
        node['name'], node['uuid'], node['servername'], node['server'], node['port'], node['path'] = name, uuid, sni, server, port, path
        node['protocol'], node['network'] = protocol, network
        country_code = str(node.get('exit_country', '') or '').strip().upper()
        if country_code and not re.fullmatch(r'[A-Z]{2}', country_code):
            raise ValueError('Invalid standalone node country code')
        node['exit_country'] = country_code
        node['tls'] = bool(node.get('tls', True))
        node['client_fingerprint'] = str(node.get('client_fingerprint', '') or 'chrome')
        node['cipher'] = str(node.get('cipher', '') or ('auto' if protocol == 'vmess' else ''))
        try:
            node['alter_id'] = int(node.get('alter_id', 0) or 0)
        except (TypeError, ValueError):
            node['alter_id'] = 0
        if node.get('host'):
            node['host'] = endpoint(node['host'])
        alpn = alpn_list(node.get('alpn'))
        if alpn:
            node['alpn'] = alpn
        names.add(name)
    settings.update({'filename': filename, 'speed_threshold': threshold,
                     'rule_cache_seconds': ttl})
    return settings


def csv_rows(url):
    snapshot = ROOT / ('csv-' + hashlib.sha256(url.encode()).hexdigest() + '.csv')
    try:
        data = fetch(url)
        rows = list(csv.DictReader(io.StringIO(data.decode('utf-8-sig'))))
        if not any(row.get('IP地址') and row.get('端口') and (row.get('TLS') or '').lower() == 'true'
                   for row in rows):
            raise ValueError('No TLS endpoints')
    except Exception:
        if not snapshot.exists() or time.time() - snapshot.stat().st_mtime >= 7200:
            raise
        return list(csv.DictReader(io.StringIO(snapshot.read_text(encoding='utf-8-sig')))), True
    try:
        with LOCK:
            if not snapshot.exists() or time.time() - snapshot.stat().st_mtime >= 300:
                temp = snapshot.with_suffix('.tmp')
                if snapshot.exists() and snapshot.read_bytes() != data:
                    previous = snapshot.with_suffix('.previous')
                    backup = snapshot.with_suffix('.backup')
                    backup.write_bytes(snapshot.read_bytes())
                    os.chmod(backup, 0o600)
                    os.utime(backup, (time.time(), snapshot.stat().st_mtime))
                    os.replace(backup, previous)
                temp.write_bytes(data)
                os.chmod(temp, 0o600)
                os.replace(temp, snapshot)
    except OSError:
        pass  # A full cache volume should not block a fresh response.
    return rows, False


def custom_candidates(settings):
    unique, failed = {}, []
    for source in settings['sources']:
        try:
            rows, stale = csv_rows(source['url'])
            if stale:
                failed.append(source['name'])
            for row in rows:
                try:
                    region = country(row['城市'])
                    if row['TLS'].lower() != 'true':
                        continue
                    ip = ipaddress.ip_address(row['IP地址'])
                    port = int(row['端口'])
                    latency, speed = float(row['平均延迟']), float(row['下载速度(MB/s)'])
                    if (not ip.is_global or ip.is_multicast or not 1 <= port <= 65535
                            or not 0 <= latency < 60000 or not 0 <= speed < 1000000):
                        continue
                except (ValueError, TypeError, KeyError, AttributeError):
                    continue
                entry = dict(server=str(ip), port=port, latency=latency, speed=speed,
                             region=region or '未知', source=source['name'],
                             peak='PK#' in str(row.get('城市', '')))
                key = (str(ip), port)
                if key not in unique or csv_rank(entry, settings) < csv_rank(unique[key], settings):
                    unique[key] = entry
        except Exception:
            failed.append(source['name'])
    return sorted(unique.values(), key=lambda r: csv_rank(r, settings)), failed


def csv_rank(row, settings):
    return (not row.get('peak'), row['speed'] <= settings['speed_threshold'], row['speed'] < 1,
            row['latency'], -row['speed'], row['server'], row['port'])


def channel_parts(node):
    if isinstance(node, str):
        node = {'name': node}
    name = node['name']
    match = re.fullmatch(r'(.+?)(?:-[^\[\]]+)?\[([A-Za-z]{2})\]', name)
    if not match:
        match = re.fullmatch(r'(.+)-([A-Za-z]{2})', name)
    alias, code = match.groups() if match else (name, '')
    return node.get('display_name') or alias, node.get('exit_country', code).upper()


def channel_label(node):
    alias, code = channel_parts(node)
    if not re.fullmatch(r'[A-Z]{2}', code):
        return alias
    flag = ''.join(chr(0x1F1E6 + ord(c) - 65) for c in code)
    return f'{flag}{code} · {alias}'


def custom_proxy(base, entry, name):
    return {'name': name, 'type': 'vless', 'server': entry['server'], 'port': entry['port'],
            'uuid': base['uuid'], 'tls': True, 'skip-cert-verify': bool(base.get('skip_cert_verify', False)),
            'servername': base['servername'], 'client-fingerprint': base.get('client_fingerprint') or 'chrome',
            'network': 'ws', 'ws-opts': {'path': base['path'], 'headers': {'Host': base.get('ws_host') or base['servername']}}}


def alpn_list(value):
    if isinstance(value, str):
        return [x.strip() for x in value.split(',') if x.strip()]
    return [str(x) for x in (value or []) if str(x).strip()]


def custom_standalone_proxy(node):
    protocol = node.get('protocol', 'vless')
    network = node.get('network', 'xhttp')
    host = node.get('host') or node['servername']
    proxy = {'name': channel_label(node), 'type': protocol, 'server': node['server'], 'port': int(node['port']),
             'uuid': node['uuid'], 'tls': bool(node.get('tls', True)),
             'skip-cert-verify': bool(node.get('skip_cert_verify', False)),
             'servername': node['servername']}
    if protocol == 'vmess':
        proxy['alterId'] = int(node.get('alter_id', 0) or 0)
        proxy['cipher'] = node.get('cipher') or 'auto'
    else:
        proxy['client-fingerprint'] = node.get('client_fingerprint') or 'chrome'
    if network == 'xhttp':
        proxy['network'] = 'xhttp'
        proxy['xhttp-opts'] = {'path': node['path'], 'host': host, 'mode': 'auto'}
    elif network == 'ws':
        proxy['network'] = 'ws'
        proxy['ws-opts'] = {'path': node['path'], 'headers': {'Host': host}}
    elif network == 'grpc':
        proxy['network'] = 'grpc'
        proxy['grpc-opts'] = {'grpc-service-name': node.get('service_name') or node['path'].lstrip('/')}
    elif network == 'h2':
        proxy['network'] = 'h2'
        proxy['h2-opts'] = {'host': [host], 'path': node['path']}
    else:
        proxy['network'] = 'tcp'
    alpn = alpn_list(node.get('alpn'))
    if alpn:
        proxy['alpn'] = alpn
    if node.get('public_key'):
        proxy['reality-opts'] = {'public-key': node['public_key'], 'short-id': node.get('short_id', '')}
    return proxy


def standalone_link(node):
    protocol = node.get('protocol', 'vless')
    network = node.get('network', 'xhttp')
    host = node.get('host') or node.get('servername') or node['server']
    tls = bool(node.get('tls', True))
    name = channel_label(node)
    if protocol == 'vmess':
        obj = {'v': '2', 'ps': name, 'add': node['server'], 'port': str(node['port']), 'id': node['uuid'],
               'aid': str(node.get('alter_id', 0) or 0), 'scy': node.get('cipher') or 'auto',
               'net': network, 'type': 'none',
               'host': host if network in ('ws', 'h2', 'xhttp') else '',
               'path': node.get('path', '') if network in ('ws', 'h2', 'xhttp') else '',
               'tls': 'tls' if tls else '', 'sni': node.get('servername', ''),
               'alpn': ','.join(alpn_list(node.get('alpn'))),
               'fp': node.get('client_fingerprint') or 'chrome'}
        return 'vmess://' + base64.b64encode(json.dumps(obj, ensure_ascii=False).encode()).decode()
    params = [('encryption', 'none'), ('security', 'tls' if tls else 'none'), ('type', network),
              ('sni', node.get('servername', '')), ('fp', node.get('client_fingerprint') or 'chrome')]
    if network == 'grpc':
        params.append(('serviceName', node.get('path', '').lstrip('/')))
    else:
        params.append(('path', node.get('path', '')))
        if host:
            params.append(('host', host))
    if network == 'xhttp':
        params.append(('mode', 'auto'))
    alpn = alpn_list(node.get('alpn'))
    if alpn:
        params.append(('alpn', ','.join(alpn)))
    if node.get('public_key'):
        params.append(('pbk', node['public_key']))
        params.append(('sid', node.get('short_id', '')))
    if node.get('skip_cert_verify'):
        params.append(('allowInsecure', '1'))
    return ('vless://' + urllib.parse.quote(node['uuid'], safe='') + '@' + node['server'] + ':' + str(node['port'])
            + '?' + urllib.parse.urlencode(params, quote_via=urllib.parse.quote) + '#' + urllib.parse.quote(name))


def base_cdn_link(base, entry, label):
    host = base.get('ws_host') or base['servername']
    params = [('encryption', 'none'), ('security', 'tls'), ('type', 'ws'),
              ('sni', base['servername']), ('fp', base.get('client_fingerprint') or 'chrome'),
              ('host', host), ('path', base['path'])]
    if base.get('skip_cert_verify'):
        params.append(('allowInsecure', '1'))
    return ('vless://' + urllib.parse.quote(base['uuid'], safe='') + '@' + entry['server'] + ':' + str(entry['port'])
            + '?' + urllib.parse.urlencode(params, quote_via=urllib.parse.quote) + '#' + urllib.parse.quote(label + '-最优'))


def rank_samples(rows, samples, limit=10):
    ranked = []
    for row, times in zip(rows, samples):
        good = [t for t in times if t > 0]
        if good:
            ranked.append(dict(row, delays=times, misses=len(times)-len(good),
                               score=round((sum(good)/len(good) + max(good))/2, 1)))
    return sorted(ranked, key=lambda r: (r['misses'], r['score'], -r['speed']))[:limit]


def measure_entries(base, rows, limit=10, controller='127.0.0.1:19879'):
    import subprocess
    import tempfile
    auth = secrets.token_hex(24)
    cfg = {'external-controller': controller, 'secret': auth, 'log-level': 'silent',
           'proxies': [custom_proxy(base, r, f'p{i}') for i, r in enumerate(rows)]}
    opener = urllib.request.build_opener(urllib.request.ProxyHandler({}))
    def get(path, timeout):
        req = urllib.request.Request('http://' + controller + path, headers={'Authorization': 'Bearer ' + auth})
        with opener.open(req, timeout=timeout) as reply:
            return json.load(reply)
    def delay(i):
        try:
            return int(get(f'/proxies/p{i}/delay?timeout=5000&url=https%3A%2F%2Fwww.gstatic.com%2Fgenerate_204', 6)['delay'])
        except Exception:
            return 0
    with tempfile.TemporaryDirectory() as folder:
        (Path(folder) / 'config.yaml').write_text(json.dumps(cfg))
        with subprocess.Popen([os.environ['CFOPT_PROBE_BIN'], '-d', folder], stdout=subprocess.DEVNULL,
                              stderr=subprocess.DEVNULL, env={'HOME': folder, 'PATH': '/usr/bin:/bin'}) as proc:
            try:
                for _ in range(50):
                    if proc.poll() is not None:
                        raise RuntimeError('Probe exited')
                    try:
                        get('/version', 1)
                        break
                    except OSError:
                        time.sleep(.1)
                else:
                    raise RuntimeError('Probe unavailable')
                with concurrent.futures.ThreadPoolExecutor(max_workers=4) as pool:
                    rounds = [list(pool.map(delay, range(len(rows)))) for _ in range(2)]
                return rank_samples(rows, zip(*rounds), limit)
            finally:
                if proc.poll() is None:
                    proc.kill()


def ranking_key(settings, base):
    transport = {key: value for key, value in base.items() if key not in ('display_name', 'exit_country')}
    return hashlib.sha256(json.dumps([settings['sources'], settings['speed_threshold'], transport],
                                     sort_keys=True).encode()).hexdigest()


def read_rankings():
    try:
        return json.loads((ROOT / 'custom-rankings.json').read_text())
    except (OSError, ValueError):
        return {}


def candidate_health():
    try:
        data = json.loads((ROOT / 'candidate-health.json').read_text(encoding='utf8'))
        timestamps = data['timestamps']
        health = dict(age=int((time.time()-data['generated'])/60), feeds={})
        for key in ('ips', 'domains', 'cleanip', 'vvhan'):
            row = data['status'].get(key, {})
            health['feeds'][key] = dict(count=row.get('valid', 0), ok=row.get('refreshed', False),
                age=int((time.time()-timestamps[key])/60) if key in timestamps else None)
        return health
    except (OSError, ValueError, TypeError, KeyError, AttributeError):
        return {}


def public_custom_candidates():
    """Public Anycast feeds supply candidates; only local VLESS measurements rank them."""
    result, failed = [], []
    sources = (
        ('VVHan', 'https://api.4ce.cn/api/bestCFIP'),
        ('CleanIP', 'https://cleanip.io/api/cf-best-ip?format=txt'),
    )
    for name, url in sources:
        try:
            snapshot = ROOT / ('public-custom-' + name.lower() + '.txt')
            fresh = False
            health = candidate_health()
            if health and 0 <= health['age'] < 25 and not health['feeds'][name.lower()]['ok']:
                failed.append(name)
                continue
            if snapshot.exists() and time.time() - snapshot.stat().st_mtime < 900:
                content = snapshot.read_text(encoding='utf-8')
            else:
                try:
                    content = fetch(url, 900, headers={'User-Agent': 'CFOpt-candidate-pool/1.0'}).decode('utf-8-sig')
                    fresh = True
                except Exception:
                    if not snapshot.exists() or time.time() - snapshot.stat().st_mtime >= 7200:
                        raise
                    content = snapshot.read_text(encoding='utf-8')
                    failed.append(name)
            if name == 'VVHan':
                payload = json.loads(content)
                ips = [row['ip'] for row in payload['data']['items'] if row.get('loss') == 0]
            else:
                ips = [line.split('#', 1)[0].strip().rsplit(':', 1)[0]
                       for line in content.splitlines() if line.split('#', 1)[0].strip().endswith(':443')]
            valid = []
            for value in ips:
                try:
                    ip = ipaddress.IPv4Address(value)
                except ValueError:
                    continue
                if ip.is_global and not ip.is_multicast:
                    valid.append(str(ip))
            if not valid:
                raise ValueError('No public IPv4 candidates')
            if fresh:
                with LOCK:
                    temp = snapshot.with_suffix('.tmp')
                    temp.write_text(content, encoding='utf-8')
                    os.chmod(temp, 0o600)
                    os.replace(temp, snapshot)
            limit = 40 if name == 'VVHan' else 32
            for ip in list(dict.fromkeys(valid))[:limit]:
                result.append(dict(server=ip, port=443, latency=0, speed=0,
                                   region='Anycast', source=name))
        except Exception:
            failed.append(name)
    return result, failed


def custom_domain_candidates(settings):
    """Use CFOpt-tested domain endpoints and the initial locally measured shortlist."""
    import socket
    rows = []
    for source in settings['sources']:
        try:
            records, _ = csv_rows(source['url'])
            for record in records:
                if record.get('TLS', '').lower() == 'true':
                    rows.append(dict(server=record['IP地址'], port=int(record['端口']),
                                     latency=float(record['平均延迟']), speed=float(record['下载速度(MB/s)']),
                                     region=country(record['城市']) or '未知', source=source['name'],
                                     peak='PK#' in str(record.get('城市', ''))))
        except (OSError, ValueError, KeyError, TypeError):
            continue
    try:
        rows += json.loads((ROOT / 'custom-domain-candidates.json').read_text(encoding='utf-8'))
    except (OSError, ValueError):
        pass
    unique = {}
    for row in sorted(rows, key=lambda r: (r['latency'], -r['speed'])):
        try:
            host = endpoint(row['server'])
            try:
                ipaddress.ip_address(host)
                continue
            except ValueError:
                pass
            port = int(row['port'])
            if port not in (443, 2053, 2083, 2087, 2096, 8443):
                continue
            addresses = {ipaddress.ip_address(info[4][0]) for info in socket.getaddrinfo(
                host, port, type=socket.SOCK_STREAM)}
            if not addresses or any(not ip.is_global or ip.is_multicast for ip in addresses):
                continue
            unique.setdefault((host, port), dict(row, server=host, port=port))
        except (OSError, ValueError, KeyError, TypeError):
            continue
    # A fresh deployment may have no measured domain CSV entries. Keep the
    # previously successful domains and explore a bounded rotating public list.
    for snapshot in read_domain_rankings().values():
        for row in snapshot.get('entries', []):
            if len(unique) >= 40:
                break
            try:
                host = endpoint(row['server'])
                if row.get('peak'):
                    continue
                port = int(row['port'])
                addresses = {ipaddress.ip_address(info[4][0]) for info in socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)}
                if addresses and all(ip.is_global and not ip.is_multicast for ip in addresses):
                    unique.setdefault((host, port), row)
            except (OSError, ValueError, KeyError):
                continue
    feed = candidate_health()
    recent = feed and feed['feeds']['domains']['ok'] and (feed['feeds']['domains']['age'] or 0) < 240
    if len(unique) < 32 and settings.get('domain_candidate_url') and (not recent or len(unique) < 15 or settings['domain_candidate_url'] != DEFAULT_DOMAIN_CANDIDATE_URL):
        try:
            content = fetch(settings['domain_candidate_url'], 3600).decode('utf-8-sig')
            raw = list(dict.fromkeys(line.split('#', 1)[0].strip() for line in content.splitlines()))
            rotation = int(time.time() // 3600)
            raw.sort(key=lambda value: hashlib.sha256(f'{rotation}:{value}'.encode()).digest())
            for value in raw[:40]:
                if len(unique) >= 32:
                    break
                host, sep, port_text = value.rpartition(':')
                if not sep:
                    host, port_text = value, '443'
                try:
                    host = endpoint(host)
                    port = int(port_text)
                    if port not in (443, 2053, 2083, 2087, 2096, 8443):
                        continue
                    try:
                        ipaddress.ip_address(host)
                        continue
                    except ValueError:
                        pass
                    addresses = {ipaddress.ip_address(info[4][0]) for info in socket.getaddrinfo(host, port, type=socket.SOCK_STREAM)}
                    if addresses and all(ip.is_global and not ip.is_multicast for ip in addresses):
                        unique.setdefault((host, port), dict(server=host, port=port, latency=0, speed=0, region='未测', source='公开域名'))
                except (OSError, ValueError, TypeError):
                    continue
        except (OSError, ValueError):
            pass
    return list(unique.values())[:40]


def read_domain_rankings():
    try:
        return json.loads((ROOT / 'custom-domain-rankings.json').read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return {}


def refresh_domain_rankings(settings):
    rows = custom_domain_candidates(settings)
    if not rows:
        return
    rankings = read_domain_rankings()
    active = [n for n in settings['nodes'] if n.get('enabled', True)]
    keys = {ranking_key(settings, n) for n in active}
    rankings = {k: v for k, v in rankings.items() if k in keys}
    for base in active:
        key = ranking_key(settings, base)
        measured = measure_entries(base, rows, len(rows))
        best = measured[:5]
        if not best:
            continue
        # Preserve a still-fresh full set during an isolated transient failure.
        prior = rankings.get(key, {})
        if len(best) < 5 and len(prior.get('entries', [])) == 5 and time.time() - prior.get('timestamp', 0) < 7200:
            continue
        rankings[key] = dict(entries=best, timestamp=time.time())
        temp = ROOT / 'custom-domain-rankings.tmp'
        temp.write_text(json.dumps(rankings), encoding='utf-8')
        os.chmod(temp, 0o600)
        os.replace(temp, ROOT / 'custom-domain-rankings.json')


def select_custom_ips(ranked):
    # Reserve two stable Peak slots, then let the other entries compete on VLESS delay.
    chosen, used = [], set()
    for row in ranked:
        if row.get('peak') and not row.get('misses') and row['server'] not in used:
            chosen.append(row)
            used.add(row['server'])
            if len(chosen) == 2:
                break
    peak_count = len(chosen)
    for row in ranked:
        if len(chosen) == 10:
            break
        if row['server'] in used or (row.get('peak') and (peak_count >= 5 or row.get('misses'))):
            continue
        chosen.append(row)
        used.add(row['server'])
        peak_count += bool(row.get('peak'))
    if len(chosen) < 10:
        chosen.extend(row for row in ranked if row not in chosen)
    return chosen[:10]


def local_ip_candidates():
    """Additional public IP/port pairs measured on the client network."""
    path = ROOT / 'custom-ip-candidates.json'
    try:
        records = json.loads(path.read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return []
    if not isinstance(records, list):
        return []
    rows = []
    for item in records[:64]:
        try:
            ip = ipaddress.IPv4Address(item['server'])
            port = int(item['port'])
            if not ip.is_global or ip.is_multicast or port not in (443, 2053, 2083, 2087, 2096, 8443):
                continue
            region = str(item.get('region', 'NRT'))
            if not re.fullmatch('[A-Z]{3}', region):
                continue
            rows.append(dict(server=str(ip), port=port, region=region, source='CFOpt-'+region,
                             latency=0, speed=0, peak=False))
        except (ValueError, KeyError, TypeError):
            continue
    return rows


def refresh_rankings(settings):
    rows, failed = custom_candidates(settings)
    public, public_failed = public_custom_candidates()
    failed += public_failed
    candidates = {}
    for row in rows:
        if row.get('peak') or row.get('source') == 'CFOPT_PEAK':
            candidates[(row['server'], row['port'])] = row
    for row in local_ip_candidates():
        candidates.setdefault((row['server'], row['port']), row)
    for row in rows[:128]:
        candidates.setdefault((row['server'], row['port']), row)
    for row in public:
        candidates.setdefault((row['server'], row['port']), row)
    rows = list(candidates.values())
    if len(rows) < 10:
        return False
    rankings = read_rankings()
    active = [n for n in settings['nodes'] if n.get('enabled', True)]
    keys = {ranking_key(settings, n) for n in active}
    rankings = {k: v for k, v in rankings.items() if k in keys}
    complete = True
    for base in active:
        key = ranking_key(settings, base)
        previous = rankings.get(key, {})
        if previous.get('direct') and time.time() - previous.get('timestamp', 0) < 7200:
            continue
        measured = measure_entries(base, rows, len(rows))
        best = select_custom_ips(measured)
        if len(best) < 10:
            complete = False
            continue
        rankings[ranking_key(settings, base)] = dict(entries=best, timestamp=time.time(), failed=failed)
        temp = ROOT / 'custom-rankings.tmp'
        temp.write_text(json.dumps(rankings))
        os.chmod(temp, 0o600)
        os.replace(temp, ROOT / 'custom-rankings.json')
    return complete


PROBE_WAKE = threading.Event()
PROBE_FORCE = threading.Event()
PROBE_BUSY = threading.Event()


def probe_loop():
    while True:
        PROBE_WAKE.clear()
        wait = 300
        try:
            settings = validate_custom_settings(config())
            peak = 19 <= time.gmtime(time.time() + 28800).tm_hour < 24
            interval = 900 if peak else 3600
            rankings = read_rankings()
            oldest = min(rankings.get(ranking_key(settings, n), {}).get('timestamp', 0)
                         for n in settings['nodes'] if n.get('enabled', True))
            changed = max((p.stat().st_mtime for p in (ROOT / 'custom-ip-candidates.json',
                          ROOT / 'custom-domain-candidates.json') if p.exists()), default=0)
            if PROBE_FORCE.is_set() or changed > oldest or time.time() - oldest >= interval:
                PROBE_BUSY.set()
                PROBE_FORCE.clear()
                try:
                    try:
                        refresh_domain_rankings(settings)
                    except Exception as exc:
                        print("Custom domain probe failed:", type(exc).__name__, flush=True)
                    refresh_rankings(settings)
                finally:
                    PROBE_BUSY.clear()
            else:
                wait = min(300, max(1, oldest + interval - time.time()))
        except Exception as exc:
            print('Custom probe failed:', type(exc).__name__, flush=True)
        PROBE_WAKE.wait(wait)



RULE_REFRESH = threading.Lock()
RULE_RETRY = {}


def update_custom_rules(url, ttl, snapshot):
    routing = compile_ini(fetch(url, ttl).decode('utf-8-sig'), lambda u: fetch(u, ttl).decode('utf-8-sig'))
    with LOCK:
        temp = snapshot.with_suffix('.tmp')
        temp.write_text(json.dumps(routing, ensure_ascii=False), encoding='utf-8')
        os.chmod(temp, 0o600)
        os.replace(temp, snapshot)
    return routing


def refresh_custom_rules(url, ttl, snapshot):
    try:
        update_custom_rules(url, ttl, snapshot)
    except Exception:
        RULE_RETRY[url] = time.time() + 60
    finally:
        RULE_REFRESH.release()


CUSTOM_EXCLUDED_POLICIES = frozenset({'Twitter', 'Steam', 'Discord'})


def custom_routing(settings, nodes):
    url = settings['rule_template_url']
    ttl = settings['rule_cache_seconds']
    snapshot = ROOT / ('custom-routing-' + hashlib.sha256(url.encode()).hexdigest() + '.json')
    stale = False
    if snapshot.exists():
        routing = json.loads(snapshot.read_text(encoding='utf-8'))
        stale = time.time() - snapshot.stat().st_mtime >= ttl
        if stale and time.time() >= RULE_RETRY.get(url, 0) and RULE_REFRESH.acquire(blocking=False):
            threading.Thread(target=refresh_custom_rules, args=(url, ttl, snapshot), daemon=True).start()
    else:
        routing = update_custom_rules(url, ttl, snapshot)
    # Apply the custom policy to both fresh and cached copies of the shared INI.
    active_policies = [p for p in routing.get('policies', []) if p not in CUSTOM_EXCLUDED_POLICIES]
    policies = set(active_policies)
    ordered = [parts[0] for parts in routing['definitions'] if parts[0] in policies]
    ordered.extend(policy for policy in active_policies if policy not in ordered and policy not in ('DIRECT', 'REJECT'))
    names = [node['name'] for node in nodes]
    groups = []
    for name in ordered:
        if name in ('DIRECT', 'REJECT', 'Direct'):
            continue
        choices = (['DIRECT'] + names) if name.lower() == 'direct' else (names + ['DIRECT'])
        if name == 'CF Verify':
            choices = [p for p in ('CodeAgent', 'Proxy') if p in policies] + ['DIRECT']
        groups.append({'name': name, 'type': 'select', 'proxies': choices})
    # Rules may target Direct as a policy group in the source INI. Keep it a
    # selectable group as requested, with DIRECT as the safe default.
    if 'Direct' in policies:
        groups.append({'name': 'Direct', 'type': 'select', 'proxies': ['DIRECT'] + names})
    valid = {g['name'] for g in groups} | {'DIRECT', 'REJECT'}
    def rule_policy(rule):
        parts = rule.split(',')
        return parts[1] if parts[0] in ('MATCH', 'FINAL') else parts[2]
    rules = [rule for rule in routing['rules'] if rule_policy(rule) not in CUSTOM_EXCLUDED_POLICIES]
    if not rules or not rules[-1].startswith('MATCH,'):
        raise ValueError('Missing final custom rule')
    if any(rule_policy(rule) not in valid for rule in rules):
        raise ValueError('Custom routing contains an unavailable policy')
    return groups, rules, stale


def build_custom(c):
    settings = validate_custom_settings(c)
    rankings = read_rankings()
    domain_rankings = read_domain_rankings()
    nodes, selected_status, failed = [], [], set()
    for st in settings.get('standalone_nodes', []):
        if st.get('enabled', True):
            nodes.append(custom_standalone_proxy(st))
    fallback = None
    for base in settings['nodes']:
        if not base.get('enabled', True):
            continue
        label = channel_label(base)
        snapshot = rankings.get(ranking_key(settings, base), {})
        age = time.time() - snapshot.get('timestamp', 0)
        if age < 7200 and len(snapshot.get('entries', [])) == 10:
            entries = snapshot['entries']
            failed.update(snapshot['failed'])
            measurement = '直连实测' if snapshot.get('direct') else '实测'
            method = f'{measurement} {int(age//60)} 分钟前'
        else:
            if fallback is None:
                fallback, errors = custom_candidates(settings)
                failed.update(errors)
            entries = select_custom_ips(fallback)
            method = 'CSV 回退'
        if len(entries) < 10:
            raise ValueError('Not enough custom endpoints')
        for slot, row in enumerate(entries):
            marker = '-Peak' if row.get('peak') else ''
            nodes.append(custom_proxy(base, row, f'{label}{marker}-{slot:02d}'))
        domain_snapshot = domain_rankings.get(ranking_key(settings, base), {})
        domains = [r for r in domain_snapshot.get('entries', []) if not r.get('peak')][:5] if time.time() - domain_snapshot.get('timestamp', 0) < 7200 else []
        nodes.extend(custom_proxy(base, r, f'{label}-域名-{slot:02d}') for slot, r in enumerate(domains))
        selected_status.append(dict(region=label + ' ' + method, count=len(entries) + len(domains),
                                    entries=entries + domains))
    if len({n['name'] for n in nodes}) != len(nodes):
        raise ValueError('Duplicate channel labels')
    groups, rules, stale = custom_routing(settings, nodes)
    try:
        result = json.loads((ROOT / 'template.json').read_text())
    except Exception:
        result = {}
    result['proxies'], result['proxy-groups'], result['rules'] = nodes, groups, rules
    counts = {group['name']: len(nodes) for group in groups}
    return result, {'nodes': len(nodes), 'rules': len(rules), 'pool_counts': counts,
                    'candidate_health': candidate_health(), 'selected_entries': selected_status, 'failed_sources': sorted(failed), 'rules_stale': stale}


MIN_ENTRIES = 8
HISTORY_LOCK = threading.Lock()
HISTORY_PENDING = set()


def metric(row, key, default):
    try:
        v = float(str(row.get(key, '')).rstrip('%'))
        return v if 0 <= v < 1000000 else default
    except ValueError:
        return default


def entry_rank(row):
    return (-metric(row, '下载速度(MB/s)', 0), metric(row, '丢包率', 100),
            metric(row, '平均延迟', 60000))


def filter_slow_entries(nodes, speeds, floor, rows=None, stats=None):
    # Retain CSV ordering and stable node names. Peak has its own upstream ranking.
    buckets = {}
    for i, (source, code, speed) in enumerate(speeds):
        buckets.setdefault((source, code), []).append(i)
    keep = set()
    for (source, code), indices in buckets.items():
        measured = [i for i in indices if speeds[i][2] is not None and speeds[i][2] > 0]
        selected = {i for i in indices if speeds[i][2] is None}
        if code == 'Peak':
            selected.update(measured)
        else:
            ranked = sorted(measured, key=lambda i: entry_rank(rows[i]) if rows else (-speeds[i][2],))
            selected.update(ranked[:MIN_ENTRIES])
            selected.update(i for i in measured if speeds[i][2] >= floor)
        keep.update(selected)
        if stats is not None:
            added = sum(bool(rows and rows[i].get('_retested')) for i in selected)
            stats.append(dict(source=source, region=code or '其他', raw=len(indices)-added,
                              dropped=len(indices)-len(selected), added=added, kept=len(selected)))
    return [node for i, node in enumerate(nodes) if i in keep]


def recheck_previous(key, base, candidates, cache):
    try:
        with HISTORY_LOCK:
            ranked = measure_entries(base, candidates, len(candidates), controller='127.0.0.1:19878')
        passed = [r for r in ranked if not r['misses']]
        temp = cache.with_suffix('.tmp')
        temp.write_text(json.dumps(dict(key=key, checked=time.time(), passed=passed)))
        os.chmod(temp, 0o600)
        os.replace(temp, cache)
    except Exception as exc:
        print('Previous CSV probe failed:', type(exc).__name__, flush=True)
    finally:
        with LOCK:
            HISTORY_PENDING.discard(cache)


def previous_entries(source, rows, base, floor):
    if not os.environ.get('CFOPT_PROBE_BIN'):
        return []
    digest = hashlib.sha256(source['url'].encode()).hexdigest()
    prior = ROOT / ('csv-' + digest + '.previous')
    cache = prior.with_suffix('.retest')
    if not prior.exists() or time.time() - prior.stat().st_mtime > 86400:
        return []
    seen, counts = set(), {}
    for r in rows:
        seen.add((r.get('IP地址'), r.get('端口')))
        code = country(r.get('城市') or '')
        if code and 'PK#' not in r['城市'] and str(r.get('TLS')).lower() == 'true' and metric(r, '下载速度(MB/s)', 0) > 0:
            counts[code] = counts.get(code, 0) + 1
    candidates = []
    previous = csv.DictReader(io.StringIO(prior.read_text(encoding='utf-8-sig')))
    for r in sorted(previous, key=entry_rank):
        code = country(r.get('城市') or '')
        speed = metric(r, '下载速度(MB/s)', 0)
        if (code not in CHAIN_ROUTES or 'PK#' in r['城市'] or speed < max(0.01, floor)
                or str(r.get('TLS')).lower() != 'true' or metric(r, '丢包率', 100) != 0
                or (r.get('IP地址'), r.get('端口')) in seen or counts.get(code, 0) >= MIN_ENTRIES):
            continue
        try:
            ip, port = ipaddress.ip_address(r['IP地址']), int(r['端口'])
            if not ip.is_global or ip.is_multicast or not 1 <= port <= 65535:
                continue
        except (KeyError, ValueError, TypeError):
            continue
        seen.add((r['IP地址'], r['端口']))
        candidates.append(dict(server=str(ip), port=port, speed=speed, code=code))
        counts[code] = counts.get(code, 0) + 1
    if not candidates:
        return []
    key = hashlib.sha256(json.dumps([base, candidates], sort_keys=True).encode()).hexdigest()
    if cache.exists():
        result = json.loads(cache.read_text())
        if result['key'] == key and time.time() - result['checked'] < 3600:
            return [{'IP地址': r['server'], '端口': r['port'], 'TLS': 'true',
                     '城市': f"{r['code']} [复测 {r['score']}ms]", '_retested': True,
                     '下载速度(MB/s)': r['speed']} for r in result['passed']]
    with LOCK:
        if cache not in HISTORY_PENDING:
            HISTORY_PENDING.add(cache)
            threading.Thread(target=recheck_previous, args=(key, base, candidates, cache), daemon=True).start()
    return []


def verified_jp(source, ordinary):
    # Limit the LAN probe to Chengdu; leave other ISPs independent.
    path = ROOT / 'jp-ws.json'
    if source.get('name') != 'CTC_CD' or not path.exists():
        return ordinary, None
    snapshot = json.loads(path.read_text(encoding='utf-8'))
    age = time.time() - snapshot['timestamp']
    if not -120 <= age <= 86400:
        raise ValueError('Expired JP WebSocket snapshot; retain the previous profile')
    replacements, buckets, seen = [], {}, set()
    for row in snapshot['rows']:
        ip = ipaddress.IPv4Address(row['server'])
        port = int(row['port'])
        if (not ip.is_global or ip.is_multicast or ip in seen
                or port not in (443, 2053, 2083, 2087, 2096, 8443)
                or row['region'] not in ('NRT', 'KIX', 'FUK')):
            continue
        seen.add(ip)
        buckets.setdefault(str(ip).rsplit('.',1)[0], []).append((str(ip),port))
    if not seen:
        raise ValueError('Empty JP WebSocket snapshot')
    # Interleave prefixes before taking second and subsequent addresses.
    for rank in range(max(map(len, buckets.values()))):
        for bucket in buckets.values():
            if rank < len(bucket):
                replacements.append(bucket[rank])
    def regular_jp(r):
        label = r.get('城市') or ''
        return country(label) == 'JP' and 'PK#' not in label
    indexes = [i for i,r in enumerate(ordinary) if regular_jp(r)]
    take = min(len(replacements), max(8,min(20,sum(
        metric(ordinary[i], '下载速度(MB/s)', 0)>0 for i in indexes))))
    selected = [dict(zip(('IP地址','端口'), pair), TLS='true', 城市=f'JP [CD#{i:02d} WS]')
                for i,pair in enumerate(replacements[:take],1)]
    at = indexes[0] if indexes else len(ordinary)
    rows = ordinary[:at] + selected + [r for r in ordinary[at:] if not regular_jp(r)]
    return rows, dict(verified=len(seen), selected=take, prefixes=len(buckets), age=int(age/60))


def quality_rows(source, ordinary):
    if source.get('name') != 'CTC_CD':
        return ordinary
    try:
        snapshot = json.loads((ROOT / 'route-quality.json').read_text())
        if not -120 <= time.time() - snapshot['timestamp'] <= 21600:
            return ordinary
        ranked, seen = [], set()
        for r in sorted(snapshot['rows'], key=lambda x: x['ms']):
            addr = ipaddress.IPv4Address(r['server'])
            if (r['country'] not in ('JP','KR','SG','HK','TW','US','GB','DE')
                    or not addr.is_global or addr.is_multicast or addr in seen
                    or r['port'] not in (443,2053,2083,2087,2096,8443)
                    or not 0 < r['ms'] <= 5200):
                continue
            seen.add(addr)
            ranked.append(r)
    except (OSError, ValueError, KeyError, TypeError):
        return ordinary
    by_region = {}
    for r in ranked:
        by_region.setdefault(r['country'], []).append(r)
    replaced = {cc for cc, rows in by_region.items() if len(rows) >= (8 if cc=='JP' else 3)}
    selected = [r for r in ranked if r['country'] in replaced and
                r in by_region[r['country']][:(11 if r['country']=='JP' else 8)]]
    peak = []
    for cap in (4, 6, 10):
        for r in selected:
            cc = r['country']
            if (len(peak) >= 10 or cc in ('GB','DE') or r in peak
                    or sum(x['country']==cc for x in peak) >= cap):
                continue
            peak.append(r)
    if len(peak)<8 or len({x['country'] for x in peak})<2:
        return ordinary
    result = []
    for r in peak + [x for x in selected if x not in peak]:
        cc = r['country']
        label = ('PK#%02d' % (peak.index(r)+1) if r in peak else
                 'CD#%02d' % (by_region[cc].index(r)+1))
        result.append({'IP地址': r['server'], '端口': r['port'], 'TLS':'true',
                       '城市': f'{cc} [{label} WS]'})
    return result + [r for r in ordinary if country(r.get('城市','')) not in replaced
                     and 'PK#' not in r.get('城市','')]


def assign_hosts(nodes, weights):
    active = [(h['name'], w) for h, w in weights if w > 0]
    total = sum(w for _, w in active)
    totals = [0.] * len(active)
    for node in nodes:
        for i, (_, w) in enumerate(active):
            totals[i] += w
        i = max(range(len(active)), key=totals.__getitem__)
        totals[i] -= total
        node['servername'] = node['ws-opts']['headers']['Host'] = active[i][0]


def build(c, isp='', region='', seed='', output_style=''):
    template = json.loads((ROOT / 'template.json').read_text())
    old = {n['name']: n for n in template['proxies']}
    sources = c['sources']
    matched = [s for s in sources if (s.get('isp') or s.get('region')) and
               (not s.get('isp') or s['isp'] == isp) and
               (not s.get('region') or s['region'] in region)]
    sources = matched or [s for s in sources if s.get('default', True)]
    weights, dynamic = host_weights(c)
    floor = float(os.environ.get('CFOPT_SUB_MIN_MBPS', '0'))
    records, stats = [], []
    jp_status = None
    nodes, seen, errors = [], set(), []
    speeds = []
    uri = urllib.parse.urlsplit(c['node_uri'])
    q = dict(urllib.parse.parse_qsl(uri.query))
    if uri.scheme != 'vless' or not uri.username or q.get('type') != 'ws' or q.get('security') != 'tls':
        raise ValueError('Only VLESS WS TLS supported')
    for source in sources:
        try:
            rows, stale = csv_rows(source['url'])
            if stale:
                errors.append(source['name'])
        except Exception:
            errors.append(source['name'])
            continue
        limit = c.get('max_nodes_per_source', 500)
        rows = rows[:limit]
        if not stale and len(rows) < limit:
            base = dict(uuid=uri.username, servername=max(weights, key=lambda pair: pair[1])[0]['name'],
                        path=q.get('path', '/'), client_fingerprint=q.get('fp', 'chrome'))
            try:
                rows = rows + previous_entries(source, rows, base, floor)[:limit-len(rows)]
            except (ValueError, OSError, KeyError, TypeError, csv.Error):
                pass
        rows, checked = verified_jp(source, rows)
        rows = quality_rows(source, rows)
        jp_status = checked or jp_status
        for row in rows[:limit]:
            try:
                address = endpoint(row['IP地址'])
                port = int(row['端口'])
                if not 1 <= port <= 65535 or row.get('TLS', '').lower() != 'true':
                    continue
            except (ValueError, KeyError):
                continue
            key = (address, port)
            if key in seen:
                continue
            seen.add(key)
            label = row.get('城市', address)
            code = country(label)
            measurement = re.search(r'\[[^\]]+\]', label)
            detail = measurement.group(0) if measurement else '[' + source['name'] + ']'
            name = f"{FLAGS.get(code, '')} {code} {detail} [{source['name']}] #{len(nodes)+1}".strip() if code else f"{label} [{source['name']}] #{len(nodes)+1}"
            node = {'name': name, 'type': 'vless', 'server': address, 'port': port,
                    'uuid': uri.username, 'tls': True, 'skip-cert-verify': False,
                    'client-fingerprint': q.get('fp', 'chrome'),
                    'network': 'ws', 'ws-opts': {'path': q.get('path', '/'), 'headers': {}}}
            if q.get('ech'):
                node['ech-opts'] = {'enable': True, 'query-server-name': q['ech'].split('+')[0]}
            nodes.append(node)
            speed = metric(row, '下载速度(MB/s)', 0) if '下载速度(MB/s)' in row else None
            records.append(row)
            speeds.append((source['name'], 'Peak' if 'PK#' in label else code, speed))
    nodes = filter_slow_entries(nodes, speeds, floor, records, stats)
    if not nodes:
        raise ValueError('No usable CSV nodes; old subscription should be retained')
    nodes, chain_status = add_chains(c, nodes)
    assign_hosts(nodes, weights)
    if c.get('random_ws_path', False):
        for node in nodes:
            node['ws-opts']['path'] = random_ws_path(node['ws-opts']['path'])
    names = [n['name'] for n in nodes]
    groups = template['proxy-groups']
    valid = {g['name'] for g in groups} | {'DIRECT', 'REJECT'}
    for g in groups:
        refs = g.get('proxies', [])
        oldrefs = [old[r] for r in refs if r in old]
        countries = {country(n['name']) for n in oldrefs} - {''}
        keep = [r for r in refs if r in valid]
        if oldrefs:
            selected = [n['name'] for n in nodes if country(n['name']) in countries] if countries and len(countries) <= 2 else names
            keep += selected or ['REJECT']
        g['proxies'] = list(dict.fromkeys(keep or ['DIRECT']))
    template['proxies'] = nodes
    routing_status = {'rule_template_url': '', 'rules_stale': False, 'empty_groups': []}
    style = output_style or c.get('output_style', 'pools')
    if style == 'classic':
        template['proxy-groups'], template['rules'], routing_status = classic_routing(nodes)
    elif style == 'pools' and c.get('rule_template_url'):
        template['proxy-groups'], template['rules'], routing_status = remote_routing(c, nodes)
    elif style != 'pools':
        raise ValueError('Unknown output style')
    if jp_status:
        for group in template['proxy-groups']:
            if group['name'] == 'JP Proxy ↪' and group['type'] == 'url-test':
                group['url'] = 'https://www.gstatic.com/generate_204'
    return template, {**routing_status, **chain_status, 'jp_ws': jp_status, 'entry_stats': stats, 'speed_floor': floor,
                      'min_entries': MIN_ENTRIES, 'rules': len(template['rules']), 'nodes': len(nodes), 'dynamic_usage': dynamic, 'sources': [s['name'] for s in sources], 'failed_sources': errors,
                      'host_counts': {h['name']: sum(n['servername'] == h['name'] for n in nodes) for h, _ in weights}}


def subscription_yaml(value):
    """Emit block YAML for JSON-compatible config without extra dependencies.

    Quoted JSON strings are YAML strings too, avoiding ambiguous names, rule
    punctuation, and implicit boolean/date conversions in clients.
    """
    def scalar(item):
        return json.dumps(item, ensure_ascii=False, allow_nan=False)

    def lines(item, indent=0):
        prefix = ' ' * indent
        if isinstance(item, dict) and item:
            for key, child in item.items():
                key = str(key)
                label = key if re.fullmatch(r'[A-Za-z_][A-Za-z0-9_-]*', key) else scalar(key)
                if isinstance(child, (dict, list)) and child:
                    yield prefix + label + ':'
                    yield from lines(child, indent + 2)
                else:
                    yield prefix + label + ': ' + scalar(child)
        elif isinstance(item, list) and item:
            for child in item:
                if isinstance(child, (dict, list)) and child:
                    nested = iter(lines(child, indent + 2))
                    yield prefix + '- ' + next(nested)[indent + 2:]
                    yield from nested
                else:
                    yield prefix + '- ' + scalar(child)
        else:
            yield prefix + scalar(item)
    return '\n'.join(lines(value)) + '\n'


class Handler(BaseHTTPRequestHandler):
    def log_message(self, *_):
        pass  # Never log token URLs, client addresses, or credentials.

    def reply(self, status, body, mime='application/json', headers=None):
        data = body.encode() if isinstance(body, str) else json.dumps(body, ensure_ascii=False).encode()
        self.send_response(status)
        self.send_header('Content-Type', mime + '; charset=utf-8')
        self.send_header('Cache-Control', 'no-store')
        self.send_header('X-Content-Type-Options', 'nosniff')
        self.send_header('Content-Security-Policy', "default-src 'none'; connect-src 'self'; script-src 'self'; style-src 'unsafe-inline'; form-action 'self'; frame-ancestors 'none'")
        self.send_header('Referrer-Policy', 'no-referrer')
        for name, value in (headers or {}).items():
            self.send_header(name, value)
        self.send_header('Content-Length', str(len(data)))
        self.end_headers()
        self.wfile.write(data)

    def admin(self, c):
        expect = 'Basic ' + base64.b64encode(('admin:' + c['admin_password']).encode()).decode()
        if hmac.compare_digest(self.headers.get('Authorization', ''), expect):
            return True
        self.send_response(401)
        self.send_header('WWW-Authenticate', 'Basic realm="CFOpt admin"')
        self.end_headers()
        return False

    def do_GET(self):
        c = config()
        url = urllib.parse.urlsplit(self.path)
        query = dict(urllib.parse.parse_qsl(url.query))
        route = url.path.strip('/').split('/')
        path_subscription = len(route) == 5 and route[:2] == ['admin', 'sub']
        path_status = len(route) == 5 and route[:2] == ['admin', 'status']
        path_token = urllib.parse.unquote(route[2]) if path_subscription or path_status else ''
        path_isp = route[3] if path_subscription or path_status else ''
        path_style = route[4] if path_subscription or path_status else ''
        custom_subscription = len(route) == 4 and route[:3] == ['admin', 'custom', 'sub']
        custom_token = urllib.parse.unquote(route[3]) if custom_subscription else ''
        if url.path == '/health':
            return self.reply(200, {'ok': True})
        if url.path == '/admin.js':
            if not self.admin(c):
                return
            return self.reply(200, ADMIN_JS, 'application/javascript')
        if url.path == '/admin':
            if not self.admin(c):
                return
            return self.reply(200, admin_page(c), 'text/html')
        if url.path == '/admin/custom':
            if not self.admin(c):
                return
            return self.reply(200, custom_admin_page(c), 'text/html')
        if url.path == '/admin/geo':
            if not self.admin(c):
                return
            try:
                host = str(query.get('host', '')).strip()
                if not host:
                    raise ValueError('Missing host')
                target = endpoint(host)
                try:
                    ipaddress.ip_address(target)
                    ip = target
                except ValueError:
                    infos = socket.getaddrinfo(target, None, proto=socket.IPPROTO_TCP)
                    ip = sorted({info[4][0] for info in infos if ':' not in info[4][0]} or
                                {info[4][0] for info in infos})[0]
                if not ipaddress.ip_address(ip).is_global:
                    raise ValueError('Not a global IP')
                geo = json.loads(fetch('https://ipinfo.io/' + urllib.parse.quote(ip, safe='') + '/json', ttl=3600))
                code = str(geo.get('country', '')).upper()
                if not re.fullmatch(r'[A-Z]{2}', code):
                    raise ValueError('No country in lookup')
                return self.reply(200, {'host': target, 'ip': ip, 'country': code})
            except Exception:
                return self.reply(502, {'error': 'Geo lookup failed'})
        if url.path == '/admin/custom/status':
            if not self.admin(c):
                return
            try:
                _, status = build_custom(c)
                return self.reply(200, status)
            except Exception:
                return self.reply(503, {'error': 'Custom generation failed'})
        if custom_subscription:
            if not hmac.compare_digest(custom_token, c['subscription_token']):
                return self.reply(404, {'error': 'Not found'})
            try:
                result, _ = build_custom(c)
                filename = validate_custom_settings(c)['filename']
                quoted = urllib.parse.quote(filename)
                ascii_name = re.sub(r'[^A-Za-z0-9._-]', '_', filename) or 'custom-nodes.yaml'
                headers = {'Content-Disposition': f"attachment; filename=\"{ascii_name}\"; filename*=UTF-8''{quoted}",
                           'profile-title': urllib.parse.quote(filename.rsplit('.', 1)[0]),
                           'Subscription-Userinfo': subscription_userinfo(c)}
                return self.reply(200, subscription_yaml(result), 'application/yaml', headers=headers)
            except Exception:
                return self.reply(503, {'error': 'Generation failed; keep existing profile and check configuration/sources'})
        admin_status = url.path == '/admin/status'
        if admin_status and not self.admin(c):
            return
        legacy_subscription = url.path in ('/sub', '/status') and hmac.compare_digest(query.get('token', ''), c['subscription_token'])
        routed_subscription = (path_subscription or path_status) and hmac.compare_digest(path_token, c['subscription_token'])
        if not admin_status and not (legacy_subscription or routed_subscription):
            return self.reply(404, {'error': 'Not found'})
        # Forwarded headers are trusted only from explicitly configured tunnel peers.
        client = self.client_address[0]
        if client in c.get('trusted_proxies', []):
            client = self.headers.get('CF-Connecting-IP', client)
        isp, region = '', ''
        try:
            if ipaddress.ip_address(client).is_global and c.get('geo_url'):
                geo = json.loads(fetch(c['geo_url'].replace('{ip}', urllib.parse.quote(client, safe=''))))
                connection = geo.get('connection', geo)
                label = str(connection.get('isp', '')) + str(connection.get('org', ''))
                region = str(geo.get('regionName', geo.get('region', '')))
                for tag, aliases in c.get('isp_aliases', {}).items():
                    if any(a.lower() in label.lower() for a in aliases):
                        isp = tag
                        break
        except Exception:
            pass
        # Explicit route overrides are available to subscription-token holders.
        try:
            selected_isp = query.get('isp', isp) if not routed_subscription else ('' if path_isp == 'AUTO' else path_isp)
            selected_style = query.get('style', '') if not routed_subscription else path_style
            result, status = build(c, selected_isp, query.get('region', region), client, selected_style)
            if url.path in ('/status', '/admin/status') or path_status:
                return self.reply(200, status)
            filename = subscription_filename(c, selected_isp)
            quoted = urllib.parse.quote(filename)
            ascii_name = re.sub(r'[^A-Za-z0-9._-]', '_', filename) or 'yuanclash.yaml'
            headers = {'Content-Disposition': f"attachment; filename=\"{ascii_name}\"; filename*=UTF-8''{quoted}",
                       'profile-title': urllib.parse.quote(filename.rsplit('.', 1)[0]),
                       'Subscription-Userinfo': subscription_userinfo(c)}
            return self.reply(200, subscription_yaml(result), 'application/yaml', headers=headers)
        except Exception:
            return self.reply(503, {'error': 'Generation failed; keep existing profile and check configuration/sources'})

    def do_POST(self):
        c = config()
        if self.path not in ('/admin', '/admin/custom') or not self.admin(c):
            return
        try:
            length = int(self.headers.get('Content-Length', '0'))
            if not 0 < length <= 65536:
                raise ValueError()
            fields = urllib.parse.parse_qs(self.rfile.read(length).decode())
            if not allowed_admin_write(c, fields, self.headers.get('Origin', ''), self.headers.get('Host', '')):
                return self.reply(403, {'error': 'Cross-origin write rejected; reload the admin page and try again'})
            if self.path == '/admin/custom':
                if fields.get('mode') == ['probe'] and os.environ.get('CFOPT_PROBE_BIN'):
                    if not PROBE_BUSY.is_set():
                        PROBE_FORCE.set()
                        PROBE_WAKE.set()
                    return self.reply(202, '后台复测中，几分钟后返回自建节点页面并刷新查看结果。', 'text/plain')
                new = form_custom_config(c, fields)
            else:
                new = form_config(c, fields) if fields.get('mode') == ['form'] else json.loads(fields['config'][0])
            if new.get('public_base_url'):
                new['public_base_url'] = public_base_url(new['public_base_url'])
            new['admin_password'], new['subscription_token'] = c['admin_password'], c['subscription_token']
            if self.path == '/admin/custom':
                build_custom(new)
            else:
                build(new)  # Validate before replacing known-good config.
            with LOCK:
                temp = ROOT / 'config.json.tmp'
                temp.write_text(json.dumps(new, ensure_ascii=False, indent=2))
                os.chmod(temp, 0o600)
                os.replace(temp, ROOT / 'config.json')
            if self.path == '/admin/custom':
                PROBE_FORCE.set()
                PROBE_WAKE.set()
            self.reply(200, '保存成功。返回 /admin 继续编辑。', 'text/plain')
        except Exception:
            self.reply(400, {'error': 'Invalid configuration or unavailable sources; previous config preserved'})


if __name__ == '__main__':
    if os.environ.get('CFOPT_PROBE_BIN'):
        threading.Thread(target=probe_loop, daemon=True).start()
    ThreadingHTTPServer((os.environ.get('CFOPT_BIND', '0.0.0.0'), int(os.environ.get('CFOPT_PORT', '8787'))), Handler).serve_forever()
