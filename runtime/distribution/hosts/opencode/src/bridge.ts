/**
 * stdio JSON-RPC bridge to the PIE MCP proxy.
 *
 * The proxy (`mcp_proxy/pie_mcp_proxy_v0_1.py`) speaks newline-delimited JSON-RPC
 * 2.0 on stdio. OpenCode has no native way to call an MCP tool from inside a
 * plugin, so this bridge owns one child process and forwards requests to it.
 *
 * One process, one lifetime: the proxy holds durable transaction/plan/engine state
 * per process, so spawning several would fork PIE's write-ahead heads.
 */

import { existsSync } from "node:fs"
import { spawn, type ChildProcessWithoutNullStreams } from "node:child_process"
import { join } from "node:path"
import { proxyPath, type ResolvedBinding } from "./runtime"

const PROTOCOL_VERSION = "2025-06-18"

interface JsonRpcMessage {
  jsonrpc: "2.0"
  id?: number
  method?: string
  params?: unknown
  result?: unknown
  error?: { code: number; message: string }
}

export interface ProxyTool {
  name: string
  description?: string
  inputSchema?: Record<string, unknown>
}

export class PieBridge {
  private child: ChildProcessWithoutNullStreams | null = null
  private buffer = ""
  private nextId = 1
  private pending = new Map<number, { resolve: (value: unknown) => void; reject: (error: Error) => void }>()
  private starting: Promise<void> | null = null
  private disposed = false
  private lastError: string | null = null

  constructor(private readonly binding: ResolvedBinding) {}

  get available(): boolean {
    return this.child !== null && !this.child.killed
  }

  get error(): string | null {
    return this.lastError
  }

  async start(): Promise<void> {
    if (this.disposed) throw new Error("PIE bridge is disposed")
    if (this.available) return
    if (this.starting) return this.starting
    this.starting = this.spawn()
    try {
      await this.starting
    } finally {
      this.starting = null
    }
  }

  private async spawn(): Promise<void> {
    const script = proxyPath(this.binding.bundleRoot)
    if (!existsSync(script)) {
      throw new Error(`PIE MCP proxy not found in bundle: ${script}`)
    }
    const env: Record<string, string> = {
      ...process.env,
      PLUGIN_ROOT: this.binding.bundleRoot,
      PIE_ASSISTANT_HOST: this.binding.backend.host,
      PIE_ASSISTANT_PORT: String(this.binding.backend.port),
      PIE_HOST_XI_ROOT: join(this.binding.dataRoot, "xi"),
      PYTHONUTF8: "1",
      PYTHONIOENCODING: "utf-8",
    }
    if (this.binding.python) env.PIE_RUNTIME_PYTHON = this.binding.python
    if (this.binding.repositoryRoot) env.PIE_REPOSITORY_ROOT = this.binding.repositoryRoot

    await new Promise<void>((resolve, reject) => {
      const child = spawn(this.binding.python ?? "python", [script], {
        cwd: this.binding.bundleRoot,
        env,
        windowsHide: true,
        stdio: ["pipe", "pipe", "pipe"],
      })

      let stderr = ""
      const onData = (chunk: Buffer) => {
        this.buffer += chunk.toString("utf-8")
        let index = this.buffer.indexOf("\n")
        while (index !== -1) {
          const line = this.buffer.slice(0, index).trim()
          this.buffer = this.buffer.slice(index + 1)
          if (line) this.handleLine(line)
          index = this.buffer.indexOf("\n")
        }
      }
      child.stdout?.on("data", onData)
      child.stderr?.on("data", (chunk: Buffer) => {
        stderr += chunk.toString("utf-8")
      })

      child.on("error", (error: Error) => {
        this.lastError = `${error.name}: ${error.message}`
        this.child = null
        this.rejectAllPending(new Error(`PIE proxy spawn failed: ${this.lastError}. ${stderr.trim()}`))
        reject(new Error(this.lastError))
      })
      child.on("close", (code: number | null) => {
        this.child = null
        this.rejectAllPending(new Error(`PIE proxy exited (code ${code ?? "null"})`))
        if (!this.available) reject(new Error(`PIE proxy exited during startup (code ${code ?? "null"}): ${stderr.trim()}`))
      })

      this.child = child
      // The proxy replies to `initialize` before anything else can be sent.
      this.request("initialize", {
        protocolVersion: PROTOCOL_VERSION,
        capabilities: {},
        clientInfo: { name: "opencode-plugin-pie-host", version: "0.1.0" },
      })
        .then(() => {
          this.notify("notifications/initialized", {})
          resolve()
        })
        .catch(reject)
    })
  }

  private handleLine(line: string): void {
    let message: JsonRpcMessage
    try {
      message = JSON.parse(line) as JsonRpcMessage
    } catch {
      return
    }
    if (typeof message.id !== "number") return // a notification from the server
    const entry = this.pending.get(message.id)
    if (!entry) return
    this.pending.delete(message.id)
    if (message.error) {
      entry.reject(new Error(message.error.message))
    } else {
      entry.resolve(message.result)
    }
  }

  private rejectAllPending(error: Error): void {
    for (const entry of this.pending.values()) entry.reject(error)
    this.pending.clear()
  }

  private send(message: JsonRpcMessage): void {
    const child = this.child
    if (!child || !child.stdin?.writable) throw new Error("PIE proxy is not running")
    child.stdin.write(`${JSON.stringify(message)}\n`)
  }

  private request(method: string, params: unknown, timeoutMs = 180000): Promise<unknown> {
    const child = this.child
    if (!child) return Promise.reject(new Error("PIE proxy is not running"))
    const id = this.nextId++
    this.send({ jsonrpc: "2.0", id, method, params })
    return new Promise((resolve, reject) => {
      const timer = setTimeout(() => {
        this.pending.delete(id)
        reject(new Error(`PIE proxy request timed out after ${timeoutMs}ms: ${method}`))
      }, timeoutMs)
      this.pending.set(id, {
        resolve: (value) => {
          clearTimeout(timer)
          resolve(value)
        },
        reject: (error) => {
          clearTimeout(timer)
          reject(error)
        },
      })
    })
  }

  private notify(method: string, params: unknown): void {
    this.send({ jsonrpc: "2.0", method, params })
  }

  async listTools(timeoutMs = 20000): Promise<ProxyTool[]> {
    await this.start()
    const result = (await this.request("tools/list", {}, timeoutMs)) as { tools?: ProxyTool[] } | undefined
    return Array.isArray(result?.tools) ? result!.tools! : []
  }

  /** Call a proxy tool and return its text payload. */
  async callTool(name: string, args: Record<string, unknown>, timeoutMs = 180000): Promise<string> {
    await this.start()
    const result = (await this.request("tools/call", { name, arguments: args }, timeoutMs)) as
      | { content?: unknown; isError?: boolean }
      | undefined
    const content = result?.content
    if (Array.isArray(content)) {
      return content
        .map((part) => {
          if (part && typeof part === "object" && (part as { type?: string }).type === "text") {
            return String((part as { text?: unknown }).text ?? "")
          }
          return ""
        })
        .filter((text) => text.length > 0)
        .join("\n")
    }
    if (typeof content === "string") return content
    return JSON.stringify(result ?? {})
  }

  dispose(): void {
    this.disposed = true
    const child = this.child
    this.child = null
    if (!child) return
    try {
      child.stdin?.end()
    } catch {
      /* already closed */
    }
    setTimeout(() => {
      if (!child.killed) child.kill()
    }, 500).unref?.()
    this.rejectAllPending(new Error("PIE bridge disposed"))
  }
}
