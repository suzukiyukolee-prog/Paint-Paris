// OpenStreetMap(Overpass)에서 센강 중심 구역 데이터를 받아 data/osm_raw.json 으로 저장한다.
// 사용: node fetch_osm.mjs
import { writeFileSync, mkdirSync } from "node:fs";
import { BBOX } from "./area.mjs";

const MIRRORS = [
  "https://overpass-api.de/api/interpreter",
  "https://overpass.kumi.systems/api/interpreter",
  "https://overpass.private.coffee/api/interpreter",
  "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
];

const b = `${BBOX.south},${BBOX.west},${BBOX.north},${BBOX.east}`;
const query = `[out:json][timeout:180];
(
  way["building"](${b});
  relation["building"](${b});
  way["building:part"](${b});
  way["highway"](${b});
  way["natural"="water"](${b});
  relation["natural"="water"](${b});
  way["waterway"="riverbank"](${b});
  relation["waterway"="riverbank"](${b});
  way["leisure"~"^(park|garden)$"](${b});
  relation["leisure"~"^(park|garden)$"](${b});
  way["landuse"="grass"](${b});
  way["man_made"="bridge"](${b});
  relation["man_made"="bridge"](${b});
);
out geom;`;

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));

async function tryMirror(url) {
  const res = await fetch(url, {
    method: "POST",
    headers: { "User-Agent": "osm-greybox-builder/0.1", "Content-Type": "application/x-www-form-urlencoded" },
    body: "data=" + encodeURIComponent(query),
    signal: AbortSignal.timeout(240_000),
  });
  const text = await res.text();
  if (!res.ok || !text.trimStart().startsWith("{")) throw new Error(`${res.status} ${text.slice(0, 120).replace(/\s+/g, " ")}`);
  return JSON.parse(text);
}

let wait = 5000;
for (let round = 0; round < 4; round++) {
  for (const url of MIRRORS) {
    try {
      console.log(`요청: ${url}`);
      const json = await tryMirror(url);
      mkdirSync("../data", { recursive: true });
      writeFileSync("../data/osm_raw.json", JSON.stringify(json));
      console.log(`완료: 요소 ${json.elements.length}개 → data/osm_raw.json`);
      process.exit(0);
    } catch (e) {
      console.log(`  실패: ${e.message}`);
    }
  }
  console.log(`${wait / 1000}초 후 다시 시도`);
  await sleep(wait);
  wait *= 2;
}
console.error("모든 미러 실패");
process.exit(1);
