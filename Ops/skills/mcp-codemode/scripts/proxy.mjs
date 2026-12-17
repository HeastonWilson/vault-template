#!/usr/bin/env node
/**
 * Generic MCP Code Mode Stdio Proxy
 *
 * Wraps any persistent stdio MCP server behind two compact tools:
 *   - `<name>_search_tools`: discover upstream tools as compact TypeScript signatures
 *   - `<name>_execute_code`: run async JS inside a restricted `node:vm` sandbox bound
 *     only to upstream MCP RPC stubs (`await <name>.<tool>(args)` / `await api.<tool>(args)`)
 *
 * Usage:
 *   node proxy.mjs --name <prefix> [--result-hint <text>] [--timeout-ms <ms>] [--max-output-chars <n>] -- <command> [args...]
 *
 * Zero external dependencies (Node.js 22+ stdlib only).
 */

import { spawn } from "node:child_process";
import readline from "node:readline";
import vm from "node:vm";

function parseArgs(argv) {
  const sep = argv.indexOf("--");
  if (sep === -1 || sep === argv.length - 1) {
    throw new Error(
      "Usage: node proxy.mjs --name <prefix> [--result-hint <text>] [--timeout-ms <ms>] [--max-output-chars <n>] -- <command> [args...]",
    );
  }
  const flags = argv.slice(0, sep);
  const upstreamCmd = argv[sep + 1];
  const upstreamArgs = argv.slice(sep + 2);

  const opts = {
    name: "mcp",
    resultHint: "",
    timeoutMs: 120000,
    maxOutputChars: 64000,
    upstreamCmd,
    upstreamArgs,
  };

  for (let i = 0; i < flags.length; i++) {
    const f = flags[i];
    if (f === "--name" && flags[i + 1]) {
      opts.name = flags[++i].replace(/[^A-Za-z0-9_]/g, "_");
    } else if (f === "--result-hint" && flags[i + 1]) {
      opts.resultHint = flags[++i];
    } else if (f === "--timeout-ms" && flags[i + 1]) {
      opts.timeoutMs = Math.min(Math.max(Number(flags[++i]) || 120000, 1000), 600000);
    } else if (f === "--max-output-chars" && flags[i + 1]) {
      opts.maxOutputChars = Math.min(Math.max(Number(flags[++i]) || 64000, 1000), 512000);
    } else {
      throw new Error(`Unknown or incomplete flag: ${f}`);
    }
  }

  if (!/^[A-Za-z_][A-Za-z0-9_]*$/.test(opts.name)) {
    throw new Error(`Invalid --name '${opts.name}': must be a valid JS identifier.`);
  }
  return opts;
}

const CONFIG = parseArgs(process.argv.slice(2));
const RESULT_HINT = CONFIG.resultHint || "";

class UpstreamMcpClient {
  constructor(command, args, env) {
    this.command = command;
    this.args = args;
    this.env = env;
    this.proc = null;
    this.nextId = 1;
    this.pending = new Map();
    this.tools = [];
    this.toolsByName = new Map();
    this.serverCapabilities = {};
    this.readyPromise = null;
    this.stderrTail = [];
    this.rootsProvider = null;
  }

  async ensureReady() {
    if (!this.readyPromise) {
      this.readyPromise = this._start();
    }
    return this.readyPromise;
  }

