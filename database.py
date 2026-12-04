"""Banco de dados local da Loja de Nimb."""

import aiosqlite

DATABASE_PATH = "loja_nimb.sqlite3"


async def initialize_database() -> None:
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute("""
            CREATE TABLE IF NOT EXISTS wallets (
                discord_user_id INTEGER PRIMARY KEY,
                balance_cents INTEGER NOT NULL DEFAULT 0
                    CHECK (balance_cents >= 0),
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP,
                updated_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)
        await db.execute("""
            CREATE TABLE IF NOT EXISTS wallet_transactions (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                discord_user_id INTEGER NOT NULL,
                amount_cents INTEGER NOT NULL,
                transaction_type TEXT NOT NULL,
                description TEXT NOT NULL,
                created_at TEXT NOT NULL DEFAULT CURRENT_TIMESTAMP
            )
        """)
        await db.commit()


async def get_balance(discord_user_id: int) -> int:
    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute(
            "INSERT OR IGNORE INTO wallets (discord_user_id) VALUES (?)",
            (discord_user_id,),
        )
        await db.commit()
        async with db.execute(
            "SELECT balance_cents FROM wallets WHERE discord_user_id = ?",
            (discord_user_id,),
        ) as cursor:
            row = await cursor.fetchone()
    return int(row[0]) if row else 0


async def set_balance(
    discord_user_id: int,
    balance_cents: int,
    description: str,
) -> None:
    if balance_cents < 0:
        raise ValueError("O saldo não pode ser negativo.")

    async with aiosqlite.connect(DATABASE_PATH) as db:
        await db.execute("BEGIN IMMEDIATE")
        await db.execute(
            "INSERT OR IGNORE INTO wallets (discord_user_id) VALUES (?)",
            (discord_user_id,),
        )
        async with db.execute(
            "SELECT balance_cents FROM wallets WHERE discord_user_id = ?",
            (discord_user_id,),
        ) as cursor:
            row = await cursor.fetchone()

        old_balance = int(row[0]) if row else 0
        difference = balance_cents - old_balance

        await db.execute(
            """
            UPDATE wallets
            SET balance_cents = ?, updated_at = CURRENT_TIMESTAMP
            WHERE discord_user_id = ?
            """,
            (balance_cents, discord_user_id),
        )

        if difference:
            await db.execute(
                """
                INSERT INTO wallet_transactions
                    (discord_user_id, amount_cents, transaction_type, description)
                VALUES (?, ?, 'admin_adjustment', ?)
                """,
                (discord_user_id, difference, description),
            )
        await db.commit()
