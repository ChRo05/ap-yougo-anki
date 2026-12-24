const DAY=864e5,MIN=6e4,SET=5,KEY='ap-terms-v1';
const ALL=DB.items,byK=new Map(ALL.map(i=>[i.k,i]));
const LEARN=ALL.filter(i=>!i.h);
const midOf=s=>DB.sub[s][0],bigOfSub=s=>DB.mid[midOf(s)][0];
const bigs=i=>[...new Set(i.s.map(bigOfSub))];
const inBig=(i,g)=>i.s.some(s=>bigOfSub(s)===g);
const hasL=i=>!!i.l;
const STAR=['なし','★','★★','★★★'];
const starTag=i=>i.r?`<span class="stars"><b aria-hidden="true">${STAR[i.r]}</b><span>重要度${i.r}</span></span>`:'<span class="stars"><span>重要度なし</span></span>';

/* ---------- 保存（使えない環境ではメモリだけで動く） ---------- */
const blank=()=>({cards:{},days:{},set:{ruby:'tap',theme:'',sound:true,vib:true,star:0}});
let S=blank(),canSave=true;
function load(){try{const t=localStorage.getItem(KEY);if(t){const o=JSON.parse(t);S={...blank(),...o,set:{...blank().set,...o.set}}}}catch(e){canSave=false}}
function save(){try{localStorage.setItem(KEY,JSON.stringify(S))}catch(e){canSave=false}}

/* ---------- 間隔反復：評価 0覚えていない 1難しい 2普通 3簡単 ---------- */
function nextReview(c,g,now){
  const r={...c};
  const prev=c.i||0;
  r.e=Math.min(2.8,Math.max(1.3,(c.e||2.3)+[-.2,-.15,0,.15][g]));
  r.n=(c.n||0)+1;
  if(g===0){r.i=0;r.due=now+10*MIN;r.lapse=(c.lapse||0)+1;return r}
  if(prev===0)r.i=[0,1,2,4][g];
  else r.i=Math.max(prev+(g>1?1:0),Math.round(prev*[0,1.2,r.e,r.e*1.3][g]));
  r.i=Math.max(1,r.i);
  r.due=now+r.i*DAY;
  return r;
}
const today=(t=Date.now())=>{const d=new Date(t);return d.getFullYear()+'-'+String(d.getMonth()+1).padStart(2,'0')+'-'+String(d.getDate()).padStart(2,'0')};
function logDay(ok,total,sec){const d=S.days[today()]||(S.days[today()]={n:0,ok:0,sec:0});d.n+=total;d.ok+=ok;d.sec+=sec}
function streak(){let n=0,t=Date.now();if(!S.days[today(t)])t-=DAY;while(S.days[today(t)]){n++;t-=DAY}return n}
/* 学習カードだけが対象。グループ見出しは出さない。★の絞り込みは設定 star */
const starOK=i=>!S.set.star||i.r===S.set.star;
function pool(f){return LEARN.filter(i=>starOK(i)&&(!f||f(i)))}
const order=(a,b)=>(b.r-a.r)||(b.c-a.c)||(a.k<b.k?-1:1);
function pick(f,quiz){
  const now=Date.now(),p=pool(f).filter(i=>!quiz||hasL(i));
  const due=p.filter(i=>S.cards[i.k]&&S.cards[i.k].due<=now).sort((a,b)=>S.cards[a.k].due-S.cards[b.k].due);
  const fresh=p.filter(i=>!S.cards[i.k]).sort(order);
  const later=p.filter(i=>S.cards[i.k]&&S.cards[i.k].due>now).sort((a,b)=>S.cards[a.k].due-S.cards[b.k].due);
  return [...due,...fresh,...later].slice(0,SET);
}
const dueCount=()=>{const n=Date.now();return pool(i=>S.cards[i.k]&&S.cards[i.k].due<=n).length};
const weak=()=>LEARN.filter(i=>S.cards[i.k]&&S.cards[i.k].w);
const everWeak=()=>LEARN.filter(i=>S.cards[i.k]&&(S.cards[i.k].w||S.cards[i.k].cleared));
const learned=i=>{const c=S.cards[i.k];return c&&(c.i||0)>=2&&!c.w};
function markWeak(k){const c=S.cards[k]||(S.cards[k]={});c.w=true;c.wOk=0;c.cleared=false}
function grade(k,g){S.cards[k]=nextReview(S.cards[k]||{},g,Date.now());if(g<=1)markWeak(k)}
function weakStep(k,right){const c=S.cards[k];if(!c||!c.w)return;if(right){c.wOk=(c.wOk||0)+1;if(c.wOk>=2){c.w=false;c.cleared=true}}else c.wOk=0}

