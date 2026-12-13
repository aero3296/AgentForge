from __future__ import annotations

from pathlib import Path

import pytest

from agent_forge.cli.commands import core


# 功能：验证 PID 文件指向存活进程时返回该 PID
# 设计：用临时 PID 文件和 stub 进程检查，隔离操作系统进程状态
def test_running_pid_returns_live_process(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    pid_file = tmp_path / "agentforge-core.pid"
    pid_file.write_text("1234", encoding="utf-8")
    monkeypatch.setattr(core, "_PID_FILE", pid_file)
    monkeypatch.setattr(core, "_process_exists", lambda pid: pid == 1234)

    assert core._running_pid() == 1234
    assert pid_file.exists()


# 功能：验证 PID 已不存在时返回 None 并清理过期文件
# 设计：将进程检查固定为 False，断言返回值和文件副作用
def test_running_pid_removes_stale_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    pid_file = tmp_path / "agentforge-core.pid"
    pid_file.write_text("1234", encoding="utf-8")
    monkeypatch.setattr(core, "_PID_FILE", pid_file)
    monkeypatch.setattr(core, "_process_exists", lambda _pid: False)

    assert core._running_pid() is None
    assert not pid_file.exists()


# 功能：验证损坏的 PID 文件不会导致命令崩溃
# 设计：写入非整数内容，断言按过期状态清理并返回 None
def test_running_pid_removes_invalid_file(tmp_path: Path, monkeypatch: pytest.MonkeyPatch) -> None:
    pid_file = tmp_path / "agentforge-core.pid"
    pid_file.write_text("invalid", encoding="utf-8")
    monkeypatch.setattr(core, "_PID_FILE", pid_file)

    assert core._running_pid() is None
    assert not pid_file.exists()
