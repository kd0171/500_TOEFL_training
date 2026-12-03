from pathlib import Path
import os,json,sqlite3,uuid,time,datetime,zipfile,io,hashlib,copy,random
from contextlib import contextmanager
from fastapi import FastAPI,HTTPException,Request
from fastapi.responses import FileResponse,JSONResponse,Response
from fastapi.staticfiles import StaticFiles
from jsonschema import Draft202012Validator
ROOT=Path(__file__).resolve().parent
DATA=Path(os.environ.get('TOEFL_DATA_DIR',ROOT/'data')); DATA.mkdir(parents=True,exist_ok=True)
DB=DATA/'toefl.sqlite'; BACKUP=DATA/'backups'; BACKUP.mkdir(exist_ok=True)
SITE=ROOT/'study_site'; SEED=json.loads((ROOT/'shared/seed.json').read_text(encoding='utf-8'))
LEARNING=json.loads((SITE/'learning_modules.json').read_text(encoding='utf-8'))['modules']
KINDS=['categories','questions','attempts','reflections','feedback','corrections','intention_analysis','revised_answers','model_answers','expressions','expression_occurrences','arguments','review_exercises','review_history','transcripts']
AI_KINDS=['feedback','corrections','intention_analysis','revised_answers','model_answers','expressions','expression_occurrences','arguments','review_exercises']
TIMES={'email':420,'discussion':600,'interview':45}
def now(): return datetime.datetime.now(datetime.timezone.utc).isoformat()
def uid(): return str(uuid.uuid4())
def dump(o): return json.dumps(o,ensure_ascii=False,separators=(',',':'))
def fail(s,status=400): raise HTTPException(status,s)
@contextmanager
def conn():
 c=sqlite3.connect(DB,timeout=15); c.row_factory=sqlite3.Row
 try:
  c.execute('PRAGMA foreign_keys=ON'); yield c; c.commit()
 except: c.rollback();raise
 finally:c.close()
def get(c,k,id):
 r=c.execute('SELECT payload FROM records WHERE kind=? AND id=?',(k,id)).fetchone();return json.loads(r[0]) if r else None
def allrows(c,k):return [json.loads(r[0]) for r in c.execute('SELECT payload FROM records WHERE kind=? ORDER BY rowid',(k,))]
def put(c,k,o):
 c.execute('INSERT INTO records(kind,id,payload) VALUES(?,?,?) ON CONFLICT(kind,id) DO UPDATE SET payload=excluded.payload',(k,o['id'],dump(o)))
def init():
 with conn() as c:
  c.execute('PRAGMA journal_mode=WAL');c.execute('CREATE TABLE IF NOT EXISTS records(kind TEXT NOT NULL,id TEXT NOT NULL,payload TEXT NOT NULL,PRIMARY KEY(kind,id))');c.execute('CREATE TABLE IF NOT EXISTS imports(id TEXT PRIMARY KEY, digest TEXT NOT NULL, imported_at TEXT NOT NULL)');c.execute('CREATE TABLE IF NOT EXISTS meta(key TEXT PRIMARY KEY,value TEXT)')
  if not c.execute("SELECT 1 FROM meta WHERE key='seed_version'").fetchone():
   for k in ['categories','questions']:
    for o in SEED[k]:put(c,k,o)
   c.execute("INSERT INTO meta VALUES('seed_version','1')")
def backup(label='manual'):
 target=BACKUP/(datetime.datetime.now().strftime('%Y%m%d_%H%M%S_%f')+'_'+label+'.sqlite'); src=sqlite3.connect(DB); dst=sqlite3.connect(target)
 try:src.backup(dst)
 finally:dst.close();src.close()
 for old in sorted(BACKUP.glob('*.sqlite'),reverse=True)[30:]:old.unlink()
 return target
init()
if not any(BACKUP.glob(datetime.datetime.now().strftime('%Y%m%d')+'*daily.sqlite')):backup('daily')
app=FastAPI(title='TOEFL Training Studio')
app.mount('/assets',StaticFiles(directory=ROOT/'app/static'),name='assets')
@app.get('/')
def index():return FileResponse(ROOT/'app/static/index.html')
@app.get('/api/library')
def library():
 with conn() as c:return {**{k:allrows(c,k) for k in KINDS},'learning_modules':LEARNING}
def attempt(c,id):
 a=get(c,'attempts',id)
 if not a:fail('Attempt not found',404)
 return a