  async _start() {
    this.proc = spawn(this.command, this.args, {
      env: this.env,
      stdio: ["pipe", "pipe", "pipe"],
      windowsHide: true,
    });

    const rl = readline.createInterface({
      input: this.proc.stdout,
      crlfDelay: Infinity,
    });

    rl.on("line", (line) => {
      if (!line.trim()) return;
      let msg;
      try {
        msg = JSON.parse(line);
      } catch {
        return;
      }
      if (msg.id !== undefined && this.pending.has(msg.id)) {
        const entry = this.pending.get(msg.id);
        this.pending.delete(msg.id);
        clearTimeout(entry.timer);
        if (msg.error) {
          entry.reject(
            new Error(`Upstream MCP error ${msg.error.code}: ${msg.error.message}`),
          );
        } else {
          entry.resolve({
            result: msg.result,
            rawBytes: Buffer.byteLength(line, "utf8"),
          });
        }
      } else if (msg.id !== undefined && msg.method) {
        if (msg.method === "roots/list") {
          Promise.resolve(this.rootsProvider ? this.rootsProvider() : [])
            .then((roots) => {
              this._write({ jsonrpc: "2.0", id: msg.id, result: { roots } });
            })
            .catch(() => {
              this._write({ jsonrpc: "2.0", id: msg.id, result: { roots: [] } });
            });
        } else {
          this._write({
            jsonrpc: "2.0",
            id: msg.id,
            error: { code: -32601, message: "Unsupported client request" },
          });
        }
      }
    });

    this.proc.stderr.on("data", (chunk) => {
      const text = chunk.toString("utf8");
      this.stderrTail.push(text);
      if (this.stderrTail.length > 20) this.stderrTail.shift();
    });

    this.proc.on("exit", (code) => {
      const err = new Error(
        `Upstream MCP exited with code ${code}. Stderr: ${this.stderrTail.join("").slice(-500)}`,
      );
      for (const [, entry] of this.pending) {
        clearTimeout(entry.timer);
        entry.reject(err);
      }
      this.pending.clear();
      this.readyPromise = null;
    });

    const initRes = await this.request(
      "initialize",
      {
        protocolVersion: "2024-11-05",
        capabilities: { roots: { listChanged: false } },
        clientInfo: { name: `${CONFIG.name}-codemode-proxy`, version: "1.0.0" },
      },
      30000,
    );
    this.serverCapabilities = initRes.result?.capabilities || {};
    this._write({ jsonrpc: "2.0", method: "notifications/initialized" });

    const listRes = await this.request("tools/list", {}, 30000);
    this.tools = Array.isArray(listRes.result?.tools) ? listRes.result.tools : [];
    this.toolsByName = new Map(this.tools.map((t) => [t.name, t]));
  }

  _write(obj) {
    if (!this.proc || this.proc.killed || !this.proc.stdin.writable) {
      throw new Error("Upstream MCP stdin is closed");
    }
    this.proc.stdin.write(JSON.stringify(obj) + "\n");
  }

  request(method, params, timeoutMs = CONFIG.timeoutMs) {
    return new Promise((resolve, reject) => {
      const id = this.nextId++;
      const timer = setTimeout(() => {
        if (this.pending.has(id)) {
          this.pending.delete(id);
          reject(new Error(`Upstream MCP '${method}' timed out after ${timeoutMs}ms`));
        }
      }, timeoutMs);
      this.pending.set(id, { resolve, reject, timer });
      try {
        this._write({ jsonrpc: "2.0", id, method, params });
      } catch (err) {
        clearTimeout(timer);
        this.pending.delete(id);
        reject(err);
      }
    });
  }

  async callTool(name, args = {}, timeoutMs = CONFIG.timeoutMs) {
    await this.ensureReady();
    if (!this.toolsByName.has(name)) {
      throw new Error(
        `Unknown tool '${name}'. Call ${CONFIG.name}_search_tools({ query: "${name.split(/[._-]/)[0]}" }) to discover valid names.`,
      );
    }
    return this.request("tools/call", { name, arguments: args ?? {} }, timeoutMs);
  }

  close() {
    if (this.proc && !this.proc.killed) {
      try {
        this.proc.stdin.end();
      } catch {}
      this.proc.kill();
    }
  }
}

function classifyDomain(tool) {
  const n = tool.name.toLowerCase();
  const dot = n.indexOf(".");
  if (dot > 0) return n.slice(0, dot);
  const parts = n.split(/[_-]/).filter(Boolean);
  return parts.length > 1 ? parts[0] : "general";
}

