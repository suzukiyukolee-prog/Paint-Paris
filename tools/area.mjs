// 맵 범위와 축척. 여기만 바꾸면 다른 구역도 같은 방식으로 만들 수 있다.
// 범위: 루브르(쿠르 카레)·퐁데자르 ~ 생루이섬, 생미셸 ~ 시청(오텔 드 빌)
export const BBOX = { south: 48.849, west: 2.334, north: 48.862, east: 2.36 };

// 1m = 3 스터드 (로블록스 기본 캐릭터 5스터드 ≈ 1.7m)
export const STUDS_PER_M = 3;

// 지도 중심 (투영 원점)
export const ORIGIN = { lat: (BBOX.south + BBOX.north) / 2, lon: (BBOX.west + BBOX.east) / 2 };

const M_PER_DEG_LAT = 110574;
const M_PER_DEG_LON = 111320 * Math.cos((ORIGIN.lat * Math.PI) / 180);

// 위경도 → 로블록스 X/Z (스터드). +X = 동쪽, +Z = 남쪽 (위에서 보면 북쪽이 화면 위)
export function project(lat, lon) {
  return [
    (lon - ORIGIN.lon) * M_PER_DEG_LON * STUDS_PER_M,
    -(lat - ORIGIN.lat) * M_PER_DEG_LAT * STUDS_PER_M,
  ];
}

export const HALF_X = ((BBOX.east - BBOX.west) / 2) * M_PER_DEG_LON * STUDS_PER_M;
export const HALF_Z = ((BBOX.north - BBOX.south) / 2) * M_PER_DEG_LAT * STUDS_PER_M;
