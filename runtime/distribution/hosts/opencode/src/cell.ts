/**
 * The active-cell boundary gate.
 *
 * This is a direct port of `codex_plugin_pie_host_v0_1/hooks/pie_pre_tool_use_v0_1.py`.
 * The Python original is one enforcement point for one demonstrated failure:
 * *broad repository search / broad test execution while PIE has already supplied a
 * bounded cell*. It does not police edits, infer new authority, or widen a routed cell.
 *
 * It is kept pure and dependency-free so its decisions can be witnessed by tests.
 */

const SEARCH_RE =
  /(?:^|[\s;&|])(?:rg(?:\.exe)?|grep|findstr|find|get-childitem|gci|select-string)(?=\s|$)/i
const TEST_RE =
  /(?:\bpytest\b|\bunittest\b|\bcargo\s+test\b|\bgo\s+test\b|\bdotnet\s+test\b|\bnpm\s+(?:run\s+)?test\b)/i

export interface ActiveCell {
  active?: boolean
  state?: string
  cell_id?: string
  boundary?: {
    active_cell_identity?: string
    admitted_files?: unknown
    [key: string]: unknown
  }
}

export type Enforcement = "off" | "shell" | "shell+tools"

export interface Decision {
  deny: boolean
  reason?: string
  /** Which rule matched, for receipts and tests. */
  rule?: "search" | "test" | "repo-tool"
}

function normalize(value: string): string {
  return value.replace(/\\/g, "/").toLowerCase()
}

function aliases(pathText: string): string[] {
  const normalized = normalize(pathText).replace(/^\.\//, "")
  const set = new Set<string>([normalized])
  if (normalized.startsWith("pie_v2.0/")) {
    set.add(normalized.slice("pie_v2.0/".length))
  }
  for (const path of Array.from(set)) {
    if (path.endsWith(".py")) {
      set.add(path.slice(0, -3).replace(/\//g, "."))
    }
  }
  return Array.from(set).filter((alias) => alias.length > 0)
}

export function mentionsAdmittedFile(command: string, admittedFiles: readonly string[]): boolean {
  const normalizedCommand = normalize(command)
  return admittedFiles.some((admitted) =>
    aliases(String(admitted)).some((alias) => normalizedCommand.includes(alias)),
  )
}

function asStringList(value: unknown): string[] {
  if (!Array.isArray(value)) return []
  return value.map((item) => String(item)).filter((item) => item.length > 0)
}

/** `active` plus `state === "ACTIVE"` plus a non-empty admitted file list. */
export function isBounded(active: ActiveCell | undefined | null): boolean {
  if (!active) return false
  if (!active.active || active.state !== "ACTIVE") return false
  const boundary = active.boundary
  if (!boundary || typeof boundary !== "object") return false
  return asStringList(boundary.admitted_files).length > 0
}

function cellLabel(active: ActiveCell): string {
  return String(active.cell_id || active.boundary?.active_cell_identity || "active PIE cell")
}

/**
 * Port of the shell gate. `command` is the command string OpenCode's permission
 * scanner produced; the Python original read the same field out of a Codex hook.
 */
export function evaluateShell(command: string, active: ActiveCell): Decision {
  if (!command) return { deny: false }
  const admitted = asStringList(active.boundary?.admitted_files)
  if (!isBounded(active)) return { deny: false }

  const bounded = mentionsAdmittedFile(command, admitted)
  const label = cellLabel(active)

  if (SEARCH_RE.test(command) && !bounded) {
    return {
      deny: true,
      rule: "search",
      reason: `${label} already supplies an admitted file boundary; broad repository search is refused`,
    }
  }
  if (TEST_RE.test(command) && !bounded) {
    return {
      deny: true,
      rule: "test",
      reason: `${label} already supplies an admitted file boundary; broad test execution is refused`,
    }
  }
  return { deny: false }
}

/**
 * OpenCode replaces Codex's `Bash` + `rg`/`grep` with first-class `grep` and `glob`
 * tools. Without this member the port would gate the shell while leaving the
 * primary repository-wide search surface of this host ungated, which would make the
 * plugin's stated purpose unenforced here.
 *
 * It is deliberately a separate, opt-in-per-default member so the strict
 * behavioural parity with the Codex plugin stays the default.
 */
export function evaluateRepoTool(
  action: string,
  resources: readonly string[],
  active: ActiveCell,
): Decision {
  if (action !== "grep" && action !== "glob") return { deny: false }
  if (!isBounded(active)) return { deny: false }

  const joined = resources.join(" ")
  const admitted = asStringList(active.boundary?.admitted_files)
  if (mentionsAdmittedFile(joined, admitted)) return { deny: false }

  const label = cellLabel(active)
  const list = admitted.map((file) => `  - ${file}`).join("\n")
  return {
    deny: true,
    rule: "repo-tool",
    reason:
      `${label} already supplies an admitted file boundary; the ${action} tool searches the whole ` +
      `repository and is refused. Admitted files:\n${list}\n` +
      `Read one of those, or call pie_route_task to re-route before searching.`,
  }
}

/**
 * One entry point for the permission hook. `shell+tools` is the default because it
 * is the only mode that actually enforces the cell on this host.
 */
export function evaluate(
  action: string,
  resources: readonly string[],
  active: ActiveCell | undefined | null,
  mode: Enforcement,
): Decision {
  if (mode === "off") return { deny: false }
  if (!active) return { deny: false }
  if (action === "shell") {
    const shellDecision = evaluateShell(resources.join(" "), active)
    if (shellDecision.deny) return shellDecision
  }
  if (mode === "shell+tools") {
    return evaluateRepoTool(action, resources, active)
  }
  return { deny: false }
}

/** Human-readable summary used by the plugin's self-check tool. */
export function describeBoundary(active: ActiveCell | undefined | null): string {
  if (!active) return "PIE active cell unavailable"
  if (!active.active) return `PIE cell ${active.cell_id ?? "?"} is not active`
  const boundary = active.boundary
  const admitted = asStringList(boundary?.admitted_files)
  return [
    `cell=${active.cell_id ?? "?"}`,
    `state=${active.state ?? "?"}`,
    `admitted_files=${admitted.length}`,
    ...admitted.map((file) => `  - ${file}`),
  ].join("\n")
}
