#!/usr/bin/env bash
# 행인 부품 키트(assets/peds/PedKit.fbx)를 로블록스에 Model 에셋으로 올림 (Open Cloud Assets API)
# 사용: ROBLOX_USER_ID=<키 주인의 사용자 번호> tools/peds_blender/upload_kit.sh
#   - API 키는 x-api-key 헤더로 보냄. Claude 클라우드 환경에서는 환경의 네트워크 비밀이 자동으로 넣어 주므로 ROBLOX_API_KEY 를 비워 둠
#   - 키 권한: Assets 읽기·쓰기. 올리는 주인(userId)은 키를 만든 계정이어야 함
# 끝나면 나온 assetId 를 src/shared/GameConfig.luau 의 Peds.KitAssetId 에 적음
set -euo pipefail
: "${ROBLOX_USER_ID:?ROBLOX_USER_ID 가 필요합니다}"
cd "$(dirname "$0")/../.."
hdr=()
[ -n "${ROBLOX_API_KEY:-}" ] && hdr=(-H "x-api-key: ${ROBLOX_API_KEY}")
op=$(curl -sS -X POST "https://apis.roblox.com/assets/v1/assets" "${hdr[@]}" \
  --form-string "request={\"assetType\":\"Model\",\"displayName\":\"ParisPedKit\",\"description\":\"Paint Paris pedestrian parts kit\",\"creationContext\":{\"creator\":{\"userId\":\"${ROBLOX_USER_ID}\"}}}" \
  -F "fileContent=@assets/peds/PedKit.fbx;type=model/fbx")
echo "$op"
id=$(printf '%s' "$op" | sed -n 's/.*"operationId":"\([^"]*\)".*/\1/p')
[ -n "$id" ] || exit 1
for _ in $(seq 1 30); do
  r=$(curl -sS "https://apis.roblox.com/assets/v1/operations/$id" "${hdr[@]}")
  if printf '%s' "$r" | grep -q '"done":true'; then echo "$r"; exit 0; fi
  sleep 5
done
echo "아직 처리 중: operations/$id" >&2; exit 1
