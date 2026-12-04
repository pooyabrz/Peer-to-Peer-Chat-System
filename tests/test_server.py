import unittest
import socket
import json

# Import from server
import sys
import os
sys.path.insert(0, os.path.join(os.path.dirname(__file__), '..', 'server'))

from app import app, validate_username, validate_ip, validate_port

class TestServer(unittest.TestCase):
    def test_validate_username(self):
        self.assertTrue(validate_username("user1"))
        self.assertFalse(validate_username("user 1"))
        self.assertFalse(validate_username(""))

    def test_validate_ip(self):
        self.assertTrue(validate_ip("192.168.1.1"))
        self.assertFalse(validate_ip("256.1.1.1"))

    def test_validate_port(self):
        self.assertTrue(validate_port("8080"))
        self.assertFalse(validate_port("70000"))
        self.assertFalse(validate_port("abc"))

    def test_health_endpoint(self):
        with app.test_client() as client:
            response = client.get('/health')
            self.assertEqual(response.status_code, 200)

    def test_register_and_unregister(self):
        with app.test_client() as client:
            response = client.post('/register', json={
                'username': 'foundation_test',
                'ip': '127.0.0.1',
                'port': 6000,
            })
            self.assertIn(response.status_code, (201, 409))
            response = client.post('/unregister', json={
                'username': 'foundation_test',
            })
            self.assertEqual(response.status_code, 200)

if __name__ == '__main__':
    unittest.main()