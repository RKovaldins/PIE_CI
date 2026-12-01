import asyncio
import json
from mcp import ClientSession
from mcp.client.streamable_http import streamablehttp_client

async def check_client(label):
    async with streamablehttp_client("http://127.0.0.1:9121/mcp") as (reader, writer, session_id):
        async with ClientSession(reader, writer) as client:
            initialized = await client.initialize()
            listing = await client.list_tools()
            report = {"client": label, "server": initialized.serverInfo.name,
                    "session_id": session_id(), "tool_count": len(listing.tools),
                    "has_find_symbol": any(t.name == "find_symbol" for t in listing.tools)}
            if label == "A":
                rejected = await client.call_tool("find_symbol", {"name_path_pattern": "validate_target", "relative_path": ""})
                rejected_text = "\n".join(getattr(c, "text", "") for c in rejected.content)
                assert "BIND_SOURCE_TARGET" in rejected_text, rejected_text
                exact = await client.call_tool("find_symbol", {
                    "name_path_pattern": "validate_target",
                    "relative_path": "PIE_v2.0/Fin/tools/serena_singleton/serena_runtime_guard.py",
                    "include_body": False, "max_answer_chars": 2000})
                exact_text = "\n".join(getattr(c, "text", "") for c in exact.content)
                assert "validate_target" in exact_text and not exact.isError, exact_text
                report.update(root_query_rejected=True, exact_file_query_succeeded=True)
            return report

async def main():
    results = await asyncio.gather(check_client("A"), check_client("B"))
    assert all(r["has_find_symbol"] for r in results), results
    assert results[0]["session_id"] != results[1]["session_id"], results
    print(json.dumps({"two_clients_connected": True, "clients": results}))

if __name__ == "__main__":
    asyncio.run(asyncio.wait_for(main(), timeout=100))
