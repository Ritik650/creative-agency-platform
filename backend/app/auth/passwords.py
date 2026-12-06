"""
Password hashing with bcrypt.

The course version stored and compared passwords in plain text. Passwords are
now stored as bcrypt hashes; migration 0002 converts existing rows.
"""

import bcrypt

from app.db.config import settings

# bcrypt only looks at the first 72 bytes; longer inputs are rejected up front.
MAX_PASSWORD_BYTES = 72


def is_bcrypt_hash(value: str) -> bool:
    return value.startswith(("$2a$", "$2b$", "$2y$")) and len(value) == 60


def hash_password(plain: str) -> str:
    data = plain.encode("utf-8")
    if len(data) > MAX_PASSWORD_BYTES:
        raise ValueError("password must be at most 72 bytes")
    return bcrypt.hashpw(data, bcrypt.gensalt(rounds=settings.BCRYPT_ROUNDS)).decode("ascii")


def verify_password(plain: str, stored_hash: str | None) -> bool:
    if not stored_hash or not is_bcrypt_hash(stored_hash):
        return False
    data = plain.encode("utf-8")
    if len(data) > MAX_PASSWORD_BYTES:
        return False
    try:
        return bcrypt.checkpw(data, stored_hash.encode("ascii"))
    except ValueError:
        return False
