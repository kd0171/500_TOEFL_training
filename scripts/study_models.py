"""Compile separately authored study-only discussion/interview examples.

Source is kept separate from exam seed: never creates an exam question or
personal model_answer record. Each answer has a compact and an expanded version.
"""
from pathlib import Path


def load_discussion(root):
    examples = []
    for line in (root/'shared/discussion_models.txt').read_text(encoding='utf-8').splitlines():
        if not line.strip() or line.startswith('#'):
            continue
        fields = line.split('|')
        if line.startswith('@'):
            topic, function, arguments, title = fields
            topic = topic[1:]
            ex = dict(id='study.discussion.'+topic, task_type='discussion', title=title,
                      topic_id='topic.'+topic, function_id='discussion.'+function,
                      argument_ids=['argument.'+a for a in arguments.split(',')], students=[], parts={})
            examples.append(ex)
        elif fields[0] == 'P':
            _, en, ja = fields
            ex['professor'] = dict(en=en, ja=ja)
        elif fields[0] in ('A','B'):
            _, name, en, ja = fields
            ex['students'].append(dict(name=name,en=en,ja=ja))
        elif fields[0] == 'K':
            _, phrase, meaning = fields
            ex['key_expression'] = dict(expression=phrase, meaning_ja=meaning)
        else:
            role,en,ja=fields
            assert role in ('1','2','3','+') and role not in ex['parts']
            roles={'1':'立場・論点提示','2':'理由・具体例','+':'追加論拠・留保・具体化','3':'結論'}
            ex['parts'][role]=dict(role=roles[role],en=en,ja=ja)
    for ex in examples:
        parts=ex.pop('parts'); assert len(ex['students'])==2 and set(parts)=={'1','2','3','+'}
        ex['answer_levels']=[]
        for band,seq in [('5.0','123'),('6.0','12+3')]:
            selected=[parts[k] for k in seq]
            en='\n\n'.join(p['en'] for p in selected)
            ja='\n\n'.join(p['ja'] for p in selected)
            ex['answer_levels'].append(dict(target_band=band,english=en,japanese=ja,parts=selected,word_count=len(en.split()),note_ja='立場を明示し、学生の意見に触れながら理由と具体例を展開する。' if band=='5.0' else '基本の論証に、追加の理由・条件・反論への応答を加えて、立場をより十分に展開する。'))
        base, high=ex['answer_levels']
        assert 120<=base['word_count']<=150 and 150<=high['word_count']<=190,(ex['id'],base['word_count'],high['word_count'])
        assert ex['key_expression']['expression'].lower() in high['english'].lower(),ex['id']
    return examples


def load_interview(root):
    examples=[]
    for line in (root/'shared/interview_models.txt').read_text(encoding='utf-8').splitlines():
        if not line.strip() or line.startswith('#'):
            continue
        fields=line.split('|')
        if line.startswith('@'):
            topic,title,en,ja=fields; topic=topic[1:]
            ex=dict(id='study.interview.'+topic,task_type='interview',title=title,topic_id='topic.'+topic,scenario_en=en,scenario_ja=ja,questions=[])
            examples.append(ex)
        elif fields[0]=='Q':
            _,function,en,ja=fields
            q=dict(id='Q'+str(len(ex['questions'])+1),function_id='interview.'+function,question_en=en,question_ja=ja)
            ex['questions'].append(q)
        elif fields[0] in ('B','+'):
            role,en,ja=fields
            q['base' if role=='B' else 'extra']=dict(en=en,ja=ja)
        elif fields[0]=='K':
            _,phrase,meaning=fields
            q['key_expression']=dict(expression=phrase,meaning_ja=meaning)
        else:
            raise ValueError(line)
    for ex in examples:
        assert len(ex['questions'])==4,ex['id']
        for q in ex['questions']:
            b=q.pop('base'); add=q.pop('extra')
            q['answer_levels']=[]
            for band,parts in [('5.0',[b]),('6.0',[b,add])]:
                en=' '.join(p['en'] for p in parts); ja=''.join(p['ja'] for p in parts)
                q['answer_levels'].append(dict(target_band=band,english=en,japanese=ja,word_count=len(en.split()),note_ja='質問に直接答え、理由や経験で具体化する。' if band=='5.0' else '基本回答に補足・条件・具体例・教訓などを加え、自然に展開する。',extension_en=add['en'] if band=='6.0' else None,extension_ja=add['ja'] if band=='6.0' else None))
            base,high=q['answer_levels']
            assert 60<=base['word_count']<=85 and 80<=high['word_count']<=100,(ex['id'],q['id'],base['word_count'],high['word_count'])
            assert q['key_expression']['expression'].lower() in high['english'].lower(),(ex['id'],q['id'])
    return examples


def attach_study_examples(root, modules):
    by_id={m['id']:m for m in modules}
    discussions=load_discussion(root); interviews=load_interview(root)
    assert len(discussions)==len(interviews)==16
    for ex in interviews:
        for q in ex['questions']:
            q['function_label']=by_id[q['function_id']]['title']
    def attach(mid,ex):
        assert mid in by_id,mid
        by_id[mid].setdefault('study_examples',[]).append(ex)
    for ex in discussions:
        for mid in [ex['topic_id'],ex['function_id'],*ex['argument_ids']]:
            attach(mid,ex)
    for ex in interviews:
        attach(ex['topic_id'],ex)
    # One representative focused answer per interview function, without duplicating
    # all four questions. Full sets live in their topic modules.
    candidates={}
    for ex in interviews:
        for q in ex['questions']:
            candidates.setdefault(q['function_id'],[]).append((ex,q))
    def excerpt(ex,q):
        return {**ex,'questions':[q],'focused':True}
    for mid, choices in candidates.items():
        ex,q=choices[0]
        attach(mid,excerpt(ex,q))
    # Representative examples for the two task basics modules.
    for ex in [discussions[0], discussions[3]]:
        attach('core.discussion',ex)
    for ex in [interviews[0],interviews[7]]:
        attach('core.interview',ex)
    # For argument modules, attach a genuinely related spoken question.
    spoken_args={
        'efficiency':('work',4),'fairness':('ethics',3),'access':('health',4),
        'freedom':('health',2),'welfare':('society',3),'sustainability':('environment',3),
        'innovation':('technology',4),'risk':('ethics',4),'feasibility':('housing',4),
        'incentives':('society',4),'long_term':('development',4),'unintended':('media',4)}
    by_topic={ex['topic_id'].split('.')[-1]:ex for ex in interviews}
    for arg,(topic,idx) in spoken_args.items():
        ex=by_topic[topic]; attach('argument.'+arg,excerpt(ex,ex['questions'][idx-1]))
    assert all(m.get('study_examples') for m in modules if m['dimension'] in ('topic','discussion_function','interview_function','argument') or m['id'] in ('core.discussion','core.interview'))
    assert {e['topic_id'] for e in discussions}=={e['topic_id'] for e in interviews}=={m['id'] for m in modules if m['dimension']=='topic'}
    print(len(discussions),'discussion examples;',len(interviews),'interview sets;',sum(len(e['questions']) for e in interviews),'interview questions')
