"""Persistence of market listings with prices in integer cents."""


def insert(db, item):
    db.execute(
        "INSERT INTO items(id,seller_id,title,category,image,status,created_at,cents) "
        "VALUES(?,?,?,?,?,?,?,?)",
        (
            item.id,
            item.seller_id,
            item.title,
            item.category,
            item.image,
            item.status,
            item.created_at,
            int(item.price * 100),
        ),
    )


def list_items(db):
    return [dict(row) for row in db.execute("SELECT id,cents AS value FROM items")]


def find(db, key):
    return db.execute(
        "SELECT id,cents AS value FROM items WHERE id=?", (key,)
    ).fetchone()


def update_price(db, key, cents):
    return db.execute("UPDATE items SET cents=? WHERE id=?", (cents, key)).rowcount


def delete(db, key):
    return db.execute("DELETE FROM items WHERE id=?", (key,)).rowcount
