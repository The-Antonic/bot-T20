import aiosqlite
import json
from pathlib import Path

DATABASE_PATH = "loja_nimb.sqlite3"


async def initialize_database():
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute("PRAGMA foreign_keys = ON")
        await db.execute("""CREATE TABLE IF NOT EXISTS wallets (
            discord_user_id INTEGER PRIMARY KEY,
            balance_cents INTEGER NOT NULL DEFAULT 0 CHECK(balance_cents >= 0),
            updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)""")
        await db.execute("""CREATE TABLE IF NOT EXISTS transactions (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            user_id INTEGER NOT NULL, amount_cents INTEGER NOT NULL,
            kind TEXT NOT NULL, description TEXT NOT NULL,
            order_id INTEGER, created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)""")
        await db.execute("""CREATE TABLE IF NOT EXISTS items (
            id INTEGER PRIMARY KEY AUTOINCREMENT,
            name TEXT NOT NULL COLLATE NOCASE UNIQUE,
            price_cents INTEGER NOT NULL CHECK(price_cents >= 0),
            description TEXT NOT NULL DEFAULT '',
            stock INTEGER NOT NULL DEFAULT -1, active INTEGER NOT NULL DEFAULT 1)""")
        await db.execute("""CREATE TABLE IF NOT EXISTS orders (
            id INTEGER PRIMARY KEY AUTOINCREMENT, user_id INTEGER NOT NULL,
            total_cents INTEGER NOT NULL, status TEXT NOT NULL DEFAULT 'paid',
            created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP)""")
        await db.execute("""CREATE TABLE IF NOT EXISTS order_items (
            id INTEGER PRIMARY KEY AUTOINCREMENT, order_id INTEGER NOT NULL,
            item_id INTEGER, item_name TEXT NOT NULL, unit_price_cents INTEGER NOT NULL,
            quantity INTEGER NOT NULL, subtotal_cents INTEGER NOT NULL)""")
        await db.execute("""CREATE TABLE IF NOT EXISTS guild_settings (
            guild_id INTEGER PRIMARY KEY, store_channel_id INTEGER,
            store_message_id INTEGER, purchase_forum_id INTEGER)""")
        await db.execute("""CREATE TABLE IF NOT EXISTS purchase_threads (
            guild_id INTEGER NOT NULL, user_id INTEGER NOT NULL, thread_id INTEGER NOT NULL,
            PRIMARY KEY(guild_id,user_id))""")
        await db.commit()


async def set_guild_setting(guild_id, **values):
    allowed = {"store_channel_id", "store_message_id", "purchase_forum_id"}
    if not values or any(key not in allowed for key in values):
        raise ValueError("Configuração inválida.")
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute("INSERT OR IGNORE INTO guild_settings(guild_id) VALUES(?)", (guild_id,))
        for key, value in values.items():
            await db.execute(f"UPDATE guild_settings SET {key}=? WHERE guild_id=?", (value, guild_id))
        await db.commit()


async def get_guild_settings(guild_id):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        async with db.execute("SELECT store_channel_id,store_message_id,purchase_forum_id FROM guild_settings WHERE guild_id=?", (guild_id,)) as cur:
            row = await cur.fetchone()
    return row or (None, None, None)


async def get_purchase_thread(guild_id, user_id):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        async with db.execute("SELECT thread_id FROM purchase_threads WHERE guild_id=? AND user_id=?", (guild_id, user_id)) as cur:
            row = await cur.fetchone()
    return int(row[0]) if row else None


async def save_purchase_thread(guild_id, user_id, thread_id):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute("""INSERT INTO purchase_threads(guild_id,user_id,thread_id) VALUES(?,?,?)
            ON CONFLICT(guild_id,user_id) DO UPDATE SET thread_id=excluded.thread_id""",
            (guild_id, user_id, thread_id))
        await db.commit()


async def ensure_wallet(db, user_id):
    await db.execute("INSERT OR IGNORE INTO wallets(discord_user_id) VALUES(?)", (user_id,))


