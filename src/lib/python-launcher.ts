import { spawn, type ChildProcess } from "node:child_process";
import path from "node:path";

const PYTHON_URL = "http://127.0.0.1:8000";

const globalForPy = globalThis as typeof globalThis & {
  __mpingesUvicorn?: ChildProcess;
  __mpingesStarting?: Promise<boolean>;
};

async function isHealthy(): Promise<boolean> {
  try {
    const res = await fetch(`${PYTHON_URL}/api/health`, {
      signal: AbortSignal.timeout(1500),
      cache: "no-store",
    });
    return res.ok;
  } catch {
    return false;
  }
}

export async function ensurePythonBackend(): Promise<boolean> {
  if (await isHealthy()) return true;

  if (!globalForPy.__mpingesStarting) {
    globalForPy.__mpingesStarting = (async () => {
      if (!globalForPy.__mpingesUvicorn || globalForPy.__mpingesUvicorn.exitCode !== null) {
        const root = process.cwd();
        const uvicorn = path.join(root, ".venv", "bin", "uvicorn");
        const child = spawn(
          uvicorn,
          ["app.main:app", "--host", "127.0.0.1", "--port", "8000"],
          {
            cwd: root,
            env: { ...process.env, PYTHONUNBUFFERED: "1" },
            stdio: ["ignore", "pipe", "pipe"],
            detached: false,
          }
        );
        child.stdout?.on("data", (d) => process.stdout.write(`[fastapi] ${d}`));
        child.stderr?.on("data", (d) => process.stderr.write(`[fastapi] ${d}`));
        child.on("exit", () => {
          globalForPy.__mpingesUvicorn = undefined;
        });
        globalForPy.__mpingesUvicorn = child;
      }

      for (let i = 0; i < 40; i++) {
        if (await isHealthy()) return true;
        await new Promise((r) => setTimeout(r, 500));
      }
      return false;
    })().finally(() => {
      globalForPy.__mpingesStarting = undefined;
    });
  }

  return globalForPy.__mpingesStarting;
}