def check_deadline(a):
 if a['status']=='active' and a['task_type']!='interview' and a.get('deadline') and time.time()>=a['deadline']:
  a.update(status='submitted',finished_at=now(),submission_type='timeout',elapsed_seconds=a['time_limit_seconds'],word_count=len(a.get('response','').split()))
 if a['status']=='active' and a['task_type']=='interview' and a.get('deadline') and time.time()>=a['deadline']:
  a['segments'][-1]['finished_at']=datetime.datetime.fromtimestamp(a['deadline'],datetime.timezone.utc).isoformat();a['segments'][-1]['status']='completed';a['deadline']=None;a['current_index']+=1
  if a['current_index']>=4:a.update(status='submitted',finished_at=now(),submission_type='timeout')
 return a
@app.post('/api/attempts')
def start(b:dict):
 with conn() as c:
  q=get(c,'questions',b.get('question_id'))
  if not q:fail('Question not found',404)
  mode=b.get('mode','exam'); task=q['task_type'];limit=TIMES[task] if mode=='exam' else int(b.get('time_limit_seconds') or TIMES[task]);limit=max(10,min(limit,7200))
  a={'id':uid(),'question_id':q['id'],'question_revision':q.get('revision',1),'question_snapshot':q,'task_type':task,'mode':mode,'started_at':now(),'start_epoch':time.time(),'deadline':None if task=='interview' else time.time()+limit,'time_limit_seconds':limit,'status':'active','response':'','segments':[],'current_index':0}
  put(c,'attempts',a);return a
@app.get('/api/attempts/{id}')
def readattempt(id:str):
 with conn() as c:a=check_deadline(attempt(c,id));put(c,'attempts',a);return a
@app.post('/api/attempts/{id}/save')
def save(id:str,b:dict):
 with conn() as c:
  a=check_deadline(attempt(c,id))
  if a['status']=='active' and a['task_type']!='interview':a['response']=str(b.get('response',''))[:100000]
  put(c,'attempts',a);return a
@app.post('/api/attempts/{id}/submit')
def submit(id:str,b:dict):
 with conn() as c:
  a=check_deadline(attempt(c,id))
  if a['status']=='active':
   if a['task_type']=='interview':fail('Finish interview questions first')
   a.update(response=str(b.get('response',a['response']))[:100000],status='submitted',finished_at=now(),submission_type='manual',elapsed_seconds=round(time.time()-a['start_epoch']));a['word_count']=len(a['response'].split())
  put(c,'attempts',a);return a
@app.post('/api/attempts/{id}/speak')
def speak(id:str,b:dict):
 with conn() as c:
  a=check_deadline(attempt(c,id));i=a['current_index']
  if a['task_type']!='interview' or a['status']!='active':put(c,'attempts',a);return a
  if int(b.get('index',-1))!=i:put(c,'attempts',a);return a
  if not a['deadline']:
   a['deadline']=time.time()+a['time_limit_seconds'];a['segments'].append({'response_id':f'Q{i+1}','started_at':now(),'status':'active','deadline':a['deadline']})
  put(c,'attempts',a);return a
@app.post('/api/attempts/{id}/finish_segment')
def finish_segment(id:str,b:dict):
 with conn() as c:
  a=check_deadline(attempt(c,id));i=a['current_index']
  if a['mode']=='practice' and a['status']=='active' and a.get('deadline') and b.get('index')==i:
   a['deadline']=None;a['segments'][-1].update(status='completed',finished_at=now());a['current_index']+=1
   if a['current_index']==4:a.update(status='submitted',finished_at=now(),submission_type='manual')
  put(c,'attempts',a);return a
@app.post('/api/attempts/{id}/reflection')
def reflection(id:str,b:dict):
 with conn() as c:
  a=attempt(c,id)
  if a['status']!='submitted':fail('Submit before reflection')
  rid=b.get('response_id','writing');allowed=['Q1','Q2','Q3','Q4'] if a['task_type']=='interview' else ['writing']
  if rid not in allowed:fail('Invalid response_id')
  # preserve revisions; newest is selected for evaluation
  o={k:str(b.get(k,'')) for k in ['intended_message','missing_arguments','missing_expressions','uncertainties','time_management','self_assessment','questions_for_ai']};o.update(id=uid(),attempt_id=id,response_id=rid,created_at=now(),recorded_before_feedback=not any(f.get('attempt_id')==id for f in allrows(c,'feedback')));put(c,'reflections',o)
  if a['task_type']=='interview' and ('transcript' in b or 'verified_transcript' in b):put(c,'transcripts',{'id':uid(),'attempt_id':id,'response_id':rid,'transcript':str(b.get('transcript','')),'verified_transcript':str(b.get('verified_transcript','')),'created_at':now()})
  return o
@app.post('/api/review')
def review(b:dict):
 with conn() as c:
  o={'id':uid(),'expression_id':b.get('expression_id'),'rating':b.get('rating'),'created_at':now()}
  if not get(c,'expressions',o['expression_id']) or o['rating'] not in ['again','hard','good','easy']:fail('Invalid review')
  put(c,'review_history',o);return o
