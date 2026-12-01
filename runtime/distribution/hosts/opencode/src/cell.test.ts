/**
 * Behavioural parity test for the active-cell boundary gate.
 *
 * These are the same cases the Python hook enforced
 * (`pie_pre_tool_use_v0_1.py`), plus the `grep`/`glob` members that are specific to
 * this host. Run with:  node --test src/cell.test.ts
 */

import test from "node:test"
import assert from "node:assert/strict"
import { readFileSync } from "node:fs"
import { stripTypeScriptTypes } from "node:module"
import { join } from "node:path"
import { EventEmitter } from "node:events"
import { evaluate, evaluateShell, isBounded, mentionsAdmittedFile, describeBoundary } from "./cell.ts"

// Execute the complete production class with controlled boundary dependencies.
// Only module imports are substituted; its startup/cache/tool methods are not
// copied or rewritten. Node's built-in transformer handles parameter properties.
function sourceModule(name: string): string {
  return stripTypeScriptTypes(readFileSync(new URL(name, import.meta.url), "utf8"), { mode: "transform" })
    .replace(/^import[\s\S]*?from\s*["'][^"']+["'];?\s*/gm, "")
}

const startupBinding = { bundleRoot: "C:/bundle", dataRoot: "C:/opencode", backend: { host: "127.0.0.1", port: 27631, startup_timeout_ms: 1000 } }
const readyOutcome = () => ({ kind: "adopted", status: { state: "READY" }, note: "current" })
function hostWith(ensure: () => Promise<unknown>, calls: string[] = []) {
  class Bridge {
    async callTool(name: string) { calls.push(name); return "actual bridge return" }
    dispose() {}
  }
  const code = sourceModule("./dispatcher.ts").replace("export class PieHost", "return class PieHost")
  const Host = new Function("PieBridge", "describeBoundary", "evaluate", "fetchActive", "ensureBackend", code)(Bridge, () => "", () => ({}), async () => null, ensure)
  return new Host(startupBinding)
}

test("startup rechecks settled readiness after service loss", async () => {
  let calls = 0
  const host = hostWith(async () => { calls++; return readyOutcome() })
  await host.waitForBackend()
  await host.waitForBackend()
  assert.equal(calls, 2)
})

test("startup can recover from a rejected or refused first attempt", async () => {
  for (const failure of ["reject", "refuse"]) {
    let calls = 0
    const host = hostWith(async () => {
      if (++calls === 1) {
        if (failure === "reject") throw new Error("first launch failed")
        return { kind: "refused", note: "first attempt" }
      }
      return readyOutcome()
    })
    if (failure === "reject") await assert.rejects(host.waitForBackend(), /first launch/)
    else assert.equal((await host.waitForBackend()).kind, "refused")
    assert.equal((await host.waitForBackend()).status.state, "READY")
    assert.equal(calls, 2)
  }
})

test("concurrent startup calls share only the in-flight launch", async () => {
  let release!: (value: unknown) => void
  let calls = 0
  const pending = new Promise(resolve => { release = resolve })
  const host = hostWith(async () => { calls++; return pending })
  const first = host.waitForBackend(), second = host.waitForBackend()
  assert.equal(calls, 1)
  release(readyOutcome())
  await Promise.all([first, second])
  await host.waitForBackend()
  assert.equal(calls, 2)
})

test("tool forwarding waits for readiness and never executes on refusal", async () => {
  const calls: string[] = []
  const failed = hostWith(async () => ({ kind: "refused", note: "wrong receiver" }), calls)
  await assert.rejects(failed.callTool("pie_status", {}), /wrong receiver/)
  assert.deepEqual(calls, [])
  const ready = hostWith(async () => readyOutcome(), calls)
  assert.equal(await ready.callTool("pie_status", {}), "actual bridge return")
  assert.deepEqual(calls, ["pie_status"])
})

