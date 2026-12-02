// data/osm_raw.json → src/data/*.luau (로블록스 맵 데이터) + data/preview.svg (위에서 본 미리보기)
// 사용: node convert.mjs
import { readFileSync, writeFileSync, mkdirSync, rmSync } from "node:fs";
import { createHash } from "node:crypto";
import pc from "polygon-clipping";
import earcut from "earcut";
import { project, HALF_X, HALF_Z, STUDS_PER_M } from "./area.mjs";

const M = STUDS_PER_M;
const LEVEL = { street: 0, berge: -16, water: -20, bottom: -40 }; // 스터드. 지형 격자(4)에 맞춤
const BERGE_W = 8 * M; // 아래 강변 산책로 폭 (수면 쪽으로 8m)
const CELL = 4; // 지형 격자

const raw = JSON.parse(readFileSync("../data/osm_raw.json", "utf8"));
const els = raw.elements;

// ---------- 기본 도구 ----------
const num = (s) => {
  if (s == null) return undefined;
  const m = String(s).replace(",", ".").match(/-?\d+(\.\d+)?/);
  return m ? parseFloat(m[0]) : undefined;
};
const hash = (n) => {
  let x = Number(n) % 2147483647;
  x = (x * 48271) % 2147483647;
  x = (x * 48271) % 2147483647;
  return x / 2147483647;
};
const r1 = (v) => {
  const r = Math.round(v * 10) / 10;
  return Object.is(r, -0) ? 0 : r;
};
const keyOf = (g) => `${g.lat},${g.lon}`;
const P = (g) => project(g.lat, g.lon);

function ringArea(r) {
  let a = 0;
  for (let i = 0, j = r.length - 1; i < r.length; j = i++) a += (r[j][0] + r[i][0]) * (r[j][1] - r[i][1]);
  return a / 2;
}
function stripClose(r) {
  if (r.length > 1 && r[0][0] === r[r.length - 1][0] && r[0][1] === r[r.length - 1][1]) return r.slice(0, -1);
  return r;
}
function closeRing(r) {
  const s = stripClose(r);
  return [...s, s[0]];
}
function pointInRing(x, z, r) {
  let inside = false;
  for (let i = 0, j = r.length - 1; i < r.length; j = i++) {
    const [xi, zi] = r[i], [xj, zj] = r[j];
    if (zi > z !== zj > z && x < ((xj - xi) * (z - zi)) / (zj - zi) + xi) inside = !inside;
  }
  return inside;
}
function pointInMulti(mp, x, z) {
  for (const poly of mp) {
    if (!poly.bb) poly.bb = bboxOf(poly[0]);
    const b = poly.bb;
    if (x < b[0] || x > b[2] || z < b[1] || z > b[3]) continue;
    if (!pointInRing(x, z, poly[0])) continue;
    let inHole = false;
    for (let h = 1; h < poly.length; h++) if (pointInRing(x, z, poly[h])) { inHole = true; break; }
    if (!inHole) return true;
  }
  return false;
}
function bboxOf(r) {
  let a = Infinity, b = Infinity, c = -Infinity, d = -Infinity;
  for (const [x, z] of r) { a = Math.min(a, x); b = Math.min(b, z); c = Math.max(c, x); d = Math.max(d, z); }
  return [a, b, c, d];
}
function segDist(px, pz, ax, az, bx, bz) {
  const dx = bx - ax, dz = bz - az;
  const L = dx * dx + dz * dz;
  let t = L ? ((px - ax) * dx + (pz - az) * dz) / L : 0;
  t = Math.max(0, Math.min(1, t));
  return Math.hypot(px - (ax + t * dx), pz - (az + t * dz));
}
// Douglas-Peucker
function simplifyLine(pts, tol) {
  if (pts.length <= 2) return pts.slice();
  const keep = new Uint8Array(pts.length);
  keep[0] = keep[pts.length - 1] = 1;
  const stack = [[0, pts.length - 1]];
  while (stack.length) {
    const [a, b] = stack.pop();
    let best = -1, bi = -1;
    for (let i = a + 1; i < b; i++) {
      const d = segDist(pts[i][0], pts[i][1], pts[a][0], pts[a][1], pts[b][0], pts[b][1]);
      if (d > best) { best = d; bi = i; }
    }
    if (best > tol) { keep[bi] = 1; stack.push([a, bi], [bi, b]); }
  }
  return pts.filter((_, i) => keep[i]);
}
function simplifyRing(ring, tol) {
  const s = stripClose(ring);
  if (s.length < 4) return s;
  // 가장 먼 두 점에서 나눠 각각 단순화 (닫힌 고리용)
  let far = 0, fd = -1;
  for (let i = 1; i < s.length; i++) {
    const d = Math.hypot(s[i][0] - s[0][0], s[i][1] - s[0][1]);
    if (d > fd) { fd = d; far = i; }
  }
  const a = simplifyLine(s.slice(0, far + 1), tol);
  const b = simplifyLine([...s.slice(far), s[0]], tol);
  return [...a, ...b.slice(1, -1)];
}

const RECT = [[[-HALF_X, -HALF_Z], [HALF_X, -HALF_Z], [HALF_X, HALF_Z], [-HALF_X, HALF_Z], [-HALF_X, -HALF_Z]]];
function clipToMap(mp) {
  try { return pc.intersection(mp, RECT); } catch { return []; }
}
const onBorder = (x, z) => Math.abs(Math.abs(x) - HALF_X) < 0.5 || Math.abs(Math.abs(z) - HALF_Z) < 0.5;

// OSM way/relation → 다각형(MultiPolygon, 스터드 좌표)
function assembleRings(lines) {
  const rings = [];
  const open = [];
  for (const l of lines) {
    if (l.length < 2) continue;
    if (keyOf(l[0]) === keyOf(l[l.length - 1])) rings.push(l);
    else open.push(l.slice());
  }
  while (open.length) {
    let cur = open.pop();
    let changed = true;
    while (keyOf(cur[0]) !== keyOf(cur[cur.length - 1]) && changed) {
      changed = false;
      for (let i = 0; i < open.length; i++) {
        const w = open[i];
        const end = keyOf(cur[cur.length - 1]), start = keyOf(cur[0]);
        if (keyOf(w[0]) === end) cur = cur.concat(w.slice(1));
        else if (keyOf(w[w.length - 1]) === end) cur = cur.concat(w.slice(0, -1).reverse());
        else if (keyOf(w[w.length - 1]) === start) cur = w.slice(0, -1).concat(cur);
        else if (keyOf(w[0]) === start) cur = w.slice(1).reverse().concat(cur);
        else continue;
        open.splice(i, 1);
        changed = true;
        break;
      }
    }
    if (keyOf(cur[0]) === keyOf(cur[cur.length - 1]) && cur.length >= 4) rings.push(cur);
  }
  return rings.map((r) => r.map(P));
}
function elementToMulti(e) {
  if (e.type === "way") {
    if (!e.geometry || e.geometry.length < 4) return [];
    if (keyOf(e.geometry[0]) !== keyOf(e.geometry[e.geometry.length - 1])) return [];
    return [[e.geometry.map(P)]];
  }
  if (e.type === "relation") {
    const outers = assembleRings(e.members.filter((m) => m.type === "way" && m.role !== "inner" && m.geometry).map((m) => m.geometry));
    const inners = assembleRings(e.members.filter((m) => m.type === "way" && m.role === "inner" && m.geometry).map((m) => m.geometry));
    const polys = outers.map((o) => [o]);
    for (const h of inners) {
      const host = polys.find((p) => pointInRing(h[0][0], h[0][1], p[0]));
      if (host) host.push(h);
    }
    return polys;
  }
  return [];
}

// ---------- 분류 ----------
const tags = (e) => e.tags || {};
const isBuilding = (t) => t.building && !["roof", "no", "canopy", "carport"].includes(t.building);
const ROAD_W = { motorway: 20, trunk: 20, primary: 18, secondary: 15, tertiary: 12, unclassified: 9, residential: 9, living_street: 7, pedestrian: 8, service: 5 };
const ROAD_KIND = { primary: 1, trunk: 1, motorway: 1, secondary: 1, tertiary: 2, unclassified: 3, residential: 3, living_street: 3, service: 3, pedestrian: 4, footway: 4 };

// ---------- 센강 ----------
let water = [];
for (const e of els) {
  const t = tags(e);
  const isWater = t.natural === "water" || t.waterway === "riverbank";
  if (!isWater) continue;
  const mp = elementToMulti(e);
  if (!mp.length) continue;
  const big = mp.reduce((s, p) => s + Math.abs(ringArea(p[0])), 0) / (M * M) > 20000;
  const river = t.water === "river" || /seine/i.test(t.name || "") || t.waterway === "riverbank" || big;
  if (!river) continue;
  try { water = pc.union(water, mp); } catch (err) { console.warn("water union 실패", e.id, err.message); }
}
water = clipToMap(water)
  .map((poly) => poly.map((r) => closeRing(simplifyRing(r, 1.5 * M))).filter((r) => r.length >= 4))
  .filter((p) => p.length && Math.abs(ringArea(p[0])) > 200 * M * M);
