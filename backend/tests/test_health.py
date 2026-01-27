"""
Health check tests for Docker services.

Usage:
    pip install -r requirements.txt
    python -m pytest tests/test_health.py -v
"""

import subprocess
import time
import os

import redis
import pytest


def is_docker_running():
    """Check if Docker containers are running."""
    result = subprocess.run(
        ["docker", "compose", "ps", "-q"],
        capture_output=True,
        text=True,
        cwd=os.path.dirname(os.path.dirname(os.path.abspath(__file__))),
    )
    return bool(result.stdout.strip())


def start_docker_services():
    """Start Docker services if not running."""
    backend_dir = os.path.dirname(os.path.dirname(os.path.abspath(__file__)))
    print("\nStarting Docker services...")
    subprocess.run(
        ["docker", "compose", "up", "-d"],
        cwd=backend_dir,
        check=True,
    )
    # Wait for services to be healthy
    print("Waiting for services to be healthy...")
    time.sleep(30)


@pytest.fixture(scope="session", autouse=True)
def ensure_docker_running():
    """Ensure Docker services are running before tests."""
    if not is_docker_running():
        start_docker_services()
    yield


class TestServiceHealth:
    """Test that all Docker services are healthy."""

    def test_redis_health(self):
        """Test Redis is responding to ping."""
        client = redis.Redis(host="localhost", port=6379, decode_responses=True)
        response = client.ping()
        assert response is True, "Redis should respond with PONG"
        client.close()

    def test_redis_read_write(self):
        """Test Redis can store and retrieve data."""
        client = redis.Redis(host="localhost", port=6379, decode_responses=True)

        # Write
        client.set("test_key", "test_value")

        # Read
        value = client.get("test_key")
        assert value == "test_value", "Redis should store and retrieve values"

        # Cleanup
        client.delete("test_key")
        client.close()

    def test_redpanda_health(self):
        """Test Redpanda cluster is healthy."""
        result = subprocess.run(
            ["docker", "exec", "context-engine-redpanda", "rpk", "cluster", "health"],
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0, f"rpk cluster health failed: {result.stderr}"
        assert "Healthy" in result.stdout, "Redpanda cluster should be healthy"

    def test_redpanda_can_list_topics(self):
        """Test Redpanda can list topics."""
        result = subprocess.run(
            ["docker", "exec", "context-engine-redpanda", "rpk", "topic", "list"],
            capture_output=True,
            text=True,
        )
        assert result.returncode == 0, f"rpk topic list failed: {result.stderr}"


if __name__ == "__main__":
    pytest.main([__file__, "-v"])
