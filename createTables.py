import asyncio
import aiosqlite
from pathlib import Path

DB_PATH = Path(__file__).parent / "data" / "database.db"

async def init_db():
    # path to database
    DB_PATH.parent.mkdir(exist_ok=True)

    async with aiosqlite.connect(DB_PATH) as db:
        await db.execute("PRAGMA foreign_keys = ON;")
        # creates pet table if is not already created
        await db.execute("""
            CREATE TABLE IF NOT EXISTS pet (
                pet_id          INTEGER PRIMARY KEY AUTOINCREMENT,
                pet_name        TEXT NOT NULL,
                pet_type        TEXT,
                pet_hunger      INTEGER NOT NULL DEFAULT 100,
                pet_last_update REAL,
                last_alert      INTEGER NOT NULL DEFAULT 100,
                guild_id        TEXT NOT NULL UNIQUE,
                channel_id      TEXT
            )
        """)

        # Adds missing columns to older databases
        for col in (
            "pet_last_update REAL",
            "last_alert INTEGER NOT NULL DEFAULT 100",
            "channel_id TEXT",

        ):
            try:
                await db.execute(f"ALTER TABLE pet ADD COLUMN {col}")
            except aiosqlite.OperationalError:
                pass

        # creates user table if is not already created
        await db.execute("""
            CREATE TABLE IF NOT EXISTS "user" (
                user_id          INTEGER PRIMARY KEY AUTOINCREMENT,
                discord_id       TEXT NOT NULL UNIQUE,
                username         TEXT NOT NULL,
                coins            INTEGER NOT NULL DEFAULT 0,
                total_study_time INTEGER DEFAULT 0,
                xp               INTEGER NOT NULL DEFAULT 0
            )
        """)

        # Adds xp to older databases
        try:
            await db.execute(
                'ALTER TABLE "user" ADD COLUMN xp INTEGER NOT NULL DEFAULT 0'
            )
        except aiosqlite.OperationalError:
            pass

        # creates store table if is not already created
        await db.execute("""
            CREATE TABLE IF NOT EXISTS store (
                item_id           INTEGER PRIMARY KEY AUTOINCREMENT,
                item_name         TEXT NOT NULL UNIQUE,
                item_hunger_value INTEGER NOT NULL,
                item_cost         INTEGER NOT NULL,
                stock             INTEGER NOT NULL DEFAULT 0
            )
        """)
        for col in (
            "stock INTEGER NOT NULL DEFAULT 0",
        ):
            try:
                await db.execute(f"ALTER TABLE store ADD COLUMN {col}")
            except aiosqlite.OperationalError:
                pass

        # creates inventory table if is not already created
        await db.execute("""
            CREATE TABLE IF NOT EXISTS inventory (
                user_id  INTEGER NOT NULL,
                item_id  INTEGER NOT NULL,
                quantity INTEGER NOT NULL DEFAULT 0 CHECK (quantity >= 0),
                PRIMARY KEY (user_id, item_id),
                FOREIGN KEY (user_id) REFERENCES "user"(user_id),
                FOREIGN KEY (item_id) REFERENCES store(item_id)
            )
        """)

        # shop items
        await db.executemany(
            "INSERT OR IGNORE INTO store (item_name, item_hunger_value, item_cost) "
            "VALUES (?, ?, ?)",
            [("Regular Food", 10, 5), ("Super Food", 20, 15), ("Mega Food", 50, 40), ("Golden Treat", 100, 70)]
        )

        await db.commit()

if __name__ == "__main__":
    asyncio.run(init_db())
    print(f"Database ready at {DB_PATH}")