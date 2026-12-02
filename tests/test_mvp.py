import json,unittest
from pathlib import Path
from rdflib import Graph,RDF,RDFS,OWL,Namespace,URIRef
ROOT=Path(__file__).resolve().parents[1];D=ROOT/'explorer/data';M=Namespace('https://w3id.org/mommis/mvp/')
class MVPTests(unittest.TestCase):
 def test_scope_and_provenance(self):
  d=json.loads((D/'mvp.json').read_text());self.assertEqual(len(d['records']),18);self.assertEqual(len(d['entities']),23)
  ids={n['id'] for n in d['entities']};src={s['id'] for s in d['sources']}
  for r in d['records']:
   self.assertIn(r['subject'],ids);self.assertIn(r['target'],ids);self.assertIn(r['sourceId'],src)
   for k in ['comparator','model','exposure','reviewStatus','origin','limitation']:self.assertTrue(r[k])
  self.assertEqual(len({r['sourceId'] for r in d['records']}),16)
  self.assertEqual([r['id'] for r in d['records'] if '3fl' in r['glycanIds']],['C5653'])
 def test_queries_and_reification(self):
  g=Graph().parse(D/'mvp.ttl');self.assertEqual(len(list(g.subjects(RDF.type,M.EvidenceAssertion))),18)
  self.assertFalse(list(g.triples((None,M.reportsEndpoint,None))))
  expected=[2,14,19,6]
  for path,count in zip(sorted((ROOT/'queries').glob('*.rq')),expected):self.assertEqual(len(list(g.query(path.read_text()))),count,path.name)
 def test_clinical_evidence_corrections_survive_exports(self):
  records={r['id']:r for r in json.loads((D/'mvp.json').read_text())['records']}
  graph=Graph().parse(D/'mvp.ttl')
  saved=json.loads((D/'query-results.json').read_text())
  q2=next(q for q in saved if q['id']=='02-host-evidence')
  saved_rows={row[0].split('/')[-1]:dict(zip(q2['columns'],row)) for row in q2['rows']}
  for key in ('system','endpointType','statement'):
   for record_id in ('C5109','CL001'):
    self.assertEqual(str(graph.value(M[record_id],M[key])),records[record_id][key])
    self.assertEqual(saved_rows[record_id][key],records[record_id][key])
  self.assertEqual(saved_rows['C5109']['system'],'Mouse')
  self.assertEqual(saved_rows['C5109']['endpointType'],'Immune biomarker')
  self.assertEqual(graph.value(M.C5109,M.source),URIRef('https://doi.org/10.1016/j.jff.2020.103993'))
  q3=next(q for q in saved if q['id']=='03-evidence-provenance')
  provenance=dict(zip(q3['columns'],next(row for row in q3['rows'] if row[0].endswith('/C5109'))))
  self.assertEqual(provenance['source'],'https://doi.org/10.1016/j.jff.2020.103993')
  self.assertIn('Rousseaux',provenance['originalDocument'])
  self.assertEqual(provenance['originalExtraction'],records['C5109']['originURL'])
  infant_query=q2['query'].replace(' FILTER (?stage',' FILTER (?system = "Human infant")\n FILTER (?stage')
  infant_ids={str(row[0]).split('/')[-1] for row in graph.query(infant_query)}
  self.assertIn('CL001',infant_ids);self.assertNotIn('C5109',infant_ids)
  sentence=saved_rows['CL001']['statement']
  self.assertIn('daily weight gain',sentence)
  self.assertIn('no significant between-group difference',sentence)
  self.assertIn('did not establish allergy resolution',sentence)
 def test_owl_isomorphic_and_scope(self):
  from rdflib.compare import isomorphic
  g=Graph().parse(ROOT/'ontology/mommis-aligned.owl');t=Graph().parse(ROOT/'ontology/mommis-aligned.ttl');self.assertTrue(isomorphic(g,t))
  self.assertEqual(len([c for c in g.subjects(RDF.type,OWL.Class) if str(c).startswith('http://purl.obolibrary.org/obo/mommis#')]),18)
  self.assertFalse(list(g.triples((URIRef('http://purl.obolibrary.org/obo/mommis#BioactivePeptide'),None,None))))
  self.assertTrue(list(g.triples((URIRef('http://purl.obolibrary.org/obo/mommis#PrebioticDisposition'),None,None))))
if __name__=='__main__':unittest.main()