console.log(`센강 다각형 ${water.length}개, 꼭짓점 ${water.reduce((s, p) => s + p.reduce((a, r) => a + r.length, 0), 0)}`);

// 강 경계선 (지도 가장자리 제외)
const riverEdges = [];
for (const poly of water)
  for (const r of poly)
    for (let i = 0; i + 1 < r.length; i++) {
      const [ax, az] = r[i], [bx, bz] = r[i + 1];
      if (onBorder(ax, az) && onBorder(bx, bz) && (Math.abs(ax - bx) < 0.5 || Math.abs(az - bz) < 0.5)) continue;
      riverEdges.push([ax, az, bx, bz]);
    }
const allWaterEdges = [];
for (const poly of water) for (const r of poly) for (let i = 0; i + 1 < r.length; i++) allWaterEdges.push([r[i][0], r[i][1], r[i + 1][0], r[i + 1][1]]);

// ---------- 다리 ----------
let bridgePolys = [];
for (const e of els) {
  if (tags(e).man_made !== "bridge") continue;
  const mp = clipToMap(elementToMulti(e));
  for (const poly of mp) bridgePolys.push({ name: tags(e).name || "", poly: poly.map((r) => closeRing(simplifyRing(r, 0.5 * M))) });
}
const inBridgePoly = (x, z) => bridgePolys.some((b) => pointInMulti([b.poly], x, z));

// ---------- 도로 ----------
function clipSeg(ax, az, bx, bz) {
  // Liang-Barsky
  let t0 = 0, t1 = 1;
  const dx = bx - ax, dz = bz - az;
  const p = [-dx, dx, -dz, dz], q = [ax + HALF_X, HALF_X - ax, az + HALF_Z, HALF_Z - az];
  for (let i = 0; i < 4; i++) {
    if (p[i] === 0) { if (q[i] < 0) return null; continue; }
    const t = q[i] / p[i];
    if (p[i] < 0) { if (t > t1) return null; if (t > t0) t0 = t; }
    else { if (t < t0) return null; if (t < t1) t1 = t; }
  }
  return [ax + t0 * dx, az + t0 * dz, ax + t1 * dx, az + t1 * dz];
}
const roads = []; // {w,k,y,p}
const bridgeDecks = []; // {w,p:[ax,az,bx,bz],par}
for (const e of els) {
  if (e.type !== "way") continue;
  const t = tags(e);
  const hw = t.highway;
  if (!hw || t.area === "yes" || t.tunnel === "yes" || t.tunnel === "building_passage") continue;
  const isBridge = t.bridge && t.bridge !== "no";
  const footBridge = isBridge && ["footway", "path", "cycleway", "steps"].includes(hw);
  if (!(hw in ROAD_W) && !footBridge) continue;
  const layer = num(t.layer) || 0;
  if (layer < 0) continue; // 아래 강변 도로(조르주 퐁피두 강변로 등)는 1차 버전에서 제외
  let w = (num(t.width) || ROAD_W[hw] || 5) * M;
  const pts = simplifyLine(e.geometry.map(P), 1 * M);
  let cur = [];
  const flush = () => { if (cur.length >= 2) roads.push({ w: r1(w), k: ROAD_KIND[hw] || 3, p: cur.flat().map(r1) }); cur = []; };
  for (let i = 0; i + 1 < pts.length; i++) {
    const c = clipSeg(pts[i][0], pts[i][1], pts[i + 1][0], pts[i + 1][1]);
    if (!c) { flush(); continue; }
    const mx = (c[0] + c[2]) / 2, mz = (c[1] + c[3]) / 2;
    const overWater = pointInMulti(water, mx, mz);
    if (overWater) {
      flush();
      if (isBridge) {
        const covered = inBridgePoly(mx, mz);
        bridgeDecks.push({ w: r1(w + (covered ? 0 : 3 * M)), p: c.map(r1), par: !covered, name: t.name || "" });
        if (!footBridge) roads.push({ w: r1(w), k: ROAD_KIND[hw] || 3, p: c.map(r1) });
      }
      continue;
    }
    if (footBridge) continue; // 육교 중 물 위가 아닌 부분은 생략
    if (!cur.length) cur.push([c[0], c[1]]);
    cur.push([c[2], c[3]]);
    if (c[2] !== pts[i + 1][0] || c[3] !== pts[i + 1][1]) flush();
  }
  flush();
}
console.log(`도로 ${roads.length}줄, 다리 상판 조각 ${bridgeDecks.length}, 다리 윤곽 ${bridgePolys.length}`);

const nearBridge = (x, z, pad) =>
  inBridgePoly(x, z) || bridgeDecks.some((d) => segDist(x, z, d.p[0], d.p[1], d.p[2], d.p[3]) < d.w / 2 + pad);

// ---------- 경사로 (거리 → 아래 강변) ----------
const RAMP_LEN = 72, RAMP_W = 10, RAMP_GAP = 600;
const ramps = [];
{
  const cands = riverEdges
    .map((e) => ({ e, len: Math.hypot(e[2] - e[0], e[3] - e[1]) }))
    .filter((c) => c.len >= RAMP_LEN + 30)
    .sort((a, b) => b.len - a.len);
  for (const { e, len } of cands) {
    const [ax, az, bx, bz] = e;
    const dx = (bx - ax) / len, dz = (bz - az) / len;
    let nx = -dz, nz = dx; // 물 쪽 법선 찾기
    if (!pointInMulti(water, (ax + bx) / 2 + nx * 6, (az + bz) / 2 + nz * 6)) { nx = -nx; nz = -nz; }
    const sx = ax + dx * 15, sz = az + dz * 15;
    const tx = sx + dx * RAMP_LEN, tz = sz + dz * RAMP_LEN;
    const off = RAMP_W / 2 + 1;
    let ok = true;
    for (let s = 0; s <= 1.0001 && ok; s += 0.1) {
      const px = sx + (tx - sx) * s + nx * off, pz = sz + (tz - sz) * s + nz * off;
      if (!pointInMulti(water, px, pz)) ok = false;
      if (nearBridge(px, pz, 20)) ok = false;
      // 반대편 강변과 너무 가까우면(좁은 곳) 제외
      let minD = Infinity;
      for (const w of allWaterEdges) minD = Math.min(minD, segDist(px, pz, ...w));
      if (minD < off - 1) ok = false;
    }
    if (!ok) continue;
    if (ramps.some((r) => Math.hypot(r.a[0] - sx, r.a[1] - sz) < RAMP_GAP)) continue;
    ramps.push({ a: [r1(sx + nx * off), r1(sz + nz * off)], b: [r1(tx + nx * off), r1(tz + nz * off)], top: [sx, sz] });
  }
}
console.log(`강변 경사로 ${ramps.length}개`);

// ---------- 강둑 벽 / 난간 ----------
// 강둑 벽도 물 쪽(칠하는 면)이 +X 가 되도록 순서를 맞춤
for (const e of riverEdges) {
  const [ax, az, bx, bz] = e;
  const L = Math.hypot(bx - ax, bz - az) || 1;
  const px = (ax + bx) / 2 + (-(bz - az) / L) * 4, pz = (az + bz) / 2 + ((bx - ax) / L) * 4;
  if (!pointInMulti(water, px, pz)) { e[0] = bx; e[1] = bz; e[2] = ax; e[3] = az; }
}
const quayWalls = [], parapets = [], bridgeParapets = []; // bridgeParapets: {n: 다리 이름, p}
{
  const PIECE = 6;
  for (const [ax, az, bx, bz] of riverEdges) {
    quayWalls.push([ax, az, bx, bz].map(r1));
    const len = Math.hypot(bx - ax, bz - az);
    const n = Math.max(1, Math.ceil(len / PIECE));
    let runStart = null;
    for (let i = 0; i <= n; i++) {
      let keep = false;
      if (i < n) {
        const t0 = i / n, t1 = (i + 1) / n;
        const mx = ax + (bx - ax) * (t0 + t1) / 2, mz = az + (bz - az) * (t0 + t1) / 2;
        keep = !nearBridge(mx, mz, 2) && !ramps.some((r) => Math.hypot(r.top[0] - mx, r.top[1] - mz) < 12);
      }
      if (keep && runStart === null) runStart = i;
      if (!keep && runStart !== null) {
        const t0 = runStart / n, t1 = i / n;
        parapets.push([ax + (bx - ax) * t0, az + (bz - az) * t0, ax + (bx - ax) * t1, az + (bz - az) * t1].map(r1));
        runStart = null;
      }
    }
  }
}

// ---------- 다리 윤곽 상판 + 난간 ----------
const bridgeShapes = [];
for (const b of bridgePolys) {
  const verts = [], holes = [];
  for (const r of b.poly) {
    const s = stripClose(r);
    if (verts.length) holes.push(verts.length / 2);
    for (const [x, z] of s) verts.push(x, z);
  }
  const tri = earcut(verts, holes.length ? holes : undefined);
  if (!tri.length) continue;
  bridgeShapes.push({ r: b.poly.map((r) => stripClose(r).flat().map(r1)), t: tri.map((i) => i + 1), name: b.name });
  for (const r of b.poly)
    for (let i = 0; i + 1 < r.length; i++) {
      const [ax, az] = r[i], [bx, bz] = r[i + 1];
      if (pointInMulti(water, (ax + bx) / 2, (az + bz) / 2)) bridgeParapets.push({ n: b.name, p: [ax, az, bx, bz].map(r1) });
    }
}
for (const d of bridgeDecks) {
  if (!d.par) continue;
  const [ax, az, bx, bz] = d.p;
  const L = Math.hypot(bx - ax, bz - az) || 1;
  const nx = -(bz - az) / L * (d.w / 2), nz = (bx - ax) / L * (d.w / 2);
  bridgeParapets.push({ n: d.name, p: [ax + nx, az + nz, bx + nx, bz + nz].map(r1) }, { n: d.name, p: [ax - nx, az - nz, bx - nx, bz - nz].map(r1) });
}

