// OSM에서 거리 소품 위치(점)를 받아 data/osm_props.json 으로 저장한다.
// 사용: node fetch_props.mjs
import { writeFileSync, mkdirSync } from "node:fs";
import { BBOX } from "./area.mjs";

const MIRRORS = [
  "https://overpass-api.de/api/interpreter",
  "https://overpass.kumi.systems/api/interpreter",
  "https://overpass.private.coffee/api/interpreter",
  "https://maps.mail.ru/osm/tools/overpass/api/interpreter",
];
const b = `${BBOX.south},${BBOX.west},${BBOX.north},${BBOX.east}`;
const query = `[out:json][timeout:120];
(
  node["highway"="street_lamp"](${b});
  node["natural"="tree"](${b});
  node["amenity"="bench"](${b});
  node["railway"="subway_entrance"](${b});
  node["advertising"="column"](${b});
  node["amenity"="drinking_water"](${b});
  node["shop"~"^(kiosk|newsagent)$"](${b});
  node["amenity"~"^(cafe|restaurant|bar)$"](${b});
  node["amenity"="bicycle_rental"](${b});
  node["tourism"="artwork"](${b});
  node["amenity"="fountain"](${b});
);
out body;`;

const sleep = (ms) => new Promise((r) => setTimeout(r, ms));
let wait = 5000;
for (let round = 0; round < 4; round++) {
  for (const url of MIRRORS) {
    try {
      console.log(`요청: ${url}`);
      const res = await fetch(url, {
        method: "POST",
        headers: { "User-Agent": "osm-greybox-builder/0.1", "Content-Type": "application/x-www-form-urlencoded" },
        body: "data=" + encodeURIComponent(query),
        signal: AbortSignal.timeout(180_000),
      });
      const text = await res.text();
      if (!res.ok || !text.trimStart().startsWith("{")) throw new Error(`${res.status} ${text.slice(0, 100).replace(/\s+/g, " ")}`);
      const json = JSON.parse(text);
      mkdirSync("../data", { recursive: true });
      writeFileSync("../data/osm_props.json", JSON.stringify(json));
      console.log(`완료: 점 ${json.elements.length}개 → data/osm_props.json`);
      process.exit(0);
    } catch (e) {
      console.log(`  실패: ${e.message}`);
    }
  }
  console.log(`${wait / 1000}초 후 다시 시도`);
  await sleep(wait);
  wait *= 2;
}
process.exit(1);
