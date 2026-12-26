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
    """Counts the calls that overlap, in place of hashing.

    One made with a token starts when its user is read, which is when a real one
    takes a database connection. Waiting for a turn to hash with one in hand
    could leave none for the requests that are hashing.
    """

    def __init__(self) -> None:
        self.running = self.most = 0
        self._lock = Lock()

    def _start(self) -> None:
        with self._lock:
            self.running += 1
            self.most = max(self.most, self.running)

    def _finish(self) -> None:
        time.sleep(0.05)
        with self._lock:
            self.running -= 1

    def register(self, email: str, password: str) -> User:
        self._start()
        self._finish()
        return User(id=1, email=email, created_at=datetime.now(UTC))

    def login(self, email: str, password: str) -> str:
        self._start()
        self._finish()
        return "token"

    def user_from_token(self, token: str) -> User:
        self._start()
        return User(id=1)

    def change_password(self, user: User, current: str, new: str) -> None:
        self._finish()

    def delete(self, user: User, password: str) -> None:
        self._finish()


def test_all_that_hashes_passwords_does_it_four_at_a_time() -> None:
    auth, app = SlowAuth(), create_app()
    app.dependency_overrides[get_auth_service] = lambda: auth
    password = "correct horse battery"
    body = {
        "email": "ana@example.com",
        "password": password,
        "current_password": password,
        "new_password": password,
    }
    endpoints = ["register", "login", "change-password", "delete-account"]

    # The context keeps one event loop for every request, as a server does.
    with (
        TestClient(app, headers={"Authorization": "Bearer token"}) as client,
        ThreadPoolExecutor(16) as pool,
    ):

        def post(endpoint: str) -> int:
            return client.post(f"/api/v1/auth/{endpoint}", json=body).status_code

        answers = list(pool.map(post, endpoints * 4))

    assert answers == [201, 200, 204, 204] * 4
    assert auth.most == 4
