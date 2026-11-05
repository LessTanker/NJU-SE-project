import hashlib
import secrets

from ..main.LoginSession import LoginSession
from ..main.User import User


class SessionManager:
    COOKIE = "campus_session"
    MAX_AGE = 12 * 3600

    def __init__(self, database):
        self.database = database

    @staticmethod
    def _hash(token):
        return hashlib.sha256(token.encode()).hexdigest()

    def createSession(self, session, user, now):
        token = secrets.token_urlsafe(32)
        self.database.save(
            session,
            LoginSession(
                token=self._hash(token),
                user_id=user.id,
                expires_at=now + self.MAX_AGE * 1000,
            ),
        )
        return token

    def resolveUser(self, session, token, now):
        login = (
            self.database.get(session, LoginSession, self._hash(token))
            if token
            else None
        )
        if not login or login.isExpired(now):
            return None
        user = self.database.get(session, User, login.user_id)
        return user if user and user.active else None

    def revokeSession(self, session, token):
        if token:
            self.database.removeSessions(
                session, (LoginSession.token == self._hash(token),)
            )

    def revokeUserSessions(self, session, userId):
        self.database.removeSessions(session, (LoginSession.user_id == userId,))

    def removeExpiredSessions(self, session, now):
        self.database.removeSessions(session, (LoginSession.expires_at <= now,))