@app.get('/api/export')
def export(kind:str='full',attempt_id:str=''):
 with conn() as c:
  if kind=='evaluation':
   a=attempt(c,attempt_id)
   if a['status']!='submitted':fail('Submit first')
   data={'categories':allrows(c,'categories'),'questions':[a['question_snapshot']],'attempts':[a]}
   for k in ['reflections','transcripts']:data[k]=[o for o in allrows(c,k) if o.get('attempt_id')==attempt_id]
   data['expressions']=[{'id':e['id'],'expression':e.get('expression'),'meaning_ja':e.get('meaning_ja')} for e in allrows(c,'expressions')]
   payload={'schema_version':1,'package_type':'evaluation_request','package_id':uid(),'data':data,'instructions':(ROOT/'prompts/evaluation.md').read_text(encoding='utf-8'),'output_schema':json.loads((ROOT/'shared/evaluation.schema.json').read_text(encoding='utf-8'))}
  elif kind=='questions':payload={'schema_version':1,'package_type':'question_bank','package_id':uid(),'data':{k:allrows(c,k) for k in ['categories','questions']}}
  elif kind=='expressions':payload={'schema_version':1,'package_type':'expression_export','package_id':uid(),'data':{k:allrows(c,k) for k in ['categories','expressions','expression_occurrences']}}
  else:payload={'schema_version':1,'package_type':'full_export','package_id':uid(),'data':{k:allrows(c,k) for k in KINDS}}
 return download(payload,f'toefl_{kind}.json')
def download(o,name):return Response(json.dumps(o,ensure_ascii=False,indent=2),media_type='application/json',headers={'Content-Disposition':f'attachment; filename="{name}"'})
def validate_question(q,cats):
 task=q.get('task_type');
 if task not in TIMES or not isinstance(q.get('title'),str) or not q['title'].strip():fail('Invalid question task/title')
 if not isinstance(q.get('category_ids'),list) or not q.get('primary_category') in q['category_ids'] or any(x not in cats for x in q['category_ids']):fail('Unknown/missing question categories')
 if task=='email' and (not all(isinstance(q.get(x),str) and q[x] for x in ['scenario','recipient','subject']) or not isinstance(q.get('requirements'),list) or len(q['requirements'])!=3 or not all(isinstance(x,str) for x in q['requirements'])):fail('Email requires scenario, recipient, subject and 3 requirements')
 if task=='discussion' and (not isinstance(q.get('professor'),str) or not isinstance(q.get('students'),list) or len(q['students'])!=2 or not all(isinstance(x,dict) and isinstance(x.get('name'),str) and isinstance(x.get('response'),str) for x in q['students'])):fail('Discussion requires professor and two student responses')
 if task=='interview' and (not isinstance(q.get('scenario'),str) or not isinstance(q.get('questions'),list) or len(q['questions'])!=4 or not all(isinstance(x,dict) and isinstance(x.get('text'),str) and x.get('id')==f'Q{i+1}' and all(y in cats for y in x.get('category_ids',[])) for i,x in enumerate(q['questions']))):fail('Interview requires scenario and Q1–Q4')
 q['time_limit_seconds']=TIMES[task]