function schemaToTsType(schema, depth = 0) {
  if (!schema || typeof schema !== "object") return "any";
  if (depth > 3) return "any";
  if (Array.isArray(schema.enum)) {
    return schema.enum.map((v) => JSON.stringify(v)).join(" | ");
  }
  if (schema.const !== undefined) return JSON.stringify(schema.const);
  if (Array.isArray(schema.anyOf)) {
    return schema.anyOf.slice(0, 4).map((s) => schemaToTsType(s, depth + 1)).join(" | ");
  }
  if (Array.isArray(schema.oneOf)) {
    return schema.oneOf.slice(0, 4).map((s) => schemaToTsType(s, depth + 1)).join(" | ");
  }
  if (schema.type === "string") return "string";
  if (schema.type === "number" || schema.type === "integer") return "number";
  if (schema.type === "boolean") return "boolean";
  if (schema.type === "null") return "null";
  if (schema.type === "array") {
    return `${schemaToTsType(schema.items, depth + 1)}[]`;
  }
  if (schema.type === "object" || schema.properties) {
    const props = schema.properties || {};
    const req = new Set(Array.isArray(schema.required) ? schema.required : []);
    const entries = Object.entries(props);
    if (entries.length === 0) {
      if (schema.additionalProperties && typeof schema.additionalProperties === "object") {
        return `Record<string, ${schemaToTsType(schema.additionalProperties, depth + 1)}>`;
      }
      return "Record<string, any>";
    }
    const parts = entries.slice(0, 16).map(([k, v]) => {
      const opt = req.has(k) ? "" : "?";
      const safeKey = /^[A-Za-z_$][A-Za-z0-9_$]*$/.test(k) ? k : JSON.stringify(k);
      return `${safeKey}${opt}: ${schemaToTsType(v, depth + 1)}`;
    });
    if (entries.length > 16) parts.push(`/* +${entries.length - 16} more */`);
    return `{ ${parts.join("; ")} }`;
  }
  return "any";
}

function firstSentence(text, maxLen = 140) {
  if (!text) return "";
  const clean = text.replace(/\s+/g, " ").trim();
  const dot = clean.indexOf(". ");
  const sentence = dot > 0 && dot < maxLen ? clean.slice(0, dot + 1) : clean;
  return sentence.length > maxLen ? sentence.slice(0, maxLen - 1) + "…" : sentence;
}

function toolToTsDecl(tool, detailed = false) {
  const doc = detailed
    ? (tool.description || "").replace(/\s+/g, " ").trim()
    : firstSentence(tool.description || "");
  const argType = schemaToTsType(tool.inputSchema, 0);
  const hasRequired =
    Array.isArray(tool.inputSchema?.required) && tool.inputSchema.required.length > 0;
  const param =
    argType === "Record<string, any>"
      ? "args?: Record<string, any>"
      : `args${hasRequired ? "" : "?"}: ${argType}`;
  const accessor = /^[A-Za-z_$][A-Za-z0-9_$]*$/.test(tool.name)
    ? `${CONFIG.name}.${tool.name}`
    : `${CONFIG.name}[${JSON.stringify(tool.name)}]`;
  return `/** ${doc} */\n${accessor}(${param}): Promise<any>;`;
}

const MAX_ATTACHED_MEDIA = 4;

function unwrapMcpResult(mcpRes, capturedMedia = null) {
  let payload;
  const mediaRefs = [];
  if (Array.isArray(mcpRes?.content)) {
    for (const block of mcpRes.content) {
      if (block && (block.type === "image" || block.type === "audio") && typeof block.data === "string") {
        let attached = false;
        let index = null;
        if (Array.isArray(capturedMedia) && capturedMedia.length < MAX_ATTACHED_MEDIA) {
          index = capturedMedia.length;
          capturedMedia.push({
            type: block.type,
            data: block.data,
            mimeType: block.mimeType || (block.type === "image" ? "image/png" : "application/octet-stream"),
          });
          attached = true;
        }
        mediaRefs.push({
          type: block.type,
          mimeType: block.mimeType || null,
          base64_chars: block.data.length,
          attached,
          ...(index !== null ? { attachment_index: index } : {}),
        });
      }
    }
  }
  if (mcpRes?.structuredContent !== undefined) {
    payload = mcpRes.structuredContent;
  } else if (Array.isArray(mcpRes?.content)) {
    const textParts = mcpRes.content
      .filter((c) => c.type === "text")
      .map((c) => c.text)
      .join("\n");
    if (textParts) {
      try {
        payload = JSON.parse(textParts);
      } catch {
        payload = textParts;
      }
    } else if (mediaRefs.length > 0) {
      payload = { media: mediaRefs };
    } else {
      payload = "";
    }
  } else {
    payload = mcpRes;
  }

  if (mediaRefs.length > 0 && payload && typeof payload === "object" && !Array.isArray(payload) && !payload.media) {
    payload = { ...payload, _media: mediaRefs };
  } else if (mediaRefs.length > 0 && typeof payload === "string") {
    payload = { text: payload, _media: mediaRefs };
  }

  if (mcpRes?.isError) {
    const msg =
      typeof payload === "string"
        ? payload.slice(0, 2400)
        : JSON.stringify(payload).slice(0, 2400);
    const err = new Error(`Upstream tool error: ${msg}`);
    err.toolPayload = payload;
    throw err;
  }
  return payload;
}

