"""Account and session queries. The caller owns the transaction."""

from ..exceptions.BusinessException import BusinessException


def initialized(db):
    return db.execute("SELECT 1 FROM accounts WHERE initial=1").fetchone() is not None


def find_account(db, key):
    row = db.execute(
        "SELECT * FROM accounts WHERE CAST(id AS TEXT)=?", (key,)
    ).fetchone()
    if row is None:
        raise BusinessException("账号不存在", 404)
    return row


def has_accounts(db):
    return db.execute("SELECT 1 FROM accounts LIMIT 1").fetchone() is not None


def by_username(db, name):
    return db.execute("SELECT * FROM accounts WHERE username=?", (name,)).fetchone()


def list_accounts(db):
    return db.execute("SELECT * FROM accounts ORDER BY CAST(id AS TEXT)")


def insert(db, username, password_hash, display, role, initial):
    result = db.execute(
        "INSERT INTO accounts(username,password_hash,display_name,role,initial) VALUES(?,?,?,?,?)",
        (username, password_hash, display, role, initial),
    )
    return find_account(db, str(result.lastrowid))


def save_session(db, token_digest, account_id):
    db.execute("INSERT INTO sessions VALUES(?,?)", (token_digest, account_id))


def revoke_session(db, token_digest):
    db.execute("DELETE FROM sessions WHERE digest=?", (token_digest,))


def by_session(db, token_digest):
    return db.execute(
        "SELECT accounts.* FROM accounts JOIN sessions ON accounts.id=sessions.account_id "
        "WHERE digest=? AND status='active'",
        (token_digest,),
    ).fetchone()


def change_access(db, account_id, role, status):
    db.execute(
        "UPDATE accounts SET role=?,status=? WHERE id=?", (role, status, account_id)
    )
    db.execute("DELETE FROM sessions WHERE account_id=?", (account_id,))
    return find_account(db, str(account_id))
