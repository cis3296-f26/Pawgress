import asyncio
from unittest.mock import AsyncMock, MagicMock
import discord
import pytest
from discord import app_commands

from conftest import make_interaction, sent
import commands.help as help_mod
import commands.pet as pet_mod
import commands.store as store_mod
import commands.user as user_mod
import commands.study as study_mod
import HungerMonitor as hm_mod
import techniques


def _http(exc):
    return exc(MagicMock(status=403, reason="x"), "msg")


# ================= help =================
async def test_help_lists_every_command():
    cog, i = help_mod.help(MagicMock()), make_interaction()
    await cog.help.callback(cog, i)
    embed = sent(i).kwargs["embed"]
    text = " ".join(f.value for f in embed.fields)
    for cmd in ["/pet_rename", "/pet_feed", "/study_start", "/store_buy", "/user_gift", "/user_leaderboard"]:
        assert cmd in text


# ================= pet helpers =================
@pytest.mark.parametrize("h,lvl", [(0, 0), (24, 0), (25, 1), (49, 1), (50, 2), (74, 2), (75, 3), (100, 3)])
def test_hunger_level(h, lvl):
    assert pet_mod.hunger_level(h) == lvl


def test_hunger_reaction_every_food_and_level():
    for food in (1, 2, 3, 4):
        for h in (0, 30, 60, 90):
            assert pet_mod.hunger_reaction(food, h) in pet_mod.FOOD_REACTIONS[food]


# ================= pet cog =================
@pytest.fixture
def pets(db, monkeypatch):
    cog = pet_mod.Pets(MagicMock())
    fake = MagicMock()
    fake.display.return_value = "img.png"
    fake.display_pet_card.return_value = __import__("io").BytesIO(b"png")
    monkeypatch.setattr(pet_mod.Pets, "disp", fake)
    return cog


async def test_rename_pet(pets, db):
    i = make_interaction()
    await pets.rename_pet.callback(pets, i, "Max")
    assert sent(i).args[0] == "Pet not found."
    await db.create_pet(100, "Rex", "Dog")
    i = make_interaction()
    await pets.rename_pet.callback(pets, i, "Max")
    assert "Max" in sent(i).args[0] and (await db.get_pet(100))[1] == "Max"


async def test_change_pet(pets, db):
    i = make_interaction()
    await pets.change_pet.callback(pets, i, app_commands.Choice(name="Cat", value="Cat"))
    assert sent(i).args[0] == "Pet not found."
    await db.create_pet(100, "Rex", "Dog")
    i = make_interaction()
    await pets.change_pet.callback(pets, i, app_commands.Choice(name="Cat", value="Cat"))
    assert (await db.get_pet(100))[2] == "Cat"


async def test_pet_display(pets, db):
    i = make_interaction()
    await pets.pet_display.callback(pets, i)
    assert sent(i).args[0] == "Pet not found."
    await db.create_pet(100, "Rex", "Dog")
    i = make_interaction()
    await pets.pet_display.callback(pets, i)
    kw = sent(i).kwargs
    assert kw["embed"].image.url == "attachment://pet_card.png" and kw["file"].filename == "pet_card.png"


async def test_pet_channel(pets, db):
    await db.create_pet(100, "Rex", "Dog")
    ch = MagicMock(id=777, mention="<#777>")
    i = make_interaction()
    await pets.pet_channel.callback(pets, i, ch)
    assert await db.get_alert_channel(100) == 777
    assert "<#777>" in sent(i).args[0]


async def _feed_setup(db, hunger=50, qty=1, xp_leader=True):
    await db.create_pet(100, "Rex", "Dog", hunger=hunger)
    uid = await db.get_or_create_user(1, "alice")
    if qty:
        await db.add_item(uid, 1, qty)
    if xp_leader:
        await db.add_xp(2, "bob", 999)
    return uid


async def test_feed_no_pet(pets, db):
    i = make_interaction()
    await pets.pet_feed.callback(pets, i, 1)
    assert sent(i).args[0] == "Pet not found."


async def test_feed_unknown_item(pets, db):
    await db.create_pet(100, "Rex", "Dog")
    i = make_interaction()
    await pets.pet_feed.callback(pets, i, 99)
    assert "doesn't exist" in sent(i).args[0]


async def test_feed_when_full(pets, db):
    await _feed_setup(db, hunger=100)
    i = make_interaction()
    await pets.pet_feed.callback(pets, i, 1)
    assert "already full" in sent(i).args[0]