// ---------- 건물 ----------
const LANDMARK_HEIGHT = [ // 대표 건물 몸체 높이 (m, 첨탑·종탑 제외). OSM 태그보다 우선
  [/^cath[ée]drale notre-dame/i, 33], [/^sainte-chapelle$/i, 36], [/^conciergerie/i, 28], [/^palais de justice/i, 30],
  [/^h[oô]tel de ville$/i, 28], [/^palais du louvre$/i, 27], [/^pyramide du louvre$/i, 21.6], [/^tour saint-jacques$/i, 52],
  [/^institut de france$/i, 30], [/^h[oô]tel de la monnaie$/i, 24], [/^[ée]glise saint-germain.l.auxerrois$/i, 30],
  [/^th[ée][aâ]tre du ch[aâ]telet$/i, 28], [/^th[ée][aâ]tre de la ville$/i, 26], [/^[ée]glise saint-gervais/i, 40],
  [/^la samaritaine$/i, 32], [/^centre georges pompidou$/i, 42], [/^[ée]glise saint-sulpice$/i, 34],
];
function buildingHeight(t, areaM2, id) {
  let h;
  if (t.name) for (const [re, v] of LANDMARK_HEIGHT) if (re.test(t.name)) { h = v; break; }
  if (h == null) h = num(t.height);
  if (h == null && t["building:levels"] != null) h = num(t["building:levels"]) * 3.2 + 1.5 + (num(t["roof:levels"]) || 0) * 2.8;
  if (h == null) h = areaM2 < 40 ? 4 : 17 + Math.floor(hash(id) * 7); // 오스만 건물 17~23m
  return Math.max(3, Math.min(h, 120));
}
// 대표 랜드마크만 따로 둔다 (Tripo 에셋 슬롯). 나머지는 블록 단위로 합친다.
const isHero = (t, areaM2) =>
  !!t.name && (LANDMARK_HEIGHT.some(([re]) => re.test(t.name)) ||
    (areaM2 > 2500 && (t.historic || t.tourism || t.amenity === "place_of_worship")));

const src = []; // 일반 건물 {mp, hM, bb}
const heroes = []; // {mp, h, m, name, slot}
let srcCount = 0;
for (const e of els) {
  const t = tags(e);
  const part = !!t["building:part"] && !t.building;
  if (!isBuilding(t) && !part) continue;
  if (t.location === "underground" || (num(t.layer) || 0) < 0) continue; // 지하 시설 제외
  if (part && !(num(t.height) >= 25)) continue; // 높은 파트(탑·종탑)만 따로 세움
  const mp = clipToMap(elementToMulti(e));
  if (!mp.length) continue;
  const areaM2 = mp.reduce((s, p) => s + Math.abs(ringArea(p[0])), 0) / (M * M);
  if (areaM2 < 6) continue;
  srcCount++;
  const hM = buildingHeight(t, areaM2, e.id);
  const minM = num(t.min_height) || 0;
  if (part || minM > 0 || isHero(t, areaM2)) {
    heroes.push({ mp, h: hM * M, m: minM * M, name: part ? undefined : t.name, slot: !part });
    continue;
  }
  src.push({ mp, hM, bb: bboxOf(mp[0][0]) });
}

// 높이 조회용 격자
const HB = 64, hIndex = new Map();
for (const s of src) {
  for (let gx = Math.floor(s.bb[0] / HB); gx <= Math.floor(s.bb[2] / HB); gx++)
    for (let gz = Math.floor(s.bb[1] / HB); gz <= Math.floor(s.bb[3] / HB); gz++) {
      const k = gx + "," + gz;
      if (!hIndex.has(k)) hIndex.set(k, []);
      hIndex.get(k).push(s);
    }
}
function heightAt(x, z) {
  for (const s of hIndex.get(Math.floor(x / HB) + "," + Math.floor(z / HB)) || [])
    if (pointInMulti(s.mp, x, z)) return s.hM * M;
  return null;
}

// 맞닿은 건물을 블록으로 합침 → 안쪽 벽이 사라짐
let blocksMP;
try { blocksMP = pc.union(...src.map((s) => s.mp)); }
catch (err) {
  console.warn("한 번에 합치기 실패, 나눠서 합침:", err.message);
  blocksMP = [];
  for (let i = 0; i < src.length; i += 300) blocksMP = pc.union(blocksMP, ...src.slice(i, i + 300).map((s) => s.mp));
}

const WALL_SEG = 20 * M; // 외벽 조각 길이(=나중에 외벽 모듈 슬롯 단위)
const HSTEP = 1 * M; // 높이 반올림
function wallsForRing(ring, fallbackH, sampler) {
  const out = [];
  const n = ring.length;
  for (let i = 0; i < n; i++) {
    const [ax, az] = ring[i], [bx, bz] = ring[(i + 1) % n];
    const len = Math.hypot(bx - ax, bz - az);
    if (len < 0.5) continue;
    const dx = (bx - ax) / len, dz = (bz - az) / len;
    let nx = -dz, nz = dx;
    const mx = (ax + bx) / 2, mz = (az + bz) / 2;
    // 로블록스 벽 파트의 +X(RightVector) = (-dz, dx). 바깥쪽이 늘 +X 가 되도록, 안쪽이 +X 면 끝점 순서를 뒤집어 저장
    const inwardIsPlusX = pointInRing(mx + nx * 1.5, mz + nz * 1.5, ring);
    if (!inwardIsPlusX) { nx = -nx; nz = -nz; }
    const pieces = Math.max(1, Math.round(len / WALL_SEG));
    let start = 0, curH = null;
    for (let p = 0; p <= pieces; p++) {
      let h = null;
      if (p < pieces) {
        const t = (p + 0.5) / pieces;
        h = sampler(ax + (bx - ax) * t + nx * 4, az + (bz - az) * t + nz * 4) ?? fallbackH;
        h = Math.round(h / HSTEP) * HSTEP;
      }
      if (curH !== null && h !== curH) {
        const t0 = start / pieces, t1 = p / pieces;
        const x0 = ax + (bx - ax) * t0, z0 = az + (bz - az) * t0, x1 = ax + (bx - ax) * t1, z1 = az + (bz - az) * t1;
        if (inwardIsPlusX) out.push(x1, z1, x0, z0, curH);
        else out.push(x0, z0, x1, z1, curH);
        start = p;
      }
      curH = h;
    }
  }
  return out.map(r1);
}
function roofTris(ring) {
  const verts = ring.flat();
  return earcut(verts).map((i) => i + 1);
}

const blocks = []; // {w:[x1,z1,x2,z2,h,...], r:[roof ring], t:[tris], h: roofH}
const wallCheck = { total: 0, outward: 0 };
for (const poly of blocksMP) {
  const outer = simplifyRing(poly[0], 1.2 * M); // 중정(구멍)은 거리에서 안 보이므로 버림
  if (outer.length < 3 || Math.abs(ringArea(outer)) < 15 * M * M) continue;
  const walls = wallsForRing(outer, 20 * M, heightAt);
  if (!walls.length) continue;
  let minH = Infinity;
  for (let i = 4; i < walls.length; i += 5) minH = Math.min(minH, walls[i]);
  const roofRing = simplifyRing(poly[0], 4 * M);
  const t = roofRing.length >= 3 ? roofTris(roofRing) : [];
  blocks.push({ h: r1(minH), w: walls, r: roofRing.flat().map(r1), t });
  // 검증: 벽 +X(RightVector = (-dz, dx)) 쪽 2스터드가 블록 바깥인지 (실제 외곽선 기준)
  for (let i = 0; i + 4 < walls.length; i += 5) {
    const [ax, az, bx, bz] = walls.slice(i, i + 4);
    const L = Math.hypot(bx - ax, bz - az);
    if (L < 4) continue;
    wallCheck.total++;
    const px = (ax + bx) / 2 + (-(bz - az) / L) * 2, pz = (az + bz) / 2 + ((bx - ax) / L) * 2;
    if (!pointInRing(px, pz, outer)) wallCheck.outward++;
  }
}

const heroShapes = [];
for (const h of heroes) {
  for (const poly of h.mp) {
    const outer = simplifyRing(poly[0], 0.8 * M);
    if (outer.length < 3 || Math.abs(ringArea(outer)) < 6 * M * M) continue;
    const walls = wallsForRing(outer, h.h, () => h.h);
    const t = roofTris(outer);
    heroShapes.push({ h: r1(h.h), m: h.m ? r1(h.m) : undefined, w: walls, r: outer.flat().map(r1), t, n: h.name });
  }
}
const singles = heroes; // 슬롯 계산용