/* ---------- 表示の部品 ---------- */
const esc=s=>String(s).replace(/[&<>"]/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;'}[c]));
const rb=s=>esc(s).replace(/\{([^|{}]+)\|([^{}]+)\}/g,'<ruby>$1<rt>$2</rt></ruby>');
const $=id=>document.getElementById(id);
const app=$('app'),nav=$('nav');
let view='home',param=null,sess=null;
function applySet(){
  document.body.className='rb-'+S.set.ruby;
  if(S.set.theme)document.documentElement.setAttribute('data-theme',S.set.theme);else document.documentElement.removeAttribute('data-theme');
}
const RUBY={all:'ルビ：全部',tap:'ルビ：タップ',off:'ルビ：なし'};
function cycleRuby(){S.set.ruby={all:'tap',tap:'off',off:'all'}[S.set.ruby];save();applySet();render()}
const BADGE='<div class="jbadge" role="img" aria-label="学習教材コンテンツ事務局"><svg class="jbadge-ic" viewBox="0 0 24 20" aria-hidden="true"><path d="M1 3c3-1.6 6.5-1.6 10 .6V19c-3.5-2.2-7-2.2-10-.6z M13 3.6c3.5-2.2 7-2.2 10-.6v15.4c-3-1.6-6.5-1.6-10 .6z" fill="currentColor"/></svg><span class="jbadge-bar" aria-hidden="true"></span><span class="jbadge-text" aria-hidden="true">学習教材コンテンツ事務局</span></div>';
const rubyBtn=()=>`<button class="icon" data-act="ruby" aria-label="ルビの表示を切り替える">${RUBY[S.set.ruby]}</button>`;
const topbar=(t,back,bp)=>back?`<div class="top"><button class="icon" data-go="${back}"${bp!==undefined?` data-p="${bp}"`:''}>戻る</button><div class="right">${rubyBtn()}</div></div><h2>${t}</h2>`
 :`<div class="top">${BADGE}<div class="right"><button class="icon" data-go="settings">設定</button></div></div><div class="top"><h1>${t}</h1><div class="right">${rubyBtn()}</div></div>`;
const starFilter=()=>`<div class="filter" role="group" aria-label="重要度で絞り込む">${[[0,'すべて',''],[3,'★★★','重要度3'],[2,'★★','重要度2'],[1,'★','重要度1']].map(([v,l,a])=>`<button data-act="star" data-v="${v}" aria-pressed="${S.set.star===v}">${l}${a?`<span class="sr">${a}</span>`:''}</button>`).join('')}</div>`;
const link=s=>s.replace(/(https?:\/\/[^\s<　]+?)(?=[\s　。、）]|$)/g,'<a href="$1" target="_blank" rel="noopener">$1</a>');
let ac;
function beep(ok){
  if(S.set.vib&&navigator.vibrate){try{navigator.vibrate(ok?30:[40,40,40])}catch(e){}}
  if(!S.set.sound)return;
  try{ac=ac||new (window.AudioContext||window.webkitAudioContext)();const o=ac.createOscillator(),g=ac.createGain();o.frequency.value=ok?880:262;g.gain.value=.06;g.gain.exponentialRampToValueAtTime(.001,ac.currentTime+.22);o.connect(g).connect(ac.destination);o.start();o.stop(ac.currentTime+.22)}catch(e){}
}
function confetti(){
  const cols=['var(--accent)','var(--ok)','var(--mark)','var(--ng)'];
  for(let i=0;i<26;i++){const e=document.createElement('i');e.className='conf';e.style.left=Math.random()*100+'vw';e.style.background=cols[i%4];e.style.animationDelay=Math.random()*.4+'s';document.body.appendChild(e);setTimeout(()=>e.remove(),2100)}
}
function go(v,p){view=v;param=p??null;sess=null;render();window.scrollTo(0,0)}
const quizN=f=>pool(f).filter(hasL).length;
const quizBtn=(attrs,label,f)=>{const n=quizN(f);return `<button class="primary" data-act="quiz" ${attrs} ${n?'':'disabled'}>${label}</button>`};
const noQuiz=f=>quizN(f)?'':'<p class="note">ここには解説がある語がないため、クイズは出ません。カードで覚えます。</p>';

/* ---------- 画面 ---------- */
const V={};
V.home=()=>{
  const all=pool(),l=all.filter(learned).length,d=dueCount(),st=streak(),w=weak().length,qn=quizN();
  const seen=all.filter(i=>S.cards[i.k]).length;
  return `${topbar('応用情報 用語')}<div class="stack">
  <p class="muted">いまの応用情報技術者試験に対応しています。この試験は2026年度で終了します（IPA発表）。</p>
  ${starFilter()}
  <div class="today">
    <div><span class="num">${d||SET}</span> <span>${d?'語の復習があります':'問で今日のひと区切り'}</span></div>
    ${quizBtn('','5問クイズを始める')}
    <button data-act="cards" ${all.length?'':'disabled'}>カードで覚える</button>
    <p class="muted">クイズは解説がある語から出ます（この絞り込みで${qn}語）。カードは${all.length}語すべてから出ます。</p>
  </div>
  <div class="row2">
    <div class="tile"><div class="muted">連続学習</div><div class="num">${st}<small style="font-size:16px"> 日</small></div></div>
    <div class="tile"><div class="muted">弱点</div><div class="num">${w}<small style="font-size:16px"> 語</small></div></div>
  </div>
  <div class="stack" style="gap:6px"><div class="prog"><span class="muted">覚えた語</span><span style="margin-left:auto">${l} / ${all.length}</span></div><div class="meter"><i style="width:${all.length?l/all.length*100:0}%"></i></div><p class="muted">学習した語 ${seen}。過去問によく出た語（★の多い語）から順に出ます。</p></div>
  ${canSave?'':'<p class="muted">この環境では記録を保存できません。閉じると学習記録が消えます。</p>'}
  </div>`};
V.genre=()=>{
  let h='';
  DB.area.forEach(([an,gs])=>{h+=`<p class="midh">${esc(an)}</p>`;gs.forEach(i=>{const n=pool(x=>inBig(x,i));const l=n.filter(learned).length;h+=n.length?`<button data-go="sub" data-p="${i}"><span>${esc(DB.big[i])}</span><span class="count">${l} / ${n.length}</span></button>`:''})});
  return `${topbar('ジャンル')}<div class="stack">${starFilter()}<div class="list">${h}</div></div>`};
V.sub=()=>{
  const g=param,n=pool(x=>inBig(x,g)).length;
  let h='';
  DB.mid.forEach(([b,mn],mi)=>{if(b!==g)return;const subs=DB.sub.map((s,i)=>[s,i]).filter(([s])=>s[0]===mi);const rows=subs.map(([s,i])=>{const c=pool(x=>x.s.includes(i)).length;return c?`<button data-go="leaf" data-p="${i}"><span>${esc(s[1])}</span><span class="count">${c}語</span></button>`:''}).join('');if(rows)h+=`<p class="midh">${esc(mn)}</p>${rows}`});
  return `${topbar(esc(DB.big[g]),'genre')}<div class="stack">${starFilter()}<div class="row2">${quizBtn(`data-g="${g}"`,'全体で5問',x=>inBig(x,g))}<button data-act="cards" data-g="${g}" ${n?'':'disabled'}>カード</button></div>${noQuiz(x=>inBig(x,g))}<p class="muted">${n}語。小分類を選ぶと、そこだけ学べます。</p><div class="list">${h}</div></div>`};
V.leaf=()=>{
  const i=param,s=DB.sub[i],list=pool(x=>x.s.includes(i));
  const vis=new Set(list.map(x=>x.k)),used=new Set();
  let li='';
  ALL.filter(x=>x.h&&x.s.includes(i)).forEach(hd=>{const kids=(hd.ch||[]).filter(k=>vis.has(k));if(!kids.length)return;li+=`<li class="hd">${rb(hd.n)}</li>`;kids.forEach(k=>{const x=byK.get(k);used.add(k);li+=`<li class="kid"><span>${rb(x.n)}</span>${starTag(x)}</li>`})});
  list.filter(x=>!used.has(x.k)).sort(order).forEach(x=>{li+=`<li><span>${rb(x.n)}</span>${starTag(x)}</li>`});
  return `${topbar(esc(s[1]),'sub',bigOfSub(i))}<div class="stack">${starFilter()}<div class="row2">${quizBtn(`data-s="${i}"`,'5問クイズ',x=>x.s.includes(i))}<button data-act="cards" data-s="${i}" ${list.length?'':'disabled'}>カード</button></div>${noQuiz(x=>x.s.includes(i))}<p class="muted">${esc(DB.big[bigOfSub(i)])} › ${esc(DB.mid[midOf(i)][1])} › ${esc(s[1])}　${list.length}語</p><ul class="terms">${li||'<li>この絞り込みでは語がありません。</li>'}</ul></div>`};
V.weak=()=>{
  const w=weak(),e=everWeak(),c=e.length-w.length,wq=w.filter(hasL).length;
  return `${topbar('弱点')}<div class="stack">
  ${e.length?`<div class="today"><div><span class="num">${c}</span> / ${e.length} 語を克服</div><div class="meter"><i style="width:${c/e.length*100}%"></i></div></div>`:''}
  ${w.length?`${wq?'<button class="primary" data-act="weak">弱点を5問つぶす</button>':''}<button ${wq?'':'class="primary"'} data-act="weakcards">弱点をカードで5枚</button><p class="muted">2回続けて正解（カードは「普通」か「簡単」）すると、弱点から外れます。</p><ul class="terms">${w.slice(0,60).map(x=>`<li><span>${rb(x.n)}</span>${starTag(x)}</li>`).join('')}</ul>`:`<div class="today"><h2>弱点はありません</h2><p>間違えた語や「自信なし」の語が、ここにたまります。点数は下がりません。</p><button class="primary" data-act="quiz" ${quizN()?'':'disabled'}>5問クイズを始める</button></div>`}
  </div>`};
function radar(vals){
  const n=vals.length,cx=170,cy=150,R=100,pt=(i,r)=>{const a=-Math.PI/2+i*2*Math.PI/n;return [cx+Math.cos(a)*r,cy+Math.sin(a)*r]};
  let s='';
  [.25,.5,.75,1].forEach(f=>{s+=`<polygon points="${vals.map((_,i)=>pt(i,R*f).map(v=>v.toFixed(1)).join(',')).join(' ')}" fill="none" stroke="var(--line)"/>`});
  vals.forEach((v,i)=>{const [x,y]=pt(i,R);s+=`<line x1="${cx}" y1="${cy}" x2="${x.toFixed(1)}" y2="${y.toFixed(1)}" stroke="var(--line)"/>`;const [tx,ty]=pt(i,R+13);const c=Math.cos(-Math.PI/2+i*2*Math.PI/n);s+=`<text x="${tx.toFixed(1)}" y="${(ty+3).toFixed(1)}" font-size="13" text-anchor="${Math.abs(c)<.06?'middle':c>0?'start':'end'}">${esc(v.s)}</text>`});
  s+=`<polygon points="${vals.map((v,i)=>pt(i,R*Math.max(.02,v.v)).map(p=>p.toFixed(1)).join(',')).join(' ')}" fill="var(--accent)" fill-opacity=".28" stroke="var(--accent)" stroke-width="2"/>`;
  return `<svg viewBox="-55 0 450 300" role="img" aria-label="大分類別の習得度。数値は下の一覧にあります。">${s}</svg>`}
V.log=()=>{
  const ds=Object.values(S.days),n=ds.reduce((a,d)=>a+d.n,0),ok=ds.reduce((a,d)=>a+d.ok,0),sec=ds.reduce((a,d)=>a+d.sec,0);
  const e=everWeak(),w=weak();
  const g=DB.big.map((name,i)=>{const p=LEARN.filter(x=>inBig(x,i));const c=p.filter(learned).length;return {l:name,s:DB.bigShort[i],t:p.length,c,v:p.length?c/p.length:0}}).filter(x=>x.t);
  const st=[3,2,1].map(r=>{const p=LEARN.filter(x=>x.r===r);return {r,t:p.length,c:p.filter(learned).length}});
  const week=[...Array(7)].map((_,i)=>{const t=Date.now()-(6-i)*DAY,d=S.days[today(t)];return {l:new Date(t).getDate()+'日',n:d?d.n:0}});
  const max=Math.max(1,...week.map(w=>w.n));
  return `${topbar('学習ログ')}<div class="stack">
  <div class="tiles">
   <div class="tile"><div class="muted">連続学習</div><div class="num">${streak()}<small style="font-size:15px"> 日</small></div></div>
   <div class="tile"><div class="muted">正答率</div><div class="num">${n?Math.round(ok/n*100):0}<small style="font-size:15px"> %</small></div></div>
   <div class="tile"><div class="muted">学習時間</div><div class="num">${Math.round(sec/60)}<small style="font-size:15px"> 分</small></div></div>
   <div class="tile"><div class="muted">弱点の克服</div><div class="num">${e.length-w.length}<small style="font-size:15px"> / ${e.length}語</small></div></div>
  </div>
  <h3>★ランク別の習得数</h3><div class="list">${st.map(x=>`<div class="starrow"><span>${STAR[x.r]}<span class="sr">重要度${x.r}</span></span><div class="meter"><i style="width:${x.t?x.c/x.t*100:0}%"></i></div><span>${x.t}語中 ${x.c}語</span></div>`).join('')}</div>
  <h3>この7日の学習数</h3><div class="chart"><svg viewBox="0 0 320 120" role="img" aria-label="直近7日の学習数">${week.map((d,i)=>{const h=d.n/max*78,x=14+i*43;return `<rect x="${x}" y="${92-h}" width="30" height="${h}" fill="var(--accent)"/><text x="${x+15}" y="108" font-size="11" text-anchor="middle">${d.l}</text><text x="${x+15}" y="${86-h}" font-size="11" text-anchor="middle">${d.n||''}</text>`}).join('')}<line x1="8" y1="92" x2="312" y2="92" stroke="var(--line)"/></svg></div>
  <h3>大分類別の習得度</h3><div class="chart">${radar(g)}</div>
  <div class="list">${g.map(x=>`<div class="barrow"><span>${esc(x.l)}</span><div class="meter"><i style="width:${x.v*100}%"></i></div><span>${x.c}/${x.t}</span></div>`).join('')}</div>
  <p class="muted">「覚えた」は、次の出題が2日以上先で、弱点に入っていない語です。</p>
  </div>`};
const FORM_URL='https://docs.google.com/forms/d/e/1FAIpQLScLtb47YfkpsdGQOEHch7tLY0AkCXRGgyC7BYW2plznHrOh0w/viewform'; // 誤りの報告・感想フォーム
V.settings=()=>{
  const ex=LEARN.filter(hasL),ap=ex.filter(i=>!i.u).length;
  return `${topbar('設定','home')}<div class="stack">
  <label class="set"><span>ルビ</span><select id="sRuby"><option value="all">全部表示</option><option value="tap">タップで表示</option><option value="off">表示しない</option></select></label>
  <label class="set"><span>画面の色</span><select id="sTheme"><option value="">端末に合わせる</option><option value="light">明るい</option><option value="dark">暗い</option></select></label>
  <label class="set"><span>正誤の音</span><input type="checkbox" id="sSound"></label>
  <label class="set"><span>正誤の振動</span><input type="checkbox" id="sVib"></label>
  <h3>記録のバックアップ</h3><p class="muted">記録はこの端末のブラウザだけにあります。下の文字をコピーして保管し、別の端末に貼り付けると移せます。</p>
  <div class="row2"><button data-act="copy">記録をコピー</button><button data-act="restore">貼り付けて復元</button></div>
  <textarea id="bk" aria-label="バックアップの文字"></textarea><p class="muted" id="bkMsg" role="status"></p>
  <button data-act="reset" id="resetBtn">記録をすべて消す</button>
  <h3>誤りの報告・感想</h3><p class="muted">解説・図・★・ふりがなの誤りや、使いにくい所を教えてください。1〜2分で終わります。名前は書きません。Googleフォームが開きます（通信が必要です）。</p>
  <a class="primary btnlink" href="${FORM_URL}" target="_blank" rel="noopener">フォームを開く</a>
  <h3>収録している語</h3><p class="muted">学習カード ${LEARN.length}語（★★★ ${LEARN.filter(i=>i.r===3).length}／★★ ${LEARN.filter(i=>i.r===2).length}／★ ${LEARN.filter(i=>i.r===1).length}／★なし ${LEARN.filter(i=>!i.r).length}）と、関連する語をまとめる見出し ${ALL.length-LEARN.length}件。解説がある語は${ex.length}語で、うち${ap}語は製作者が確認済み、${ex.length-ap}語は「AI点検済み」です。AIが書き、過去問題と公的資料などに照らしてAIが点検しました（製作者は未確認）。</p>
  <h3>出典</h3><p class="muted">${DB.cite.map(c=>link(rb(c))).join('</p><p class="muted">')}</p>
  <h3>AIの注釈</h3><p class="muted">${esc(DB.aiNote)}語ごとの出典は、カードの解説の下にある「出典」に示しています。</p>
  <h3>使い方と配布</h3><p class="muted">${link(esc(DB.maker))}</p>
  <p class="muted">版：${esc(DB.ver)}</p>
</div>`};

/* ---------- 図解 ---------- */
const nd=(t,h)=>`<span class="nd${h?' hl':''}">${esc(t)}</span>`;
function posFig(it){
  const s=it.s[0],sib=LEARN.filter(a=>a.s.includes(s)&&a.k!==it.k).sort(order).slice(0,6);
  const more=it.s.slice(1).map(x=>DB.sub[x][1]);
  return `<div class="fig" role="group" aria-label="シラバスでの位置"><div class="fcap">シラバスでの位置</div><div class="f-flow">${nd(DB.big[bigOfSub(s)])}<span class="ar" aria-hidden="true">›</span>${nd(DB.mid[midOf(s)][1])}<span class="ar" aria-hidden="true">›</span>${nd(DB.sub[s][1])}<span class="ar" aria-hidden="true">›</span>${nd(it.p,1)}</div>${more.length?`<div class="fcap">ほかの分類：${more.map(esc).join('、')}</div>`:''}${sib.length?`<div class="fcap">同じ分類の語</div><div class="chips">${sib.map(a=>`<span>${esc(a.p)}</span>`).join('')}</div>`:''}</div>`}
function fig(it){
  const v=it.v;
  if(!v)return posFig(it);
  let b='';
  if(v.t==='F')b=`<div class="f-flow">${v.n.map((t,i)=>(i?'<span class="ar" aria-hidden="true">→</span>':'')+nd(t,i===v.h)).join('')}</div>`;
  if(v.t==='T')b=`<div class="f-tree">${nd(v.r,1)}<span class="ar" aria-hidden="true">↓</span><div class="f-kids">${v.k.map(t=>nd(t)).join('')}</div></div>`;
  if(v.t==='V')b=`<div class="f-vs">${[v.a,v.b].map((c,i)=>`<div class="nd${i===v.h?' hl':''}"><b>${esc(c[0])}</b>${c[1].map(t=>`<span>${esc(t)}</span>`).join('')}</div>`).join('')}</div>`;
  if(v.t==='G')b=`<table class="f-table"><thead><tr>${v.head.map(h=>`<th scope="col">${esc(h)}</th>`).join('')}</tr></thead><tbody>${v.rows.map(r=>`<tr>${r.map(c=>`<td>${esc(c)}</td>`).join('')}</tr>`).join('')}</tbody></table>`;
  if(v.t==='L')b=`<div class="f-stack">${v.n.map((t,i)=>nd(t,(v.h||[]).includes(i))).join('')}</div>`;
  if(v.t==='B')b=`<div class="f-bits">${v.bits.split('').map(c=>`<span>${c}</span>`).join('')}</div>`;
  return `<div class="fig" role="group" aria-label="図解">${b}${v.cap?`<div class="fcap">${esc(v.cap)}</div>`:''}</div>`}
function relBlock(it){
  const g=(label,ks)=>{const xs=(ks||[]).map(k=>byK.get(k)).filter(Boolean);return xs.length?`<div class="grp">${label}</div><div class="chips">${xs.map(x=>`<span class="${x.h?'hd':''}">${esc(x.p)}${x.h?'（見出し）':''}</span>`).join('')}</div>`:''};
  const h=g('まとめる語（親）',it.pa)+g('含まれる語（子）',it.ch)+g('関連する語',it.rl);
  return h?`<div class="rel">${h}</div>`:''}
function srcBlock(it){
  if(!it.l)return '';
  return `<p class="ai">${esc(DB.aiNote)}</p><details><summary>出典（${it.src.length}件）と根拠の原文</summary><ul>${it.src.map(x=>`<li>${link(esc(x))}</li>`).join('')}${it.why?`<li>根拠の原文：${esc(it.why)}</li>`:''}</ul></details>`}
const meta=it=>`<div class="meta"><span>シラバス p.${esc(it.pg)}</span><span>科目A（旧・午前）の出題 ${it.c}回（直近10回）</span></div>`;
function explain(it){
  if(it.l)return `<div class="lay"><b>一言で言うと</b><div class="one"><span class="m">${rb(it.l[0])}</span></div></div>${fig(it)}<div class="lay"><b>身近な例え</b><p>${rb(it.l[1])}</p></div><div class="lay"><b>試験対策の要点</b><p>${rb(it.l[2])}</p></div>`;
  return `${posFig(it)}<p class="note">この語には解説がまだありません。シラバスでの位置と、まとめる語・含まれる語で覚えます。</p>`}

/* ---------- カード学習 ---------- */
function startCards(f,mode){const list=mode==='weak'?weak().sort((a,b)=>(S.cards[a.k].due||0)-(S.cards[b.k].due||0)).slice(0,SET):pick(f);sess={type:'cards',mode,list,i:0,flip:false,t0:Date.now(),ok:0,n:0,done:false,f};view='cards';render()}
function sessBar(){const s=sess;return `<div class="top"><button class="icon" data-act="quit">やめる</button><div class="right"><button class="icon" data-act="ruby">${RUBY[S.set.ruby]}</button></div></div><div class="prog"><div class="meter"><i style="width:${s.i/s.list.length*100}%"></i></div><span>${s.i+1} / ${s.list.length}</span></div>`}
const preview=(c,g)=>{const r=nextReview(c,g,0);return g===0?'10分後':r.i+'日後'};
V.cards=()=>{
  const s=sess;if(s.done)return result();
  if(!s.list.length)return `${topbar('カード','home')}<p>この絞り込みでは出せる語がありません。重要度の絞り込みを「すべて」にしてください。</p>`;
  const it=s.list[s.i],c=S.cards[it.k]||{};
  if(!s.flip)return `<div class="deck">${sessBar()}<div class="card front" id="card" role="button" tabindex="0" aria-label="カードをめくる">${starTag(it)}<div class="term">${rb(it.n)}</div></div><p class="hint">タップでめくる</p></div>`;
  return `<div class="deck">${sessBar()}<div class="card" id="card">${starTag(it)}${it.l&&it.u?'<span class="badge">AI点検済み</span>':''}<div class="head">${rb(it.n)}</div>${explain(it)}${relBlock(it)}${meta(it)}${srcBlock(it)}<div class="stamp" id="stamp"></div></div>
  <p class="hint"><span>→ 右スワイプで簡単</span>　<span>← 左スワイプで覚えていない</span></p>
  <div class="grades">${[['again','× 覚えていない',0],['','難しい',1],['','普通',2],['easy','○ 簡単',3]].map(([k,l,g])=>`<button class="${k}" data-grade="${g}"><span>${l}</span><span class="sm">${preview(c,g)}</span></button>`).join('')}</div></div>`};
function rate(g){
  const s=sess,it=s.list[s.i];
  if(s.mode==='weak')weakStep(it.k,g>=2);
  grade(it.k,g);beep(g>=2);s.n++;if(g>=2)s.ok++;
  s.i++;s.flip=false;
  if(s.i>=s.list.length)finish();save();render();
  const c=$('card');if(c)c.focus();
}
function finish(){const s=sess;s.done=true;logDay(s.ok,s.n,Math.round((Date.now()-s.t0)/1000));save();if(s.ok===s.n&&s.n>0)confetti()}
function result(){
  const s=sess,st=streak(),all=s.ok===s.n;
  const msg=all?'全部できました。':s.ok?`${s.ok}語、手応えあり。残りは伸びしろです。`:'伸びしろが見つかりました。弱点に入れておきます。';
  return `<div class="deck"><div class="today" style="margin-top:32px"><div><span class="num">${s.ok}</span> / ${s.n}</div><div class="meter"><i style="width:${s.n?s.ok/s.n*100:0}%"></i></div><p>${msg}</p><p class="muted">連続学習 ${st}日</p><button class="primary" data-act="again">もう1セット</button><button data-go="home">ホームに戻る</button></div></div>`}

/* ---------- クイズ ---------- */
const shuffle=a=>{a=[...a];for(let i=a.length-1;i>0;i--){const j=Math.random()*(i+1)|0;[a[i],a[j]]=[a[j],a[i]]}return a};
function options(it){
  const ex=new Set([it.k,...(it.pa||[]),...(it.ch||[]),...(it.rl||[])]);
  /* 答えと親子・関連の語、名前がもう一方を含む語（例：サーバとWebサーバ）は、正解にもなりうるので外す */
  const near=a=>a.p.length>1&&it.p.length>1&&(a.p.includes(it.p)||it.p.includes(a.p));
  const ok=a=>!a.h&&!ex.has(a.k)&&a.p!==it.p&&!near(a)&&!(a.pa||[]).includes(it.k)&&!(a.ch||[]).includes(it.k)&&!(a.rl||[]).includes(it.k);
  const pri=a=>shuffle(a).sort((x,y)=>(y.r>0)-(x.r>0));
  const out=[];
  for(const p of [LEARN.filter(a=>a.s.some(s=>it.s.includes(s))&&ok(a)),LEARN.filter(a=>bigs(it).some(g=>inBig(a,g))&&ok(a)),LEARN.filter(ok)]){
    for(const a of pri(p)){if(out.length<3&&!out.some(o=>o.p===a.p))out.push(a)}
  }
  return shuffle([it,...out]);
}
function startQuiz(f,mode){
  const list=mode==='weak'?weak().filter(hasL).sort((a,b)=>(S.cards[a.k].due||0)-(S.cards[b.k].due||0)).slice(0,SET):pick(f,true);
  sess={type:'quiz',mode,list,i:0,t0:Date.now(),ok:0,n:0,done:false,f,ans:null,opts:list.length?options(list[0]):[]};view='quiz';render()}
V.quiz=()=>{
  const s=sess;if(s.done)return result();
  if(!s.list.length)return `${topbar('クイズ','home')}<p>この絞り込みでは、解説がある語がありません。重要度の絞り込みを「すべて」「★★★」「★★」のどれかにしてください。</p>`;
  const it=s.list[s.i],a=s.ans;
  return `<div class="deck">${sessBar()}<div class="stack">
  <p class="muted">この説明に合う語はどれ？</p><p class="qtext">${rb(it.q||it.l[0])}</p>
  <div class="opts">${s.opts.map((o,i)=>{let c='',m='';if(a!==null){if(o.k===it.k){c='good';m='○'}else if(i===a){c='bad';m='×'}}return `<button class="${c}" data-opt="${i}" ${a!==null?'disabled':''}><span class="mk">${m||i+1}</span><span>${rb(o.n)}</span></button>`}).join('')}</div>
  ${a!==null?(()=>{const right=s.opts[a].k===it.k;return `<div class="fb" role="status"><div class="v ${right?'ok':'ng'}">${right?'○ 正解':'× 惜しい。解説を確認'}</div><div>${starTag(it)}${it.u?'　<span class="muted">AI点検済み</span>':''}</div><p><b>${rb(it.n)}</b>：${rb(it.l[0])}</p>${fig(it)}<p>${rb(it.l[1])}</p><p class="muted">${rb(it.l[2])}</p>${srcBlock(it)}</div><div class="row2">${right?`<button data-act="unsure" ${s.un?'disabled':''}>${s.un?'弱点に入れました':'自信なし'}</button>`:'<span></span>'}<button class="primary" data-act="next">次へ</button></div>`})():''}
  </div></div>`};
function answer(i){
  const s=sess,it=s.list[s.i];if(s.ans!==null)return;s.ans=i;const right=s.opts[i].k===it.k;beep(right);s.n++;
  if(s.mode==='weak')weakStep(it.k,right);
  if(right){s.ok++;grade(it.k,2)}else{grade(it.k,0)}
  save();render();
}
function nextQ(){const s=sess;s.i++;s.ans=null;s.un=false;if(s.i>=s.list.length)finish();else s.opts=options(s.list[s.i]);render();window.scrollTo(0,0)}

/* ---------- 描画と操作 ---------- */
function render(){
  const focus=(view==='cards'||view==='quiz');
  app.className=focus?'focus':'';nav.hidden=focus;
  app.innerHTML=V[view]();
  if(!focus)nav.innerHTML=[['home','🏠','ホーム'],['genre','📚','ジャンル'],['weak','🔥','弱点'],['log','📊','ログ']].map(([v,e,l])=>`<button data-go="${v}" ${view===v||(v==='genre'&&(view==='sub'||view==='leaf'))?'aria-current="page"':''}><span class="e" aria-hidden="true">${e}</span>${l}</button>`).join('');
  if(view==='settings'){
    $('sRuby').value=S.set.ruby;$('sTheme').value=S.set.theme;$('sSound').checked=S.set.sound;$('sVib').checked=S.set.vib;
    const up=()=>{S.set.ruby=$('sRuby').value;S.set.theme=$('sTheme').value;S.set.sound=$('sSound').checked;S.set.vib=$('sVib').checked;save();applySet()};
    ['sRuby','sTheme','sSound','sVib'].forEach(i=>$(i).onchange=up);
  }
  bindSwipe();
}
function filterFrom(d){if(d.s!==undefined){const n=+d.s;return x=>x.s.includes(n)}if(d.g!==undefined){const n=+d.g;return x=>inBig(x,n)}return null}
document.addEventListener('click',e=>{
  const rub=e.target.closest('ruby');
  if(rub&&S.set.ruby==='tap'&&!rub.closest('#card.front')){rub.classList.toggle('on');e.stopPropagation();return}
  const t=e.target.closest('[data-go],[data-act],[data-grade],[data-opt],#card.front');if(!t||t.disabled)return;
  const d=t.dataset;
  if(t.id==='card'){sess.flip=true;render();return}
  if(d.go)return go(d.go,d.p!==undefined?+d.p:null);
  if(d.grade)return rate(+d.grade);
  if(d.opt)return answer(+d.opt);
  switch(d.act){
    case 'ruby':cycleRuby();break;
    case 'star':S.set.star=+d.v;save();render();break;
    case 'quiz':startQuiz(filterFrom(d));break;
    case 'cards':startCards(filterFrom(d));break;
    case 'weak':startQuiz(null,'weak');break;
    case 'weakcards':startCards(null,'weak');break;
    case 'next':nextQ();break;
    case 'unsure':{markWeak(sess.list[sess.i].k);sess.un=true;save();render();break}
    case 'quit':{const s=sess;if(s.n)logDay(s.ok,s.n,Math.round((Date.now()-s.t0)/1000));save();go('home');break}
    case 'again':{const s=sess;s.type==='quiz'?startQuiz(s.f,s.mode):startCards(s.f,s.mode);break}
    case 'copy':{const t=JSON.stringify(S);$('bk').value=t;const ok=()=>$('bkMsg').textContent='コピーしました。';(navigator.clipboard?navigator.clipboard.writeText(t).then(ok,()=>{$('bk').select();$('bkMsg').textContent='文字を選択しました。手動でコピーしてください。'}):$('bk').select());break}
    case 'restore':{try{const o=JSON.parse($('bk').value);if(!o.cards||!o.days)throw 0;S={...blank(),...o,set:{...blank().set,...o.set}};save();applySet();$('bkMsg').textContent='復元しました。'}catch(x){$('bkMsg').textContent='復元できません。バックアップの文字全体を貼り付けてください。'}break}
    case 'reset':{if(t.dataset.sure){S=blank();save();applySet();go('home')}else{t.dataset.sure=1;t.textContent='もう一度押すと消します'}break}
  }
});
document.addEventListener('keydown',e=>{
  if(e.target.closest&&e.target.closest('textarea,select'))return;
  if(view==='cards'&&sess&&!sess.done){
    if(!sess.flip&&(e.key===' '||e.key==='Enter')){e.preventDefault();sess.flip=true;render()}
    else if(sess.flip&&'1234'.includes(e.key))rate(+e.key-1);
  }
  if(view==='quiz'&&sess&&!sess.done&&sess.list.length){
    if(sess.ans===null&&'1234'.includes(e.key)&&+e.key<=sess.opts.length)answer(+e.key-1);
    else if(sess.ans!==null&&e.key==='Enter'){e.preventDefault();nextQ()}
  }
});
function bindSwipe(){
  const c=$('card');if(!c||c.classList.contains('front'))return;
  let x0=null,dx=0;const st=$('stamp');
  c.onpointerdown=e=>{if(e.target.closest('details,a,button'))return;x0=e.clientX;dx=0;c.setPointerCapture(e.pointerId);c.style.transition='none'};
  c.onpointermove=e=>{if(x0===null)return;dx=e.clientX-x0;c.style.transform=`translateX(${dx}px) rotate(${dx/40}deg)`;st.style.opacity=Math.min(1,Math.abs(dx)/90);st.textContent=dx>0?'○ 簡単':'× 覚えていない';st.style.color=dx>0?'var(--ok)':'var(--ng)'};
  const up=()=>{if(x0===null)return;x0=null;if(Math.abs(dx)>90)rate(dx>0?3:0);else{c.style.transition='transform .15s';c.style.transform='';st.style.opacity=0}};
  c.onpointerup=up;c.onpointercancel=up;
}
load();applySet();render();
/* 通信のない所でも開けるようにする（https で開いたときだけ。使えなくてもアプリは動く） */
if('serviceWorker' in navigator&&(location.protocol==='https:'||location.hostname==='localhost')){navigator.serviceWorker.register('./sw.js').catch(()=>{})}