async function handleSearchTools(upstream, args = {}) {
  await upstream.ensureReady();
  const query = typeof args.query === "string" ? args.query.trim().toLowerCase() : "";
  const domainFilter = typeof args.domain === "string" ? args.domain.trim().toLowerCase() : "";
  const detailed = Boolean(args.detailed);
  const limit = Math.min(Math.max(Number(args.limit) || 15, 1), 50);

  const domainCounts = {};
  for (const t of upstream.tools) {
    const d = classifyDomain(t);
    domainCounts[d] = (domainCounts[d] || 0) + 1;
  }

  if (!query && !domainFilter) {
    return {
      total_tools: upstream.tools.length,
      domains: domainCounts,
      ...(RESULT_HINT ? { result_envelope: RESULT_HINT } : {}),
      usage: `Pass \`domain\` and/or \`query\` (space-separated keywords) to get compact TypeScript signatures for calling tools inside \`${CONFIG.name}_execute_code\` via \`await ${CONFIG.name}.<tool_name>(args)\`.`,
    };
  }

  const terms = query ? query.split(/\s+/).filter(Boolean) : [];
  const scored = [];
  for (const t of upstream.tools) {
    const d = classifyDomain(t);
    if (domainFilter && d !== domainFilter) continue;
    if (terms.length === 0) {
      scored.push({ tool: t, domain: d, score: 1 });
      continue;
    }
    const nameL = t.name.toLowerCase();
    const descL = (t.description || "").toLowerCase();
    let score = 0;
    for (const term of terms) {
      if (nameL === term) score += 10;
      else if (nameL.includes(term)) score += 5;
      else if (descL.includes(term)) score += 2;
      else if (d.includes(term)) score += 1;
    }
    if (score > 0) scored.push({ tool: t, domain: d, score });
  }

  scored.sort((a, b) => b.score - a.score || a.tool.name.localeCompare(b.tool.name));
  const selected = scored.slice(0, limit);

  return {
    total_tools: upstream.tools.length,
    matched: scored.length,
    returned: selected.length,
    domains: domainCounts,
    ...(RESULT_HINT ? { result_envelope: RESULT_HINT } : {}),
    typescript_api: selected.map((s) => toolToTsDecl(s.tool, detailed)).join("\n\n"),
  };
}

