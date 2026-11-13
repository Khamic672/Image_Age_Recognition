import hashlib
import secrets
import sqlite3


class ProfileStore:
    """Local anonymous profiles authenticated by an opaque, HttpOnly session cookie."""

    def __init__(self, path):
        path.parent.mkdir(parents=True, exist_ok=True)
        self.path = path
        with sqlite3.connect(path) as db:
            db.execute("CREATE TABLE IF NOT EXISTS profiles (session_hash TEXT PRIMARY KEY, avatar_id TEXT)")

    def get(self, token):
        if not token or len(token) > 128:
            return None
        with sqlite3.connect(self.path) as db:
            return db.execute("SELECT avatar_id FROM profiles WHERE session_hash = ?",
                              (self._hash(token),)).fetchone()

    def create(self):
        token = secrets.token_urlsafe(32)
        with sqlite3.connect(self.path) as db:
            db.execute("INSERT INTO profiles (session_hash) VALUES (?)", (self._hash(token),))
        return token

    def save(self, token, avatar_id):
        with sqlite3.connect(self.path) as db:
            db.execute("UPDATE profiles SET avatar_id = ? WHERE session_hash = ?",
                       (avatar_id, self._hash(token)))

    @staticmethod
    def _hash(token):
        return hashlib.sha256(token.encode()).hexdigest()
