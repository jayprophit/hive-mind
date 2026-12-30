"""Pure-stdlib P-256 ECDSA signatures for worker identity challenges (HM-F030).

No third-party packages. Private keys never leave the caller; the registry stores
only the public key point. This replaces hash-keyed HMAC challenges where the
stored token hash could itself authenticate a worker.
"""
from __future__ import annotations

import hashlib
import secrets

P = 0xffffffff00000001000000000000000000000000ffffffffffffffffffffffff
A = P - 3
B = 0x5ac635d8aa3a93e7b3ebbd55769886bc651d06b0cc53b0f63bce3c3e27d2604b
G = (0x6b17d1f2e12c4247f8bce6e563a440f277037d812deb33a0f4a13945d898c296,
     0x4fe342e2fe1a7f9b8ee7eb4a7c0f9e162bce33576b315ececbb6406837bf51f5)
N = 0xffffffff00000000ffffffffffffffffbce6faada7179e84f3b9cac2fc632551


def _inv(x: int, m: int) -> int:
    return pow(x % m, -1, m)


def _add(p1, p2):
    if p1 is None:
        return p2
    if p2 is None:
        return p1
    x1, y1 = p1
    x2, y2 = p2
    if x1 == x2 and (y1 + y2) % P == 0:
        return None
    if p1 == p2:
        lam = ((3 * x1 * x1 + A) * _inv(2 * y1, P)) % P
    else:
        lam = ((y2 - y1) * _inv(x2 - x1, P)) % P
    x3 = (lam * lam - x1 - x2) % P
    y3 = (lam * (x1 - x3) - y1) % P
    return (x3, y3)


def _mul(k: int, point=G):
    result = None
    addend = point
    k %= N
    while k:
        if k & 1:
            result = _add(result, addend)
        addend = _add(addend, addend)
        k >>= 1
    return result


def _point_hex(pt):
    return "%064x%064x" % (pt[0], pt[1])


def _point_unhex(s: str):
    s = str(s)
    if len(s) != 128:
        raise ValueError("invalid public key")
    return (int(s[:64], 16), int(s[64:], 16))


def _valid_public(pt) -> bool:
    if pt is None:
        return False
    x, y = pt
    return 0 <= x < P and 0 <= y < P and (y * y - (x * x * x + A * x + B)) % P == 0


def generate_keypair() -> dict:
    d = secrets.randbelow(N - 1) + 1
    pt = _mul(d, G)
    return {"private_key": "%064x" % d, "public_key": _point_hex(pt), "algorithm": "P-256"}


def _digest(message: str) -> int:
    return int.from_bytes(hashlib.sha256(str(message).encode()).digest(), "big")


def sign(private_key: str, message: str) -> dict:
    d = int(private_key, 16)
    if not (1 <= d < N):
        raise ValueError("invalid private key")
    e = _digest(message) % N
    while True:
        k = secrets.randbelow(N - 1) + 1
        r_pt = _mul(k, G)
        r = r_pt[0] % N
        if r == 0:
            continue
        s = (_inv(k, N) * (e + r * d)) % N
        if s == 0:
            continue
        if s > N // 2:
            s = N - s
        return {"r": "%064x" % r, "s": "%064x" % s, "algorithm": "P-256-SHA256"}


def verify(public_key: str, message: str, signature: dict) -> bool:
    try:
        Q = _point_unhex(public_key)
        if not _valid_public(Q):
            return False
        r = int(signature["r"], 16)
        s = int(signature["s"], 16)
        if not (1 <= r < N and 1 <= s < N):
            return False
        e = _digest(message) % N
        w = _inv(s, N)
        u1 = (e * w) % N
        u2 = (r * w) % N
        X = _add(_mul(u1, G), _mul(u2, Q))
        if X is None:
            return False
        return X[0] % N == r
    except Exception:
        return False
