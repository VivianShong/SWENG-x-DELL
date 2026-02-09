import redis
import unittest
import os
import time

class TestDB(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        # Connect to Redis server
        host = os.getenv("REDIS_HOST", "localhost")
        password = os.getenv("REDIS_PASSWORD")
        cls.redis_server = redis.Redis(host=host, password=password, port="6379", decode_responses=True)
        for attempt in range(1, 6):
                try:
                    if cls.redis_server.ping():
                        return  # Success!
                except Exception as e:
                    print(f"Could not connect to Redis for reason {e} - Attempt {attempt}/5")
                    time.sleep(1)
        raise RuntimeError("Could not connect to Redis server!")

    def test_db_insertion_and_fetch(self):
        # Insert item and check present
        self.redis_server.hset("test", mapping={"foo": "bar"})
        self.assertEqual(self.redis_server.hget("test", "foo"), "bar")

    def test_db_delete(self):
        # Insert item and check present
        self.redis_server.hset("test", mapping={"foo": "bar"})
        self.assertEqual(self.redis_server.hget("test", "foo"), "bar")
        # Delete item and check absent
        self.redis_server.hdel("test", "foo")
        self.assertEqual(self.redis_server.hget("test", "foo"), None)

if __name__ == '__main__':
    unittest.main()