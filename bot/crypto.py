"""At-rest encryption for sensitive server credentials.

New writes use ENCRYPTION_KEY. LEGACY_ENCRYPTION_KEY is read-only compatibility
for values encrypted by older releases (which used TELEGRAM_BOT_TOKEN or a
previous ENCRYPTION_KEY). Keep the legacy key until all old records are migrated.
"""
import base64
import hashlib
import logging
import os

from cryptography.fernet import Fernet, InvalidToken

logger = logging.getLogger(__name__)
_PREFIX = "enc::"


def _fernet_for(secret: str) -> Fernet:
    digest = hashlib.sha256(secret.encode("utf-8")).digest()
    return Fernet(base64.urlsafe_b64encode(digest))


_primary_secret = os.environ.get("ENCRYPTION_KEY", "").strip()
if not _primary_secret:
    raise RuntimeError(
        "ENCRYPTION_KEY is required. Set a long, random, persistent secret before starting the bot."
    )

_fernet = _fernet_for(_primary_secret)
_legacy_secret = os.environ.get("LEGACY_ENCRYPTION_KEY", "").strip()
_legacy_fernet = (
    _fernet_for(_legacy_secret)
    if _legacy_secret and _legacy_secret != _primary_secret
    else None
)


def is_encrypted(value) -> bool:
    return isinstance(value, str) and value.startswith(_PREFIX)


def encrypt(value):
    """Encrypt a string with the primary key. Already-encrypted values are unchanged."""
    if not value or not isinstance(value, str):
        return value
    if is_encrypted(value):
        return value
    token = _fernet.encrypt(value.encode("utf-8")).decode("ascii")
    return _PREFIX + token


def decrypt(value):
    """Decrypt with the primary key, then the optional legacy migration key."""
    if not is_encrypted(value):
        return value
    token = value[len(_PREFIX):].encode("ascii")
    try:
        return _fernet.decrypt(token).decode("utf-8")
    except InvalidToken:
        if _legacy_fernet is not None:
            try:
                return _legacy_fernet.decrypt(token).decode("utf-8")
            except InvalidToken:
                pass
        logger.error("Unable to decrypt stored credentials; check ENCRYPTION_KEY and LEGACY_ENCRYPTION_KEY.")
        raise RuntimeError(
            "Stored credentials could not be decrypted. Restore the correct encryption key; do not overwrite the database."
        )
