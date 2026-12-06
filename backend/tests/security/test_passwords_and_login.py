"""Password hashing, login rate limiting, security headers and settings guards."""

import pytest
from sqlalchemy import text

from app.auth.passwords import hash_password, is_bcrypt_hash, verify_password
from app.auth.rate_limit import SlidingWindowLimiter
from app.db.config import Settings


def login(client, email="pm@agency.com", password="123456"):
    return client.post("/api/auth/login", json={"email": email, "password": password})


class TestPasswordHashing:
    def test_hash_and_verify(self):
        hashed = hash_password("s3cret!")
        assert is_bcrypt_hash(hashed)
        assert verify_password("s3cret!", hashed)
        assert not verify_password("wrong", hashed)

    def test_plain_text_value_is_never_accepted(self):
        # A legacy plain-text row must not log anyone in, even with the same text.
        assert not verify_password("123456", "123456")

    def test_password_over_72_bytes_is_rejected(self):
        with pytest.raises(ValueError):
            hash_password("x" * 73)
        assert not verify_password("x" * 73, hash_password("x" * 72))

    def test_seeded_users_are_stored_as_hashes(self, db_session):
        rows = db_session.execute(text("SELECT password FROM users")).scalars().all()
        assert rows and all(is_bcrypt_hash(p) for p in rows)

    def test_change_password_stores_a_hash(self, client, db_session):
        assert login(client).status_code == 200
        res = client.post(
            "/api/auth/change-password",
            json={"current_password": "123456", "new_password": "newpass99"},
        )
        assert res.status_code == 200
        stored = db_session.execute(text("SELECT password FROM users WHERE id = 'usr_003'")).scalar()
        assert is_bcrypt_hash(stored) and verify_password("newpass99", stored)

    def test_created_user_password_is_hashed(self, client, db_session):
        assert login(client, "owner@agency.com").status_code == 200
        res = client.post(
            "/api/users/",
            json={"email": "new.hire@agency.com", "password": "welcome1", "name": "New Hire",
                  "role": "team_member", "job_title": "Designer"},
        )
        assert res.status_code in (200, 201), res.text
        stored = db_session.execute(
            text("SELECT password FROM users WHERE email = 'new.hire@agency.com'")
        ).scalar()
        assert is_bcrypt_hash(stored)
        client.cookies.clear()
        assert login(client, "new.hire@agency.com", "welcome1").status_code == 200


class TestRateLimiter:
    def test_blocks_after_limit_within_window(self):
        limiter = SlidingWindowLimiter(limit=3, window_seconds=60)
        assert [limiter.allow("ip:a@b.c") for _ in range(4)] == [True, True, True, False]
        assert limiter.allow("ip:other@b.c")  # separate key

    def test_zero_limit_disables(self):
        limiter = SlidingWindowLimiter(limit=0)
        assert all(limiter.allow("k") for _ in range(100))

    def test_login_endpoint_returns_429_when_limited(self, client, monkeypatch):
        from app.api import auth

        monkeypatch.setattr(auth, "login_limiter", SlidingWindowLimiter(limit=2, window_seconds=60))
        codes = [login(client, password="wrong").status_code for _ in range(3)]
        assert codes == [401, 401, 429]


class TestHeadersAndSettings:
    def test_security_headers_present(self, client):
        res = client.get("/health")
        assert res.headers["X-Content-Type-Options"] == "nosniff"
        assert res.headers["X-Frame-Options"] == "DENY"

    def test_production_refuses_default_jwt_secret(self):
        with pytest.raises(ValueError):
            Settings(APP_ENV="production")

    def test_production_requires_long_secret(self):
        with pytest.raises(ValueError):
            Settings(APP_ENV="production", JWT_SECRET_KEY="short")
        assert Settings(APP_ENV="production", JWT_SECRET_KEY="x" * 40).cookie_secure

    def test_database_url_env_is_normalised(self, monkeypatch):
        monkeypatch.setenv("DATABASE_URL", "postgres://u:p@db.example.com/app?sslmode=require")
        assert Settings().DATABASE_URL == "postgresql://u:p@db.example.com/app?sslmode=require"
