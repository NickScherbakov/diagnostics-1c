"""Reproduce an MCP HTTP session lifecycle in memory. No 1C instance or listener."""
import asyncio
import logging

import httpx
from mcp.server.fastmcp import FastMCP


VERSION = "2025-03-26"
SID = "Mcp-Session-Id"
ACCEPT = "application/json, text/event-stream"


async def run():
    # The SDK may log session identifiers. Print the observed HTTP status only.
    server = FastMCP("example-1c", json_response=True, log_level="ERROR")
    logging.disable(logging.CRITICAL)

    @server.tool()
    def list_documents() -> list[str]:
        """Return two fixed training names."""
        return ["ЗаказКлиента", "РеализацияТоваровУслуг"]

    app = server.streamable_http_app()
    transport = httpx.ASGITransport(app=app)
    async with server.session_manager.run(), httpx.AsyncClient(
        base_url="http://127.0.0.1:8000", transport=transport, trust_env=False,
        headers={"Accept": ACCEPT}, follow_redirects=False,
    ) as client:
        seq = 0

        async def step(name, code, method, *, sid=None, params=None):
            nonlocal seq
            kwargs = {"headers": {SID: sid} if sid is not None else {}}
            if method == "DELETE":
                response = await client.delete("/mcp", **kwargs)
            else:
                msg = {"jsonrpc": "2.0", "method": method}
                if not method.startswith("notifications/"):
                    seq += 1
                    msg["id"] = seq
                if params is not None:
                    msg["params"] = params
                response = await client.post("/mcp", json=msg, **kwargs)
            if response.status_code != code:
                raise RuntimeError(f"{name} expected {code}, got {response.status_code}")
            print(f"{code}  {name}")
            return response

        async def start(label):
            init = await step(f"initialize {label}", 200, "initialize", params={
                "protocolVersion": VERSION, "capabilities": {},
                "clientInfo": {"name": "example", "version": "1"},
            })
            if init.json()["result"]["protocolVersion"] != VERSION:
                raise RuntimeError("Unexpected protocol version")
            sid = init.headers.get(SID)
            if not sid:
                raise RuntimeError("Expected the session-enabled test server")
            await step(f"initialized {label}", 202, "notifications/initialized", sid=sid)
            tools = await step(f"tools/list {label}", 200, "tools/list", sid=sid)
            if [t["name"] for t in tools.json()["result"]["tools"]] != ["list_documents"]:
                raise RuntimeError("Unexpected tool list")
            return sid

        old = await start("A")
        await step("tools/list without header", 400, "tools/list")
        await step("end A", 200, "DELETE", sid=old)
        await step("tools/list after end A", 404, "tools/list", sid=old)
        current = await start("B")
        if old == current:
            raise RuntimeError("Expected a new session")
        await step("end B", 200, "DELETE", sid=current)


if __name__ == "__main__":
    asyncio.run(run())
