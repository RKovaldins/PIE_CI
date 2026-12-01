/**
 * Receiver-local binding resolution for the PIE OpenCode host plugin.
 *
 * Law, mirrored from HOST_PATH_BINDINGS.md:
 *   - executable components live in a bundle root that is named explicitly;
 *   - `PLUGIN_DATA`-style storage owns writable receipts/state only;
 *   - neither a config directory nor an index file's parent chain is authority
 *     for locating executable code;
 *   - when several values survive, the plugin compares their declared contracts
 *     instead of guessing.
 *
 * Every source below is explicit. There is no fallback that derives an
 * executable path from a receipt, cache, or storage directory.
 */

import { existsSync, readFileSync, statSync } from "node:fs"
import { homedir } from "node:os"
import { isAbsolute, join, resolve } from "node:path"

export interface BackendBinding {
  host: string
  port: number
  startup_timeout_ms: number
}

export interface BindingFile {
  schema?: string
  host?: string
  python?: string | null
  repository_root?: string | null
  backend?: Partial<BackendBinding>
  data_root?: string | null
  /** Explicitly adopted PIE plugin bundle root, when it is not this plugin's own `runtime/`. */
  bundle_root?: string | null
  /** Gate strength: `off` | `shell` | `shell+tools`. */
  enforcement?: "off" | "shell" | "shell+tools"
  /** Push the active PIE cell into the model's system context. */
  inject_context?: boolean
  /** Register the Z3 solver MCP servers alongside the orchestration proxy. */
  register_solvers?: boolean
  /** Trim the forwarded tool catalogue to the routing core. */
  tools?: "all" | "core"
}

export interface ResolvedBinding {
  /** The OpenCode plugin directory. */
  pluginRoot: string
  /** The PIE plugin bundle root holding runtime/, runtime.local.json, BUNDLE_MANIFEST.json. */
  bundleRoot: string
  /** Whether the bundle root is this plugin's own bundled snapshot or an adopted sibling. */
  bundleSource: "bundled" | "adopted"
  /** Receiver Python interpreter used for the backend launcher and solver workers. */
  python: string | null
  /** The admitted writable PIE v1 repository field. */
  repositoryRoot: string | null
  /** OpenCode-owned writable data root. */
  dataRoot: string
  backend: BackendBinding
  enforcement: "off" | "shell" | "shell+tools"
  injectContext: boolean
  registerSolvers: boolean
  tools: "all" | "core"
  /** Non-fatal notes collected during resolution; surfaced in logs and receipts. */
  notes: string[]
}

const BUNDLE_MARKER = "runtime/PIE_v1.0/PIE_v2.0/Fin/pie_runtime/forcing_map.py"
const LAUNCHER = "runtime/PIE_v1.0/PIE_v2.0/Fin/tools/run_pie_development_assistant_v0_1.py"

function isDir(path: string): boolean {
  try {
    return statSync(path).isDirectory()
  } catch {
    return false
  }
}

function isFile(path: string): boolean {
  try {
    return statSync(path).isFile()
  } catch {
    return false
  }
}

function readJson(path: string): Record<string, unknown> {
  if (!isFile(path)) return {}
  try {
    const parsed = JSON.parse(readFileSync(path, "utf-8"))
    return parsed && typeof parsed === "object" ? (parsed as Record<string, unknown>) : {}
  } catch {
    return {}
  }
}

function normalizeSlash(path: string): string {
  return resolve(path).replace(/\\/g, "/")
}

/** A candidate is only a bundle root when its declared executable closure is present. */
function validateBundleRoot(candidate: string): string | null {
  if (!candidate || !isDir(candidate)) return null
  if (!isFile(join(candidate, BUNDLE_MARKER))) return null
  if (!isFile(join(candidate, LAUNCHER))) return null
  return normalizeSlash(candidate)
}

function expandHome(path: string): string {
  if (path === "~") return homedir()
  if (path.startsWith("~/") || path.startsWith("~\\")) return join(homedir(), path.slice(2))
  return path
}

function optionalString(value: unknown): string | null {
  if (typeof value !== "string") return null
  const trimmed = value.trim()
  return trimmed ? trimmed : null
}

function defaultDataRoot(): string {
  const override = optionalString(process.env.PIE_HOST_DATA_ROOT)
  if (override) return resolve(expandHome(override))
  // OpenCode's own configuration root, not a receipt directory.
  return join(homedir(), ".config", "opencode", "data", "pie-host-runtime")
}

