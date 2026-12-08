import asyncio, time
from types import SimpleNamespace
from unittest.mock import AsyncMock, MagicMock
import pytest
import techniques
from TimeTracker import TimeTracker


# ---------- techniques ----------
def test_base_technique_schedule_not_implemented():
    with pytest.raises(NotImplementedError):
        techniques.StudyTechnique().schedule()


def test_pomodoro_pattern():
    it = techniques.POMODORO.schedule()
    got = [next(it) for _ in range(9)]
    assert got[0] == ("Focus", 1500) and got[1] == ("Break", 300)
    assert got[7] == ("Break", 900)
    # cycles
    assert got[8] == ("Focus", 1500)


def test_ninety_min_block_pattern():
    it = techniques.NINETY_MIN_BLOCK.schedule()
    assert [next(it) for _ in range(3)] == [("Focus", 5400), ("Break", 1200), ("Focus", 5400)]


def test_flowtime_single_open_ended_focus():
    assert list(techniques.FLOWTIME.schedule()) == [("Focus", None)]


# ---------- TimeTracker ----------
async def test_timer_start_stop_cycle(db):
    t = TimeTracker()
    # new user
    assert t.timer_start(1) == 0
    assert t.is_running(1)
    # already running
    assert t.timer_start(1) == 1
    t.hashmap["1"] = (0, time.time() - 600)
    assert await t.timer_stop(1, "a") == 0
    assert not t.is_running(1)
    # 600s // 120
    assert await db.get_coins(1) == 5
    # restart after stop
    assert t.timer_start(1) == 0


async def test_timer_stop_errors(db):
    t = TimeTracker()
    # unknown user
    assert await t.timer_stop(9, "x") == 2
    t.timer_start(1)
    t.hashmap["1"] = (0, 0)
    # user not running
    assert await t.timer_stop(1, "a") == 1


def test_get_time_and_seconds(db):
    t = TimeTracker()
    # user not running
    assert "over" in t.get_time(1)
    assert t.get_seconds(1) == 0
    assert not t.is_running(1)
    t.hashmap["1"] = (125, 0)
    assert t.get_time(1) == "2 minutes"
    assert t.get_seconds(1) == 125


# ---------- StudySession ----------
def _user():
    return SimpleNamespace(id=1, name="alice", mention="<@1>")


async def test_flowtime_session_runs_and_returns(db):
    tracker, channel = TimeTracker(), MagicMock(send=AsyncMock())
    s = techniques.StudySession(_user(), channel, techniques.FLOWTIME, tracker)
    s.start()
    await s._task
    assert tracker.is_running(1)
    channel.send.assert_not_awaited()


async def test_pomodoro_session_announces_phases(db, monkeypatch):
    sleep = AsyncMock(side_effect=[None, None, asyncio.CancelledError()])
    monkeypatch.setattr(techniques, "asyncio", SimpleNamespace(sleep=sleep, create_task=asyncio.create_task))
    tracker, channel = TimeTracker(), MagicMock(send=AsyncMock())
    s = techniques.StudySession(_user(), channel, techniques.POMODORO, tracker)
    with pytest.raises(asyncio.CancelledError):
        await s.run()
    msgs = [c.args[0] for c in channel.send.await_args_list]
    assert msgs == ["<@1> Break time for 5 minutes.", "<@1> Focus time for 25 minutes."]


async def test_session_stop_reports_minutes(db):
    tracker, channel = TimeTracker(), MagicMock(send=AsyncMock())
    s = techniques.StudySession(_user(), channel, techniques.POMODORO, tracker)
    s.start()
    # let task begin and start the timer
    await asyncio.sleep(0)
    tracker.hashmap["1"] = (0, time.time() - 600)
    assert await s.stop() == 10


async def test_session_stop_when_not_running(db):
    s = techniques.StudySession(_user(), MagicMock(), techniques.FLOWTIME, TimeTracker())
    assert await s.stop() == 0