async function handleExecuteCode(upstream, args = {}) {
  await upstream.ensureReady();
  const code = typeof args.code === "string" ? args.code : "";
  if (!code.trim()) {
    throw new Error("`code` must be a non-empty JavaScript async body.");
  }
  const timeoutMs = Math.min(Math.max(Number(args.timeout_ms) || CONFIG.timeoutMs, 1000), 600000);
  const maxOutputChars = Math.min(
    Math.max(Number(args.max_output_chars) || CONFIG.maxOutputChars, 1000),
    512000,
  );

  const logs = [];
  const capturedMedia = [];
  const stats = {
    upstream_calls: 0,
    upstream_tools_called: [],
    upstream_raw_bytes: 0,
  };

  const apiProxy = new Proxy(Object.create(null), {
    get(_target, prop) {
      if (typeof prop !== "string") return undefined;
      if (prop === "then") return undefined;
      return async (toolArgs = {}) => {
        stats.upstream_calls += 1;
        stats.upstream_tools_called.push(prop);
        const { result, rawBytes } = await upstream.callTool(prop, toolArgs, timeoutMs);
        stats.upstream_raw_bytes += rawBytes;
        return unwrapMcpResult(result, capturedMedia);
      };
    },
  });

  const formatLogArg = (a) => {
    if (typeof a === "string") return a;
    try {
      return JSON.stringify(a);
    } catch {
      return String(a);
    }
  };

  const sandboxConsole = Object.freeze({
    log: (...a) => logs.push(a.map(formatLogArg).join(" ")),
    info: (...a) => logs.push(a.map(formatLogArg).join(" ")),
    warn: (...a) => logs.push("[warn] " + a.map(formatLogArg).join(" ")),
    error: (...a) => logs.push("[error] " + a.map(formatLogArg).join(" ")),
  });

  const sandboxGlobals = {
    api: apiProxy,
    [CONFIG.name]: apiProxy,
    console: sandboxConsole,
    JSON,
    Math,
    Date,
    Array,
    Object,
    Map,
    Set,
    RegExp,
    Number,
    String,
    Boolean,
    Promise,
    Error,
    TypeError,
    RangeError,
    URL,
    URLSearchParams,
  };

  const context = vm.createContext(sandboxGlobals, {
    name: `${CONFIG.name}-codemode-sandbox`,
    codeGeneration: { strings: false, wasm: false },
  });

  const wrappedSource = `(async () => {\n${code}\n})()`;
  const script = new vm.Script(wrappedSource, {
    filename: `${CONFIG.name}-codemode-script.js`,
  });

  let resultValue;
  let timer;
  try {
    const execPromise = script.runInContext(context, { timeout: 10000 });
    const timeoutPromise = new Promise((_, reject) => {
      timer = setTimeout(
        () => reject(new Error(`Code Mode execution timed out after ${timeoutMs}ms`)),
        timeoutMs,
      );
    });
    resultValue = await Promise.race([execPromise, timeoutPromise]);
  } finally {
    clearTimeout(timer);
  }

  let output = {
    result: resultValue === undefined ? null : resultValue,
    ...(logs.length > 0 ? { logs } : {}),
    _codemode_stats: stats,
  };

  let serialized = JSON.stringify(output);
  if (serialized.length > maxOutputChars) {
    output = {
      truncated: true,
      max_output_chars: maxOutputChars,
      preview: serialized.slice(0, maxOutputChars - 500),
      _codemode_stats: stats,
    };
    serialized = JSON.stringify(output);
  }

  return { text: serialized, media: capturedMedia };
}

const SEARCH_TOOL_NAME = `${CONFIG.name}_search_tools`;
const EXEC_TOOL_NAME = `${CONFIG.name}_execute_code`;

function buildToolDefinitions(upstreamCount) {
  const countLabel = upstreamCount > 0 ? `${upstreamCount} upstream tools` : "upstream tools";
  return [
    {
      name: SEARCH_TOOL_NAME,
      description: `Discover ${CONFIG.name} MCP tools (${countLabel}) and get compact TypeScript signatures for calling them via \`${EXEC_TOOL_NAME}\`. Omit \`query\` and \`domain\` to list domains and counts.`,
      inputSchema: {
        type: "object",
        properties: {
          query: { type: "string", description: "Space-separated search keywords." },
          domain: { type: "string", description: "Optional domain filter returned by calling with no arguments." },
          detailed: { type: "boolean", description: "Include full upstream tool descriptions instead of one-sentence summaries." },
          limit: { type: "integer", description: "Maximum signatures to return (default 15, max 50)." },
        },
        additionalProperties: false,
      },
    },
    {
      name: EXEC_TOOL_NAME,
      description: `Execute an async JavaScript body in a sandboxed VM bound to the persistent \`${CONFIG.name}\` MCP session (\`await ${CONFIG.name}.<tool_name>(args)\` or \`await api.<tool_name>(args)\`).${RESULT_HINT ? " " + RESULT_HINT : ""} Chain calls, loop, filter, and aggregate large payloads locally so only the distilled return value enters context. No filesystem, network, or process globals are exposed; return a JSON-serializable object or use \`console.log\`.`,
      inputSchema: {
        type: "object",
        properties: {
          code: { type: "string", description: `Async JavaScript function body using \`await ${CONFIG.name}.<tool_name>(args)\` and \`return ...\`.` },
          timeout_ms: { type: "integer", description: `Execution timeout in ms (default ${CONFIG.timeoutMs}, max 600000).` },
          max_output_chars: { type: "integer", description: `Maximum returned JSON characters (default ${CONFIG.maxOutputChars}).` },
        },
        required: ["code"],
        additionalProperties: false,
      },
    },
  ];
}

