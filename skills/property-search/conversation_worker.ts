import { readFile, writeFile, rename, lstat, unlink } from "node:fs/promises";
import { randomUUID } from "node:crypto";
import { join } from "node:path";
import { homedir } from "node:os";
import { handleConversationSearch } from "./conversation_search.ts";
import { pool } from "./db.ts";

const workspace = join(
  homedir(),
  ".openclaw-idx-internship",
  "sandboxes",
  "workspace-18a1dc58f08c28157fa44e9a89e4b866"
);

const requestPath = join(workspace, "idx-conversation-request.json");
const responsePath = join(workspace, "idx-conversation-response.json");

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
    if (!info.isFile() || info.isSymbolicLink() || info.size > 2048)
      throw new Error("Invalid conversation request file.");

    const request = JSON.parse(await readFile(requestPath, "utf8"));

    if (request && typeof request === "object" &&
        typeof request.requestId === "string" &&
        /^[A-Za-z0-9_-]{1,64}$/.test(request.requestId))
      requestId = request.requestId;

    if (!request || typeof request !== "object" || Array.isArray(request) ||
        Object.keys(request).some(key =>
          !["requestId", "userId", "message", "includeComps"].includes(key)) ||
        requestId === null ||
        typeof request.userId !== "string" ||
        !/^[A-Za-z0-9_-]{1,64}$/.test(request.userId) ||
        typeof request.message !== "string" ||
        request.message.length < 1 || request.message.length > 500 ||
        (request.includeComps !== undefined &&
         typeof request.includeComps !== "boolean"))
      throw new Error("Invalid conversation request.");

    const result = await handleConversationSearch(
      request.userId,
      request.message,
      request.includeComps === true
    );

    await publishResponse({ requestId, ...result });
    console.log("Conversation request processed:", result.status);
  } catch (error) {
    console.error("Conversation processing failed:",
      error instanceof Error ? error.message : "Unknown error");

    await publishResponse({
      requestId,
      status: "error",
      message: "The property search request could not be processed."
    });
  }
}

async function main(): Promise<void> {
  console.log("Persistent IDX conversation worker started.");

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
        console.error("Conversation processing failed:",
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
  console.error("Conversation worker stopped:",
    error instanceof Error ? error.message : "Unknown error");
  process.exitCode = 1;
});