// 랜드마크 슬롯 (Tripo 에셋 교체용): 방향이 있는 최소 사각형
function orientedBox(pts) {
  let best = null;
  for (let i = 0; i < pts.length; i++) {
    const [ax, az] = pts[i], [bx, bz] = pts[(i + 1) % pts.length];
    const L = Math.hypot(bx - ax, bz - az);
    if (L < 1e-6) continue;
    const ux = (bx - ax) / L, uz = (bz - az) / L;
    let mnU = Infinity, mxU = -Infinity, mnV = Infinity, mxV = -Infinity;
    for (const [x, z] of pts) { const u = x * ux + z * uz, v = -x * uz + z * ux; mnU = Math.min(mnU, u); mxU = Math.max(mxU, u); mnV = Math.min(mnV, v); mxV = Math.max(mxV, v); }
    const area = (mxU - mnU) * (mxV - mnV);
    if (!best || area < best.area) {
      const cu = (mnU + mxU) / 2, cv = (mnV + mxV) / 2;
      best = { area, cx: cu * ux - cv * uz, cz: cu * uz + cv * ux, sx: mxU - mnU, sz: mxV - mnV, yaw: Math.atan2(-uz, ux) };
    }
  }
  return best;
}
const slots = [];
for (const s of singles.filter((s) => s.slot)) {
  const pts = s.mp.flatMap((p) => stripClose(p[0]));
  const ob = orientedBox(pts);
  if (!ob) continue;
  const slug = s.name.normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/[^A-Za-z0-9]+/g, "_").replace(/^_|_$/g, "");
  if (slots.some((x) => x.id === slug)) continue;
  slots.push({ id: slug, name: s.name, x: r1(ob.cx), z: r1(ob.cz), sx: r1(ob.sx), sz: r1(ob.sz), h: r1(s.h), yaw: Math.round(ob.yaw * 1000) / 1000 });
}

// 다리 슬롯 (Tripo 에셋 교체용): 같은 이름의 다리 윤곽을 모아 방향 있는 사각형
const bridgeSlots = [];
{
  const byName = new Map();
  for (const b of bridgePolys) {
    if (!b.name) continue;
    if (!byName.has(b.name)) byName.set(b.name, []);
    byName.get(b.name).push(...stripClose(b.poly[0]));
  }
  for (const [name, pts] of byName) {
    const ob = orientedBox(pts);
    if (!ob) continue;
    const id = name.normalize("NFD").replace(/[̀-ͯ]/g, "").replace(/[^A-Za-z0-9]+/g, "_").replace(/^_|_$/g, "");
    bridgeSlots.push({ id, name, x: r1(ob.cx), z: r1(ob.cz), sx: r1(ob.sx), sz: r1(ob.sz), yaw: Math.round(ob.yaw * 1000) / 1000 });
  }
}
console.log(`다리 슬롯 ${bridgeSlots.length}개`);

// ---------- 지형 (4스터드 격자 줄 단위) ----------
let parks = [];
for (const e of els) {
  const t = tags(e);
  if (!(t.leisure === "park" || t.leisure === "garden" || t.landuse === "grass")) continue;
  for (const poly of clipToMap(elementToMulti(e))) parks.push(poly);
}
const x0 = Math.floor(-HALF_X / CELL) * CELL, x1 = Math.ceil(HALF_X / CELL) * CELL;
const z0 = Math.floor(-HALF_Z / CELL) * CELL, z1 = Math.ceil(HALF_Z / CELL) * CELL;
const NX = (x1 - x0) / CELL, NZ = (z1 - z0) / CELL;
// 1=강변 산책로, 2=물, 3=잔디
const grid = new Uint8Array(NX * NZ);
// 가장자리 거리 계산 가속용 버킷
const BK = 64;
const edgeBuckets = new Map();
for (const e of allWaterEdges) {
  const [ax, az, bx, bz] = e;
  for (let gx = Math.floor((Math.min(ax, bx) - BERGE_W) / BK); gx <= Math.floor((Math.max(ax, bx) + BERGE_W) / BK); gx++)
    for (let gz = Math.floor((Math.min(az, bz) - BERGE_W) / BK); gz <= Math.floor((Math.max(az, bz) + BERGE_W) / BK); gz++) {
      const k = gx + "," + gz;
      if (!edgeBuckets.has(k)) edgeBuckets.set(k, []);
      edgeBuckets.get(k).push(e);
    }
}
function nearEdge(x, z, d) {
  const list = edgeBuckets.get(Math.floor(x / BK) + "," + Math.floor(z / BK));
  if (!list) return false;
  for (const e of list) if (segDist(x, z, ...e) < d) return true;
  return false;
}
for (let iz = 0; iz < NZ; iz++) {
  const cz = z0 + (iz + 0.5) * CELL;
  for (let ix = 0; ix < NX; ix++) {
    const cx = x0 + (ix + 0.5) * CELL;
    let v = 0;
    if (pointInMulti(water, cx, cz)) v = nearEdge(cx, cz, BERGE_W) ? 1 : 2;
    else if (parks.length && pointInMulti(parks, cx, cz)) v = 3;
    grid[iz * NX + ix] = v;
  }
}
// 도로는 파트 대신 지형 재질(아스팔트)로 칠한다 → 파트 0개
for (const r of roads) {
  for (let i = 0; i + 3 < r.p.length; i += 2) {
    const [ax, az, bx, bz] = [r.p[i], r.p[i + 1], r.p[i + 2], r.p[i + 3]];
    const hw = r.w / 2;
    const ix0 = Math.max(0, Math.floor((Math.min(ax, bx) - hw - x0) / CELL)), ix1 = Math.min(NX - 1, Math.floor((Math.max(ax, bx) + hw - x0) / CELL));
    const iz0 = Math.max(0, Math.floor((Math.min(az, bz) - hw - z0) / CELL)), iz1 = Math.min(NZ - 1, Math.floor((Math.max(az, bz) + hw - z0) / CELL));
    for (let iz = iz0; iz <= iz1; iz++)
      for (let ix = ix0; ix <= ix1; ix++) {
        const k = iz * NX + ix, v = grid[k];
        if (v === 1 || v === 2) continue; // 강 위는 다리 파트가 담당
        if (segDist(x0 + (ix + 0.5) * CELL, z0 + (iz + 0.5) * CELL, ax, az, bx, bz) <= hw) grid[k] = 4;
      }
  }
}
// 줄 단위 구간 → 세로로 같은 구간 합치기 (FillBlock 호출 수 줄이기)
const rects = []; // [type, x0, z0, x1, z1]
{
  const active = new Map(); // "type,a,b" → rect
  for (let iz = 0; iz <= NZ; iz++) {
    const seen = new Set();
    if (iz < NZ) {
      let ix = 0;
      while (ix < NX) {
        const v = grid[iz * NX + ix];
        if (!v) { ix++; continue; }
        let j = ix;
        while (j < NX && grid[iz * NX + j] === v) j++;
        const k = `${v},${ix},${j}`;
        seen.add(k);
        if (active.has(k)) active.get(k)[4] = iz + 1;
        else active.set(k, [v, ix, iz, j, iz + 1]);
        ix = j;
      }
    }
    for (const [k, r] of active) if (!seen.has(k)) { rects.push(r); active.delete(k); }
  }
}
const terrain = rects.map(([v, a, b, c, d]) => [v, x0 + a * CELL, z0 + b * CELL, x0 + c * CELL, z0 + d * CELL]);
console.log(`지형 사각형 ${terrain.length}개 (격자 ${NX}×${NZ})`);

// ---------- 통계 ----------
const sumWalls = (list) => list.reduce((s, b) => s + b.w.length / 5, 0);
const sumTris = (list) => list.reduce((s, b) => s + b.t.length / 3, 0);
const stats = {
  sourceBuildings: srcCount,
  blocks: blocks.length,
  blockWallParts: sumWalls(blocks),
  blockRoofWedges_optional: sumTris(blocks) * 2,
  heroShapes: heroShapes.length,
  heroWallParts: sumWalls(heroShapes),
  heroRoofWedges: sumTris(heroShapes) * 2,
  quayWalls: quayWalls.length,
  parapets: parapets.length + bridgeParapets.length,
  bridgeDecks: bridgeDecks.length,
  bridgeShapeWedges: bridgeShapes.reduce((s, b) => s + b.t.length / 3, 0) * 2,
  ramps: ramps.length,
  slots: slots.length,
  terrainRects: terrain.length,
};
stats.wallOutwardRatio = Math.round((wallCheck.outward / Math.max(1, wallCheck.total)) * 10000) / 10000;
stats.partsDefault =stats.blockWallParts + stats.heroWallParts + stats.heroRoofWedges + stats.quayWalls + stats.parapets + stats.bridgeDecks + stats.bridgeShapeWedges + stats.ramps;
stats.partsWithAllRoofs = stats.partsDefault + stats.blockRoofWedges_optional;
console.log(stats);

