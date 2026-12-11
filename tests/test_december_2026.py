"""Regression checks for recovered New Recruit JSON. Run with python tests/test_december_2026.py."""
import csv
import json
import unittest
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]


def nodes(value):
    if isinstance(value, list):
        for child in value:
            yield from nodes(child)
    if isinstance(value, dict):
        yield value
        for child in value.values():
            yield from nodes(child)


def catalogue(stem):
    return json.loads((ROOT / (stem + '.json')).read_text(encoding='utf8'))['catalogue']


def unit(stem, name):
    return next(x for x in catalogue(stem)['sharedSelectionEntries'] if x['name'] == name)


def profile(entry, name):
    return next(p for p in nodes(entry) if p.get('name') == name and 'characteristics' in p)


class DecemberUpdate(unittest.TestCase):
    def test_support(self):
        for stem, name in [('Genestealer Cults', 'Benefictus'), ('Imperium - Space Marines', 'Judiciar')]:
            entry = unit(stem, name)
            self.assertEqual([a['name'] for a in entry['associations']], ['Supporting'])
            self.assertIn('Support', [x['name'] for x in entry['categoryLinks']])
            self.assertNotIn('Leader', [x['name'] for x in entry['infoLinks']])

    def test_attachments(self):
        for stem, name, host in [('Orks', 'Big Mek', 'Lootas'), ('Orks', 'Painboy', 'Burna Boyz'),
                                 ('Imperium - Space Marines', 'Apothecary', 'Company Heroes')]:
            target = next(x['id'] for x in catalogue(stem)['categoryEntries'] if x['name'] == host)
            self.assertIn(target, [x.get('childId') for x in nodes(unit(stem, name)['associations'])])

    def test_dispositions(self):
        with (ROOT / 'tests/fixtures/mfm-1.7-dispositions.csv').open(encoding='utf8') as f:
            rows = list(csv.DictReader(f))
        self.assertEqual(len(rows), 217)
        lookup = {}
        for stem in {row['catalogue'] for row in rows}:
            for node in nodes(catalogue(stem)):
                for cost in node.get('costs', []):
                    if cost['name'] == 'Detachment Points' and cost['value']:
                        lookup[stem, node['name']] = cost['value'], node['categoryLinks']
        dispositions = {'Reconnaissance','Take and Hold','Purge the Foe','Priority Assets','Disruption'}
        for row in rows:
            key = row['catalogue'], row['detachment']
            with self.subTest(detachment=key):
                points, links = lookup[key]
                tags = {link['name'] for link in links}
                self.assertEqual(points, int(row['dp']))
                self.assertEqual(tags & dispositions, set(row['dispositions'].split('|')))
                self.assertEqual('3DP Detachment' in tags, points == 3)

    def test_commander(self):
        p = profile(unit('Necrons','Nekrosor Ammentar'), 'Strategic Commander')
        self.assertTrue(p['hidden'])
        active = {t['childId'] for t in nodes(p) if 'childId' in t}
        self.assertEqual({x['name'] for x in nodes(catalogue('Necrons')) if x.get('id') in active},
                         {'Annihilation Legion','Cursed Legion'})
        eldrad = unit('Aeldari - Aeldari Library','Eldrad Ulthran')
        self.assertFalse(profile(eldrad, 'Strategic Commander')['hidden'])
        self.assertIn('core stratagem',profile(eldrad, 'Tactical Leader')['characteristics'][0]['$text'])

    def test_unit_specific_profiles(self):
        stem = 'Imperium - Space Marines'
        def keywords(name):
            ref = next(t['targetId'] for t in nodes(unit(stem,name)) if t.get('name')=='Twin bolt rifle')
            entry = next(t for t in catalogue(stem)['sharedSelectionEntries'] if t['id']==ref)
            return profile(entry,'Twin bolt rifle')['characteristics'][-1]['$text']
        self.assertIn('Assault',keywords('Chaplain on Bike'))
        self.assertNotIn('Assault',keywords('Outrider Squad'))
        x = unit('Aeldari - Aeldari Library','Wraithknight with Ghostglaive')
        self.assertEqual(profile(x,'Titanic Ghostglaive')['characteristics'][1]['$text'],'8')
        self.assertNotIn('Titanic Ghostglaive - Sweep',str(x))

    def test_carnifex_upgrade(self):
        link = next(x for x in unit('Tyranids','Carnifexes')['entryLinks'] if x['name']=='Enhanced Senses (Upgrade)')
        upgrade = unit('Library - Tyranids',link['name'])
        self.assertEqual(link['targetId'],upgrade['id'])
        self.assertEqual(next(x['value'] for x in upgrade['costs'] if x['name']=='pts'),10)


if __name__ == '__main__':
    unittest.main()
