import os
import tempfile
import unittest
from pathlib import Path
from unittest.mock import patch
import sys
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
import server

class OrbitPulseTests(unittest.TestCase):
    def setUp(self):
        self.folder = tempfile.TemporaryDirectory()
        self.original = server.DB_PATH
        server.DB_PATH = Path(self.folder.name)/'test.sqlite3'
        server.setup()

    def tearDown(self):
        server.DB_PATH = self.original
        self.folder.cleanup()

    def test_seeds_and_preferences(self):
        data = server.state()
        self.assertEqual(len(data['sites']), 12)
        self.assertEqual(data['preferences']['interval'], 300)
        self.assertEqual(data['checks'], [])

    def test_no_samples_yet(self):
        self.assertTrue(all(s['uptime'] is None for s in server.state()['sites']))
        self.assertIsNone(server.p95([]))
        self.assertEqual(server.p95([100,200,300,400]),400)

    def test_record_analytics_and_incident(self):
        now = int(server.time.time())
        with server.conn() as db:
            db.execute('INSERT INTO checks(site_id,checked_at,http_code,latency_ms,healthy) VALUES(?,?,?,?,?)',(1,now-20,500,100,0))
            db.execute('INSERT INTO checks(site_id,checked_at,http_code,latency_ms,healthy) VALUES(?,?,?,?,?)',(1,now,200,250,1))
        s = next(x for x in server.state()['sites'] if x['id']==1)
        self.assertEqual(s['uptime'],50.0)
        self.assertEqual(s['avg_ms'],250)
        self.assertEqual(len(server.state()['incidents']),1)

    def test_blocks_private_urls(self):
        for url in ['file:///etc/passwd','http://localhost/','http://127.0.0.1/']:
            with self.assertRaises(ValueError):server.public_url(url)

if __name__ == '__main__':unittest.main()