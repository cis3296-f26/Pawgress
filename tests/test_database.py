import time
import random
import pytest
import database as database_mod


# ---------- users / xp / coins ----------
async def test_get_or_create_user_creates_then_reuses(db):
    a = await db.get_or_create_user(1, "alice")
    b = await db.get_or_create_user(1, "alice")
    c = await db.get_or_create_user(2, "bob")
    assert a == b and c != a


async def test_add_and_get_xp(db):
    # unknown user
    assert await db.get_xp(1) == 0
    assert await db.add_xp(1, "alice", 30) is True
    await db.add_xp(1, "alice", 12)
    assert await db.get_xp(1) == 42


async def test_add_and_get_coins(db):
    assert await db.get_coins(1) == 0
    assert await db.add_coins(1, "alice", 25) is True
    assert await db.get_coins(1) == 25


async def test_xp_ranking_order_and_tiebreak(db):
    await db.add_xp(1, "a", 10)
    await db.add_xp(2, "b", 50)
    await db.add_xp(3, "c", 10)
    # xp 0 -> excluded
    await db.get_or_create_user(4, "zero")
    assert await db.get_xp_ranking() == [(2, "b", 50), (1, "a", 10), (3, "c", 10)]


async def test_gift_coins_success_and_insufficient(db):
    await db.add_coins(1, "a", 10)
    await db.get_or_create_user(2, "b")
    assert await db.gift_coins(1, 2, 4) is True
    assert (await db.get_coins(1), await db.get_coins(2)) == (6, 4)
    assert await db.gift_coins(1, 2, 100) is False
    assert (await db.get_coins(1), await db.get_coins(2)) == (6, 4)


async def test_study_time(db):
    assert await db.get_study_time(1) == 0
    await db.add_study_time(1, "a", 15)
    await db.add_study_time(1, "a", 5)
    assert await db.get_study_time(1) == 20


# ---------- pets ----------
async def test_create_get_rename_and_type(db):
    assert await db.get_pet(5) is None
    await db.create_pet(5, "Rex", "Dog")
    pet = await db.get_pet(5)
    assert pet[1:] == ("Rex", "Dog", 50)
    await db.rename_pet(5, "Max")
    await db.set_pet_type(5, "Cat")
    assert (await db.get_pet(5))[1:3] == ("Max", "Cat")


async def test_create_pet_duplicate_guild_rejected(db):
    await db.create_pet(5, "Rex", "Dog")
    with pytest.raises(Exception):
        await db.create_pet(5, "Other", "Cat")


# ---------- inventory / store ----------
async def test_add_remove_and_list_inventory(db):
    uid = await db.get_or_create_user(1, "a")
    await db.add_item(uid, 1, 2)
     # upsert path
    await db.add_item(uid, 1, 1)
    assert await db.get_inventory(uid) == [("Regular Food", 3, 10)]
    assert await db.remove_item(uid, 1, 2) is True
    # not enough
    assert await db.remove_item(uid, 1, 5) is False
    # never owned
    assert await db.remove_item(uid, 2) is False
    await db.remove_item(uid, 1, 1)
    # qty 0 hidden
    assert await db.get_inventory(uid) == []


async def test_get_item_and_catalog(db):
    assert await db.get_item(999) is None
    assert (await db.get_item(2))[:3] == ("Super Food", 20, 15)
    cat = await db.get_store_catalog()
    assert [r["item_cost"] for r in cat] == [5, 15, 40, 70]


async def test_get_item_hunger(db):
    assert await db.get_item_hunger(3) == 50
    assert await db.get_item_hunger(999) == 0


async def _stock(db, item_id, n):
    async with db.connect() as c:
        await c.execute("UPDATE store SET stock=? WHERE item_id=?", (n, item_id))
        await c.commit()


async def test_purchase_no_item(db):
    assert await db.purchase_item(1, "a", 999) == ("no_item", None)


async def test_purchase_out_of_stock(db):
    assert await db.purchase_item(1, "a", 1) == ("out_of_stock", "Regular Food")


async def test_purchase_no_coins_restores_stock(db):
    await _stock(db, 1, 3)
    assert await db.purchase_item(1, "a", 1) == ("no_coins", ("Regular Food", 5))
    assert (await db.get_item(1))[3] == 3


async def test_purchase_ok(db):
    await _stock(db, 1, 3)
    await db.add_coins(1, "a", 12)
    status, data = await db.purchase_item(1, "a", 1)
    assert status == "ok" and data == ("Regular Food", 5, 7, 2)
    uid = await db.get_or_create_user(1, "a")
    assert await db.get_inventory(uid) == [("Regular Food", 1, 10)]


async def test_restock_within_ranges_and_persisted(db):
    random.seed(1)
    new = await db.restock()
    ranges = {"Regular Food": (6, 10), "Super Food": (2, 7), "Mega Food": (0, 5), "Golden Treat": (0, 2)}
    for name, (lo, hi) in ranges.items():
        assert lo <= new[name] <= hi
    stocks = {i[1]: i[4] for i in await db.get_store_items()}
    assert stocks == new


# ---------- hunger ----------
async def test_get_hunger_no_pet(db):
    assert await db.get_hunger(1) is None
    assert await db.add_hunger(1, 10) is None


async def test_hunger_decays_over_time(db):
    await db.create_pet(1, "Rex", "Dog", hunger=80)
    async with db.connect() as c:
        await c.execute("UPDATE pet SET pet_last_update=? WHERE guild_id='1'", (time.time() - 2 * 3600 - 5,))
        await c.commit()
    # 10/hour * 2h
    assert await db.get_hunger(1) == 60


async def test_hunger_never_below_zero(db):
    await db.create_pet(1, "Rex", "Dog", hunger=5)
    async with db.connect() as c:
        await c.execute("UPDATE pet SET pet_last_update=? WHERE guild_id='1'", (time.time() - 10 * 3600,))
        await c.commit()
    assert await db.get_hunger(1) == 0


async def test_add_hunger_caps_at_max(db):
    await db.create_pet(1, "Rex", "Dog", hunger=90)
    assert await db.add_hunger(1, 50) == 100


async def test_feed_pet_statuses(db):
    assert (await db.feed_pet(1, 1, "a", 1)) == ("no_pet", None)
    await db.create_pet(1, "Rex", "Dog", hunger=100)
    assert (await db.feed_pet(1, 1, "a", 1)) == ("full", None)
    async with db.connect() as c:
        await c.execute("UPDATE pet SET pet_hunger=50 WHERE guild_id='1'")
        await c.commit()
    assert (await db.feed_pet(1, 1, "a", 1)) == ("no_item", "Regular Food")
    uid = await db.get_or_create_user(1, "a")
    await db.add_item(uid, 1)
    assert (await db.feed_pet(1, 1, "a", 1)) == ("ok", ("Regular Food", 60))