async def get_balance(user_id):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await ensure_wallet(db, user_id)
        await db.commit()
        async with db.execute("SELECT balance_cents FROM wallets WHERE discord_user_id=?", (user_id,)) as cur:
            row = await cur.fetchone()
    return int(row[0])


async def adjust_balance(user_id, delta_cents, description):
    if delta_cents == 0:
        raise ValueError("O valor precisa ser maior que zero.")
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute("BEGIN IMMEDIATE")
        await ensure_wallet(db, user_id)
        async with db.execute("SELECT balance_cents FROM wallets WHERE discord_user_id=?", (user_id,)) as cur:
            row = await cur.fetchone()
        new_balance = int(row[0]) + delta_cents
        if new_balance < 0:
            await db.rollback()
            raise ValueError("Saldo insuficiente para esse ajuste.")
        await db.execute("UPDATE wallets SET balance_cents=?, updated_at=CURRENT_TIMESTAMP WHERE discord_user_id=?", (new_balance, user_id))
        await db.execute("INSERT INTO transactions(user_id,amount_cents,kind,description) VALUES(?,?,?,?)",
                         (user_id, delta_cents, "admin", description))
        await db.commit()
    return new_balance


async def add_item(name, price_cents, description, stock):
    if not name.strip() or price_cents < 0 or stock < -1:
        raise ValueError("Dados inválidos.")
    async with aiosqlite.connect(DATABASE_PATH) as db:
        cur = await db.execute("INSERT INTO items(name,price_cents,description,stock) VALUES(?,?,?,?)",
                               (name.strip(), price_cents, description.strip(), stock))
        await db.commit()
        return cur.lastrowid


async def list_items(limit=10, offset=0):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        async with db.execute("SELECT id,name,price_cents,description,stock FROM items WHERE active=1 ORDER BY name LIMIT ? OFFSET ?", (limit, offset)) as cur:
            return await cur.fetchall()


async def search_items(query, limit=25):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        async with db.execute("SELECT id,name,price_cents,description,stock FROM items WHERE active=1 AND name LIKE ? ORDER BY name LIMIT ?", (f"%{query}%", limit)) as cur:
            return await cur.fetchall()


async def get_item(item_id):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        async with db.execute("SELECT id,name,price_cents,description,stock FROM items WHERE id=? AND active=1", (item_id,)) as cur:
            return await cur.fetchone()


async def deactivate_item(item_id):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        cur = await db.execute("UPDATE items SET active=0 WHERE id=? AND active=1", (item_id,))
        await db.commit()
        return cur.rowcount > 0


async def purchase(user_id, item_id, quantity):
    if not 1 <= quantity <= 99:
        raise ValueError("Quantidade deve ficar entre 1 e 99.")
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute("BEGIN IMMEDIATE")
        await ensure_wallet(db, user_id)
        async with db.execute("SELECT name,price_cents,stock FROM items WHERE id=? AND active=1", (item_id,)) as cur:
            item = await cur.fetchone()
        if not item:
            await db.rollback()
            raise ValueError("Item não encontrado ou indisponível.")
        name, price, stock = item
        if stock != -1 and stock < quantity:
            await db.rollback()
            raise ValueError(f"Estoque insuficiente. Disponível: {stock}.")
        total = int(price) * quantity
        async with db.execute("SELECT balance_cents FROM wallets WHERE discord_user_id=?", (user_id,)) as cur:
            wallet = await cur.fetchone()
        if int(wallet[0]) < total:
            await db.rollback()
            raise ValueError(f"Saldo insuficiente. A compra custa {total} centavos.")
        cur = await db.execute("INSERT INTO orders(user_id,total_cents) VALUES(?,?)", (user_id,total))
        order_id = cur.lastrowid
        await db.execute("INSERT INTO order_items(order_id,item_id,item_name,unit_price_cents,quantity,subtotal_cents) VALUES(?,?,?,?,?,?)",
                         (order_id,item_id,name,price,quantity,total))
        await db.execute("UPDATE wallets SET balance_cents=balance_cents-?, updated_at=CURRENT_TIMESTAMP WHERE discord_user_id=?", (total,user_id))
        await db.execute("INSERT INTO transactions(user_id,amount_cents,kind,description,order_id) VALUES(?,?,?,?,?)",
                         (user_id,-total,"purchase",f"Compra #{order_id}: {quantity}x {name}",order_id))
        if stock != -1:
            await db.execute("UPDATE items SET stock=stock-? WHERE id=?", (quantity,item_id))
        await db.commit()
    return {"order_id":order_id,"name":name,"quantity":quantity,"unit_price":int(price),
            "total":total,"balance":await get_balance(user_id)}


