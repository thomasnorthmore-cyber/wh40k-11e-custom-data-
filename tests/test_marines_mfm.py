import unittest
from test_december_2026 import ROOT, catalogue


class Marines(unittest.TestCase):
    def test_mfm_space_marines(self):
        c = catalogue('Imperium - Space Marines')
        groups = {g['name']: g for g in c['sharedSelectionEntryGroups']}
        detachments = {d['name']: d for d in groups['Detachment']['selectionEntries']}
        enhancements = {g['name']: g for g in groups['Enhancements']['selectionEntryGroups']}
        categories = {k['id']: k for k in c['categoryEntries']}
        rows = (ROOT / 'tests/fixtures/mfm-1.7-marines.psv').read_text().splitlines()
        self.assertEqual(len(rows), 22)
        for row in rows:
            name, dp, tags, unique, *options = row.split('|')
            with self.subTest(name=name):
                entry = detachments[name]
                costs = {a['name']: a['value'] for a in entry['costs']}
                self.assertEqual(costs['Detachment Points'], int(dp))
                links = {a['name']: a['targetId'] for a in entry['categoryLinks']}
                self.assertTrue(set(tags.split(',')) <= links.keys())
                if unique:
                    category = categories[links['Unique: ' + unique]]
                    self.assertEqual(category['name'], 'Unique: ' + unique)
                    self.assertEqual(category['constraints'][0]['value'], 1)
                group = enhancements.get(name + ' Enhancements', {})
                items = group.get('selectionEntries', []) + entry.get('selectionEntries', [])
                prices = [(a['name'], p['value']) for a in items if not a.get('hidden')
                          for p in a['costs'] if p['name'] == 'pts']
                expected = [(n, int(v)) for n, v in (o.rsplit(' ', 1) for o in options)]
                self.assertCountEqual(prices, expected)
