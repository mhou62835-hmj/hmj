from pathlib import Path
import sys
import unittest
from fastapi.testclient import TestClient
sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from backend.main import app

class ApiTests(unittest.TestCase):
    def setUp(self):
        self.client = TestClient(app)
    def test_catalog_has_topics(self):
        response = self.client.get('/api/catalog')
        self.assertEqual(response.status_code, 200)
        self.assertGreater(len(response.json()['topics']), 0)
    def test_answer_is_checked_server_side(self):
        response = self.client.post('/api/attempts', json={'question_id':'q-count-01','chosen_index':1})
        self.assertEqual(response.status_code, 200)
        self.assertTrue(response.json()['correct'])
    def test_chat_fallback(self):
        response = self.client.post('/api/chat', json={'message':'怎么做？'})
        self.assertEqual(response.status_code, 200)
        self.assertIn('本地演示', response.json()['reply'])

if __name__ == '__main__':
    unittest.main()
