"""Skip marker for tests that need the Linux seccomp participant sandbox (ADR 0012)."""
import ctypes
import unittest


def _available():
    try:
        ctypes.CDLL("libseccomp.so.2")
    except OSError:
        return False
    return True


# review.phase0 rejects any skip, so release checks on Linux still run every test.
requires_seccomp = unittest.skipUnless(_available(), "needs Linux libseccomp.so.2 for the participant sandbox")