test("a live endpoint is adopted only for READY exact bundle and receiver state", async () => {
  const code = sourceModule("./backend.ts").replace(/\bexport /g, "") + "\nreturn ensureBackend"
  const correct = { state: "READY", pid: 123, path_bindings: { runtime_root: join(startupBinding.bundleRoot, "runtime", "PIE_v1.0"), run_root: join(startupBinding.dataRoot, "backend"), bundle_sha256: "current" } }
  for (const mutation of [{}, { state: "FAILED" }, { runtime_root: "C:/foreign" }, { run_root: "C:/codex/backend" }, { bundle_sha256: "stale" }]) {
    const live = structuredClone(correct)
    if ("state" in mutation) live.state = mutation.state!
    else Object.assign(live.path_bindings, mutation)
    const ensure = new Function("existsSync", "readFileSync", "spawn", "join", "launcherPath", "fetch", code)(
      () => true, () => JSON.stringify({ content_set_sha256: "current" }),
      () => { throw new Error("must not stop or spawn on an occupied endpoint") }, join, () => "unused",
      async () => ({ ok: true, text: async () => JSON.stringify(live) }))
    assert.equal((await ensure(startupBinding)).kind, Object.keys(mutation).length ? "refused" : "adopted")
  }
})

test("native project contexts coalesce a cold backend start, not its later status", async () => {
  let spawns = 0
  const live = { state: "READY", path_bindings: { runtime_root: join(startupBinding.bundleRoot, "runtime", "PIE_v1.0"), run_root: join(startupBinding.dataRoot, "backend"), bundle_sha256: "current" } }
  const code = sourceModule("./backend.ts").replace(/\bexport /g, "") + "\nreturn ensureBackend"
  const ensure = new Function("existsSync", "readFileSync", "spawn", "join", "launcherPath", "fetch", code)(
    (path: string) => path.endsWith("BUNDLE_MANIFEST.json"),
    () => JSON.stringify({ content_set_sha256: "current" }),
    () => {
      spawns++
      const child = new EventEmitter() as any
      child.stderr = new EventEmitter(); child.stdout = new EventEmitter()
      queueMicrotask(() => child.emit("close", 0))
      return child
    }, join, () => "fixture-launcher",
    async () => ({ ok: spawns > 0, text: async () => JSON.stringify(live) }))
  const first = ensure(startupBinding), second = ensure(structuredClone(startupBinding))
  assert.equal(first, second)
  await Promise.all([first, second])
  assert.equal(spawns, 1)
  await ensure(startupBinding)
  assert.equal(spawns, 1) // fresh status adopted the existing receiver, not another start
})

const ACTIVE = {
  active: true,
  state: "ACTIVE",
  cell_id: "pie-cell::test",
  boundary: {
    active_cell_identity: "pie-cell::test",
    admitted_files: ["PIE_v2.0/Fin/pie_runtime/development_assistant.py", "tools/run_x_v0_1.py"],
  },
}

const IDLE = { active: false, cell_id: "pie-cell::test", state: "CLOSE_CURRENT", boundary: { admitted_files: [] } }

test("no active cell is never gated", () => {
  assert.equal(evaluate("shell", ["rg foo"], null, "shell+tools").deny, false)
  assert.equal(evaluate("shell", ["rg foo"], IDLE, "shell+tools").deny, false)
  assert.equal(evaluate("grep", ["foo"], IDLE, "shell+tools").deny, false)
})

test("an active cell with no admitted files is never gated", () => {
  const empty = { active: true, state: "ACTIVE", boundary: { admitted_files: [] } }
  assert.equal(evaluate("shell", ["rg foo"], empty, "shell+tools").deny, false)
  assert.equal(evaluate("grep", ["foo"], empty, "shell+tools").deny, false)
})

test("state must be ACTIVE, not merely present", () => {
  const pending = { active: true, state: "PENDING", boundary: { admitted_files: ["a.py"] } }
  assert.equal(evaluate("shell", ["rg foo"], pending, "shell+tools").deny, false)
  assert.equal(isBounded(pending), false)
})

