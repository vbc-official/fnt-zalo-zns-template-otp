#!/usr/bin/env bash
set -euo pipefail

SKILL_ID="408"
SKILL_SLUG="fnt-zalo-zns-template-otp"
REPO_URL="https://github.com/vbc-official/fnt-zalo-zns-template-otp.git"
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"

show_help() {
  cat <<EOF
Usage: bash scripts/quickstart.sh [--info | --inputs | --checklist | --template FILE | --validate FILE | --install DIR]
Skill: [${SKILL_ID}] ${SKILL_SLUG}
EOF
}

show_info() {
  printf 'Skill ID: %s\n' "${SKILL_ID}"
  printf 'Slug:     %s\n' "${SKILL_SLUG}"
  printf 'Repo:     %s\n' "${REPO_URL}"
}

show_inputs() {
  printf 'Required inputs for %s:\n' "${SKILL_SLUG}"
  printf '  - %s: %s\n' "Thông tin Zalo App & OA" "App ID, Secret Key, OA ID và cặp Access Token / Refresh Token khởi tạo ban đầu."
  printf '  - %s: %s\n' "Template ID đã duyệt" "Mã template_id trên trang quản trị ZNS kèm danh sách tên biến (template_data) và kiểu dữ liệu từng biến."
  printf '  - %s: %s\n' "Số điện thoại người nhận" "Số điện thoại chuẩn hóa định dạng quốc tế bỏ dấu '+' (ví dụ 84912345678)."
  printf '  - %s: %s\n' "Cơ chế lưu trữ Token tập trung" "Redis hoặc bảng DB có khóa phân tán (distributed lock) để lưu Refresh Token mới mỗi lần gia hạn."
}

show_checklist() {
  printf 'Verification checklist for %s:\n' "${SKILL_SLUG}"
  printf '%s\n' "1. [ ] ZaloTokenService có distributed lock đảm bảo refresh token an toàn trên nhiều node."
  printf '%s\n' "2. [ ] ZnsClient hỗ trợ gửi tin theo template_id, tracking_id và chuẩn hóa số điện thoại 84xxx."
  printf '%s\n' "3. [ ] Bảng ánh xạ mã lỗi ZNS (-108, -114, -109, -124...) sang hành động retry hoặc failover SMS."
  printf '%s\n' "4. [ ] Dashboard/log theo dõi tỷ lệ gửi thành công và cảnh báo số dư ZCA."
}

MODE="${1:---info}"
case "${MODE}" in
  --help|-h) show_help ;;
  --info) show_info ;;
  --inputs) show_inputs ;;
  --checklist) show_checklist ;;
  --template)
    OUT_FILE="${2:-input-template.json}"
    if command -v python >/dev/null 2>&1; then python "${SCRIPT_DIR}/run_skill.py" --template "${OUT_FILE}"; else node "${SCRIPT_DIR}/validate_skill.js" --template "${OUT_FILE}"; fi
    ;;
  --validate)
    IN_FILE="${2:?Missing input JSON file path}"
    if command -v python >/dev/null 2>&1; then python "${SCRIPT_DIR}/run_skill.py" --validate "${IN_FILE}"; else node "${SCRIPT_DIR}/validate_skill.js" --validate "${IN_FILE}"; fi
    ;;
  --install)
    TARGET_DIR="${2:-.agents/skills/${SKILL_SLUG}}"
    git clone "${REPO_URL}" "${TARGET_DIR}"
    ;;
  *)
    show_help
    exit 1
    ;;
esac
