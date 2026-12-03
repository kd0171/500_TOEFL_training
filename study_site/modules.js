/* Shared PC / mobile learning library. All dynamic content is escaped. */
window.LearningLibrary=(()=>{
 const E=x=>String(x??'').replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
 const dimensions={core:'Task basics / 基本表現',email_function:'Email functions / 伝達目的',discussion_function:'Discussion functions / 議論形式',interview_function:'Interview functions / 質問タイプ',topic:'Topics / テーマ',argument:'Arguments / 論拠',register:'Register / 文体',language:'Grammar & usage / 文法・語法'};
 const tasks={email:'Write an Email',discussion:'Academic Discussion',interview:'Take an Interview'};
 function mount(root,modules,opts={}){
  let task=opts.task||'',cat=opts.category||'',query='',dim='',hidden=false;
  const options=(xs)=>xs.map(([v,l])=>`<option value="${E(v)}">${E(l)}</option>`).join('');
  root.innerHTML=`<div class="lm-toolbar"><label>Task<select data-lm="task"><option value="">All tasks</option>${options(Object.entries(tasks))}</select></label><label>Category type<select data-lm="dim"><option value="">All types</option>${options(Object.entries(dimensions))}</select></label><label>Module<select data-lm="cat"><option value="">All modules</option></select></label><label>Search<input data-lm="search" placeholder="English / 日本語"></label><label class="lm-check"><input data-lm="hide" type="checkbox"> 英語を隠して復習</label></div><p class="muted" data-lm="count"></p><div data-lm="list"></div>`;
  const $=s=>root.querySelector(`[data-lm="${s}"]`);
  $('task').value=task;
  function eligible(m){return (!task||m.task_types.includes(task))&&(!dim||m.dimension===dim)}
  function syncOptions(){let pool=modules.filter(eligible);$('cat').innerHTML='<option value="">All modules</option>'+options(pool.map(m=>[m.id,m.title]));if(!pool.some(m=>m.id===cat))cat='';$('cat').value=cat}
  function row(e){return `<article class="lm-expression"><h4>${hidden?'英語を思い出す':E(e.expression)}</h4><div class="lm-meaning">${E(e.meaning_ja)}</div>${hidden?`<details class="lm-reveal"><summary>英語・例文を表示</summary><strong>${E(e.expression)}</strong><p class="lm-example">${E(e.example_en)}</p><p>${E(e.example_ja)}</p><p><b>使い分け：</b>${E(e.contrast_ja)}</p></details>`:`<p class="lm-example">${E(e.example_en)}</p><p>${E(e.example_ja)}</p><p><b>使い分け：</b>${E(e.contrast_ja)}</p>`}</article>`}
  function draw(){let list=modules.filter(m=>eligible(m)&&(!cat||m.id===cat)&&(!query||JSON.stringify(m).toLowerCase().includes(query)));$('count').textContent=`${list.length} modules · ${list.reduce((a,m)=>a+m.expressions.length,0)} expressions`; $('list').innerHTML=list.map(m=>`<details class="lm-module" ${cat?'open':''}><summary><span>${E(m.title)}</span><small>${E(dimensions[m.dimension]||m.dimension)} · ${m.expressions.length} expressions</small></summary><div class="lm-body"><h3>学習目標</h3><p>${E(m.goal_ja)}</p><h3>回答の組み立て・学習方法</h3><p>${E(m.approach_ja)}</p><h3>文法・語法上の注意</h3><ul>${m.grammar_ja.map(g=>`<li>${E(g)}</li>`).join('')}</ul><h3>Useful expressions</h3>${m.expressions.map(row).join('')}${opts.onPractice&&m.category_ids.length?`<button class="secondary" data-practice="${E(m.id)}">このカテゴリの問題を探す</button>`:''}</div></details>`).join('')||'<p>該当する教材がありません。</p>';if(opts.onPractice)root.querySelectorAll('[data-practice]').forEach(b=>b.onclick=()=>opts.onPractice(b.dataset.practice,task));}
  $('task').onchange=()=>{task=$('task').value;syncOptions();draw()};$('dim').onchange=()=>{dim=$('dim').value;syncOptions();draw()};$('cat').onchange=()=>{cat=$('cat').value;draw()};$('search').oninput=()=>{query=$('search').value.trim().toLowerCase();draw()};$('hide').onchange=()=>{hidden=$('hide').checked;draw()};syncOptions();draw();
 }
 return {mount};
})();
