import unittest
from datetime import datetime
import pandas as pd
from operations import simulate_berths
from insights import yard_scenario
from fixed import join_calls
from model import clean, fit_evaluate

class CoreTests(unittest.TestCase):
    def test_queue(self):
        calls=[dict(name='A',arrival=datetime(2026,1,1,8),duration=24),dict(name='B',arrival=datetime(2026,1,1,9),duration=18),dict(name='C',arrival=datetime(2026,1,1,12),duration=30)]
        result=simulate_berths(calls,2)
        self.assertEqual(list(result['Attente simulée (h)']),[0,0,15])
    def test_yard(self):
        self.assertEqual(yard_scenario(600,1000,200,100),(700,70))
        with self.assertRaises(ValueError):yard_scenario(100,1000,0,200)
        with self.assertRaises(ValueError):yard_scenario(100,0,0,0)
        with self.assertRaises(ValueError):yard_scenario(float('nan'),1000,0,0)
    def test_join_duplicates(self):
        with self.assertRaises(pd.errors.MergeError):
            join_calls(pd.DataFrame({'Escale':['A','A']}),pd.DataFrame({'Escale':['A']}))
    def test_real_pipeline(self):
        ops=clean(pd.read_excel('data/escales.xlsx',sheet_name='dataProdCall'))
        fb=pd.read_csv('data/fixed_berthing_clean.csv')
        model,m,audit,valid=fit_evaluate(join_calls(ops,fb))
        self.assertEqual(len(valid),860)
        self.assertEqual(m['train']+m['test'],860)
        self.assertEqual(m['selection_train']+m['validation'],m['train'])
        self.assertLess(m['validation_start'],m['start'])
        self.assertTrue((audit['Mois'].astype(str)>=m['start']).all())
        self.assertTrue(m['comparison']['MAE (h)'].ge(0).all())
        print('\nSelection:\n',m['comparison'].to_string(index=False))
        print('Final test:',{k:v for k,v in m.items() if k!='comparison'})
if __name__=='__main__':unittest.main()
