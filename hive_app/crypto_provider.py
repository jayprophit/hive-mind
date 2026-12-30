"""Cryptographic provider abstraction for production identity qualification.

If the established `cryptography` library is installed (hosted CI), use Ed25519.
Otherwise fall back to the bounded pure-stdlib P-256 prototype in crypto.py,
clearly labelled NOT production-ready. No silent claim of equivalence.
"""
from __future__ import annotations

import base64

from . import crypto as prototype


def _cryptography_backend():
    try:
        from cryptography.hazmat.primitives.asymmetric.ed25519 import (
            Ed25519PrivateKey, Ed25519PublicKey,
        )
        from cryptography.hazmat.primitives import serialization
        return Ed25519PrivateKey, Ed25519PublicKey, serialization
    except Exception:
        return None


def provider_info() -> dict:
    backend = _cryptography_backend()
    if backend is not None:
        return {"provider": "cryptography-ed25519", "production_candidate": True,
                "prototype": False,
                "note": "established library available; qualification via RFC 8032 vector in hosted tests"}
    return {"provider": "pure-python-p256-prototype", "production_candidate": False,
            "prototype": True,
            "note": "bounded research/compatibility prototype only; not recommended for production"}


def generate_keypair() -> dict:
    backend = _cryptography_backend()
    if backend is not None:
        Ed25519PrivateKey, _Ed25519PublicKey, serialization = backend
        key = Ed25519PrivateKey.generate()
        priv = key.private_bytes(serialization.Encoding.Raw, serialization.PrivateFormat.Raw,
                                 serialization.NoEncryption())
        pub = key.public_key().public_bytes(serialization.Encoding.Raw, serialization.PublicFormat.Raw)
        return {"private_key": priv.hex(), "public_key": pub.hex(), "algorithm": "Ed25519",
                "provider": "cryptography-ed25519", "production_candidate": True}
    k = prototype.generate_keypair()
    k.update({"provider": "pure-python-p256-prototype", "production_candidate": False})
    return k


def sign(keypair_or_private: str | dict, message: str) -> dict:
    if isinstance(keypair_or_private, dict):
        priv_hex = keypair_or_private.get("private_key", "")
        alg = keypair_or_private.get("algorithm", "")
    else:
        priv_hex, alg = str(keypair_or_private), ""
    backend = _cryptography_backend()
    if backend is not None and (alg == "Ed25519" or len(priv_hex) == 64):
        Ed25519PrivateKey, _Ed25519PublicKey, _serialization = backend
        key = Ed25519PrivateKey.from_private_bytes(bytes.fromhex(priv_hex))
        sig = key.sign(str(message).encode())
        return {"signature": sig.hex(), "algorithm": "Ed25519", "provider": "cryptography-ed25519"}
    sig = prototype.sign(priv_hex, message)
    sig.update({"provider": "pure-python-p256-prototype", "production_candidate": False})
    return sig


def verify(public_key: str, message: str, signature: dict) -> bool:
    backend = _cryptography_backend()
    if backend is not None and isinstance(signature, dict) and signature.get("algorithm") == "Ed25519":
        _Ed25519PrivateKey, Ed25519PublicKey, _serialization = backend
        try:
            key = Ed25519PublicKey.from_public_bytes(bytes.fromhex(public_key))
            key.verify(bytes.fromhex(signature["signature"]), str(message).encode())
            return True
        except Exception:
            return False
    if isinstance(signature, dict) and "r" in signature and "s" in signature:
        return prototype.verify(public_key, message, signature)
    return False


# RFC 8032 Ed25519 test vector 1 (empty message)
RFC8032_VECTOR_1 = {
    "private_key": "9d61b19deffd5a60ba844af492ec2cc44449c5697b326919703bac031cae7f60",
    "public_key": "d75a980182b10ab7d54bfed3c964073a0ee172f3daa62325af021a68f707511a",
    "message": "",
    "signature": "e5564300c360ac729086e2cc806e828a84877f1eb8e5d974d873e06522490155"
                 "5fb8821590a33bacc61e39701cf9b46bd25bf5f0595bbe24655141438e7a100b",
}
