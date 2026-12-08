import pytest_asyncio
from unittest.mock import MagicMock, AsyncMock
import createTables, database, TimeTracker


@pytest_asyncio.fixture
async def db(tmp_path, monkeypatch):
    """Fresh, isolated SQLite database for every test."""
    path = tmp_path / "data" / "test.db"
    monkeypatch.setattr(createTables, "DB_PATH", path)
    monkeypatch.setattr(database, "DB_PATH", path)
    await createTables.init_db()
    TimeTracker.TimeTracker.hashmap.clear()
    yield database


def make_interaction(user_id=1, name="alice", display="Alice", guild_id=100):
    i = MagicMock()
    i.guild_id = guild_id
    i.user.id = user_id
    i.user.name = name
    i.user.display_name = display
    i.response.send_message = AsyncMock()
    i.response.defer = AsyncMock()
    i.followup.send = AsyncMock()
    return i


def sent(interaction):
    """(args, kwargs) of the first send_message call."""
    return interaction.response.send_message.call_args