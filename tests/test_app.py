import os,tempfile,unittest,collections,uuid,time,json,sqlite3
from pathlib import Path
TMP=tempfile.TemporaryDirectory();os.environ['TOEFL_DATA_DIR']=TMP.name
from main import app,DB,conn,get,put
from fastapi.testclient import TestClient
C=TestClient(app)
class AppTests(unittest.TestCase):
 @classmethod
 def setUpClass(cls):
  cls.snapshot=Path(__file__).resolve().parents[1]/'study_site/data/study_data.json'
  cls.original=cls.snapshot.read_bytes() if cls.snapshot.exists() else None
 @classmethod
 def tearDownClass(cls):
  if cls.original is not None:cls.snapshot.write_bytes(cls.original)
  elif cls.snapshot.exists():cls.snapshot.unlink()
 def test_workflow(self):
  d=C.get('/api/library').json();qs=d['questions'];self.assertEqual(len(qs),86);self.assertEqual(len(d['categories']),107); self.assertEqual(len(d['learning_modules']),96); self.assertEqual(sum(len(m['expressions']) for m in d['learning_modules']),293)
  m=C.get('/study/learning_modules.json').json(); self.assertEqual(m['modules'],d['learning_modules']); self.assertEqual({x['id'] for x in m['modules'] if x['dimension']!='core'},{x['id'] for x in d['categories'] if x['dimension']!='error'})
  examples=[f for x in m['modules'] for f in x.get('format_examples',[])]
  self.assertEqual(len(examples),18)
  for f in examples:
   base,high=f['answer_levels'];self.assertEqual([base['target_band'],high['target_band']],['5.0','6.0']);self.assertGreater(high['word_count'],base['word_count']);self.assertTrue(110<=high['word_count']<=145)
   for level in [base,high]:
    self.assertEqual(level['word_count'],len(' '.join(p['en'] for p in level['parts']).split()));self.assertTrue(all(p['ja'] for p in level['parts']))
  topics=[x for x in m['modules'] if x['dimension']=='topic'];self.assertEqual(len(topics),16)
  for topic in topics:
   de,ie=topic['study_examples'];self.assertEqual(de['task_type'],'discussion');self.assertEqual(ie['task_type'],'interview');self.assertEqual(len(ie['questions']),4)
   self.assertEqual(len(de['students']),2)
   for answer_holder in [de,*ie['questions']]:
    levels=answer_holder['answer_levels'];self.assertEqual([a['target_band'] for a in levels],['5.0','6.0'])
    for a in levels:
     self.assertEqual(a['word_count'],len(a['english'].split()));self.assertTrue(a['japanese'])
    self.assertGreater(levels[1]['word_count'],levels[0]['word_count'])
    self.assertIn(answer_holder['key_expression']['expression'].lower(),levels[1]['english'].lower())
   self.assertTrue(120<=de['answer_levels'][0]['word_count']<=150 and 150<=de['answer_levels'][1]['word_count']<=190)
   self.assertTrue(all(60<=q['answer_levels'][0]['word_count']<=85 and 80<=q['answer_levels'][1]['word_count']<=100 for q in ie['questions']))
  for module in m['modules']:
   if module['dimension'] in ('discussion_function','interview_function','argument') or module['id'] in ('core.discussion','core.interview'):
    self.assertTrue(module['study_examples'],module['id'])
   if module['dimension']=='discussion_function':self.assertTrue(all(x['function_id']==module['id'] for x in module['study_examples']))
   if module['dimension']=='interview_function':self.assertTrue(all(q['function_id']==module['id'] for x in module['study_examples'] for q in x['questions']))
  self.assertTrue(all(v==2 for v in collections.Counter((q['task_type'],q['primary_category']) for q in qs).values()))
  q=next(q for q in qs if q['task_type']=='email');a=C.post('/api/attempts',json={'question_id':q['id']}).json();aid=a['id'];self.assertEqual(a['time_limit_seconds'],420)
  self.assertEqual(C.post(f'/api/attempts/{aid}/save',json={'response':'I would like to ask.'}).json()['response'],'I would like to ask.')
  a=C.post(f'/api/attempts/{aid}/submit',json={'response':'I would like to ask.'}).json();self.assertEqual(a['status'],'submitted');self.assertEqual(C.post(f'/api/attempts/{aid}/save',json={'response':'changed'}).json()['response'],'I would like to ask.')
  self.assertEqual(C.post(f'/api/attempts/{aid}/reflection',json={'intended_message':'締切延長をお願いしたい'}).status_code,200)
  e=C.get('/api/export',params={'kind':'evaluation','attempt_id':aid}).json();self.assertEqual(len(e['data']['reflections']),1)
  pkg={'schema_version':1,'package_type':'evaluation_result','package_id':str(uuid.uuid4()),'data':{'feedback':[{'id':'f1','attempt_id':aid,'estimated_task_score':4}],'expressions':[{'id':'exp1','expression':'request an extension','meaning_ja':'延長を依頼する','source_category_ids':q['category_ids']}],'expression_occurrences':[{'id':'occ1','attempt_id':aid,'expression_id':'exp1','type':'gap','original':'延長を依頼する'}],'model_answers':[{'id':'mod1','question_id':q['id'],'title':'Sample A','target_band':'6.0','english':'Could I request an extension?','japanese':'延長をお願いできますか。'}]}}
  self.assertEqual(C.post('/api/import',json=pkg).json()['new'],4);self.assertEqual(C.post('/api/import?commit=true',json=pkg).status_code,200);self.assertTrue(C.post('/api/import?commit=true',json=pkg).json()['already_imported'])
  self.assertEqual(C.post('/api/review',json={'expression_id':'exp1','rating':'good'}).status_code,200)
  self.assertEqual(C.get('/api/backup').status_code,200)
  bad={'schema_version':1,'package_id':'bad','data':{'expressions':[{'id':'x','expression':'x','meaning_ja':'x','category_ids':['unknown']}]}};self.assertEqual(C.post('/api/import?commit=true',json=bad).status_code,400)
  self.assertEqual(C.post('/api/publish',json={'include':['expressions','expression_occurrences']}).status_code,200);site=C.get('/study/data/study_data.json').json();self.assertEqual(site['data']['expression_occurrences'][0]['question_id'],q['id']);self.assertNotIn('attempts',site['data']);self.assertEqual(C.get('/api/site.zip').status_code,200)
  i=next(q for q in qs if q['task_type']=='interview');a=C.post('/api/attempts',json={'question_id':i['id'],'mode':'practice','time_limit_seconds':10}).json();aid=a['id']
  for j in range(4):
   a=C.post(f'/api/attempts/{aid}/speak',json={'index':j}).json();self.assertIsNotNone(a['deadline']);a=C.post(f'/api/attempts/{aid}/finish_segment',json={'index':j}).json()
  self.assertEqual(a['status'],'submitted');self.assertEqual(len(a['segments']),4)
  self.assertEqual(C.post(f'/api/attempts/{aid}/reflection',json={'response_id':'Q1','transcript':'I take the train.'}).status_code,200)
  a=C.post('/api/attempts',json={'question_id':q['id']}).json();aid=a['id'];
  with conn() as c:a=get(c,'attempts',aid);a['deadline']=time.time()-1;put(c,'attempts',a)
  self.assertEqual(C.get(f'/api/attempts/{aid}').json()['submission_type'],'timeout')
  self.assertEqual(C.get('/').status_code,200)
if __name__=='__main__':unittest.main()