// ---------- Luau 출력 ----------
function lua(v) {
  if (v === undefined || v === null) return "nil";
  if (Array.isArray(v)) return "{" + v.map(lua).join(",") + "}";
  if (typeof v === "number") return String(r1(v));
  if (typeof v === "string") return JSON.stringify(v);
  if (typeof v === "boolean") return String(v);
  return "{" + Object.entries(v).filter(([, x]) => x !== undefined).map(([k, x]) => `${k}=${lua(x)}`).join(",") + "}";
}
const HEADER = "-- 자동 생성 파일 (tools/convert.mjs). 직접 고치지 마세요.\n-- 지도 데이터 © OpenStreetMap contributors, ODbL 1.0\n";
const outDir = "../src/data";
rmSync(outDir, { recursive: true, force: true });
mkdirSync(outDir, { recursive: true });
const chunks = [];
{
  let cur = [], size = 0;
  for (const b of blocks) {
    const s = lua(b);
    if (size + s.length > 350_000 && cur.length) { chunks.push(cur); cur = []; size = 0; }
    cur.push(s); size += s.length + 2;
  }
  if (cur.length) chunks.push(cur);
}
chunks.forEach((c, i) => writeFileSync(`${outDir}/Blocks${i + 1}.luau`, HEADER + "-- 블록: w={x1,z1,x2,z2,높이, ...} 외벽 조각, r=지붕 윤곽, t=지붕 삼각형, h=지붕 높이\nreturn {\n" + c.join(",\n") + "\n}\n"));
writeFileSync(`${outDir}/Heroes.luau`, HEADER + "-- 랜드마크(합치지 않은 건물): w=외벽 조각, r=윤곽, t=지붕 삼각형, h=높이, m=시작 높이, n=이름\nreturn {\n" + heroShapes.map(lua).join(",\n") + "\n}\n");
// 시작 지점: 퐁뇌프 위 (없으면 지도 중심)
let spawn = [0, 0];
{
  const pn = bridgePolys.find((b) => /^pont neuf$/i.test(b.name));
  if (pn) {
    const s = stripClose(pn.poly[0]);
    // 퐁뇌프는 시테섬을 가로지르므로 다리 위(물 위) 점 중 중심에 가장 가까운 점
    const cx = s.reduce((a, p) => a + p[0], 0) / s.length, cz = s.reduce((a, p) => a + p[1], 0) / s.length;
    let best = null;
    for (let gx = -40; gx <= 40; gx++) for (let gz = -40; gz <= 40; gz++) {
      const x = cx + gx * 4, z = cz + gz * 4;
      if (!pointInMulti([pn.poly], x, z) || !pointInMulti(water, x, z)) continue;
      const d = Math.hypot(x - cx, z - cz);
      if (!best || d < best.d) best = { x, z, d };
    }
    if (best) spawn = [r1(best.x), r1(best.z)];
  }
}
// 데이터 지문: 미리 만든 맵(src/prebuilt/ParisMap.rbxm)이 이 데이터로 만든 것인지 확인용
const stamp = createHash("sha1").update(JSON.stringify([blocks, heroShapes, quayWalls, parapets, bridgeParapets, bridgeDecks, bridgeShapes, ramps, slots, bridgeSlots, spawn])).digest("hex").slice(0, 12);
const meta = {
  version: 2, stamp, wallOutward: Math.round((wallCheck.outward / Math.max(1, wallCheck.total)) * 10000) / 10000, studsPerM: M, halfX: HALF_X, halfZ: HALF_Z, cell: CELL,
  levels: LEVEL, blockChunks: chunks.length, spawn,
  attribution: "© OpenStreetMap contributors (ODbL)",
};
writeFileSync(`${outDir}/Meta.luau`, HEADER + "return " + lua(meta) + "\n");
writeFileSync(`${outDir}/Roads.luau`, HEADER + "return {\n" + roads.map(lua).join(",\n") + "\n}\n");
writeFileSync(`${outDir}/River.luau`, HEADER + "return " + lua({
  quayWalls, parapets, bridgeParapets, ramps: ramps.map((r) => ({ a: r.a, b: r.b })),
  decks: bridgeDecks.map((d) => ({ w: d.w, p: d.p, n: d.name || undefined })), shapes: bridgeShapes.map((s) => ({ r: s.r, t: s.t, n: s.name || undefined })),
  bridgeSlots,
}) + "\n");
// 도로 위 점 (경찰 순찰 목적지·생성 위치·체포 후 리스폰 위치). 40스터드 간격, 다리 위 제외
{
  const pts = [];
  const STEP = 40;
  for (const r of roads) {
    if (r.k === 4 && r.w < 6 * M) continue; // 좁은 보행로 제외
    for (let i = 0; i + 3 < r.p.length; i += 2) {
      const [ax, az, bx, bz] = [r.p[i], r.p[i + 1], r.p[i + 2], r.p[i + 3]];
      const len = Math.hypot(bx - ax, bz - az);
      for (let s = 0; s < len; s += STEP) {
        const x = ax + ((bx - ax) * s) / len, z = az + ((bz - az) * s) / len;
        if (Math.abs(x) > HALF_X - 20 || Math.abs(z) > HALF_Z - 20) continue;
        if (pointInMulti(water, x, z)) continue;
        pts.push(r1(x), r1(z));
      }
    }
  }
  writeFileSync(`${outDir}/RoadPoints.luau`, HEADER + "-- 도로 위 점 {x,z,x,z,...} (y=0)\nreturn {" + pts.join(",") + "}\n");
  console.log(`도로 점 ${pts.length / 2}개`);
}
// ---------- 거리 소품 (data/osm_props.json, node fetch_props.mjs) ----------
const propOut = {};
const propStats = {};
{
  let propsRaw = null;
  try { propsRaw = JSON.parse(readFileSync("../data/osm_props.json", "utf8")); } catch { console.warn("data/osm_props.json 없음 → 소품 생략 (node fetch_props.mjs)"); }
  // 건물 안 판정용: 블록 + 랜드마크
  const solids = [...blocksMP.map((p) => [p[0]]), ...heroes.flatMap((h) => h.mp.map((p) => [p[0]]))];
  const SB = 64, solidIdx = new Map();
  solids.forEach((poly, i) => {
    const bb = bboxOf(poly[0]);
    for (let gx = Math.floor(bb[0] / SB); gx <= Math.floor(bb[2] / SB); gx++)
      for (let gz = Math.floor(bb[1] / SB); gz <= Math.floor(bb[3] / SB); gz++) {
        const k = gx + "," + gz;
        if (!solidIdx.has(k)) solidIdx.set(k, []);
        solidIdx.get(k).push(poly);
      }
  });
  const inSolid = (x, z, pad = 0) => {
    for (const [ox, oz] of pad ? [[0, 0], [pad, 0], [-pad, 0], [0, pad], [0, -pad]] : [[0, 0]]) {
      const list = solidIdx.get(Math.floor((x + ox) / SB) + "," + Math.floor((z + oz) / SB));
      if (list && list.some((p) => pointInRing(x + ox, z + oz, p[0]))) return true;
    }
    return false;
  };
  // 가까운 도로 찾기용
  const RB = 96, roadIdx = new Map();
  for (const r of roads) for (let i = 0; i + 3 < r.p.length; i += 2) {
    const seg = [r.p[i], r.p[i + 1], r.p[i + 2], r.p[i + 3], r.w];
    for (let gx = Math.floor((Math.min(seg[0], seg[2]) - RB) / RB); gx <= Math.floor((Math.max(seg[0], seg[2]) + RB) / RB); gx++)
      for (let gz = Math.floor((Math.min(seg[1], seg[3]) - RB) / RB); gz <= Math.floor((Math.max(seg[1], seg[3]) + RB) / RB); gz++) {
        const k = gx + "," + gz;
        if (!roadIdx.has(k)) roadIdx.set(k, []);
        roadIdx.get(k).push(seg);
      }
  }
  function nearestRoad(x, z) {
    let best = null;
    for (const s of roadIdx.get(Math.floor(x / RB) + "," + Math.floor(z / RB)) || []) {
      const [ax, az, bx, bz, w] = s;
      const dx = bx - ax, dz = bz - az, L = dx * dx + dz * dz;
      const t = L ? Math.max(0, Math.min(1, ((x - ax) * dx + (z - az) * dz) / L)) : 0;
      const px = ax + t * dx, pz = az + t * dz, d = Math.hypot(x - px, z - pz);
      if (!best || d < best.d) best = { d, px, pz, w };
    }
    return best;
  }
  // 정면(로블록스 LookVector = (-sin y, -cos y))이 (dx,dz)를 보게 하는 각도
  const yawToward = (dx, dz) => Math.atan2(-dx, -dz);
  const r2 = (v) => Math.round(v * 100) / 100;

  const SPACING = { lamp: 10 * M, tree: 6 * M, bench: 4 * M, metro: 3 * M, morris: 3 * M, wallace: 3 * M, kiosk: 3 * M, terrace: 12 * M, bike: 8 * M, statue: 3 * M, fountain: 3 * M };
  const FACE_ROAD = new Set(["bench", "metro", "kiosk", "terrace", "bike", "statue", "morris", "wallace", "lamp"]);
  const kept = {};
  const grids = {};
  function tooClose(type, x, z) {
    const sp = SPACING[type] || 0;
    if (!sp) return false;
    const g = grids[type] || (grids[type] = new Map());
    const cx = Math.floor(x / sp), cz = Math.floor(z / sp);
    for (let i = -1; i <= 1; i++) for (let j = -1; j <= 1; j++)
      for (const [px, pz] of g.get(cx + i + "," + (cz + j)) || []) if (Math.hypot(px - x, pz - z) < sp) return true;
    const k = cx + "," + cz;
    if (!g.has(k)) g.set(k, []);
    g.get(k).push([x, z]);
    return false;
  }
  function add(type, x, z, yaw) {
    (kept[type] || (kept[type] = [])).push(r1(x), r1(z), r2(yaw));
  }
  const classify = (t) => {
    if (t.highway === "street_lamp") return "lamp";
    if (t.natural === "tree") return "tree";
    if (t.amenity === "bench") return "bench";
    if (t.railway === "subway_entrance") return "metro";
    if (t.advertising === "column") return "morris";
    if (t.amenity === "drinking_water" && Object.values(t).some((v) => /wallace/i.test(String(v)))) return "wallace";
    if (t.shop === "kiosk") return "kiosk";
    // 술집(bar·pub)은 넣지 않음: 카페·식당 테라스만 (술 표현 금지)
    if (["cafe", "restaurant"].includes(t.amenity) && t.outdoor_seating === "yes") return "terrace";
    if (t.amenity === "bicycle_rental") return "bike";
    if (t.tourism === "artwork" && ["statue", "sculpture", "bust"].includes(t.artwork_type)) return "statue";
    if (t.amenity === "fountain") return "fountain";
    return null; // 벽화·모자이크(저작권 작품) 등은 넣지 않음
  };
  const drop = { inside: 0, water: 0, spacing: 0, noRoad: 0 };
  for (const e of propsRaw ? propsRaw.elements : []) {
    if (e.type !== "node") continue;
    const type = classify(e.tags || {});
    if (!type) continue;
    let [x, z] = P(e);
    if (Math.abs(x) > HALF_X - 6 || Math.abs(z) > HALF_Z - 6) continue;
    const road = nearestRoad(x, z);
    let yaw = (hash(e.id) * 2 - 1) * Math.PI;
    if (type === "terrace") {
      // 가게 점(건물 안) → 가게 앞 보도: 도로 가장자리에서 2.5m 안쪽
      if (!road || road.d > 40 * M) { drop.noRoad++; continue; }
      let dx = x - road.px, dz = z - road.pz, L = Math.hypot(dx, dz) || 1;
      dx /= L; dz /= L;
      // 보도가 좁으면 도로 쪽으로 당김 (2.5m → 1.5m → 0.8m)
      for (const off of [2.5, 1.5, 0.8]) {
        x = road.px + dx * (road.w / 2 + off * M);
        z = road.pz + dz * (road.w / 2 + off * M);
        if (!inSolid(x, z, 1.5)) break;
      }
      yaw = yawToward(-dx, -dz);
    } else if (road && FACE_ROAD.has(type) && road.d > 0.5) {
      yaw = yawToward(road.px - x, road.pz - z);
    }
    if (pointInMulti(water, x, z) && !inBridgePoly(x, z)) { drop.water++; continue; }
    if (inSolid(x, z, type === "tree" ? 0 : 1.5)) { drop.inside++; continue; }
    if (tooClose(type, x, z)) { drop.spacing++; continue; }
    add(type, x, z, yaw);
  }

  // 부키니스트: 센강 양안 난간(바깥 고리) 위 초록 상자. 4개씩 붙여 놓고 한 칸 띄움
  {
    const BOX = 2 * M, GAP = 2 * M;
    for (const poly of water) {
      const ring = poly[0];
      for (let i = 0; i + 1 < ring.length; i++) {
        const [ax, az] = ring[i], [bx, bz] = ring[i + 1];
        if (onBorder(ax, az) && onBorder(bx, bz)) continue;
        const len = Math.hypot(bx - ax, bz - az);
        if (len < BOX * 2) continue;
        const dx = (bx - ax) / len, dz = (bz - az) / len;
        let nx = -dz, nz = dx; // 거리 쪽(물 반대) 법선
        if (pointInMulti(water, (ax + bx) / 2 + nx * 4, (az + bz) / 2 + nz * 4)) { nx = -nx; nz = -nz; }
        let k = 0;
        for (let s = BOX; s + BOX < len; s += BOX + 0.3) {
          k++;
          if (k % 5 === 0) { s += GAP; continue; }
          const x = ax + dx * s + nx * 0.4, z = az + dz * s + nz * 0.4;
          if (nearBridge(x, z, 3) || ramps.some((r) => Math.hypot(r.top[0] - x, r.top[1] - z) < 14)) continue;
          if (hash(Math.floor(x) * 31 + Math.floor(z)) < 0.25) continue; // 군데군데 비어 있게
          add("bouquiniste", x, z, yawToward(nx, nz));
        }
      }
    }
  }
  for (const [t, arr] of Object.entries(kept)) { propOut[t] = arr; propStats[t] = arr.length / 3; }
  console.log("소품:", propStats, "버림:", drop);
}
mkdirSync("../src/props", { recursive: true });
writeFileSync("../src/props/PropData.luau", HEADER + "-- 거리 소품 위치: 종류 = {x, z, yaw, ...} (y는 PropCatalog 의 baseY)\nreturn " + lua(propOut) + "\n");
stats.props = propStats;