async def statement(user_id, limit=10):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        async with db.execute("SELECT amount_cents,kind,description,created_at FROM transactions WHERE user_id=? ORDER BY id DESC LIMIT ?", (user_id,limit)) as cur:
            return await cur.fetchall()


async def history(user_id, limit=10):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        async with db.execute("SELECT id,total_cents,status,created_at FROM orders WHERE user_id=? ORDER BY id DESC LIMIT ?", (user_id,limit)) as cur:
            return await cur.fetchall()


async def refund(order_id, admin_id):
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute("BEGIN IMMEDIATE")
        async with db.execute("SELECT user_id,total_cents,status FROM orders WHERE id=?", (order_id,)) as cur:
            order = await cur.fetchone()
        if not order:
            await db.rollback()
            raise ValueError("Compra não encontrada.")
        user_id,total,status = order
        if status != "paid":
            await db.rollback()
            raise ValueError("Essa compra já foi estornada.")
        await db.execute("UPDATE orders SET status='refunded' WHERE id=?", (order_id,))
        await db.execute("UPDATE wallets SET balance_cents=balance_cents+?, updated_at=CURRENT_TIMESTAMP WHERE discord_user_id=?", (total,user_id))
        await db.execute("INSERT INTO transactions(user_id,amount_cents,kind,description,order_id) VALUES(?,?,?,?,?)",
                         (user_id,total,"refund",f"Estorno da compra #{order_id} por admin {admin_id}",order_id))
        async with db.execute("SELECT item_id,quantity FROM order_items WHERE order_id=?", (order_id,)) as cur:
            lines = await cur.fetchall()
        for item_id,qty in lines:
            if item_id is not None:
                await db.execute("UPDATE items SET stock=stock+? WHERE id=? AND stock>=0", (qty,item_id))
        await db.commit()
    return int(user_id),int(total)


async def import_catalog_seed():
    """Importa o catálogo inicial sem duplicar itens já cadastrados."""
    seed_path = Path(__file__).with_name("catalogo_inicial.json")
    data = json.loads(seed_path.read_text(encoding="utf-8"))
    added = 0
    skipped = 0
    async with aiosqlite.connect(DATABASE_PATH) as db:
        for item in data["items"]:
            description = f"Categoria: {item['category']}. Fonte: compilação não oficial (PDF enviado)."
            if item.get("note"):
                description += f" {item['note']}"
            cur = await db.execute(
                """INSERT OR IGNORE INTO items(name,price_cents,description,stock,active)
                   VALUES(?,?,?,?,?)""",
                (item["name"], int(item["price_cents"]), description,
                 int(item.get("stock", -1)), 1 if item.get("active", True) else 0),
            )
            if cur.rowcount:
                added += 1
            else:
                skipped += 1
        await db.commit()
    return added, skipped


async def set_item_price(item_id, price_cents):
    if price_cents < 0:
        raise ValueError("O preço não pode ser negativo.")
    async with aiosqlite.connect(DATABASE_PATH) as db:
        cur = await db.execute(
            "UPDATE items SET price_cents=?, active=1 WHERE id=?",
            (price_cents, item_id),
        )
        await db.commit()
        return cur.rowcount > 0
