"""Password protection of backup files: AES-256-GCM in chunks, the key made from the password with scrypt.

File: MAGIC, 16 bytes salt, 8 bytes nonce prefix, then chunks of [4 bytes length][ciphertext]. Each chunk's
nonce is the prefix + its number, and the last chunk is marked, so chunks can't be reordered, dropped or cut off.
"""

from __future__ import annotations

import os
import struct
from pathlib import Path

MAGIC = b"BILDSCHEMA-ENC\x01"
CHUNK = 1024 * 1024
_SCRYPT = {"n": 2**15, "r": 8, "p": 1}  # ~32 MB memory: fine on a Raspberry Pi 3


class BadPassword(Exception):
    """Wrong password, or the file is damaged."""


def _key(password: str, salt: bytes) -> bytes:
    from cryptography.hazmat.primitives.kdf.scrypt import Scrypt  # noqa: PLC0415

    return Scrypt(salt=salt, length=32, **_SCRYPT).derive(password.encode("utf-8"))


def is_encrypted(path: Path) -> bool:
    with path.open("rb") as fh:
        return fh.read(len(MAGIC)) == MAGIC


def encrypt_file(src: Path, dst: Path, password: str) -> None:
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM  # noqa: PLC0415

    salt, prefix = os.urandom(16), os.urandom(8)
    aes = AESGCM(_key(password, salt))
    size = src.stat().st_size
    with src.open("rb") as fin, dst.open("wb") as fout:
        fout.write(MAGIC + salt + prefix)
        n, done = 0, 0
        while True:
            data = fin.read(CHUNK)
            done += len(data)
            last = done >= size
            ct = aes.encrypt(prefix + struct.pack(">I", n), data, b"last" if last else b"more")
            fout.write(struct.pack(">I", len(ct)) + ct)
            n += 1
            if last:
                break


def decrypt_file(src: Path, dst: Path, password: str) -> None:
    from cryptography.exceptions import InvalidTag  # noqa: PLC0415
    from cryptography.hazmat.primitives.ciphers.aead import AESGCM  # noqa: PLC0415

    with src.open("rb") as fin, dst.open("wb") as fout:
        if fin.read(len(MAGIC)) != MAGIC:
            raise BadPassword("not encrypted")
        salt, prefix = fin.read(16), fin.read(8)
        aes = AESGCM(_key(password, salt))
        n = 0
        while True:
            head = fin.read(4)
            if len(head) != 4:
                raise BadPassword("cut off")
            ct = fin.read(struct.unpack(">I", head)[0])
            nonce = prefix + struct.pack(">I", n)
            try:
                data, last = aes.decrypt(nonce, ct, b"more"), False
            except InvalidTag:
                try:
                    data, last = aes.decrypt(nonce, ct, b"last"), True
                except InvalidTag as err:
                    raise BadPassword("wrong password") from err
            fout.write(data)
            n += 1
            if last:
                if fin.read(1):
                    raise BadPassword("extra data")
                return
