// data/ 폴더의 미리보기를 보여주는 간단한 서버
//   http://localhost:4790/            → 3D 미리보기 (viewer.html)
//   http://localhost:4790/preview.svg → 위에서 본 2D 지도
import { createServer } from "node:http";
import { readFile } from "node:fs/promises";
import { fileURLToPath } from "node:url";
import { join, dirname, basename, extname } from "node:path";

const dataDir = join(dirname(fileURLToPath(import.meta.url)), "..", "data");
const TYPES = { ".svg": "image/svg+xml", ".html": "text/html; charset=utf-8", ".json": "application/json" };
const ALLOWED = new Set(["viewer.html", "viewer.json", "preview.svg", "facades.json"]);
createServer(async (req, res) => {
  const name = basename(decodeURIComponent((req.url || "/").split("?")[0])) || "viewer.html";
  if (!ALLOWED.has(name)) { res.writeHead(404).end(); return; }
  try {
    const body = await readFile(join(dataDir, name));
    res.writeHead(200, { "Content-Type": TYPES[extname(name)], "Cache-Control": "no-store" }).end(body);
  } catch { res.writeHead(404).end(); }
}).listen(Number(process.env.PORT) || 4790, "127.0.0.1", () => console.log(`http://localhost:${Number(process.env.PORT) || 4790}/`));
