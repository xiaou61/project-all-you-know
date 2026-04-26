import { spawn } from "node:child_process";
import { dirname, resolve } from "node:path";
import { fileURLToPath } from "node:url";

const [distDir, command, ...args] = process.argv.slice(2);

if (!distDir || !command) {
  console.error("Usage: node scripts/run-next.mjs <distDir> <next-command> [...args]");
  process.exit(1);
}

const scriptDir = dirname(fileURLToPath(import.meta.url));
const nextBin = resolve(scriptDir, "../node_modules/next/dist/bin/next");

const child = spawn(process.execPath, [nextBin, command, ...args], {
  env: {
    ...process.env,
    NEXT_DIST_DIR: distDir
  },
  stdio: "inherit"
});

child.on("error", (error) => {
  console.error(error);
  process.exit(1);
});

child.on("exit", (code, signal) => {
  if (signal) {
    process.kill(process.pid, signal);
    return;
  }
  process.exit(code ?? 1);
});
