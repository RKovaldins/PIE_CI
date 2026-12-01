/**
 * Local structural types for the OpenCode plugin surface this host binding uses.
 *
 * These are declared locally on purpose. The plugin must load from a plain
 * directory with no installed package graph, so no runtime import of
 * `@opencode/plugin` is performed. Only the shapes exercised below are modelled.
 */

export type Json = null | boolean | number | string | Json[] | { [key: string]: Json }

export interface TextContentPart {
  type: "text"
  text: string
}

export interface ToolExecutionResult {
  content: string | TextContentPart[]
  metadata?: Record<string, unknown>
}

export interface ToolDefinition {
  id: string
  name: string
  description: string
  input: Record<string, unknown>
  execute: (input: Record<string, unknown>, context: ToolExecuteContext) => Promise<ToolExecutionResult>
}

export interface ToolExecuteContext {
  signal: AbortSignal
  sessionID?: string
  messageID?: string
  progress?: (update: { status?: string }) => Promise<void>
}

export interface ToolEditor {
  list(): readonly ToolDefinition[]
  get(id: string): ToolDefinition | undefined
  add(tool: ToolDefinition): void
  update(id: string, update: (tool: ToolDefinition) => void): void
  remove(id: string): void
  namespace(description: { name: string; description: string }): void
}

export interface ToolDomain {
  transform(callback: (editor: ToolEditor) => void): Promise<Registration>
  reload(): Promise<void>
  hook(
    name: "execute.before" | "execute.after",
    callback: (event: unknown) => Promise<void> | void,
  ): Promise<Registration>
}

export interface SkillInfo {
  id: string
  name: string
  description?: string
  path: string
  content: string
  autoinvoke?: boolean
}

export interface SkillEditor {
  list(): readonly SkillInfo[]
  get(id: string): SkillInfo | undefined
  add(skill: SkillInfo): void
  update(id: string, update: (skill: SkillInfo) => void): void
  remove(id: string): void
}

export interface SkillDomain {
  list(input?: unknown, requestOptions?: unknown): Promise<{ skills: readonly SkillInfo[] }>
  transform(callback: (editor: SkillEditor) => void): Promise<Registration>
  reload(): Promise<void>
}

export interface McpLocalServerConfig {
  type: "local"
  command: string[]
  cwd?: string
  environment?: Record<string, string>
  disabled?: boolean
  enabled?: boolean
  codemode?: boolean
  timeout?: { startup?: number; catalog?: number; execution?: number }
}

export interface McpRemoteServerConfig {
  type: "remote"
  url: string
  headers?: Record<string, string>
  disabled?: boolean
}

export type McpServerConfig = McpLocalServerConfig | McpRemoteServerConfig

export interface McpEditor {
  list(): readonly (readonly [string, McpServerConfig])[]
  get(name: string): McpServerConfig | undefined
  set(name: string, config: McpServerConfig): void
  update(name: string, update: (config: McpServerConfig) => void): void
  remove(name: string): void
}

export interface McpDomain {
  list(input?: unknown, requestOptions?: unknown): Promise<unknown>
  transform(callback: (editor: McpEditor) => void): Promise<Registration>
  reload(): Promise<void>
}

export interface PermissionEvaluationEvent {
  readonly sessionID: string
  readonly agent?: string
  readonly action: string
  readonly resources: readonly string[]
  readonly metadata?: Record<string, unknown>
  readonly source?: { type: string; messageID?: string; id?: string }
  effect: "allow" | "ask" | "deny"
  message?: string
}

export interface PermissionDomain {
  hook(
    name: "evaluate",
    callback: (event: PermissionEvaluationEvent) => Promise<void> | void,
  ): Promise<Registration>
}

export interface SessionPromptEvent {
  readonly sessionID: string
  readonly messageID?: string
  prompt: {
    text: string
    files?: unknown[]
    agents?: unknown[]
    skills?: unknown[]
  }
  metadata?: Record<string, unknown>
  delivery?: "steer" | "queue"
}

export interface SessionContextEvent {
  readonly sessionID: string
  readonly agent?: string
  readonly kind?: string
  system: unknown[]
  messages?: unknown[]
  tools?: Record<string, unknown>
  options: Record<string, unknown>
}

export interface SessionHookContext {
  hook(
    name: "prompt",
    callback: (event: SessionPromptEvent) => Promise<void> | void,
  ): Promise<Registration>
  hook(
    name: "context",
    callback: (event: SessionContextEvent) => Promise<void> | void,
  ): Promise<Registration>
  hook(
    name: "compaction",
    callback: (event: SessionContextEvent & { result?: unknown }) => Promise<void> | void,
  ): Promise<Registration>
}

export interface SessionDomain {
  hook: SessionHookContext
  context(input: { sessionID: string }): Promise<unknown>
  prompt(input: Record<string, unknown>): Promise<unknown>
  update(input: Record<string, unknown>): Promise<unknown>
}

export interface StorageDomain {
  get(key: string): Promise<Json | undefined>
  set(key: string, value: Json): Promise<void>
  remove(key: string): Promise<void>
  scan(options: { prefix?: string; limit?: number }): Promise<{
    entries: readonly { key: string; value: Json }[]
    next?: string
  }>
}

export interface EventDomain {
  subscribe(options?: { signal?: AbortSignal }): AsyncIterable<{ type: string; properties?: unknown }>
}

export interface AppInfo {
  version: string
}

export interface LocationInfo {
  directory: string
  workspaceID?: string
  project?: { id: string; directory: string; canonical?: string }
}

export interface PluginContext {
  app: AppInfo
  location: LocationInfo
  options: Record<string, unknown>
  directory: string
  worktree?: string
  storage: StorageDomain
  event: EventDomain
  session: SessionDomain
  tool: ToolDomain
  skill: SkillDomain
  mcp: McpDomain
  permission: PermissionDomain
  client?: unknown
}

export interface Registration {
  dispose(): Promise<void>
}
