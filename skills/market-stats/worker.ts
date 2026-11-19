import { readFile, writeFile, rename, lstat, unlink } from "node:fs/promises";
import { randomUUID } from "node:crypto";
import { join } from "node:path";
import { homedir } from "node:os";
import { answerMarketQuestion } from "./agent.ts";
import { pool } from "../property-search/db.ts";

const workspace = join(
  homedir(),
  ".openclaw-idx-internship",
  "sandboxes",
  "workspace-18a1dc58f08c28157fa44e9a89e4b866"
);

const requestPath = join(workspace, "idx-market-request.json");
const responsePath = join(workspace, "idx-market-response.json");

let running = true;

process.on("SIGINT", () => { running = false; });
process.on("SIGTERM", () => { running = false; });

async function publishResponse(data: unknown): Promise<void> {
  const temporary = responsePath + "." + randomUUID() + ".tmp";

  try {
    await writeFile(temporary, JSON.stringify(data, null, 2), {
      encoding: "utf8",
      mode: 0o600,
      flag: "wx"
    });

    await rename(temporary, responsePath);
  } finally {
    await unlink(temporary).catch(error => {
      if (error.code !== "ENOENT") throw error;
    });
  }
}

async function processRequest(): Promise<void> {
  let requestId: string | null = null;

  try {
    const info = await lstat(requestPath);

    if (!info.isFile() || info.isSymbolicLink() || info.size > 2048) {
      throw new Error("Invalid market request file.");
    }

    const request = JSON.parse(await readFile(requestPath, "utf8"));

    if (request && typeof request === "object" &&
        !Array.isArray(request) &&
        typeof request.requestId === "string" &&
        /^[A-Za-z0-9_-]{1,64}$/.test(request.requestId)) {
      requestId = request.requestId;
    }

    if (!request || typeof request !== "object" || Array.isArray(request) ||
        Object.keys(request).some(key => !["requestId", "question"].includes(key)) ||
        requestId === null ||
        typeof request.question !== "string" ||
        request.question.length < 5 ||
        request.question.length > 500) {
      throw new Error("Invalid market request.");
    }

    const result = await answerMarketQuestion(request.question);

    await publishResponse({ requestId, ...result });
    console.log("Market question processed successfully.");
  } catch (error) {
    console.error("Market processing failed:",
      error instanceof Error ? error.message : "Unknown error");

    await publishResponse({
      requestId,
      status: "error",
      message: "The market statistics request could not be processed."
    });
  }
}

async function main(): Promise<void> {
  console.log("Persistent IDX market statistics worker started.");

  try {
    while (running) {
      try {
        await lstat(requestPath);
      } catch (error) {
        if ((error as NodeJS.ErrnoException).code === "ENOENT") {
          await new Promise(resolve => setTimeout(resolve, 300));
          continue;
        }
        throw error;
      }

      try {
        await processRequest();
      } catch (error) {
        console.error("Market worker error:",
          error instanceof Error ? error.message : "Unknown error");
      }

      await unlink(requestPath).catch(error => {
        if (error.code !== "ENOENT") throw error;
      });
    }
  } finally {
    await pool.end();
  }
}

void main().catch(error => {
  console.error("Market worker stopped:",
    error instanceof Error ? error.message : "Unknown error");
  process.exitCode = 1;
});
