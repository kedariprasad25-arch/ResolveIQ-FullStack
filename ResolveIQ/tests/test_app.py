import tempfile, unittest
from pathlib import Path
import app
class HelpdeskTests(unittest.TestCase):
    def setUp(self):
        self.tmp=tempfile.TemporaryDirectory(); self.old=app.DB; app.DB=Path(self.tmp.name)/'test.db'; app.init()
    def tearDown(self):
        app.DB=self.old; self.tmp.cleanup()
    def test_seed_idempotent(self):
        app.init(); self.assertEqual(len(app.all_tickets()),8)
    def test_create_classifies_and_persists(self):
        t=app.create({'title':'VPN problem','requester':'Dev','priority':'High'}); self.assertEqual(t['category'],'Network'); self.assertEqual(t['status'],'Open'); self.assertEqual(len(app.all_tickets()),9)
    def test_resolve_and_reopen(self):
        t=app.create({'title':'Printer','requester':'Dev'}); t=app.update(t['id'],{'status':'Resolved'}); self.assertIsNotNone(t['resolved_at']); t=app.update(t['id'],{'status':'Open'}); self.assertIsNone(t['resolved_at'])
    def test_invalid_input(self):
        with self.assertRaises(ValueError): app.create({'title':'','requester':'Dev'})
    def test_metrics(self):
        s=app.stats(app.all_tickets()); self.assertEqual(s['total'],8); self.assertEqual(s['resolved'],3); self.assertEqual(s['active'],5); self.assertEqual(s['breached'],2)
if __name__=='__main__': unittest.main()
