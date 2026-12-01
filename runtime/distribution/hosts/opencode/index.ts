/**
 * PIE Host Runtime — OpenCode host plugin.
 *
 * A port of `PIE_v2.0/Fin/codex_plugin_pie_host_v0_1` from the Codex desktop app to
 * OpenCode. What the Codex plugin achieves with `.mcp.json` + `hooks/hooks.json`,
 * this plugin achieves with the OpenCode plugin API: MCP tools are forwarded from a
 * single owned proxy process, the enforced boundary is a permission hook, and the
 * lifecycle events are prompt / tool / compaction / idle hooks.
 *
 * Everything that can fail is contained. A PIE failure degrades to "no gate", never
 * to a broken editor.
 */

import { mkdirSync, readFileSync, existsSync } from "node:fs"
import { spawn } from "node:child_process"
import { join } from "node:path"
import { resolveBinding } from "./src/runtime"
import { PieHost } from "./src/dispatcher"
import type { PluginContext, ToolDefinition } from "./src/types"

const CORE_FALLBACK = [
  {
    name: "pie_status",
    description: "Check the resident PIE development-assistant backend readiness.",
    inputSchema: { type: "object", properties: {}, additionalProperties: false },
  },
  {
    name: "pie_route_task",
    description:
      "Route ONE development task through PIE before inspecting the repository. Returns a bounded cell: scope, obstruction, action, at most six admitted files, stopping condition and residue.",
    inputSchema: {
      type: "object",
      properties: {
        question: { type: "string" },
        scope: { type: "string" },
        context: { type: "object" },
      },
      required: ["question"],
    },
  },
]

/** Provider JSON schemas reject some of the assertion keywords MCP servers emit. */
function sanitizeSchema(schema: unknown): Record<string, unknown> {
  if (!schema || typeof schema !== "object") return { type: "object", properties: {} }
  const clone = JSON.parse(JSON.stringify(schema)) as Record<string, unknown>
  const walk = (node: unknown): void => {
    if (Array.isArray(node)) {
      node.forEach(walk)
      return
    }
    if (!node || typeof node !== "object") return
    const record = node as Record<string, unknown>
    delete record.additionalProperties
    delete record["$schema"]
    for (const value of Object.values(record)) walk(value)
  }
  walk(clone)
  if (typeof clone.type !== "string") clone.type = "object"
  return clone
}

const SKILL_NAMES = ["pie-host-runtime", "pie-engine", "pie-pile", "pie-plan", "pie-build", "pie-verify", "pie-update", "pie-certify", "pie-tools", "pie-agents", "pie-calibrate"]

function readSkill(name: string): { content: string; description: string } | null {
  const path = join(pluginRootForSkill(), "skills", name, "SKILL.md")
  if (!existsSync(path)) return null
  const content = readFileSync(path, "utf-8")
  const frontmatter = /^---\r?\n([\s\S]*?)\r?\n---/.exec(content)
  let description = ""
  if (frontmatter) {
    const line = frontmatter[1]
      .split(/\r?\n/)
      .find((entry) => entry.trim().startsWith("description:"))
    description = line ? line.replace(/^\s*description:\s*/, "").trim() : ""
  }
  const body = frontmatter ? content.slice(frontmatter[0].length).trim() : content.trim()
  return { content: body, description }
}

// Resolved once at module scope so both the plugin and the skill reader share it.
const binding = resolveBinding(import.meta.url)

function pluginRootForSkill(): string {
  return binding.pluginRoot
}