async def test_feed_without_item(pets, db):
    await _feed_setup(db, qty=0)
    i = make_interaction()
    await pets.pet_feed.callback(pets, i, 1)
    assert "don't have any" in sent(i).args[0]


async def test_feed_success_awards_xp_no_leader_change(pets, db):
    uid = await _feed_setup(db)
    i = make_interaction()
    await pets.pet_feed.callback(pets, i, 1)
    assert "fed Rex" in sent(i).kwargs["embed"].fields[0].name
    assert await db.get_xp(1) == 10 and await db.get_inventory(uid) == []
    i.followup.send.assert_not_awaited()


async def test_feed_success_announces_new_leader(pets, db):
    await _feed_setup(db, xp_leader=False)
    # alice's +10 overtakes bob
    await db.add_xp(2, "bob", 5)
    i = make_interaction()
    await pets.pet_feed.callback(pets, i, 1)
    assert "<@1> has taken first place from <@2>" in i.followup.send.call_args.args[0]


# ================= store cog =================
@pytest.fixture
def store(db):
    return store_mod.Store(MagicMock())


async def test_store_catalog_lists_items(store, db):
    i = make_interaction()
    await store.store_catalog.callback(store, i)
    fields = sent(i).kwargs["embed"].fields
    assert len(fields) == 4 and "Out of stock" in fields[0].value
    async with db.connect() as c:
        await c.execute("UPDATE store SET stock=4 WHERE item_id=1"); await c.commit()
    i = make_interaction()
    await store.store_catalog.callback(store, i)
    assert "**4** left" in sent(i).kwargs["embed"].fields[0].value


async def test_store_catalog_empty(store, db):
    async with db.connect() as c:
        await c.execute("DELETE FROM store"); await c.commit()
    i = make_interaction()
    await store.store_catalog.callback(store, i)
    assert "empty" in sent(i).args[0]


async def test_store_buy_all_outcomes(store, db):
    i = make_interaction(); await store.store_buy.callback(store, i, 99)
    assert "doesn't exist" in sent(i).args[0]
    i = make_interaction(); await store.store_buy.callback(store, i, 1)
    assert "out of stock" in sent(i).args[0]
    async with db.connect() as c:
        await c.execute("UPDATE store SET stock=2"); await c.commit()
    i = make_interaction(); await store.store_buy.callback(store, i, 1)
    assert "enough coins" in sent(i).args[0]
    await db.add_coins(1, "alice", 20)
    i = make_interaction(); await store.store_buy.callback(store, i, 1)
    assert "bought **Regular Food** for 5 coins" in sent(i).args[0]


async def test_store_buy_autocomplete(store, db):
    r = await store.store_buy_autocomplete(make_interaction(), "golden")
    assert r[0].name == "Golden Treat - 70 coins (sold out)"
    async with db.connect() as c:
        await c.execute("UPDATE store SET stock=3 WHERE item_id=4"); await c.commit()
    r = await store.store_buy_autocomplete(make_interaction(), "golden")
    assert "3 left" in r[0].name


async def test_restock_loop_first_run_is_silent(store, db):
    await db.create_pet(1, "Rex", "Dog"); await db.set_alert_channel(1, 10)
    ch = MagicMock(send=AsyncMock()); store.bot.get_channel.return_value = ch
    await store.restock_loop()
    ch.send.assert_not_awaited()
    # but stock was refreshed
    assert any(i[4] > 0 for i in await db.get_store_items())


async def test_restock_loop_broadcasts(store, db):
    await db.create_pet(1, "A", "Dog"); await db.set_alert_channel(1, 10)
    await db.create_pet(2, "B", "Cat"); await db.set_alert_channel(2, 20)
    await db.create_pet(3, "C", "Cat"); await db.set_alert_channel(3, 30)
    good, denied = MagicMock(send=AsyncMock()), MagicMock(send=AsyncMock(side_effect=_http(discord.Forbidden)))
    store.bot.get_channel.side_effect = lambda cid: {10: good, 20: None, 30: denied}[cid]
    store.restock_loop._current_loop = 1
    await store.restock_loop()
    good.send.assert_awaited_once()
    assert good.send.call_args.kwargs["embed"].title == "The store has been restocked!"
    denied.send.assert_awaited_once()


async def test_store_cog_load_unload_and_before_loop(store):
    store.bot.wait_until_ready = AsyncMock()
    await store.cog_load()
    assert store.restock_loop.is_running()
    await store.before_restock_loop()
    store.bot.wait_until_ready.assert_awaited()
    await store.cog_unload()
    await asyncio.sleep(0)


