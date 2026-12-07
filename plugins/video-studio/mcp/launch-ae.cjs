const fs = require("node:fs");
const path = require("node:path");
const { spawn } = require("node:child_process");

// Launch the same bridge distribution as the CEP panel on this workstation.
function findBridge() {
  const override = process.env.AE_MCP_ENTRY;
  if (override) {
    if (path.isAbsolute(override) && fs.statSync(override, { throwIfNoEntry: false })?.isFile()) {
      return override;
    }
    throw new Error("AE_MCP_ENTRY must be the absolute path to the installed mcp/ae-mcp.js.");
  }
  if (process.env.LOCALAPPDATA) {
    const root = path.join(process.env.LOCALAPPDATA, "CodexTools", "aftereffects-mcp-bridge");
    if (fs.existsSync(root)) {
      const candidates = [root, ...fs.readdirSync(root, { withFileTypes: true })
        .filter((entry) => entry.isDirectory() && entry.name.startsWith("aftereffects-mcp-"))
        .map((entry) => path.join(root, entry.name))];
      const servers = candidates.map((dir) => path.join(dir, "mcp", "ae-mcp.js"))
        .filter((file) => fs.statSync(file, { throwIfNoEntry: false })?.isFile());
      if (servers.length === 1) return servers[0];
    }
  }
  throw new Error("Set AE_MCP_ENTRY to the matching After Effects Bridge mcp/ae-mcp.js, then restart Codex.");
}

try {
  const env = { ...process.env };
  const localFfmpeg = "F:/AutoCutVideo/ffmpeg.exe";
  if (!env.FFMPEG && process.platform === "win32" && fs.existsSync(localFfmpeg)) {
    env.FFMPEG = localFfmpeg;
  }
  const bridge = spawn(process.execPath, [findBridge()], { stdio: "inherit", windowsHide: true, env });
  bridge.on("error", (error) => {
    console.error(error.message);
    process.exitCode = 1;
  });
  bridge.on("exit", (code) => { process.exitCode = code ?? 1; });
} catch (error) {
  console.error(error.message);
  process.exitCode = 1;
}
