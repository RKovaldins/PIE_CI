/**
 * Resident PIE backend supervision.
 *
 * The backend is a long-lived HTTP service owned by whoever started it. This module
 * never claims ownership it does not hold. Order of business, mirroring
 * `codex_plugin_pie_host_v0_1/hooks/pie_session_start_v0_1.py`:
 *
 *   1. adopt a READY endpoint on the exact receiver bundle/state;
 *   2. if the endpoint is ours by recorded ownership, stop and restart it;
 *   3. if the endpoint is foreign, refuse to touch it and report.
 *
 * Codex and OpenCode have separate ports and histories. Several native project
 * contexts can load this adapter; they share only an in-flight readiness attempt
 * for the same endpoint/store, never a permanent readiness verdict.
 */

import { existsSync, readFileSync } from "node:fs"
import { spawn } from "node:child_process"
import { join } from "node:path"
import { launcherPath, type ResolvedBinding } from "./runtime"

export interface StatusResponse {
  schema?: string
  state?: string
  pid?: number
  path_bindings?: {
    pie_v1_root?: string
    workspace_root?: string
    runtime_root?: string
    run_root?: string
    bundle_sha256?: string
  }
  active_cell?: { cell_id?: string; state?: string }
  [key: string]: unknown
}

export interface ActiveResponse {
  active?: boolean
  cell_id?: string
  state?: string
  boundary?: Record<string, unknown>
}

export type BackendOutcome =
  | { kind: "adopted"; status: StatusResponse; note: string }
  | { kind: "started"; status: StatusResponse | null; note: string }
  | { kind: "stopped-then-started"; status: StatusResponse | null; note: string }
  | { kind: "refused"; note: string }

function baseUrl(binding: ResolvedBinding): string {
  return `http://${binding.backend.host}:${binding.backend.port}`
}

function readJsonOrNull(path: string): Record<string, unknown> | null {
  if (!existsSync(path)) return null
  try {
    const parsed = JSON.parse(readFileSync(path, "utf-8"))
    return parsed && typeof parsed === "object" ? (parsed as Record<string, unknown>) : null
  } catch {
    return null
  }
}

function normalizeSlash(value: string): string {
  return value.replace(/\\/g, "/").toLowerCase()
}

export async function fetchStatus(binding: ResolvedBinding, timeoutMs = 5000): Promise<StatusResponse | null> {
  const controller = new AbortController()
  const timer = setTimeout(() => controller.abort(), timeoutMs)
  try {
    const response = await fetch(`${baseUrl(binding)}/status`, { signal: controller.signal })
    if (!response.ok) return null
    const text = await response.text()
    const parsed = JSON.parse(text)
    return parsed && typeof parsed === "object" ? (parsed as StatusResponse) : null
  } catch {
    return null
  } finally {
    clearTimeout(timer)
  }
}

export async function fetchActive(binding: ResolvedBinding, timeoutMs = 1500): Promise<ActiveResponse | null> {
  const controller = new AbortController()
  const timer = setTimeout(() => controller.abort(), timeoutMs)
  try {
    const response = await fetch(`${baseUrl(binding)}/active`, { signal: controller.signal })
    if (!response.ok) return null
    const text = await response.text()
    const parsed = JSON.parse(text)
    return parsed && typeof parsed === "object" ? (parsed as ActiveResponse) : null
  } catch {
    return null
  } finally {
    clearTimeout(timer)
  }
}

function manifestDigest(binding: ResolvedBinding): string | null {
  const manifest = readJsonOrNull(join(binding.bundleRoot, "BUNDLE_MANIFEST.json"))
  const digest = manifest?.content_set_sha256
  return typeof digest === "string" ? digest : null
}

function runLauncher(
  binding: ResolvedBinding,
  command: "start" | "stop",
  env: Record<string, string>,
  timeoutMs: number,
): Promise<{ code: number; stderr: string }> {
  return new Promise((resolve) => {
    let settled = false
    const finish = (code: number, stderr: string) => {
      if (settled) return
      settled = true
      resolve({ code, stderr })
    }
    const child = spawn(
      binding.python ?? "python",
      [launcherPath(binding.bundleRoot), command, "--host", binding.backend.host, "--port", String(binding.backend.port), "--run-root", join(binding.dataRoot, "backend")],
      { cwd: binding.bundleRoot, env: { ...process.env, ...env }, windowsHide: true, stdio: ["ignore", "pipe", "pipe"] },
    )
    let stderr = ""
    child.stderr?.on("data", (chunk: Buffer) => {
      stderr += chunk.toString("utf-8")
    })
    child.stdout?.on("data", () => {
      /* the launcher is chatty; only its exit code and stderr matter here */
    })
    const timer = setTimeout(() => {
      child.kill()
      finish(-1, "PIE backend launcher timed out")
    }, timeoutMs)
    child.on("error", (error: Error) => {
      clearTimeout(timer)
      finish(-1, `${error.name}: ${error.message}`)
    })
    child.on("close", (code: number | null) => {
      clearTimeout(timer)
      finish(code ?? -1, stderr)
    })
  })
}

