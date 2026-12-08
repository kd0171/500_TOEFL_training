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
# Supplement the shared library with separately authored email examples.
by_id={m['id']:m for m in modules}
roles=['Salutation','Opening','Body','Closing','Sign-off']
for n,line in enumerate((root/'shared/email_formats.txt').read_text(encoding='utf-8').splitlines(),1):
 if not line.strip() or line.startswith('#'):continue
 a=line.split('|')
 if line.startswith('@'):
  assert len(a)==7,(n,a)
  mid=a[0][1:]
  example=dict(zip(['title','register','recipient','subject','scenario_en','scenario_ja'],a[1:]))
  example.update(requirements=[],parts=[])
  by_id[mid].setdefault('format_examples',[]).append(example)
 elif line.startswith('!'):
  assert len(a)==2,(n,a)
  example['requirements'].append({'en':a[0][1:],'ja':a[1]})
 else:
  assert len(a)==4,(n,a)
  example['parts'].append(dict(zip(['role','en','ja','note_ja'],[x.replace('\\n','\n') for x in a])))
for m in modules:
 if m['id']=='core.email' or m['dimension']=='email_function':
  assert len(m['format_examples'])==(3 if m['id']=='core.email' else 1)
  for ex in m['format_examples']:
   assert len(ex['requirements'])==3 and [x['role'] for x in ex['parts']]==roles
# Two target-band study examples per teaching prompt. These are not ETS scores.
advanced=[line.split('|') for line in (root/'shared/email_advanced.txt').read_text(encoding='utf-8').splitlines() if line.strip() and not line.startswith('#')]
examples=[(m,f) for m in modules for f in m.get('format_examples',[])]
assert len(advanced)==len(examples)==18
for (m,f),(mid,en,ja,note) in zip(examples,advanced):
 assert mid==m['id'], (mid,m['id'])
 import copy
 base=copy.deepcopy(f['parts']); high=copy.deepcopy(base)
 high[2].update(en=en,ja=ja,note_ja=note)
 # Paragraph separation makes the longer body easier to read without changing wording.
 f['answer_levels']=[{'target_band':'5.0','parts':base,'note_ja':'要件を明確に満たす、簡潔で自然な回答を目指す。'}, {'target_band':'6.0','parts':high,'note_ja':'具体的な情報、適切な配慮、より精密な語法で伝達目的を十分に達成する。'}]
 for level in f['answer_levels']:
  level['word_count']=len(' '.join(p['en'] for p in level['parts']).split())
 assert 95<=f['answer_levels'][1]['word_count']<=155,(mid,f['answer_levels'][1]['word_count'])
 f['parts']=high # default and compatibility with earlier renderer
# Organize the core email expressions in the order of the email structure.
core=by_id['core.email']; groups={
 'Salutation':['Dear Professor + surname,','Dear + team name,','Hi + first name,'],
 'Opening':["I'm writing to ...","I hope you're doing well.",'I am writing regarding ...','I wanted to ask if ...'],
 'Body':['Unfortunately, ...','Due to ...','Would it be possible to ...?','Could you please ...?','I would appreciate it if you could ...','How about ...?','I would be happy to ...'],
 'Closing':['Please let me know if ...','Thank you for your time and consideration.','Thank you for your understanding.','I look forward to hearing from you.'],
 'Sign-off':['Best regards,','Kind regards,','Sincerely,','Best,','See you,']}
expr={e['expression']:e for e in core['expressions']}
assert set(expr)==set(x for group in groups.values() for x in group)
core['expressions']=[dict(expr[x],stage=stage) for stage,group in groups.items() for x in group]
# Mark real surface forms (not the abstract dictionary patterns) in examples.
import re
manual={
 '..., which ...':['which'],
 'Dear Professor + surname,':['Dear Professor Morgan,'],'Dear + team name,':['Dear Admissions Team,'],'Hi + first name,':['Hi Jamie,'],
 'While X makes a valid point, ...':['While Nina makes a valid point'], 'be eligible for ...':['eligible for'],
 'bring an issue to your attention':['bring a recurring issue with the elevator to your attention'], 'cause considerable inconvenience':['caused considerable inconvenience'], "go out of one's way to ...":['went out of your way to'],
 'I agree with X to a certain extent.':['I agree with Leo to a certain extent'],'make a compelling case for ...':['makes a compelling case for'],'phase in a policy':['phase in the new standards'],'strike a balance between A and B':['strike a balance between innovation and customer satisfaction'], 'be likely to become ...':['are likely to become'], 'I would support X as long as ...':['I would support recording lectures as long as'],
 'make a point of doing ...':['make a point of taking'],'I ended up doing ...':['I ended up taking'],'It suits my lifestyle.':['suits my lifestyle'],'have a welcoming atmosphere':['has a welcoming atmosphere'],'be particularly memorable for ...':['was particularly memorable for'],'be inspired by ...':['was inspired by'],"I've gradually shifted from A to B.":["I've gradually shifted from printed newspapers to digital subscriptions"], 'It might be worth doing ...':['It might be worth trying'],
 "advance one's career":['advance their careers'],'take on additional responsibilities':['took on additional responsibilities'],"reduce one's carbon footprint":['reduce their carbon footprint'],"incorporate exercise into one's routine":['incorporate exercise into my daily routine'],"explore a destination at one's own pace":['explore a destination at my own pace'],"step outside one's comfort zone":['step outside my comfort zone'],"put oneself in someone else's shoes":["put ourselves in someone else's shoes"],'have access to shared facilities':['have access to shared laundry facilities'],"take responsibility for one's actions":['take responsibility for the decisions they make'],'be feasible within existing constraints':['be feasible within existing budget constraints'],
 'Not only does X ..., but it also ...':['Not only does','but it also'],'I have been doing ... for ...':['I have been studying','for several years'],'a solution / the solution':['a solution','The solution'],'be responsible for ...':["I'm responsible for"],'a piece of advice':['a useful piece of advice'],'should consider doing ...':['should consider offering'],'address a concern':["address students' concerns"],'pose a challenge':['poses a challenge'],'reach a conclusion':['reached a conclusion'],'come up with ...':['came up with'],'be concerned about ...':["I'm concerned about"],'exacerbate existing problems':['exacerbate existing inequalities'],'separate A from B':['separate facts from opinions']}
for m in modules:
 for e in m['expressions']:
  key=e['expression']; example=e['example_en']; stem=re.sub(r'\s*\.{3}.*$','',key).strip(' ,?!.')
  parts=manual.get(key,[stem]); matches=[]
  for part in parts:
   hit=re.search(re.escape(part),example,re.I) if part else None
   assert hit,(key,part,example)
   matches.append(hit.group())
  e['example_highlights']=matches
from study_models import attach_study_examples
attach_study_examples(root, modules)
(root/'study_site/learning_modules.json').write_text(json.dumps({'schema_version':1,'modules':modules},ensure_ascii=False,indent=2)+'\n',encoding='utf-8')
print(len(modules),'modules',sum(len(m['expressions']) for m in modules),'expressions')
