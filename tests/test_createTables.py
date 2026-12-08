import aiosqlite
import createTables


async def _tables(path):
    async with aiosqlite.connect(path) as c:
        cur = await c.execute("SELECT name FROM sqlite_master WHERE type='table'")
        return {r[0] for r in await cur.fetchall()}


async def test_init_db_creates_all_tables(db):
    names = await _tables(createTables.DB_PATH)
    assert {"pet", "user", "store", "inventory"} <= names


async def test_init_db_seeds_four_store_items(db):
    items = await db.get_store_items()
    assert [i[1] for i in items] == ["Regular Food", "Super Food", "Mega Food", "Golden Treat"]
    assert [i[2] for i in items] == [10, 20, 50, 100]


async def test_init_db_is_idempotent(db):
    await createTables.init_db()
    assert len(await db.get_store_items()) == 4


async def test_init_db_migrates_legacy_schema(tmp_path, monkeypatch):
    path = tmp_path / "data" / "old.db"
    path.parent.mkdir()
    monkeypatch.setattr(createTables, "DB_PATH", path)
    async with aiosqlite.connect(path) as c:
        await c.execute("CREATE TABLE pet (pet_id INTEGER PRIMARY KEY, pet_name TEXT NOT NULL, "
                        "pet_type TEXT, pet_hunger INTEGER NOT NULL DEFAULT 100, guild_id TEXT NOT NULL UNIQUE)")
        await c.execute('CREATE TABLE "user" (user_id INTEGER PRIMARY KEY, discord_id TEXT NOT NULL UNIQUE, '
                        'username TEXT NOT NULL, coins INTEGER NOT NULL DEFAULT 0, total_study_time INTEGER DEFAULT 0)')
        await c.execute("CREATE TABLE store (item_id INTEGER PRIMARY KEY, item_name TEXT NOT NULL UNIQUE, "
                        "item_hunger_value INTEGER NOT NULL, item_cost INTEGER NOT NULL)")
        await c.commit()
    await createTables.init_db()
    async with aiosqlite.connect(path) as c:
        pet_cols = {r[1] for r in await (await c.execute("PRAGMA table_info(pet)")).fetchall()}
        user_cols = {r[1] for r in await (await c.execute('PRAGMA table_info("user")')).fetchall()}
        store_cols = {r[1] for r in await (await c.execute("PRAGMA table_info(store)")).fetchall()}
    assert {"pet_last_update", "last_alert", "channel_id"} <= pet_cols
    assert "xp" in user_cols
    assert "stock" in store_cols