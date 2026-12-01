/**
 * OpenCode lifecycle event -> PIE hook dispatch.
 *
 * The Codex plugin does this with a `hooks.json` that maps six lifecycle events
 * onto the `pie-host-runtime` MCP tool `pie_hook_dispatch`. OpenCode has no
 * hook-manifest mechanism, so the same mapping is expressed with plugin hooks.
 *
 * Every dispatch is contained: a PIE failure must degrade to "no gate", never to a
 * broken editor. The Python original had the same requirement in its hook exit
 * codes; here it is enforced by construction.
 */

import { PieBridge } from "./bridge"
import { describeBoundary, evaluate, type ActiveCell, type Decision, type Enforcement } from "./cell"
import { fetchActive, ensureBackend, type BackendOutcome } from "./backend"
import type { ResolvedBinding } from "./runtime"

export interface DispatchResult {
  ok: boolean
  text?: string
  error?: string
}

const EVENT_TIMEOUT_MS = 30000

export class PieHost {
  private readonly bridge: PieBridge
  private cachedCell: { value: ActiveCell | null; at: number } = { value: null, at: 0 }
  private backendReady: Promise<BackendOutcome> | null = null
  private turnCounter = 0
  private lastDispatchError: string | null = null

  constructor(readonly binding: ResolvedBinding) {
    this.bridge = new PieBridge(binding)
  }

  /** Kick off the resident backend without blocking plugin setup. */
  primeBackend(): void {
    if (this.backendReady) return
    const pending = ensureBackend(this.binding)
    this.backendReady = pending
    // Coalesce only a launch in flight, not a historical readiness verdict.
    // A later prompt must notice service loss and retry a refused/failed launch.
    void pending.then(
      (outcome) => {
        if (outcome.kind === "refused") this.lastDispatchError = `backend: ${outcome.note}`
        else if (this.lastDispatchError?.startsWith("backend:")) this.lastDispatchError = null
        if (this.backendReady === pending) this.backendReady = null
      },
      (error: Error) => {
        this.lastDispatchError = `backend: ${error.message}`
        if (this.backendReady === pending) this.backendReady = null
      },
    )
  }

  async waitForBackend(timeoutMs = 20000): Promise<BackendOutcome | null> {
    this.primeBackend()
    const pending = this.backendReady
    if (!pending) return null
    let timer: ReturnType<typeof setTimeout> | undefined
    const timeout = new Promise<null>((resolve) => {
      timer = setTimeout(() => resolve(null), timeoutMs)
    })
    try {
      const result = await Promise.race([pending, timeout])
      return result
    } finally {
      if (timer) clearTimeout(timer)
    }
  }

  /**
   * Current active cell, cached briefly. Mirrors the 1.5 s budget the Python
   * pre-tool hook used for its `/active` call.
   */
  async activeCell(maxAgeMs = 1000): Promise<ActiveCell | null> {
    const now = Date.now()
    if (now - this.cachedCell.at < maxAgeMs) return this.cachedCell.value
    const live = await fetchActive(this.binding, 1500)
    this.cachedCell = { value: live, at: now }
    return live
  }

  /** The gate the permission hook calls. Pure decision, no side effects. */
  async decide(action: string, resources: readonly string[]): Promise<Decision> {
    if (this.binding.enforcement === "off") return { deny: false }
    const active = await this.activeCell()
    return evaluate(action, resources, active, this.binding.enforcement as Enforcement)
  }

  async boundarySummary(): Promise<string> {
    const active = await this.activeCell(0)
    return describeBoundary(active)
  }

  /** One lifecycle dispatch. Never throws. */
  async dispatch(
    event: "UserPromptSubmit" | "PostToolUse" | "PostCompact" | "SessionStart" | "Stop",
    payload: Record<string, unknown>,
    timeoutMs = EVENT_TIMEOUT_MS,
  ): Promise<DispatchResult> {
    try {
      const text = await this.bridge.callTool(
        "pie_hook_dispatch",
        { event, session_id: String(payload.session_id ?? ""), ...payload },
        timeoutMs,
      )
      return { ok: true, text }
    } catch (error) {
      this.lastDispatchError = `${event}: ${(error as Error).message}`
      return { ok: false, error: this.lastDispatchError }
    }
  }

