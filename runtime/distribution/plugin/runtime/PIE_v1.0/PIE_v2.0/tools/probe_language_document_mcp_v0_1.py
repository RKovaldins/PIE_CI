"""Verify installed translation and the existing HTTP Serena through actual MCP."""
import argparse
import asyncio
import hashlib
import json
import os
from pathlib import Path
import sys

from mcp import ClientSession, StdioServerParameters
from mcp.client.stdio import stdio_client
from mcp.client.streamable_http import streamablehttp_client

V2 = Path(__file__).resolve().parents[1]


def value(response):
    if response.isError:
        raise AssertionError(str(response))
    text = "\n".join(getattr(c, "text", "") for c in response.content)
    try:
        return json.loads(text)
    except ValueError:
        return text


async def probe(bundle, output):
    config = json.loads((bundle / ".mcp.json").read_text(encoding="utf-8"))["mcpServers"]["pie-host-runtime"]
    env = {k: v for k, v in os.environ.items() if k not in {"CODEX_THREAD_ID", "CODEX_CONVERSATION_ID", "CODEX_CHAT_ID"}}
    env.update(config.get("env", {}))
    env["PLUGIN_ROOT"] = str(bundle)
    args = [str((bundle / arg).resolve()) if arg.startswith("./") else arg for arg in config.get("args", [])]
    results = {"schema": "pie-language-document-live-mcp-v0.1", "checks": {}}
    async with stdio_client(StdioServerParameters(command=config["command"], args=args, env=env)) as (read, write):
        async with ClientSession(read, write) as client:
            await client.initialize()
            listing = await client.list_tools()
            assert "pie_translate_packet" in [t.name for t in listing.tools]
            packet = value(await client.call_tool("pie_translate_packet", {"mode": "operation", "query": "distinctio", "source_domain": "Latin", "target_domain": "English"}))
            lexical = packet["translation"]["lexical_candidates"]
            assert lexical["senses"], lexical
            assert packet["authority"] == "RECORDED_NOT_GRADED_NO_COMMIT_AUTHORITY"
            assert all(Path(s["source"]["path"]).resolve().is_relative_to(bundle) for s in lexical["senses"])
            assert all(not r["translation_equality_established"] for r in lexical["related_language_candidates"])
            results["checks"]["installed_lexical_translation"] = {"passed": True, "verdict": lexical["verdict"],
                "sense_ids": [s["id"] for s in lexical["senses"]], "index_sha256": lexical["index_sha256"], "all_sources_inside_installed_bundle": True}
            document = value(await client.call_tool("pie_translate_packet", {"mode": "document", "text": 'Do not run the comparison. bound mācīties distinctio', "source_domain": "natural_language", "target_domain": "PIE"}))
            lattice = document["translation"]
            assert any(t["normalized"] == "mācīties" for t in lattice["atomic_tokens"])
            assert lattice["language_lattice"]["matches"]
            assert not lattice["arbitrary_document_invariant_forced"]
            results["checks"]["installed_unicode_and_lattice"] = {"passed": True, "occurrences": lattice["language_lattice"]["total_matches"], "normalization": "mācīties", "arbitrary_execution_inferred": False}
            status = value(await client.call_tool("pie_status", {}))
            assert status["state"] == "READY", status
            results["checks"]["existing_pie_backend_ready"] = {"passed": True, "pid": status.get("pid"), "core": status["pie_core"]}
    prefix = "PIE_v2.0/Fin/tools/serena_singleton/fixtures/"
    async with streamablehttp_client("http://127.0.0.1:9121/mcp") as (read, write, _):
        async with ClientSession(read, write) as client:
            await client.initialize()
            configuration = value(await client.call_tool("get_current_config", {}))
            assert "Active project: PIE_v1.0" in configuration and "Document packs: pdf, word" in configuration
            results["checks"]["same_shared_serena_project"] = {"passed": True, "endpoint": "http://127.0.0.1:9121/mcp", "document_packs": ["pdf", "word"]}
            pdf = value(await client.call_tool("search_for_pattern", {"relative_path": prefix + "pack_probe.pdf", "substring_pattern": "Valere", "max_answer_chars": 3500}))
            assert pdf[prefix + "pack_probe.pdf"][0]["source_anchor"]["page"] == 1
            results["checks"]["pdf_page_search"] = {"passed": True, "source": pdf["_document_source"]}
            word = value(await client.call_tool("find_symbol", {"relative_path": prefix + "pack_probe.docx", "name_path_pattern": "Paragraph 2", "include_body": True, "max_answer_chars": 3500}))
            assert "mācīties" in word[0]["body"] and word[0]["source_anchor"]["paragraph"] == 2
            results["checks"]["word_paragraph_body"] = {"passed": True, "anchor": word[0]["source_anchor"], "source_sha256": word[0]["source_sha256"]}
            directory = value(await client.call_tool("search_for_pattern", {"relative_path": prefix.rstrip("/"), "substring_pattern": "Valere|Discere", "max_answer_chars": 7000}))
            assert len(directory["document_results"]) == 2, directory
            results["checks"]["bounded_mixed_document_cone"] = {"passed": True, "documents": 2}
            markdown = value(await client.call_tool("get_symbols_overview", {"relative_path": "PIE_v2.0/Fin/tools/serena_singleton/README.md", "max_answer_chars": 4500}))
            assert "Serena" in json.dumps(markdown), markdown
            python = value(await client.call_tool("find_symbol", {"relative_path": "PIE_v2.0/Fin/tools/serena_singleton/serena_runtime_guard.py", "name_path_pattern": "validate_target", "max_answer_chars": 2000}))
            assert "validate_target" in json.dumps(python)
            results["checks"]["existing_python_and_markdown"] = {"passed": True}
            fixture = V2 / "Fin/tools/serena_singleton/fixtures/pack_probe.pdf"
            prior = hashlib.sha256(fixture.read_bytes()).hexdigest()
            edit = await client.call_tool("replace_symbol_body", {"relative_path": prefix + "pack_probe.pdf", "name_path": "Page 1", "body": "must not write"})
            assert edit.isError and "READ_ONLY_DOCUMENT_PACK" in str(edit), edit
            assert hashlib.sha256(fixture.read_bytes()).hexdigest() == prior
            results["checks"]["document_edit_refused_without_mutation"] = {"passed": True}
            root = await client.call_tool("find_symbol", {"relative_path": "", "name_path_pattern": "anything"})
            assert "BIND_SOURCE_TARGET" in str(root)
            results["checks"]["existing_root_guard_preserved"] = {"passed": True}
            candidates = list((V2.parent / "lit/lazy").glob("*.pdf"))
            if candidates:
                existing = candidates[0].relative_to(V2.parent).as_posix()
                real = value(await client.call_tool("find_symbol", {"relative_path": existing, "name_path_pattern": "Page 1", "include_body": True, "max_answer_chars": 10000}))
                assert real and real[0].get("body"), real
                results["checks"]["existing_research_pdf"] = {"passed": True, "source_sha256": real[0]["source_sha256"], "page": real[0]["source_anchor"]["page"], "extracted_characters": len(real[0]["body"])}
    results["passed"] = all(row["passed"] for row in results["checks"].values())
    output.write_text(json.dumps(results, ensure_ascii=False, indent=2) + "\n", encoding="utf-8")
    print(json.dumps({"passed": results["passed"], "checks": len(results["checks"]), "receipt": str(output)}))


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--bundle-root", type=Path, required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    asyncio.run(asyncio.wait_for(probe(args.bundle_root.resolve(), args.output), timeout=240))