// ======================================================================
// 구역 · 지도 이미지 · 스케이트 스팟 · 그라인드 선
// ======================================================================
// 건물 안 판정 (블록 바깥선 + 랜드마크)
const SOLIDS = [...blocksMP.map((p) => p[0]), ...heroes.flatMap((h) => h.mp.map((p) => p[0]))];
const SOLID_B = 64, solidIdx2 = new Map();
SOLIDS.forEach((ring) => {
  const bb = bboxOf(ring);
  for (let gx = Math.floor(bb[0] / SOLID_B); gx <= Math.floor(bb[2] / SOLID_B); gx++)
    for (let gz = Math.floor(bb[1] / SOLID_B); gz <= Math.floor(bb[3] / SOLID_B); gz++) {
      const k = gx + "," + gz;
      if (!solidIdx2.has(k)) solidIdx2.set(k, []);
      solidIdx2.get(k).push(ring);
    }
});
const isSolid = (x, z) => (solidIdx2.get(Math.floor(x / SOLID_B) + "," + Math.floor(z / SOLID_B)) || []).some((r) => pointInRing(x, z, r));
const gridAt = (x, z) => {
  const ix = Math.floor((x - x0) / CELL), iz = Math.floor((z - z0) / CELL);
  if (ix < 0 || iz < 0 || ix >= NX || iz >= NZ) return 255;
  return grid[iz * NX + ix];
};