  async onPrompt(sessionID: string, prompt: string): Promise<DispatchResult> {
    this.turnCounter += 1
    await this.waitForBackend()
    return this.dispatch("UserPromptSubmit", {
      session_id: sessionID,
      turn_id: `opencode-turn-${this.turnCounter}`,
      prompt,
    })
  }

  async onToolResult(
    sessionID: string,
    toolName: string,
    toolInput: unknown,
    toolResponse: unknown,
  ): Promise<DispatchResult> {
    this.turnCounter += 1
    return this.dispatch(
      "PostToolUse",
      {
        session_id: sessionID,
        turn_id: `opencode-turn-${this.turnCounter}`,
        tool_name: toolName,
        tool_input: toolInput,
        tool_response: toolResponse,
      },
      20000,
    )
  }

  async onCompaction(sessionID: string, trigger: string): Promise<DispatchResult> {
    return this.dispatch(
      "PostCompact",
      { session_id: sessionID, turn_id: `opencode-turn-${this.turnCounter}`, trigger },
      15000,
    )
  }

  async onStop(sessionID: string): Promise<DispatchResult> {
    return this.dispatch(
      "Stop",
      {
        session_id: sessionID,
        turn_id: `opencode-turn-${this.turnCounter}`,
        stop_hook_active: true,
      },
      15000,
    )
  }

  /** System text pushed into the model context while a cell is active. */
  async contextInjection(): Promise<string | null> {
    if (!this.binding.injectContext) return null
    const active = await this.activeCell(0)
    if (!active || active.active !== true) return null
    const admitted = Array.isArray(active.boundary?.admitted_files)
      ? (active.boundary!.admitted_files as unknown[]).map((item) => String(item))
      : []
    const lines = [
      `[PIE active cell ${active.cell_id ?? "?"} — state ${active.state ?? "?"}]`,
      "PIE has already routed this work. Do not broad-search the repository.",
      `Admitted files (at most ${admitted.length}):`,
      ...admitted.map((file) => `  - ${file}`),
      "Take one action, then return its consequence with pie_return_result.",
    ]
    return lines.join("\n")
  }

  /** Forwarded proxy tools, trimmed per the binding. */
  async toolNames(): Promise<string[]> {
    const all = await this.bridge.listTools().catch(() => [] as { name: string }[])
    if (all.length === 0) return []
    if (this.binding.tools === "core") {
      const core = new Set([
        "pie_status",
        "pie_route_task",
        "pie_return_result",
        "pie_prepare_request",
        "pie_hook_status",
      ])
      return all.map((tool) => tool.name).filter((name) => core.has(name))
    }
    return all.map((tool) => tool.name)
  }

  async callTool(name: string, args: Record<string, unknown>): Promise<string> {
    const ready = await this.waitForBackend(Math.min(this.binding.backend.startup_timeout_ms, 180000))
    if (!ready || ready.kind === "refused" || ready.status?.state !== "READY") {
      throw new Error(ready?.note ?? "PIE backend startup is still pending; no tool was executed")
    }
    return this.bridge.callTool(name, args, 200000)
  }

  /** Raw tool schemas so registrations stay in sync with the proxy. */
  async toolSchemas(): Promise<{ name: string; description?: string; inputSchema?: Record<string, unknown> }[]> {
    return this.bridge.listTools()
  }

  dispose(): void {
    this.bridge.dispose()
  }

  diagnostics(): Record<string, unknown> {
    return {
      pluginRoot: this.binding.pluginRoot,
      bundleRoot: this.binding.bundleRoot,
      bundleSource: this.binding.bundleSource,
      dataRoot: this.binding.dataRoot,
      python: this.binding.python,
      repositoryRoot: this.binding.repositoryRoot,
      backend: `${this.binding.backend.host}:${this.binding.backend.port}`,
      enforcement: this.binding.enforcement,
      injectContext: this.binding.injectContext,
      tools: this.binding.tools,
      bridgeAvailable: this.bridge.available,
      lastError: this.lastDispatchError ?? this.bridge.error,
      notes: this.binding.notes,
    }
  }
}
