"""Authenticated password-based encryption using PBKDF2-HMAC-SHA256 and AES-GCM."""

from __future__ import annotations

import os
from typing import Optional, Tuple

from cryptography.exceptions import InvalidTag
from cryptography.hazmat.primitives import hashes
from cryptography.hazmat.primitives.ciphers.aead import AESGCM
from cryptography.hazmat.primitives.kdf.pbkdf2 import PBKDF2HMAC

SALT_SIZE = 16
NONCE_SIZE = 12
KEY_SIZE = 32  # AES-256
PBKDF2_ITERATIONS = 200_000


class EncryptionError(Exception):
    """Base exception for encryption and decryption errors."""


class InvalidPasswordError(EncryptionError):
    """Raised when decryption fails due to an incorrect password or tampering."""


def derive_key(password: str, salt: bytes) -> bytes:
    """Derive a 256-bit AES key from a password and random salt using PBKDF2."""
    if not password:
        raise EncryptionError("Password cannot be empty.")
    if len(salt) != SALT_SIZE:
        raise EncryptionError(f"Invalid salt length: expected {SALT_SIZE} bytes.")

    kdf = PBKDF2HMAC(
        algorithm=hashes.SHA256(),
        length=KEY_SIZE,
        salt=salt,
        iterations=PBKDF2_ITERATIONS,
    )
    return kdf.derive(password.encode("utf-8"))


def encrypt_data(
    plaintext: bytes,
    password: str,
    associated_data: Optional[bytes] = None,
) -> Tuple[bytes, bytes, bytes]:
    """Encrypt compressed bytes using AES-256-GCM with a unique random salt & nonce.

    Returns:
        (salt, nonce, ciphertext)
    """
    if not password:
        raise EncryptionError("A password must be provided when encryption is enabled.")

    salt = os.urandom(SALT_SIZE)
    nonce = os.urandom(NONCE_SIZE)
    key = derive_key(password, salt)
    aesgcm = AESGCM(key)
    ciphertext = aesgcm.encrypt(nonce, plaintext, associated_data)
    return salt, nonce, ciphertext


def decrypt_data(
    ciphertext: bytes,
    password: str,
    salt: bytes,
    nonce: bytes,
    associated_data: Optional[bytes] = None,
) -> bytes:
    """Decrypt AES-256-GCM ciphertext and verify password authenticity."""
    if not password:
        raise InvalidPasswordError("A password is required to decrypt this file.")
    if len(salt) != SALT_SIZE or len(nonce) != NONCE_SIZE:
        raise EncryptionError("Corrupted encryption parameters in file header.")

    key = derive_key(password, salt)
    aesgcm = AESGCM(key)
    try:
        return aesgcm.decrypt(nonce, ciphertext, associated_data)
    except InvalidTag as exc:
        raise InvalidPasswordError(
            "Incorrect password or the encrypted file has been tampered with."
        ) from exc
