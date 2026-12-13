from __future__ import annotations

import asyncio
import os
import socket
import subprocess
import sys
import time
from collections.abc import AsyncGenerator

import pytest


# 分配一个当前未占用的本地 TCP 端口
@pytest.fixture
def free_port() -> int:
    with socket.socket(socket.AF_INET, socket.SOCK_STREAM) as s:
        s.bind(("127.0.0.1", 0))
        port = s.getsockname()[1]
    return port  # socket released; daemon can bind to this port


# 启动临时 Core daemon，等待就绪后交给集成测试并在结束时回收
@pytest.fixture
async def running_daemon(free_port: int) -> AsyncGenerator[subprocess.Popen[bytes], None]:
    env = os.environ.copy()
    env.setdefault("ANTHROPIC_API_KEY", "test-dummy-key")
    env["AGENTFORGE_PORT"] = str(free_port)
    env["AGENTFORGE_LOG_FILE"] = ""
    env["AGENTFORGE_LOG_LEVEL"] = "WARNING"

    proc = subprocess.Popen(
        [sys.executable, "-m", "agent_forge.core"],
        env=env,
        stdout=subprocess.DEVNULL,
        stderr=subprocess.PIPE,
    )

    deadline = time.monotonic() + 10.0
    while time.monotonic() < deadline:
        if proc.poll() is not None:
            _, stderr = proc.communicate()
            detail = stderr.decode(errors="replace").strip()
            pytest.fail(f"Daemon exited during startup (code={proc.returncode}): {detail}")
        await asyncio.sleep(0.05)
        try:
            _reader, writer = await asyncio.open_connection("127.0.0.1", free_port)
            writer.close()
            await writer.wait_closed()
            break
        except (ConnectionRefusedError, OSError):
            pass
    else:
        proc.terminate()
        _, stderr = proc.communicate()
        detail = stderr.decode(errors="replace").strip()
        pytest.fail(f"Daemon did not start within 10 seconds: {detail}")

    yield proc

    proc.terminate()
    try:
        proc.wait(timeout=2)
    except subprocess.TimeoutExpired:
        proc.kill()
        proc.wait()