export default {
  id: "pie-host-runtime",
  name: "PIE Host Runtime",

  async setup(ctx: PluginContext): Promise<() => void> {
    for (const dir of [binding.dataRoot, join(binding.dataRoot, "backend"), join(binding.dataRoot, "xi")]) {
      mkdirSync(dir, { recursive: true })
    }

    // Transfers carry the receiver's existing singleton owner. Starting
    // OpenCode first uses that owner too, not an OpenCode-local Serena tree.
    const localPath = join(binding.bundleRoot, "runtime.local.json")
    const local = existsSync(localPath) ? JSON.parse(readFileSync(localPath, "utf-8")) : {}
    const sharedStarter = join(binding.bundleRoot, "tools", "receiver_setup_v0_1.py")
    if (local.serena_executable && existsSync(sharedStarter) && binding.python) {
      await new Promise<void>((resolve, reject) => {
        const child = spawn(binding.python!, [sharedStarter, "shared-start"], {
          windowsHide: true, stdio: ["ignore", "ignore", "pipe"],
          env: { ...process.env, PLUGIN_ROOT: binding.bundleRoot, PLUGIN_DATA: local.data_root },
        })
        let error = ""
        child.stderr.on("data", (data) => { error = (error + String(data)).slice(-2000) })
        child.once("error", reject)
        child.once("exit", (code) => code === 0 ? resolve() : reject(new Error(`Shared Serena startup failed: ${error}`)))
      })
    }
    const host = new PieHost(binding)
    host.primeBackend()

    // The installer/startup owner supplies this endpoint. Register another
    // client connection, never another Serena process or guessed project.
    const mcpPath = join(binding.bundleRoot, ".mcp.json")
    const sharedMcp = JSON.parse(readFileSync(mcpPath, "utf-8"))
    const serenaUrl = sharedMcp.mcpServers?.serena?.url
    if (typeof serenaUrl === "string") {
      const endpoint = new URL(serenaUrl)
      if (endpoint.protocol !== "http:" || endpoint.hostname !== "127.0.0.1") {
        throw new Error("Shared Serena must be an explicitly bound loopback HTTP endpoint")
      }
      await ctx.mcp.transform((editor) => {
        editor.set("serena", { type: "remote", url: serenaUrl })
      })
    }

    // --- MCP servers (Z3 solvers) ------------------------------------------
    // The orchestration proxy is bridged in-process so its durable per-process
    // state is not forked. The solver servers are stateless workers and are safe
    // to expose directly as MCP.
    const solverServers: Array<{ name: string; script: string }> = binding.registerSolvers
      ? [
          { name: "pie-plugin-solver", script: "mcp_proxy/pie_system_solver_v0_1.py" },
          { name: "pie-solver", script: "mcp_proxy/pie_domain_solver_v0_1.py" },
        ]
      : []
    if (solverServers.length > 0) {
      const python = binding.python ?? "python"
      await ctx.mcp.transform((editor) => {
        for (const server of solverServers) {
          const command = join(binding.bundleRoot, server.script)
          if (!existsSync(command)) continue
          editor.set(server.name, {
            type: "local",
            command: [python, command],
            cwd: binding.bundleRoot,
            environment: {
              PLUGIN_ROOT: binding.bundleRoot,
              PLUGIN_DATA: binding.dataRoot,
              PIE_ASSISTANT_HOST: binding.backend.host,
              PIE_ASSISTANT_PORT: String(binding.backend.port),
              PIE_HOST_XI_ROOT: join(binding.dataRoot, "xi"),
              PIE_RUNTIME_PYTHON: binding.python ?? "",
              PYTHONUTF8: "1",
              PYTHONIOENCODING: "utf-8",
            },
            timeout: { startup: 120000, execution: 600000 },
          })
        }
      })
    }

    // --- forwarded tools ----------------------------------------------------
    let schemas = await host.toolSchemas().catch(() => [] as typeof CORE_FALLBACK)
    if (schemas.length === 0) schemas = CORE_FALLBACK
    if (binding.tools === "core") {
      const core = new Set(["pie_status", "pie_route_task", "pie_return_result", "pie_prepare_request", "pie_hook_status", "pie_tools", "pie_source_query", "pie_agent_bind", "pie_agent_dispatch", "pie_agent_status"])
      const trimmed = schemas.filter((tool) => core.has(tool.name) || tool.name.startsWith("pie_project_"))
      if (trimmed.length > 0) schemas = trimmed
    }

    await ctx.tool.transform((editor) => {
      for (const schema of schemas) {
        const name = schema.name
        const tool: ToolDefinition = {
          id: name,
          name,
          description: schema.description ?? `PIE tool ${name}`,
          input: sanitizeSchema(schema.inputSchema),
          execute: async (input) => {
            const args = (input ?? {}) as Record<string, unknown>
            const text = await host.callTool(name, args)
            return { content: text }
          },
        }
        editor.add(tool)
      }
    })

    // --- skills: discovery is not satisfied by files existing on disk --------
    await ctx.skill.transform((editor) => {
      for (const name of SKILL_NAMES) {
        const skill = readSkill(name)
        if (!skill) throw new Error(`Required PIE skill is missing: ${name}`)
        editor.add({
          id: name,
          name,
          description: skill.description,
          path: join(binding.pluginRoot, "skills", name, "SKILL.md"),
          content: skill.content,
        })
      }
    })

    // --- enforced boundary --------------------------------------------------
    // A permission hook only sees decisions that resolve to allow or ask; a
    // configured deny never reaches it. That is why opencode.json asks for shell
    // instead of allowing it.
    await ctx.permission.hook("evaluate", async (event) => {
      if (event.effect === "deny") return
      const resources = event.resources ?? []
      if (resources.length === 0) return
      const decision = await host.decide(event.action, resources)
      if (!decision.deny) return
      console.log(
        `[pie-host-runtime] boundary gate denied ${event.action} ${JSON.stringify(resources).slice(0, 160)}`,
      )
      event.effect = "deny"
      event.message = decision.reason
    })

    // --- lifecycle: prompt admission ---------------------------------------
    // The dispatch is what makes the cell boundary real. It is logged because a
    // silent no-op here looks identical to a working one from the outside.
    await ctx.session.hook("prompt", async (event) => {
      const prompt = event?.prompt
      const text = typeof prompt?.text === "string" ? prompt.text : ""
      const sessionID = event?.sessionID
      if (!text) {
        console.log(`[pie-host-runtime] prompt hook fired without text (session=${String(sessionID)})`)
        return
      }
      console.log(`[pie-host-runtime] prompt hook: session=${String(sessionID)} chars=${text.length}`)
      const result = await host.onPrompt(String(sessionID ?? ""), text)
      if (!result.ok) {
        console.log(`[pie-host-runtime] UserPromptSubmit dispatch failed (contained): ${result.error}`)
      }
    })

    // --- lifecycle: tool consequences --------------------------------------
    await ctx.tool.hook("execute.after", async (event) => {
      const record = event as {
        sessionID?: string
        tool?: string
        input?: unknown
        result?: unknown
        status?: string
      }
      if (!record.sessionID) return
      await host.onToolResult(record.sessionID, String(record.tool ?? "tool"), record.input, record.result)
    })

    // --- lifecycle: compaction ---------------------------------------------
    await ctx.session.hook("compaction", async (event) => {
      await host.onCompaction(event.sessionID, "compaction")
    })

    // --- lifecycle: idle ----------------------------------------------------
    // OpenCode exposes no `Stop` event name, so the idle signal is discovered
    // rather than assumed. Every event type seen is recorded once so the mapping
    // can be corrected from evidence instead of guesswork.
    const controller = new AbortController()
    const seenTypes = new Set<string>()
    void (async () => {
      try {
        for await (const event of ctx.event.subscribe({ signal: controller.signal })) {
          const type = typeof event?.type === "string" ? event.type : null
          if (!type) continue
          if (!seenTypes.has(type)) {
            seenTypes.add(type)
            console.log(`[pie-host-runtime] observed event type: ${type}`)
          }
          if (type.endsWith("session.idle")) {
            const properties = (event.properties ?? {}) as { sessionID?: string }
            if (properties.sessionID) await host.onStop(properties.sessionID)
          }
        }
      } catch {
        /* stream aborted during cleanup */
      }
    })()

    // --- context injection --------------------------------------------------
    await ctx.session.hook("context", async (event) => {
      const injection = await host.contextInjection()
      if (!injection) return
      if (Array.isArray(event.system)) {
        event.system.push({ type: "text", text: injection })
      }
    })

    const diagnostics = host.diagnostics()
    console.log(
      `[pie-host-runtime] loaded: bundle=${diagnostics.bundleRoot} (${diagnostics.bundleSource}) ` +
        `backend=${diagnostics.backend} enforcement=${diagnostics.enforcement} ` +
        `tools=${schemas.length}${Array.isArray(diagnostics.notes) && diagnostics.notes.length > 0 ? ` notes=${JSON.stringify(diagnostics.notes)}` : ""}`,
    )

    return () => {
      controller.abort()
      host.dispose()
      console.log("[pie-host-runtime] unloaded")
    }
  },
}