# ================= user cog =================
@pytest.fixture
def usercog(db):
    return user_mod.User(MagicMock())


async def test_gift_rejects_nonpositive(usercog):
    i = make_interaction()
    await usercog.gift_coins.callback(usercog, i, MagicMock(id=2), 0)
    assert "less than 1" in sent(i).args[0]


async def test_gift_success_and_insufficient(usercog, db):
    await db.add_coins(1, "alice", 10); await db.get_or_create_user(2, "bob")
    bob = MagicMock(id=2, mention="@bob")
    i = make_interaction()
    await usercog.gift_coins.callback(usercog, i, bob, 6)
    assert "gifted **6** coins" in sent(i).args[0]
    i = make_interaction()
    await usercog.gift_coins.callback(usercog, i, bob, 6)
    assert "Too few" in sent(i).args[0]


async def test_user_info(usercog, db):
    uid = await db.get_or_create_user(1, "alice")
    await db.add_item(uid, 2, 3); await db.add_coins(1, "alice", 9); await db.add_xp(1, "alice", 4)
    i = make_interaction()
    await usercog.user_info.callback(usercog, i)
    fields = sent(i).kwargs["embed"].fields
    assert fields[0].name == "Super Food" and "3" in fields[0].value
    assert "9 coins" in fields[-1].value and "4 XP" in fields[-1].value


def test_build_embed():
    board = [(1, 1, "A", 50), (2, 2, "B", 20), (4, 4, "D", 1)]
    e = user_mod.build_embed(board, "Rex")
    assert "🥇 **A**: 50 XP" in e.description and "`#4`" in e.description
    assert "Rex" in e.footer.text
    assert user_mod.build_embed(board).footer.text is None


async def test_get_guild_leaderboard_member_resolution_and_limit(db):
    for n in range(1, 6):
        await db.add_xp(n, f"u{n}", 100 - n)
    guild = MagicMock()
    members = {1: MagicMock(display_name="One")}
    guild.get_member.side_effect = lambda d: members.get(d)

    async def fetch(d):
        if d == 2: raise _http(discord.NotFound)
        if d == 3: raise _http(discord.HTTPException)
        return MagicMock(display_name=f"F{d}")
    guild.fetch_member = fetch
    board = await user_mod.get_guild_leaderboard(guild, limit=2)
    # 2 and 3 skipped, limit honoured
    assert board == [(1, 1, "One", 99), (2, 4, "F4", 96)]


async def test_leaderboard_command(usercog, db):
    i = make_interaction(); i.guild = MagicMock()
    await usercog.leaderboard.callback(usercog, i)
    assert "Nobody has any XP" in i.followup.send.call_args.args[0]
    await db.add_xp(1, "alice", 5); await db.create_pet(100, "Rex", "Dog")
    i = make_interaction(); i.guild = MagicMock()
    i.guild.get_member.return_value = MagicMock(display_name="Alice")
    await usercog.leaderboard.callback(usercog, i)
    assert "Rex" in i.followup.send.call_args.kwargs["embed"].footer.text


async def test_leaderboard_command_without_pet(usercog, db):
    await db.add_xp(1, "alice", 5)
    i = make_interaction(); i.guild = MagicMock()
    i.guild.get_member.return_value = MagicMock(display_name="Alice")
    await usercog.leaderboard.callback(usercog, i)
    assert i.followup.send.call_args.kwargs["embed"].footer.text is None


async def test_daily_leaderboard_branches(usercog, db):
    await db.add_xp(1, "alice", 5)
    for g, ch in ((1, None), (2, 20), (3, 30), (4, 40), (5, 50)):
        await db.create_pet(g, f"P{g}", "Dog")
        if ch: await db.set_alert_channel(g, ch)
    ok = MagicMock(send=AsyncMock())
    denied = MagicMock(send=AsyncMock(side_effect=_http(discord.Forbidden)))
    guilds = {2: None, 3: MagicMock(), 4: MagicMock(), 5: MagicMock()}
    for g in (3, 4, 5):
        guilds[g].get_member.return_value = MagicMock(display_name="Alice")
    chans = {20: MagicMock(), 30: None, 40: ok, 50: denied}
    usercog.bot.get_guild.side_effect = lambda g: guilds.get(g)
    usercog.bot.get_channel.side_effect = lambda c: chans.get(c)
    await usercog.daily_leaderboard()
    ok.send.assert_awaited_once(); denied.send.assert_awaited_once()


