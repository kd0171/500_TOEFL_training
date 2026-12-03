"""Compile reviewed bilingual source into the shared static module library."""
from pathlib import Path
import json
root=Path(__file__).resolve().parents[1]
seed=json.loads((root/'shared/seed.json').read_text(encoding='utf-8'))
labels={c['id']:c for c in seed['categories']}
cores={'core.email':'Email — 基本表現と構成','core.discussion':'Academic Discussion — 基本表現と論証','core.interview':'Interview — 基本表現と即答'}
modules=[]
for n,line in enumerate((root/'shared/learning_source.txt').read_text(encoding='utf-8').splitlines(),1):
 if not line.strip() or line.startswith('#'):continue
 a=line.split('|')
 if line.startswith('@'):
  assert len(a)==6,(n,a)
  mid=a[0][1:]; c=labels.get(mid)
  assert c or mid in cores,mid
  modules.append({'id':mid,'title':c['label'] if c else cores[mid],'dimension':c['dimension'] if c else 'core','category_ids':[mid] if c else [],'task_types':a[1].split(','),'goal_ja':a[2],'approach_ja':a[3],'grammar_ja':a[4:],'expressions':[]})
 else:
  assert len(a)==5,(n,a)
  modules[-1]['expressions'].append(dict(zip(['expression','meaning_ja','example_en','example_ja','contrast_ja'],[x.replace('\\n','\n') for x in a])))
assert len({m['id'] for m in modules})==len(modules)
assert {m['id'] for m in modules}==set(cores)|{c['id'] for c in seed['categories'] if c['dimension']!='error'}
assert all(len(m['expressions'])>=2 and len(m['grammar_ja'])>=2 for m in modules)
(root/'study_site/learning_modules.json').write_text(json.dumps({'schema_version':1,'modules':modules},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(len(modules),'modules',sum(len(m['expressions']) for m in modules),'expressions')