// ---------- 구역 (64스터드 칸) ----------
const ZC = 64;
const ZNX = Math.ceil((2 * HALF_X) / ZC), ZNZ = Math.ceil((2 * HALF_Z) / ZC);
const zgrid = new Int8Array(ZNX * ZNZ).fill(-1);
const ZONES = [
  { id: "cite", name: "Île de la Cité", ko: "시테섬", color: "#ff3d7f" },
  { id: "stlouis", name: "Île Saint-Louis", ko: "생루이섬", color: "#a66bff" },
  { id: "louvre", name: "Louvre · Châtelet", ko: "루브르 · 샤틀레", color: "#ffd23f" },
  { id: "marais", name: "Hôtel de Ville · Marais", ko: "시청 · 마레", color: "#3fd6e0" },
  { id: "germain", name: "Saint-Germain", ko: "생제르맹", color: "#7cf06b" },
  { id: "latin", name: "Quartier Latin", ko: "라탱 지구", color: "#ff8a3d" },
];
const zIndex = Object.fromEntries(ZONES.map((z, i) => [z.id, i]));
const SPLIT_NORTH_X = 500, SPLIT_SOUTH_X = -700;
const cellCenter = (ix, iz) => [-HALF_X + (ix + 0.5) * ZC, -HALF_Z + (iz + 0.5) * ZC];
const zoneOf = (x, z) => {
  const ix = Math.floor((x + HALF_X) / ZC), iz = Math.floor((z + HALF_Z) / ZC);
  if (ix < 0 || iz < 0 || ix >= ZNX || iz >= ZNZ) return -1;
  return zgrid[iz * ZNX + ix];
};
{
  // 4스터드 지형 격자에서 땅 덩어리를 찾음 (강물·강변 산책로 = 물, 다리는 땅이 아님)
  // 위쪽 가장자리에 닿는 가장 큰 덩어리 = 우안, 아래쪽 = 좌안, 노트르담이 든 덩어리 = 시테섬, 나머지 큰 덩어리 = 생루이섬
  const N = NX * NZ;
  const comp = new Int32Array(N).fill(-1);
  const sizes = [];
  // 지형 격자는 지도보다 반 칸 넓어서, 지도 밖 칸까지 땅으로 치면 가장자리 띠가 양쪽 둑을 이어 버림 → 지도 안만
  const isLand = (k) => {
    if (!(grid[k] === 0 || grid[k] === 3 || grid[k] === 4)) return false;
    const ix = k % NX, iz = (k - ix) / NX;
    const cx = x0 + (ix + 0.5) * CELL, cz = z0 + (iz + 0.5) * CELL;
    return Math.abs(cx) < HALF_X - CELL && Math.abs(cz) < HALF_Z - CELL;
  };
  for (let s = 0; s < N; s++) {
    if (comp[s] >= 0 || !isLand(s)) continue;
    const id = sizes.length;
    let n = 0;
    const stack = [s];
    comp[s] = id;
    while (stack.length) {
      const k = stack.pop();
      n++;
      const ix = k % NX, iz = (k - ix) / NX;
      if (ix > 0 && comp[k - 1] < 0 && isLand(k - 1)) { comp[k - 1] = id; stack.push(k - 1); }
      if (ix < NX - 1 && comp[k + 1] < 0 && isLand(k + 1)) { comp[k + 1] = id; stack.push(k + 1); }
      if (iz > 0 && comp[k - NX] < 0 && isLand(k - NX)) { comp[k - NX] = id; stack.push(k - NX); }
      if (iz < NZ - 1 && comp[k + NX] < 0 && isLand(k + NX)) { comp[k + NX] = id; stack.push(k + NX); }
    }
    sizes.push(n);
  }
  // 가장자리에서 안쪽 8줄 안에 나타나는 가장 큰 덩어리
  const biggestTouching = (row, dir) => {
    let best = -1;
    for (let r = 0; r < 8; r++) {
      const rr = row + r * dir;
      for (let ix = 0; ix < NX; ix++) {
        const c = comp[rr * NX + ix];
        if (c >= 0 && (best < 0 || sizes[c] > sizes[best])) best = c;
      }
    }
    return best;
  };
  const northC = biggestTouching(0, 1), southC = biggestTouching(NZ - 1, -1);
  const compAt = (x, z) => {
    const ix = Math.floor((x - x0) / CELL), iz = Math.floor((z - z0) / CELL);
    return ix < 0 || iz < 0 || ix >= NX || iz >= NZ ? -1 : comp[iz * NX + ix];
  };
  const nd = slots.find((x) => /Notre_Dame/.test(x.id));
  const citeC = nd ? compAt(nd.x, nd.z) : -1;
  let stlouisC = -1;
  sizes.forEach((n, c) => {
    if (c !== northC && c !== southC && c !== citeC && n > 2000 && (stlouisC < 0 || n > sizes[stlouisC])) stlouisC = c;
  });
  console.log(`땅 덩어리 ${sizes.length}개: 우안 ${sizes[northC]}칸, 좌안 ${sizes[southC]}칸, 시테섬 ${sizes[citeC]}칸, 생루이섬 ${sizes[stlouisC]}칸`);
  if (northC === southC) console.warn("경고: 우안과 좌안이 한 덩어리로 이어져 있음");
  var landKind = new Int8Array(ZNX * ZNZ); // 0 물, 1 땅 (64스터드 칸 가운데 기준)
  for (let iz = 0; iz < ZNZ; iz++) for (let ix = 0; ix < ZNX; ix++) {
    const [cx, cz] = cellCenter(ix, iz);
    const c = compAt(cx, cz);
    if (c < 0) continue;
    let zi = -1;
    if (c === citeC) zi = zIndex.cite;
    else if (c === stlouisC) zi = zIndex.stlouis;
    else if (c === northC) zi = cx < SPLIT_NORTH_X ? zIndex.louvre : zIndex.marais;
    else if (c === southC) zi = cx < SPLIT_SOUTH_X ? zIndex.germain : zIndex.latin;
    if (zi >= 0) {
      zgrid[iz * ZNX + ix] = zi;
      landKind[iz * ZNX + ix] = 1;
    }
  }
  // 물 칸(다리 포함)은 가장 가까운 땅 구역으로
  let frontier = [];
  for (let k = 0; k < ZNX * ZNZ; k++) if (zgrid[k] >= 0) frontier.push(k);
  while (frontier.length) {
    const next = [];
    for (const k of frontier) {
      const ix = k % ZNX, iz = (k - ix) / ZNX;
      for (const [dx, dz] of [[1, 0], [-1, 0], [0, 1], [0, -1]]) {
        const nx = ix + dx, nz = iz + dz;
        if (nx < 0 || nz < 0 || nx >= ZNX || nz >= ZNZ) continue;
        const nk = nz * ZNX + nx;
        if (zgrid[nk] < 0) { zgrid[nk] = zgrid[k]; next.push(nk); }
      }
    }
    frontier = next;
  }
  // 구역별 중심·범위·시작 지점(구역 안 도로 점 중 중심에 가까운 곳)
  const acc = ZONES.map(() => ({ n: 0, sx: 0, sz: 0, x0: Infinity, z0: Infinity, x1: -Infinity, z1: -Infinity }));
  for (let k = 0; k < ZNX * ZNZ; k++) {
    const zi = zgrid[k];
    if (zi < 0 || landKind[k] === 0) continue;
    const [cx, cz] = cellCenter(k % ZNX, (k - (k % ZNX)) / ZNX);
    const a = acc[zi];
    a.n++; a.sx += cx; a.sz += cz;
    a.x0 = Math.min(a.x0, cx - ZC / 2); a.z0 = Math.min(a.z0, cz - ZC / 2); a.x1 = Math.max(a.x1, cx + ZC / 2); a.z1 = Math.max(a.z1, cz + ZC / 2);
  }
  ZONES.forEach((zn, i) => {
    const a = acc[i];
    zn.center = [r1(a.sx / Math.max(1, a.n)), r1(a.sz / Math.max(1, a.n))];
    zn.bounds = a.n ? [r1(a.x0), r1(a.z0), r1(a.x1), r1(a.z1)] : [zn.center[0], zn.center[1], zn.center[0], zn.center[1]];
    zn.cells = a.n;
    let best = null;
    for (const r of roads) for (let j = 0; j + 1 < r.p.length; j += 2) {
      const x = r.p[j], z = r.p[j + 1];
      if (zoneOf(x, z) !== i || pointInMulti(water, x, z) || isSolid(x, z)) continue;
      const d = Math.hypot(x - zn.center[0], z - zn.center[1]);
      if (!best || d < best.d) best = { x, z, d };
    }
    zn.spawn = best ? [r1(best.x), r1(best.z)] : zn.center;
  });
}
let zstr = "";
for (let k = 0; k < ZNX * ZNZ; k++) zstr += String.fromCharCode(97 + Math.max(0, zgrid[k]));

// ---------- 지도 이미지 (8스터드 = 1픽셀, 줄마다 반복 길이 압축) ----------
// 0 땅 1 도로 2 공원 3 물 4 강변 산책로 5 건물 6 랜드마크
const MPX = 8;
const MW = Math.ceil((2 * HALF_X) / MPX), MH = Math.ceil((2 * HALF_Z) / MPX);
const heroRings = heroes.flatMap((h) => h.mp.map((p) => p[0]));
const heroBB = heroRings.map((r) => bboxOf(r));
const mapPix = new Uint8Array(MW * MH);
for (let py = 0; py < MH; py++) for (let px = 0; px < MW; px++) {
  const x = -HALF_X + (px + 0.5) * MPX, z = -HALF_Z + (py + 0.5) * MPX;
  const g = gridAt(x, z);
  let v = g === 2 ? 3 : g === 1 ? 4 : g === 4 ? 1 : g === 3 ? 2 : 0;
  if (v === 0 || v === 2) {
    let hero = false;
    for (let i = 0; i < heroRings.length; i++) {
      const bb = heroBB[i];
      if (x >= bb[0] && x <= bb[2] && z >= bb[1] && z <= bb[3] && pointInRing(x, z, heroRings[i])) { hero = true; break; }
    }
    if (hero) v = 6;
    else if (isSolid(x, z)) v = 5;
  }
  mapPix[py * MW + px] = v;
}
const mapRows = [];
for (let py = 0; py < MH; py++) {
  let row = "", px = 0;
  while (px < MW) {
    const v = mapPix[py * MW + px];
    let n = 1;
    while (px + n < MW && mapPix[py * MW + px + n] === v) n++;
    row += String.fromCharCode(65 + v) + n.toString(36);
    px += n;
  }
  mapRows.push(row);
}

