#!/usr/bin/env bash
# 랜드마크 FBX(assets/landmarks/fbx/<id>.fbx)를 로블록스에 Model 에셋으로 올림 (Open Cloud Assets API)
# 사용: ROBLOX_USER_ID=<키 주인의 사용자 번호> tools/blender/upload_landmark.sh <id> [<id> ...]
#   API 키는 x-api-key 헤더. Claude 클라우드 환경에서는 네트워크 비밀이 자동으로 넣어 주므로 ROBLOX_API_KEY 를 비워 둠
#   키 권한: Assets 읽기·쓰기. 올리는 주인(userId)은 키를 만든 계정이어야 함
# 건물마다 "<id> = <assetId>," 한 줄을 출력 → src/server/MapConfig.luau 의 LandmarkAssetIds 에 붙여 넣기
set -uo pipefail
: "${ROBLOX_USER_ID:?ROBLOX_USER_ID 가 필요합니다}"
cd "$(dirname "$0")/../.."
hdr=()
[ -n "${ROBLOX_API_KEY:-}" ] && hdr=(-H "x-api-key: ${ROBLOX_API_KEY}")
for id in "$@"; do
  op=$(curl -sS -m 600 -X POST "https://apis.roblox.com/assets/v1/assets" "${hdr[@]}" \
    --form-string "request={\"assetType\":\"Model\",\"displayName\":\"Paris_${id:0:40}\",\"description\":\"Paint Paris landmark\",\"creationContext\":{\"creator\":{\"userId\":\"${ROBLOX_USER_ID}\"}}}" \
    -F "fileContent=@assets/landmarks/fbx/${id}.fbx;type=model/fbx")
  oid=$(printf '%s' "$op" | sed -n 's/.*"operationId":"\([^"]*\)".*/\1/p')
  if [ -z "$oid" ]; then echo "-- $id 실패: $op" >&2; continue; fi
  ok=""
  for _ in $(seq 1 60); do
    r=$(curl -sS -m 60 "https://apis.roblox.com/assets/v1/operations/$oid" "${hdr[@]}")
    if printf '%s' "$r" | grep -q '"done":true'; then
      aid=$(printf '%s' "$r" | sed -n 's/.*"assetId":"\([0-9]*\)".*/\1/p')
      if [ -n "$aid" ]; then echo "	$id = $aid,"; ok=1; else echo "-- $id 실패: $r" >&2; ok=1; fi
      break
    fi
    sleep 5
  done
  [ -n "$ok" ] || echo "-- $id 아직 처리 중: operations/$oid" >&2
done