const upstream = new UpstreamMcpClient(
  CONFIG.upstreamCmd,
  CONFIG.upstreamArgs,
  { ...process.env },
);

function send(obj) {
  process.stdout.write(JSON.stringify(obj) + "\n");
}

const rl = readline.createInterface({
  input: process.stdin,
  crlfDelay: Infinity,
});

rl.on("line", async (line) => {
  if (!line.trim()) return;
  let req;
  try {
    req = JSON.parse(line);
  } catch {
    return;
  }
  if (req.id === undefined) return;

  try {
    if (req.method === "initialize") {
      await upstream.ensureReady();
      const capabilities = { tools: {} };
      if (upstream.serverCapabilities.resources) capabilities.resources = {};
      if (upstream.serverCapabilities.prompts) capabilities.prompts = {};
      send({
        jsonrpc: "2.0",
        id: req.id,
        result: {
          protocolVersion: req.params?.protocolVersion || "2024-11-05",
          capabilities,
          serverInfo: { name: `${CONFIG.name}-codemode-proxy`, version: "1.0.0" },
          instructions: `Code Mode proxy over persistent \`${CONFIG.name}\` MCP (${upstream.tools.length} upstream tools). Use \`${SEARCH_TOOL_NAME}\` to discover TypeScript signatures, then \`${EXEC_TOOL_NAME}\` to batch and filter calls via \`await ${CONFIG.name}.<tool>(args)\`.${RESULT_HINT ? " " + RESULT_HINT : ""}`,
        },
      });
    } else if (req.method === "ping") {
      send({ jsonrpc: "2.0", id: req.id, result: {} });
    } else if (req.method === "tools/list") {
      await upstream.ensureReady();
      send({
        jsonrpc: "2.0",
        id: req.id,
        result: { tools: buildToolDefinitions(upstream.tools.length) },
      });
    } else if (req.method === "tools/call") {
      const name = req.params?.name;
      const args = req.params?.arguments || {};
      if (name === SEARCH_TOOL_NAME) {
        const res = await handleSearchTools(upstream, args);
        send({
          jsonrpc: "2.0",
          id: req.id,
          result: { content: [{ type: "text", text: JSON.stringify(res, null, 2) }] },
        });
      } else if (name === EXEC_TOOL_NAME) {
        const { text, media } = await handleExecuteCode(upstream, args);
        send({
          jsonrpc: "2.0",
          id: req.id,
          result: { content: [{ type: "text", text }, ...media] },
        });
      } else {
        send({
          jsonrpc: "2.0",
          id: req.id,
          result: { isError: true, content: [{ type: "text", text: `Unknown Code Mode tool: ${name}` }] },
        });
      }
    } else if (
      req.method === "resources/list" ||
      req.method === "resources/read" ||
      req.method === "prompts/list" ||
      req.method === "prompts/get"
    ) {
      await upstream.ensureReady();
      const { result } = await upstream.request(req.method, req.params || {});
      send({ jsonrpc: "2.0", id: req.id, result });
    } else {
      send({
        jsonrpc: "2.0",
        id: req.id,
        error: { code: -32601, message: `Method not found: ${req.method}` },
      });
    }
  } catch (err) {
    send({
      jsonrpc: "2.0",
      id: req.id,
      result: {
        isError: true,
        content: [{ type: "text", text: err instanceof Error ? err.message : String(err) }],
      },
    });
  }
});

const shutdown = () => {
  upstream.close();
  process.exit(0);
};
rl.on("close", shutdown);
process.on("SIGINT", shutdown);
process.on("SIGTERM", shutdown);
process.on("exit", () => upstream.close());
