"""One MCP tool, a fixed XML fixture and a local stdio client. No 1C connection."""
import asyncio
import json
from pathlib import Path
import sys

from mcp import Client, StdioServerParameters
from mcp.server import MCPServer
from scope_check import SAMPLE, scopes, verify

server = MCPServer("1C XML field scope")


@server.tool()
def document_fields(include_nested: bool = False) -> dict[str, object]:
    """Учебный документ. include_nested=True намеренно показывает ошибку."""
    return scopes(SAMPLE.read_bytes(), include_nested=include_nested)


async def check():
    params = StdioServerParameters(
        command=sys.executable,
        args=["-X", "utf8", "-B", str(Path(__file__).resolve()), "--serve"],
    )
    async with Client(params) as client:
        for flag in (True, False):
            reply = await client.call_tool("document_fields", {"include_nested": flag})
            if reply.is_error:
                raise RuntimeError(reply.content)
            data = reply.structured_content
            print(json.dumps(data, ensure_ascii=False))
            if flag:
                if data.get("Шапка") != ["СкладПолучатель", "Склад"]:
                    raise ValueError("Учебный пример не воспроизвёл ошибку обхода")
            else:
                verify(data)
    print("Проверено через MCP. Склад найден только в строках Товары.")


if __name__ == "__main__":
    if sys.argv[1:] == ["--serve"]:
        server.run(transport="stdio")
    elif not sys.argv[1:]:
        asyncio.run(check())
    else:
        raise SystemExit("Запустите demo_mcp.py без аргументов")
