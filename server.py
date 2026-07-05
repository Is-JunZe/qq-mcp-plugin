#!/usr/bin/env python3
"""QQ MCP Server — exposes QQ messaging as Claude Code tools via Windows UI automation.

Requirements:
    - Windows OS
    - QQ (desktop) installed and logged in
    - Python 3.10+
    - pip install mcp pywinauto
"""

import sys
import time
import subprocess
import asyncio

from mcp.server import Server
from mcp.server.stdio import stdio_server
import mcp.types as types

server = Server("qq-automation")


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _find_qq_window():
    """Locate the QQ main window via Windows UIA (pywinauto).

    Returns a ``pywinauto`` window handle or ``None`` if QQ isn't running.
    """
    try:
        from pywinauto import Desktop

        desktop = Desktop(backend="uia")
        for w in desktop.windows():
            title = w.window_text()
            if title and title.strip() == "QQ":
                return w
    except Exception:
        pass
    return None


def _send_qq_message(friend: str, message: str) -> str:
    """Core: send a QQ message via keyboard automation.

    1. Focus the QQ main window.
    2. ``Ctrl+F`` to open search, type the friend's nickname, press Enter.
    3. Copy *message* to clipboard.
    4. ``Ctrl+V`` + Enter to send.
    """
    from pywinauto.keyboard import send_keys

    qq = _find_qq_window()
    if not qq:
        return "ERROR: QQ 窗口未找到，请确认 QQ 已登录并运行"

    # 1. Focus QQ
    qq.set_focus()
    time.sleep(0.3)

    # 2. Open search (Ctrl+F), clear it, type friend name, confirm
    send_keys("^f")
    time.sleep(0.3)
    send_keys("^a")
    time.sleep(0.1)
    send_keys(friend)
    time.sleep(0.8)
    send_keys("{ENTER}")
    time.sleep(0.5)

    # 3. Copy message → paste → send
    subprocess.run("clip.exe", input=message.encode("utf-16-le"))
    time.sleep(0.2)
    send_keys("^v")
    time.sleep(0.2)
    send_keys("{ENTER}")

    return f"已发送给 '{friend}': {message}"


# ---------------------------------------------------------------------------
# MCP tool definitions
# ---------------------------------------------------------------------------

@server.list_tools()
async def list_tools():
    return [
        types.Tool(
            name="qq_send_message",
            description="发送消息给 QQ 好友。在 QQ 已登录的情况下，自动搜索好友并发送消息。",
            inputSchema={
                "type": "object",
                "properties": {
                    "friend": {
                        "type": "string",
                        "description": "QQ 好友的昵称（支持模糊匹配）",
                    },
                    "message": {
                        "type": "string",
                        "description": "要发送的消息内容",
                    },
                },
                "required": ["friend", "message"],
            },
        ),
        types.Tool(
            name="qq_check_status",
            description="检查 QQ 是否在线，自动化功能是否可用",
            inputSchema={
                "type": "object",
                "properties": {},
            },
        ),
    ]


@server.call_tool()
async def call_tool(name: str, arguments: dict):
    if name == "qq_send_message":
        result = _send_qq_message(arguments["friend"], arguments["message"])
        return [types.TextContent(type="text", text=result)]

    if name == "qq_check_status":
        qq = _find_qq_window()
        if qq:
            return [types.TextContent(type="text", text="QQ 在线，自动化功能正常。")]
        return [
            types.TextContent(
                type="text",
                text="QQ 未运行或窗口未找到。请确认 QQ 已登录。",
            )
        ]

    return [types.TextContent(type="text", text=f"Unknown tool: {name}")]


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

def main():
    """Run the QQ MCP server over stdio (single-process)."""
    async def _run():
        async with stdio_server() as (read_stream, write_stream):
            await server.run(
                read_stream, write_stream, server.create_initialization_options()
            )

    asyncio.run(_run())


if __name__ == "__main__":
    main()
