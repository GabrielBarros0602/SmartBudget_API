"""How many passwords are hashed at the same time."""

import time
from concurrent.futures import ThreadPoolExecutor
from datetime import UTC, datetime
from threading import Lock

from fastapi.testclient import TestClient

from app.api.dependencies import get_auth_service
from app.main import create_app
from app.models import User
from app.services.auth import AuthService


class SlowAuth(AuthService):
    """Counts the calls that overlap, in place of hashing."""

    def __init__(self) -> None:
        self.running = self.most = 0
        self._lock = Lock()

    def _work(self) -> None:
        with self._lock:
            self.running += 1
            self.most = max(self.most, self.running)
        time.sleep(0.05)
        with self._lock:
            self.running -= 1

    def register(self, email: str, password: str) -> User:
        self._work()
        return User(id=1, email=email, created_at=datetime.now(UTC))

    def login(self, email: str, password: str) -> str:
        self._work()
        return "token"


def test_registrations_and_logins_together_hash_four_passwords_at_a_time() -> None:
    auth, app = SlowAuth(), create_app()
    app.dependency_overrides[get_auth_service] = lambda: auth
    body = {"email": "ana@example.com", "password": "correct horse battery"}

    # The context keeps one event loop for every request, as a server does.
    with TestClient(app) as client, ThreadPoolExecutor(16) as pool:

        def post(endpoint: str) -> int:
            return client.post(f"/api/v1/auth/{endpoint}", json=body).status_code

        answers = list(pool.map(post, ["register", "login"] * 8))

    assert answers == [201, 200] * 8
    assert auth.most == 4