async def test_daily_leaderboard_skips_empty_board(usercog, db):
    await db.create_pet(1, "P", "Dog"); await db.set_alert_channel(1, 10)
    ch = MagicMock(send=AsyncMock())
    usercog.bot.get_guild.return_value = MagicMock(); usercog.bot.get_channel.return_value = ch
    await usercog.daily_leaderboard()
    ch.send.assert_not_awaited()


async def test_user_cog_load_unload(usercog):
    usercog.bot.wait_until_ready = AsyncMock()
    await usercog.cog_load()
    assert usercog.daily_leaderboard.is_running()
    await usercog.before_daily_leaderboard()
    await usercog.cog_unload()
    await asyncio.sleep(0)


# ================= study cog =================
@pytest.fixture
def studycog(db):
    return study_mod.study(MagicMock())


async def test_study_info(studycog):
    i = make_interaction()
    await studycog.study_info.callback(studycog, i)
    assert sent(i).kwargs["ephemeral"] is True and len(sent(i).kwargs["embed"].fields) == 3


async def test_study_start_stop_flow(studycog, db):
    await db.create_pet(100, "Rex", "Dog")
    i = make_interaction(); i.channel = MagicMock(send=AsyncMock())
    await studycog.start.callback(studycog, i, app_commands.Choice(name="Pomodoro", value="pomodoro"))
    assert "Pomodoro Study Method" in sent(i).args[0] and 1 in studycog.sessions
    i = make_interaction()
    await studycog.stop.callback(studycog, i)
    assert "Timer stopped" in sent(i).args[0] and 1 not in studycog.sessions


async def test_study_stop_without_session_or_pet(studycog, db):
    i = make_interaction(); await studycog.stop.callback(studycog, i)
    assert sent(i).args[0] == "Pet not found."
    await db.create_pet(100, "Rex", "Dog")
    i = make_interaction(); await studycog.stop.callback(studycog, i)
    assert "No timer" in sent(i).args[0]


def test_techniques_mapping():
    assert study_mod.TECHNIQUES["freeflow"] is techniques.FLOWTIME


# ================= hunger monitor =================
@pytest.fixture
def monitor(db):
    return hm_mod.HungerMonitor(MagicMock())


def _guild(gid, channel):
    g = MagicMock(); g.id = gid; g.name = f"g{gid}"; g.get_channel.return_value = channel
    return g


@pytest.mark.parametrize("hunger,key", [(0, 0), (20, 1), (25, 1), (40, 2), (50, 2)])
async def test_monitor_alerts_each_state(monitor, db, hunger, key):
    await db.create_pet(1, "Rex", "Dog", hunger=hunger); await db.set_alert_channel(1, 10)
    ch = MagicMock(send=AsyncMock()); monitor.bot.guilds = [_guild(1, ch)]
    await monitor.check_hunger()
    assert monitor.hunger_status[key] in ch.send.call_args.args[0]


async def test_monitor_silent_when_fed_and_deduplicates(monitor, db):
    await db.create_pet(1, "Rex", "Dog", hunger=90); await db.set_alert_channel(1, 10)
    ch = MagicMock(send=AsyncMock()); monitor.bot.guilds = [_guild(1, ch)]
    await monitor.check_hunger()
    ch.send.assert_not_awaited()
    async with db.connect() as c:
        await c.execute("UPDATE pet SET pet_hunger=10"); await c.commit()
    await monitor.check_hunger(); await monitor.check_hunger()
    # same state not repeated
    assert ch.send.await_count == 1


async def test_monitor_skips_missing_pet_channel_or_discord_channel(monitor, db):
    # no channel configured
    await db.create_pet(2, "NoChan", "Dog", hunger=0)
    await db.create_pet(3, "GhostChan", "Dog", hunger=0); await db.set_alert_channel(3, 33)
    monitor.bot.guilds = [_guild(1, MagicMock()), _guild(2, MagicMock(send=AsyncMock())), _guild(3, None)]
    # must not raise
    await monitor.check_hunger()
    assert monitor.hunger_alerted == {}


async def test_monitor_load_unload(monitor):
    monitor.bot.wait_until_ready = AsyncMock()
    await monitor.cog_load()
    assert monitor.check_hunger.is_running()
    await monitor.before_check_hunger()
    await monitor.cog_unload()
    await asyncio.sleep(0)


# ================= setup() entry points =================
@pytest.mark.parametrize("mod", [help_mod, pet_mod, store_mod, user_mod, study_mod, hm_mod])
async def test_setup_registers_cog(mod):
    bot = MagicMock(add_cog=AsyncMock())
    await mod.setup(bot)
    bot.add_cog.assert_awaited_once()