// ---------- 스케이트 스팟 (광장 빈자리에 렛지·레일·킥커·매뉴얼 패드) ----------
const SPOT_ANCHORS = [
  { id: "parvis_notre_dame", name: "Parvis Notre-Dame", ko: "노트르담 앞 광장", near: () => { const s = slots.find((x) => /Notre_Dame/.test(x.id)); return s && [s.x - 260, s.z]; } },
  { id: "hotel_de_ville", name: "Place de l'Hotel de Ville", ko: "시청 앞 광장", near: () => { const s = slots.find((x) => x.id === "Hotel_de_ville"); return s && [s.x - 300, s.z + 40]; } },
  { id: "chatelet", name: "Place du Chatelet", ko: "샤틀레 광장", near: () => { const a = slots.find((x) => x.id === "Theatre_du_Chatelet"), b = slots.find((x) => x.id === "Theatre_de_la_Ville"); return a && b && [(a.x + b.x) / 2, (a.z + b.z) / 2]; } },
  { id: "saint_michel", name: "Place Saint-Michel", ko: "생미셸 광장", near: () => [-300, 1350] },
  { id: "saint_sulpice", name: "Place Saint-Sulpice", ko: "생쉴피스 광장", near: () => { const s = slots.find((x) => x.id === "Eglise_Saint_Sulpice"); return s && [s.x + 330, s.z]; } },
  { id: "pompidou", name: "Place Georges-Pompidou", ko: "퐁피두 광장", near: () => { const s = slots.find((x) => x.id === "Centre_Georges_Pompidou"); return s && [s.x - 230, s.z]; } },
];
function clearanceAt(x, z, maxR) {
  for (let r = 8; r <= maxR; r += 8) {
    for (let a = 0; a < 16; a++) {
      const px = x + Math.cos((a / 16) * Math.PI * 2) * r, pz = z + Math.sin((a / 16) * Math.PI * 2) * r;
      const g = gridAt(px, pz);
      if ((g !== 0 && g !== 3) || isSolid(px, pz)) return r - 8;
    }
  }
  return maxR;
}
const spots = [];
for (const sp of SPOT_ANCHORS) {
  const c = sp.near();
  if (!c) continue;
  let best = null;
  for (let r = 0; r <= 260; r += 16) {
    for (let a = 0; a < (r === 0 ? 1 : 12); a++) {
      const x = c[0] + Math.cos((a / 12) * Math.PI * 2) * r, z = c[1] + Math.sin((a / 12) * Math.PI * 2) * r;
      if (Math.abs(x) > HALF_X - 60 || Math.abs(z) > HALF_Z - 60) continue;
      const g = gridAt(x, z);
      if ((g !== 0 && g !== 3) || isSolid(x, z)) continue;
      const cl = clearanceAt(x, z, 64);
      if (!best || cl > best.cl + 4 || (cl >= best.cl && r < best.r)) best = { x, z, cl, r };
    }
    if (best && best.cl >= 64) break;
  }
  if (!best || best.cl < 24) { console.log(`스케이트 스팟 ${sp.id}: 빈자리 부족 → 생략`); continue; }
  const zi = zoneOf(best.x, best.z);
  spots.push({ id: sp.id, name: sp.name, ko: sp.ko, x: r1(best.x), z: r1(best.z), s: Math.round(Math.min(1, best.cl / 56) * 100) / 100, zone: zi >= 0 ? ZONES[zi].id : undefined });
}
console.log(`스케이트 스팟 ${spots.length}개: ${spots.map((s) => s.ko + "(" + s.s + ")").join(", ")}`);

// ---------- 그라인드 선 (클라이언트 스케이트용): 강둑·다리 난간 위. 스팟 레일·렛지와 벤치는 런타임에 더함 ----------
const grindLines = [];
for (const p of [...parapets, ...bridgeParapets.map((b) => b.p)]) {
  const L = Math.hypot(p[2] - p[0], p[3] - p[1]);
  if (L >= 6) grindLines.push(p[0], p[1], p[2], p[3], 3);
}

writeFileSync("../src/props/MapInfo.luau", HEADER + "-- 구역·지도 이미지·스케이트 스팟·그라인드 선 (클라이언트·서버 공용)\nreturn " + lua({
  halfX: HALF_X, halfZ: HALF_Z, zoneCell: ZC, zoneNX: ZNX, zoneNZ: ZNZ, zones: ZONES, zoneGrid: zstr,
  mapScale: MPX, mapW: MW, mapH: MH, mapRows,
  spots, spotStamp: createHash("sha1").update(JSON.stringify(spots)).digest("hex").slice(0, 12), grindLines,
}) + "\n");
stats.zones = ZONES.map((z) => z.ko);
stats.spots = spots.length;
writeFileSync("../data/stats.json", JSON.stringify(stats, null, 2));
writeFileSync(`${outDir}/Terrain.luau`, HEADER + "-- {종류, x0, z0, x1, z1}  1=강변 산책로 2=물 3=잔디 4=도로\nreturn {\n" + terrain.map(lua).join(",\n") + "\n}\n");
writeFileSync(`${outDir}/Slots.luau`, HEADER + "-- 랜드마크 슬롯: ServerStorage.ParisAssets 안에 같은 id 이름의 Model을 넣으면 회색 박스 대신 배치됩니다.\nreturn {\n" + slots.map(lua).join(",\n") + "\n}\n");
writeFileSync("../data/stats.json", JSON.stringify(stats, null, 2));

// ---------- 3D 웹 미리보기용 데이터 (data/viewer.html 이 읽음) ----------
writeFileSync("../data/viewer.json", JSON.stringify({
  meta: { halfX: HALF_X, halfZ: HALF_Z, spawn, levels: LEVEL },
  grid: { x0, z0, nx: NX, nz: NZ, cell: CELL, b64: Buffer.from(grid).toString("base64") },
  blocks, heroes: heroShapes,
  river: { quayWalls, parapets: [...parapets, ...bridgeParapets.map((b) => b.p)], ramps: ramps.map((r) => ({ a: r.a, b: r.b })), decks: bridgeDecks.map((d) => ({ w: d.w, p: d.p })), shapes: bridgeShapes, bridgeSlots },
  slots, stats, props: propOut,
}));

// ---------- SVG 미리보기 ----------
{
  const S = 0.25; // 1px = 4스터드
  const W = Math.ceil(HALF_X * 2 * S), H = Math.ceil(HALF_Z * 2 * S);
  const tx = (x) => ((x + HALF_X) * S).toFixed(1), tz = (z) => ((z + HALF_Z) * S).toFixed(1);
  const path = (rings) => rings.map((r) => "M" + r.map(([x, z]) => `${tx(x)},${tz(z)}`).join("L") + "Z").join("");
  const flatRing = (f) => { const o = []; for (let i = 0; i < f.length; i += 2) o.push([f[i], f[i + 1]]); return o; };
  const COL = { 1: "#e9dfc9", 2: "#e3d5ba", 3: "#efe6d2", 4: "#ddd0b6", 5: "#c9a96e", 6: "#b9b2a6" };
  const o = [`<svg xmlns="http://www.w3.org/2000/svg" width="${W}" height="${H}" viewBox="0 0 ${W} ${H}" style="background:#d8d4cc">`];
  const TCOL = { 1: "#a39a8a", 2: "#4f86b8", 3: "#8fbf6a", 4: "#5d5f66" };
  for (const [v, a, b, c, d] of terrain) o.push(`<rect x="${tx(a)}" y="${tz(b)}" width="${((c - a) * S).toFixed(1)}" height="${((d - b) * S).toFixed(1)}" fill="${TCOL[v]}"/>`);
  for (const s of bridgeShapes) o.push(`<path d="${path(s.r.map(flatRing))}" fill="#bdb3a0" fill-rule="evenodd"/>`);
  for (const d of bridgeDecks) o.push(`<line x1="${tx(d.p[0])}" y1="${tz(d.p[1])}" x2="${tx(d.p[2])}" y2="${tz(d.p[3])}" stroke="#bdb3a0" stroke-width="${(d.w * S).toFixed(1)}"/>`);
  const hcol = (h) => { const k = Math.max(0, Math.min(1, (h / M - 12) / 14)); return `rgb(${Math.round(240 - k * 60)},${Math.round(228 - k * 70)},${Math.round(205 - k * 90)})`; };
  for (const b of blocks) {
    o.push(`<path d="${path([flatRing(b.r)])}" fill="#e9dfc9"/>`);
    for (let i = 0; i < b.w.length; i += 5) o.push(`<line x1="${tx(b.w[i])}" y1="${tz(b.w[i + 1])}" x2="${tx(b.w[i + 2])}" y2="${tz(b.w[i + 3])}" stroke="${hcol(b.w[i + 4])}" stroke-width="2"/>`);
  }
  for (const b of heroShapes) o.push(`<path d="${path([flatRing(b.r)])}" fill="#c9a96e" fill-opacity="${b.m ? 0.6 : 0.9}" stroke="#6b5a48" stroke-width="0.6"/>`);
  for (const p of [...parapets, ...bridgeParapets.map((b) => b.p)]) o.push(`<line x1="${tx(p[0])}" y1="${tz(p[1])}" x2="${tx(p[2])}" y2="${tz(p[3])}" stroke="#222" stroke-width="1"/>`);
  for (const r of ramps) o.push(`<line x1="${tx(r.a[0])}" y1="${tz(r.a[1])}" x2="${tx(r.b[0])}" y2="${tz(r.b[1])}" stroke="#ff3d7f" stroke-width="3"/>`);
  for (const s of slots) o.push(`<circle cx="${tx(s.x)}" cy="${tz(s.z)}" r="4" fill="#ff3d7f"/><text x="${tx(s.x)}" y="${(+tz(s.z) - 6).toFixed(1)}" font-size="11" font-family="sans-serif" text-anchor="middle" fill="#1b1530">${s.name.replace(/&/g, "&amp;").replace(/</g, "&lt;")}</text>`);
  o.push("</svg>");
  writeFileSync("../data/preview.svg", o.join("\n"));
}
console.log("완료: src/data/*.luau, data/preview.svg");
