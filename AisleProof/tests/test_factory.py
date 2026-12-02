import io
import json
import os
from pathlib import Path
import tempfile
import unittest
from unittest.mock import patch
from PIL import Image
from aisleproof.layout import answer, question
from aisleproof.render import render
from aisleproof.verify import inspect,decode
from aisleproof.dataset import build,audit,load_json,save_json
from aisleproof.score import baselines,score
from aisleproof.providers import packet,get_answer,run_provider,read_predictions

class FloorPlans(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory()
        self.root=Path(self.tmp.name)
    def tearDown(self):
        self.tmp.cleanup()
    def check_case(self,board,family,mode,dock,expected):
        path=self.root/'plan.png'
        render(board).save(path)
        self.assertEqual(answer(board,family,mode,dock),expected)
        self.assertEqual(inspect(path,question(family,mode,dock))[0],expected)
    def test_one_narrow_passage(self):
        board=('S~A','###','B..')
        self.check_case(board,'reachability','foot','A','YES')
        self.check_case(board,'reachability','cart','A','NO')
    def test_count_steps_and_pass_through_dock(self):
        self.check_case(('SAB','###','...'),'distance','cart','B','2')
    def test_diagonal_touch_is_disconnected(self):
        self.check_case(('S##','#A#','##B'),'coverage','foot','A','0')
    def test_nearest_tie(self):
        self.check_case(('ASB','###','...'),'nearest','foot','A','TIE')
    def test_unreachable_and_one_reachable(self):
        board=('SA#','###','#B#')
        self.check_case(board,'distance','cart','B','X')
        self.check_case(board,'nearest','cart','A','A')
        self.check_case(board,'coverage','foot','A','1')
        self.check_case(('S##','###','AB.'),'nearest','cart','A','NONE')
    def test_invalid_swatch(self):
        p=self.root/'bad.png';im=render(('S.A','...','B..'));im.putpixel((16,16),(1,2,3));im.save(p)
        with self.assertRaises(ValueError): decode(p)
    def test_missing_marker(self):
        p=self.root/'bad.png';render(('S.A','...','...')).save(p)
        with self.assertRaises(ValueError): decode(p)
    def test_replay_and_distinct_seeds(self):
        a,b,c=(self.root/k for k in 'abc')
        self.assertEqual(build(a,875,4),build(b,875,4));build(c,876,4)
        for path in a.rglob('*'):
            if path.is_file(): self.assertEqual(path.read_bytes(),(b/path.relative_to(a)).read_bytes())
        self.assertNotEqual(load_json(a/'key.json')[0]['sha256'],load_json(c/'key.json')[0]['sha256'])
    def test_audit_rejects_tampered_reference_and_incomplete_group(self):
        p=self.root/'data';build(p,22,1);k=load_json(p/'key.json');k[0]['answer']='invalid';save_json(p/'key.json',k)
        with self.assertRaises(ValueError): audit(p)
        save_json(p/'key.json',k[1:])
        with self.assertRaises(ValueError): audit(p)
    def test_no_overwrite(self):
        with self.assertRaises(ValueError):build(self.root,55,1)
    def test_no_oracle_fields_in_model_input(self):
        p=self.root/'data';build(p,95,4)
        for row in load_json(p/'tasks.json'): self.assertEqual(set(row),{'question','rules','image','id'})
    def test_shortcut_cannot_pass_matched_triplets(self):
        p=self.root/'data';build(p,124,8);k=load_json(p/'key.json')
        for pred in baselines(p).values(): self.assertEqual(score(k,pred)['all_three_correct'],{'correct':0,'total':8})
    def test_scoring_and_missing(self):
        p=self.root/'data';build(p,7,1);k=load_json(p/'key.json')
        pred=[{'id':row['id'],'answer':'  '+row['answer'].lower()+'  '} for row in k]
        self.assertEqual(score(k,pred)['all_three_correct']['correct'],1)
        self.assertEqual(score(k,pred[1:])['overall'],{'total':3,'correct':2})
        pred[0]['answer']='perhaps '+k[0]['answer']
        self.assertEqual(score(k,pred)['overall']['correct'],2)
        for bad in [[pred[0],pred[0]],[{'id':'unknown','answer':'A'}]]:
            with self.assertRaises(ValueError):score(k,bad)
    def test_api_payload_and_response(self):
        for provider,key,raw in [('openai','OPENAI_API_KEY',{'choices':[{'message':{'content':'YES'}}],'model':'reported'}),
                                 ('gemini','GEMINI_API_KEY',{'candidates':[{'content':{'parts':[{'text':'YES'}]}}],'modelVersion':'reported'})]:
            with patch.dict(os.environ,{key:'dummy'}):
                url,headers,body=packet(provider,'test',b'image','visible question')
                self.assertIn('visible question',json.dumps(body));self.assertNotIn('dummy',url+json.dumps(body))
                with patch('urllib.request.urlopen',return_value=io.BytesIO(json.dumps(raw).encode())):
                    self.assertEqual(get_answer(provider,'test',b'image','visible question'),('YES','reported'))
    def test_provider_limit_and_resume(self):
        p=self.root/'data';build(p,81,1);out=self.root/'pred.jsonl'
        with patch('aisleproof.providers.get_answer',return_value=('YES','frozen-id')) as call:
            run_provider(p,out,'openai','my-model',1);run_provider(p,out,'openai','my-model',1)
            self.assertEqual(call.call_count,2);self.assertEqual(len({r['id'] for r in read_predictions(out)}),2)
            with self.assertRaises(ValueError):run_provider(p,out,'gemini','other-model',1)

if __name__=='__main__':unittest.main()