def prepare(c,p):
 if p.get('schema_version')!=1 or not isinstance(p.get('data'),dict):fail('Expected schema_version: 1 and data object')
 if not isinstance(p.get('package_id'),str) or not p['package_id']:fail('Missing package_id')
 if p.get('package_type')=='evaluation_result':
  errors=list(Draft202012Validator(json.loads((ROOT/'shared/evaluation.schema.json').read_text(encoding='utf-8'))).iter_errors(p))
  if errors:fail('Schema: '+errors[0].message)
 d=copy.deepcopy(p['data']); allowed=set(KINDS)
 if set(d)-allowed:fail('Unknown collection: '+str(set(d)-allowed))
 for k,rows in d.items():
  if not isinstance(rows,list):fail(k+' must be an array')
  seen=set()
  for o in rows:
   if not isinstance(o,dict) or not isinstance(o.get('id'),str) or not o['id'] or o['id'] in seen:fail('Missing or duplicate id in '+k)
   seen.add(o['id'])
 ids={k:{o['id'] for o in allrows(c,k)}|{o['id'] for o in d.get(k,[])} for k in KINDS}
 for o in d.get('categories',[]):
  if not isinstance(o.get('label'),str) or not isinstance(o.get('dimension'),str):fail('Invalid category')
 for o in d.get('questions',[]):validate_question(o,ids['categories'])
 for k,rows in d.items():
  for o in rows:
   for key,target in [('attempt_id','attempts'),('question_id','questions'),('expression_id','expressions')]:
    if key in o and o[key] not in ids[target]:fail(f'{k}: unknown {key} {o[key]}')
   for key in ['category_ids','applicable_category_ids','source_category_ids']:
    if key in o and (not isinstance(o[key],list) or any(x not in ids['categories'] for x in o[key])):fail(f'{k}: unknown {key}')
   if k in ['feedback','corrections','intention_analysis','revised_answers','reflections','transcripts'] and not o.get('attempt_id'):fail(k+' requires attempt_id')
   if k in ['model_answers','arguments'] and not o.get('question_id'):fail(k+' requires question_id')
   if k=='expressions' and not all(isinstance(o.get(x),str) and o[x].strip() for x in ['expression','meaning_ja']):fail('Expression requires expression and meaning_ja')
   if k=='expression_occurrences' and (not o.get('expression_id') or not o.get('attempt_id')):fail('Occurrence requires expression_id and attempt_id')
   if k in ['model_answers','revised_answers'] and not all(isinstance(o.get(x),str) for x in ['english','japanese']):fail(k+' requires english and japanese')
   if k=='attempts' and not isinstance(o.get('question_snapshot'),dict):fail('Attempt requires question_snapshot')
 result={'new':0,'same':0,'conflicts':[]};changes=[]
 for k,rows in d.items():
  for o in rows:
   old=get(c,k,o['id'])
   if old is None:result['new']+=1;changes.append((k,o))
   elif old==o:result['same']+=1
   else:result['conflicts'].append({'kind':k,'id':o['id']})
 return result,changes
@app.post('/api/import')
def import_package(p:dict,commit:bool=False):
 digest=hashlib.sha256(dump(p).encode()).hexdigest()
 with conn() as c:
  prev=c.execute('SELECT digest FROM imports WHERE id=?',(p.get('package_id'),)).fetchone()
  if prev:
   if prev[0]!=digest:fail('Package ID already used with different content',409)
   return {'new':0,'same':0,'conflicts':[],'already_imported':True}
  result,changes=prepare(c,p)
  if commit:
   if result['conflicts']:fail('Conflicts must be resolved by assigning new IDs or removing conflicting rows',409)
   backup('before_import')
   c.execute('BEGIN IMMEDIATE')
   result,changes=prepare(c,p)
   if result['conflicts']:fail('Data changed during import',409)
   for k,o in changes:put(c,k,o)
   c.execute('INSERT INTO imports VALUES(?,?,?)',(p['package_id'],digest,now()))
  return result
@app.get('/api/backup')
def backup_download():
 p=backup();return FileResponse(p,filename=p.name,media_type='application/octet-stream')
@app.get('/api/prompt')
def prompt():return {'text':(ROOT/'prompts/evaluation.md').read_text(encoding='utf-8')}
@app.post('/api/publish')
def publish(b:dict):
 selected=b.get('include',KINDS); selected=[k for k in KINDS if k in selected and k!='review_history'];selected=list(dict.fromkeys(['categories','questions']+selected))
 with conn() as c:
  d={k:allrows(c,k) for k in selected};
  if 'attempts' in d:d['attempts']=[a for a in d['attempts'] if a['status']=='submitted']
  # Keep source labels for study data even when full attempts are excluded.
  for k,rows in d.items():
   for o in rows:
    if o.get('attempt_id'):
     a=get(c,'attempts',o['attempt_id'])
     if a:
      o.setdefault('question_id',a['question_id']);o.setdefault('task_type',a['task_type']);o.setdefault('source_category_ids',a['question_snapshot']['category_ids'])
  payload={'schema_version':1,'generated_at':now(),'data':d}
 dest=SITE/'data';dest.mkdir(exist_ok=True);tmp=dest/'study_data.tmp';tmp.write_text(json.dumps(payload,ensure_ascii=False),encoding='utf-8');tmp.replace(dest/'study_data.json')
 return {'counts':{k:len(v) for k,v in d.items()},'path':'study_site/data/study_data.json'}
@app.get('/api/site.zip')
def sitezip():
 if not (SITE/'data/study_data.json').exists():fail('Generate site first')
 buf=io.BytesIO()
 with zipfile.ZipFile(buf,'w',zipfile.ZIP_DEFLATED) as z:
  for p in SITE.rglob('*'):
   if p.is_file() and p.suffix in ['.html','.js','.css','.json','.txt']:z.write(p,p.relative_to(SITE))
 return Response(buf.getvalue(),media_type='application/zip',headers={'Content-Disposition':'attachment; filename="toefl_study_site.zip"'})
app.mount('/study',StaticFiles(directory=SITE,html=True),name='study')
if __name__=='__main__':
 import uvicorn;uvicorn.run(app,host='127.0.0.1',port=8000)