test("off disables every member", () => {
  assert.equal(evaluate("shell", ["rg foo"], ACTIVE, "off").deny, false)
  assert.equal(evaluate("grep", ["foo"], ACTIVE, "off").deny, false)
})

test("broad repository search is refused", () => {
  for (const command of ["rg TODO", "grep -rn foo .", "findstr /s foo *.py", "find . -name '*.py'", "Get-ChildItem -Recurse", "gci -Recurse", "Select-String -Path *.py -Pattern x"]) {
    const decision = evaluateShell(command, ACTIVE)
    assert.equal(decision.deny, true, `expected denial for: ${command}`)
    assert.equal(decision.rule, "search")
    assert.match(decision.reason ?? "", /admitted file boundary/)
  }
})

test("broad test execution is refused", () => {
  for (const command of ["pytest", "python -m unittest discover", "cargo test", "go test ./...", "dotnet test", "npm test", "npm run test"]) {
    const decision = evaluateShell(command, ACTIVE)
    assert.equal(decision.deny, true, `expected denial for: ${command}`)
    assert.equal(decision.rule, "test")
  }
})

test("a search that names an admitted file is allowed", () => {
  assert.equal(evaluateShell("rg TODO PIE_v2.0/Fin/pie_runtime/development_assistant.py", ACTIVE).deny, false)
  assert.equal(evaluateShell("pytest tools/run_x_v0_1.py", ACTIVE).deny, false)
})

test("admitted file aliases include the PIE_v2.0 prefix stripped and the dotted module name", () => {
  const admitted = ["PIE_v2.0/Fin/pie_runtime/development_assistant.py"]
  assert.equal(mentionsAdmittedFile("rg Fin/pie_runtime/development_assistant.py", admitted), true)
  assert.equal(mentionsAdmittedFile("python -m fin.pie_runtime.development_assistant", admitted), true)
  assert.equal(mentionsAdmittedFile("rg nothing_here", admitted), false)
  // Carried residue from the Python original: the bare module name
  // `pie_runtime.development_assistant` is NOT an alias, because `_aliases` only
  // emits the dotted form of a fully-qualified declared path. Verified against
  // hooks/pie_pre_tool_use_v0_1.py 2026-10-15.
  assert.equal(mentionsAdmittedFile("python -m pie_runtime.development_assistant", admitted), false)
})

test("matching ignores backslashes and case", () => {
  assert.equal(mentionsAdmittedFile("type PIE_V2.0\\FIN\\pie_runtime\\DEVELOPMENT_ASSISTANT.PY", ["PIE_v2.0/Fin/pie_runtime/development_assistant.py"]), true)
})

test("grep and glob tools are refused only in shell+tools mode", () => {
  const decision = evaluate("grep", ["def route_task"], ACTIVE, "shell+tools")
  assert.equal(decision.deny, true)
  assert.equal(decision.rule, "repo-tool")
  assert.match(decision.reason ?? "", /Admitted files/i)
  assert.equal(evaluate("glob", ["**/*.py"], ACTIVE, "shell+tools").deny, true)
  assert.equal(evaluate("grep", ["def route_task"], ACTIVE, "shell").deny, false)
})

test("grep naming an admitted file is allowed", () => {
  assert.equal(evaluate("grep", ["PIE_v2.0/Fin/pie_runtime/development_assistant.py"], ACTIVE, "shell+tools").deny, false)
})

test("read, edit and write are never policed", () => {
  for (const action of ["read", "edit", "write", "patch", "webfetch", "websearch"]) {
    assert.equal(evaluate(action, ["PIE_v2.0/Fin/pie_runtime/development_assistant.py"], ACTIVE, "shell+tools").deny, false, action)
  }
})

test("describeBoundary reports the cell", () => {
  const text = describeBoundary(ACTIVE)
  assert.match(text, /pie-cell::test/)
  assert.match(text, /admitted_files=2/)
  assert.equal(describeBoundary(null), "PIE active cell unavailable")
})
