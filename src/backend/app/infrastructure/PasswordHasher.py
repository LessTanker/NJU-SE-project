import secrets

from pwdlib import PasswordHash


class PasswordHasher:
    def __init__(self):
        self._hasher = PasswordHash.recommended()
        self._dummy = self._hasher.hash(secrets.token_urlsafe(24))

    def hashPassword(self, password):
        return self._hasher.hash(password)

    def verifyPassword(self, password, storedHash):
        valid = self._hasher.verify(password, storedHash or self._dummy)
        return storedHash is not None and valid