function launcherEnvironment(binding: ResolvedBinding): Record<string, string> {
  const env: Record<string, string> = {}
  if (binding.python) env.PIE_RUNTIME_PYTHON = binding.python
  const digest = manifestDigest(binding)
  if (digest) env.PIE_BUNDLE_DIGEST = digest
  if (binding.repositoryRoot) {
    env.PIE_REPOSITORY_ROOT = binding.repositoryRoot
  }
  return env
}

/**
 * Make sure a backend is reachable. Never stops a process this host does not own.
 */
const pendingBackends = new Map<string, Promise<BackendOutcome>>()

export function ensureBackend(binding: ResolvedBinding): Promise<BackendOutcome> {
  const key = [normalizeSlash(binding.bundleRoot), normalizeSlash(binding.dataRoot), binding.backend.host, binding.backend.port].join("|")
  const current = pendingBackends.get(key)
  if (current) return current
  const pending = ensureBackendOnce(binding)
  pendingBackends.set(key, pending)
  const release = () => { if (pendingBackends.get(key) === pending) pendingBackends.delete(key) }
  void pending.then(release, release)
  return pending
}

async function ensureBackendOnce(binding: ResolvedBinding): Promise<BackendOutcome> {
  const live = await fetchStatus(binding, 4000)
  if (live?.state) {
    const runtimeRoot = normalizeSlash(String(live.path_bindings?.runtime_root ?? ""))
    const ours = normalizeSlash(join(binding.bundleRoot, "runtime", "PIE_v1.0"))
    const sameState = normalizeSlash(String(live.path_bindings?.run_root ?? "")) === normalizeSlash(join(binding.dataRoot, "backend"))
    const digest = manifestDigest(binding)
    if (live.state !== "READY" || runtimeRoot !== ours || !sameState || !digest || live.path_bindings?.bundle_sha256 !== digest) {
      return { kind: "refused", note: "PIE endpoint is not READY on this receiver's exact bundle and state; no foreign or mismatched service was stopped" }
    }
    return { kind: "adopted", status: live, note: `adopted READY PIE backend at ${baseUrl(binding)} (pid ${live.pid}, exact bundle and receiver state)` }
  }

  const statePath = join(binding.dataRoot, "backend", "service-state.json")
  const state = readJsonOrNull(statePath)
  const recordedPid = typeof state?.pid === "number" ? state.pid : null
  const recordedRunRoot = typeof state?.run_root === "string" ? state.run_root : null
  const ourRunRoot = join(binding.dataRoot, "backend")

  const env = launcherEnvironment(binding)
  if (recordedPid && recordedRunRoot && normalizeSlash(recordedRunRoot) === normalizeSlash(ourRunRoot)) {
    // We own a previous launch on our own run root: it is lawful to replace it.
    const stopped = await runLauncher(binding, "stop", env, 70000)
    if (stopped.code !== 0) {
      return {
        kind: "refused",
        note: `owned PIE backend did not stop cleanly: ${stopped.stderr.trim() || stopped.code}`,
      }
    }
    const started = await runLauncher(binding, "start", env, binding.backend.startup_timeout_ms)
    if (started.code !== 0) {
      return {
        kind: "refused",
        note: `PIE backend did not start: ${started.stderr.trim() || started.code}`,
      }
    }
    const status = await fetchStatus(binding, 10000)
    return { kind: "stopped-then-started", status, note: "replaced an owned PIE backend and started a new one" }
  }

  const started = await runLauncher(binding, "start", env, binding.backend.startup_timeout_ms)
  if (started.code !== 0) {
    return {
      kind: "refused",
      note: `PIE backend did not start: ${started.stderr.trim() || started.code}. The port may be held by another host.`,
    }
  }
  const status = await fetchStatus(binding, 10000)
  return { kind: "started", status, note: "started a PIE backend for this host" }
}
