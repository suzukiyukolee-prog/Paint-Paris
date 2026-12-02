#!/usr/bin/env bash
# 재질 텍스처 6장(assets/2d/Paris*.png)을 로블록스에 이미지(Decal)로 올림 (Open Cloud Assets API)
# 사용: ROBLOX_USER_ID=<키 주인의 사용자 번호> ROBLOX_API_KEY=<키> tools/upload_textures.sh
#   - 키 권한: Assets 읽기·쓰기. 올리는 주인(userId)은 키를 만든 계정이어야 함
#   - 키는 채팅·파일에 적지 말고 환경 변수로만 넣기
# 끝나면 "이름 = 번호" 6줄이 나옴 → default.project.json 의 MaterialService 항목 ColorMap 에 적음
set -euo pipefail
: "${ROBLOX_USER_ID:?ROBLOX_USER_ID 가 필요합니다}"
cd "$(dirname "$0")/.."
hdr=()
[ -n "${ROBLOX_API_KEY:-}" ] && hdr=(-H "x-api-key: ${ROBLOX_API_KEY}")

upload() {
  local name=$1 file=assets/2d/$1.png op id r
  op=$(curl -sS -X POST "https://apis.roblox.com/assets/v1/assets" "${hdr[@]}" \
    --form-string "request={\"assetType\":\"Decal\",\"displayName\":\"$name\",\"description\":\"Paint Paris material texture\",\"creationContext\":{\"creator\":{\"userId\":\"${ROBLOX_USER_ID}\"}}}" \
    -F "fileContent=@$file;type=image/png")
  id=$(printf '%s' "$op" | sed -n 's/.*"operationId":"\([^"]*\)".*/\1/p')
  if [ -z "$id" ]; then echo "$name 실패: $op" >&2; return 1; fi
  for _ in $(seq 1 30); do
    r=$(curl -sS "https://apis.roblox.com/assets/v1/operations/$id" "${hdr[@]}")
    if printf '%s' "$r" | grep -q '"done":true'; then
      echo "$name = $(printf '%s' "$r" | sed -n 's/.*"assetId":"\([0-9]*\)".*/\1/p')"
      return 0
    fi
    sleep 3
  done
  echo "$name 아직 처리 중: operations/$id" >&2; return 1
}

for n in ParisPierre ParisTrottoir ParisAsphalte ParisPave ParisZinc ParisMetal; do
  upload "$n"
done
