import unittest
from src.api.routes import app

class APITestCase(unittest.TestCase):
    def setUp(self):
        self.app = app.test_client()
        self.app.testing = True

    def test_upload_photo(self):
        response = self.app.post('/api/upload_photo', data={
            'photo': (open('tests/test_image.jpg', 'rb'), 'test_image.jpg')
        })
        self.assertEqual(response.status_code, 200)
        self.assertIn('photo_url', response.json)

    def test_get_kyc_record(self):
        response = self.app.get('/api/kyc_record/1')
        self.assertEqual(response.status_code, 200)
        self.assertIn('name', response.json)

    def test_invalid_route(self):
        response = self.app.get('/api/invalid_route')
        self.assertEqual(response.status_code, 404)

if __name__ == '__main__':
    unittest.main()