export function detectPluginRoot(metaUrl: string): string | null {
  const fromEnv = optionalString(process.env.PIE_PLUGIN_ROOT)
  if (fromEnv && isFile(join(fromEnv, "index.ts"))) return normalizeSlash(fromEnv)
  if (!metaUrl.startsWith("file:")) return null
  let current: string
  try {
    current = decodeURIComponent(metaUrl.replace(/^file:\/\/\//, "").replace(/\//g, "\\"))
  } catch {
    return null
  }
  // Walk up from this module looking for the plugin root marker.
  for (let depth = 0; depth < 6; depth += 1) {
    if (isFile(join(current, "index.ts")) && isDir(join(current, "src"))) {
      return normalizeSlash(current)
    }
    const parent = resolve(current, "..")
    if (parent === current) break
    current = parent
  }
  return null
}

export function resolveBinding(metaUrl: string): ResolvedBinding {
  const notes: string[] = []
  const pluginRoot = detectPluginRoot(metaUrl)
  if (!pluginRoot) {
    throw new Error(
      "PIE OpenCode plugin root could not be located from import.meta.url or PIE_PLUGIN_ROOT",
    )
  }

  const bindingPath = join(pluginRoot, "opencode.binding.json")
  const binding = readJson(bindingPath) as BindingFile
  if (!isFile(bindingPath)) {
    notes.push(`binding file absent: ${normalizeSlash(bindingPath)}; defaults only`)
  }

  // --- bundle root ---------------------------------------------------------
  const candidates: Array<{ source: "bundled" | "adopted"; value: string | null; origin: string }> = [
    { source: "bundled", value: join(pluginRoot, "runtime"), origin: "plugin runtime snapshot" },
    {
      source: "adopted",
      value: optionalString(binding.bundle_root) ? expandHome(String(binding.bundle_root)) : null,
      origin: "opencode.binding.json bundle_root",
    },
    {
      source: "adopted",
      value: optionalString(process.env.PIE_PLUGIN_ROOT_BUNDLE),
      origin: "PIE_PLUGIN_ROOT_BUNDLE",
    },
  ]

  let bundleRoot: string | null = null
  let bundleSource: "bundled" | "adopted" = "bundled"
  const survivors: string[] = []
  for (const candidate of candidates) {
    if (!candidate.value) continue
    const validated = validateBundleRoot(candidate.value)
    if (!validated) {
      notes.push(`rejected bundle candidate (${candidate.origin}): ${normalizeSlash(candidate.value)}`)
      continue
    }
    survivors.push(validated)
  }
  const distinct = Array.from(new Set(survivors))
  if (distinct.length > 1) {
    notes.push(`several bundle roots survived; the first declared one is used: ${distinct.join(" | ")}`)
  }
  if (distinct.length > 0) {
    const chosen = distinct[0]
    // The bundled snapshot always wins when present: it is the versioned code.
    const bundled = candidates.find((c) => c.source === "bundled" && validateBundleRoot(c.value ?? "") === chosen)
    bundleRoot = chosen
    bundleSource = bundled ? "bundled" : "adopted"
  }
  if (!bundleRoot) {
    throw new Error(
      "PIE OpenCode plugin has no executable bundle: neither <plugin>/runtime nor a declared bundle_root contains the PIE runtime closure. Rebuild or install the plugin bundle.",
    )
  }
  if (bundleSource === "adopted") {
    notes.push(`adopting declared bundle root: ${bundleRoot}`)
  }

  // --- receiver python -----------------------------------------------------
  let python: string | null = null
  const pythonCandidates: Array<{ value: string; origin: string }> = []
  const envPython = optionalString(process.env.PIE_RUNTIME_PYTHON)
  if (envPython) pythonCandidates.push({ value: expandHome(envPython), origin: "PIE_RUNTIME_PYTHON" })
  const bindingPython = optionalString(binding.python)
  if (bindingPython) {
    pythonCandidates.push({ value: expandHome(bindingPython), origin: "opencode.binding.json python" })
  }
  const localBinding = readJson(join(bundleRoot, "runtime.local.json")) as { python?: unknown }
  const localPython = optionalString(localBinding.python)
  if (localPython) {
    pythonCandidates.push({ value: expandHome(localPython), origin: "bundle runtime.local.json python" })
  }
  for (const candidate of pythonCandidates) {
    const resolved = isAbsolute(candidate.value) ? candidate.value : resolve(candidate.value)
    if (isFile(resolved)) {
      python = normalizeSlash(resolved)
      break
    }
    notes.push(`rejected Python candidate (${candidate.origin}): ${normalizeSlash(candidate.value)}`)
  }
  if (!python && pythonCandidates.length > 1) {
    notes.push("several Python candidates were declared but none resolved to an interpreter file")
  }

  // --- repository field ----------------------------------------------------
  let repositoryRoot: string | null = null
  const fieldCandidates = [
    { value: optionalString(process.env.PIE_REPOSITORY_ROOT), origin: "PIE_REPOSITORY_ROOT" },
    { value: optionalString(binding.repository_root), origin: "opencode.binding.json repository_root" },
    { value: optionalString(localBinding.repository_root), origin: "bundle runtime.local.json repository_root" },
  ]
  for (const candidate of fieldCandidates) {
    if (!candidate.value) continue
    const expanded = expandHome(candidate.value)
    const resolved = isAbsolute(expanded) ? expanded : resolve(expanded)
    if (isDir(join(resolved, "PIE_v2.0"))) {
      repositoryRoot = normalizeSlash(resolved)
      break
    }
    notes.push(`rejected repository field (${candidate.origin}): ${normalizeSlash(resolved)}`)
  }
  if (!repositoryRoot) {
    notes.push("no admitted PIE v1 repository field was resolved; the field-bound backend calls will report their own binding")
  }

  // --- data root -----------------------------------------------------------
  const dataRootBinding = optionalString(binding.data_root) ?? optionalString(process.env.PIE_HOST_DATA_ROOT)
  const dataRoot = dataRootBinding
    ? resolve(expandHome(dataRootBinding))
    : defaultDataRoot()

  // --- backend -------------------------------------------------------------
  const backendPart = binding.backend ?? {}
  const host = optionalString(process.env.PIE_ASSISTANT_HOST) ?? optionalString(backendPart.host) ?? "127.0.0.1"
  const rawPort = optionalString(process.env.PIE_ASSISTANT_PORT) ?? String(backendPart.port ?? "")
  const port = Number.parseInt(rawPort, 10)
  const startupTimeout =
    Number.parseInt(optionalString(process.env.PIE_BACKEND_STARTUP_TIMEOUT_MS) ?? "", 10) ||
    backendPart.startup_timeout_ms ||
    240000

  const enforcement =
    (optionalString(process.env.PIE_ENFORCEMENT) as ResolvedBinding["enforcement"]) ??
    (binding.enforcement as ResolvedBinding["enforcement"]) ??
    "shell+tools"
  const injectContext =
    (optionalString(process.env.PIE_INJECT_CONTEXT) ?? "") === "false"
      ? false
      : binding.inject_context !== false
  const registerSolvers =
    (optionalString(process.env.PIE_REGISTER_SOLVERS) ?? "") === "true"
      ? true
      : binding.register_solvers === true
  const tools =
    (optionalString(process.env.PIE_TOOLS) as ResolvedBinding["tools"]) ?? binding.tools ?? "all"

  if (!["off", "shell", "shell+tools"].includes(enforcement)) {
    throw new Error(`unsupported PIE enforcement mode: ${enforcement}`)
  }

  return {
    pluginRoot,
    bundleRoot,
    bundleSource,
    python,
    repositoryRoot,
    dataRoot: normalizeSlash(dataRoot),
    backend: { host, port: Number.isFinite(port) ? port : 27631, startup_timeout_ms: startupTimeout },
    enforcement,
    injectContext,
    registerSolvers,
    tools,
    notes,
  }
}

export function launcherPath(bundleRoot: string): string {
  return join(bundleRoot, LAUNCHER)
}

export function proxyPath(bundleRoot: string): string {
  return join(bundleRoot, "mcp_proxy", "pie_mcp_proxy_v0_1.py")
}

export function systemSolverPath(bundleRoot: string): string {
  return join(bundleRoot, "mcp_proxy", "pie_system_solver_v0_1.py")
}

export function domainSolverPath(bundleRoot: string): string {
  return join(bundleRoot, "mcp_proxy", "pie_domain_solver_v0_1.py")
}
