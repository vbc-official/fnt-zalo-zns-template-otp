#!/usr/bin/env python3
"""Python runner and input validator for fnt-zalo-zns-template-otp."""

import argparse
import json
import sys
from pathlib import Path
from typing import Any, Dict, List

SKILL_SPEC: Dict[str, Any] = json.loads(r"""{
  "id": "408",
  "slug": "fnt-zalo-zns-template-otp",
  "title": "Tích hợp gửi thông báo chăm sóc và mã OTP qua Zalo ZNS chính thống",
  "description": "Triển khai hệ thống gửi tin nhắn thông báo giao dịch, xác nhận đơn hàng và mã OTP qua Zalo Notification Service (ZNS) chính thống, quản lý vòng đời Access/Refresh Token OA và xử lý mã lỗi trả về.",
  "category": "Tích hợp Web/App & Fintech Việt Nam",
  "language": "vi",
  "nd30Compliant": false,
  "inputsRequired": [
    {
      "field": "Thông tin Zalo App & OA",
      "detail": "App ID, Secret Key, OA ID và cặp Access Token / Refresh Token khởi tạo ban đầu."
    },
    {
      "field": "Template ID đã duyệt",
      "detail": "Mã template_id trên trang quản trị ZNS kèm danh sách tên biến (template_data) và kiểu dữ liệu từng biến."
    },
    {
      "field": "Số điện thoại người nhận",
      "detail": "Số điện thoại chuẩn hóa định dạng quốc tế bỏ dấu '+' (ví dụ 84912345678)."
    },
    {
      "field": "Cơ chế lưu trữ Token tập trung",
      "detail": "Redis hoặc bảng DB có khóa phân tán (distributed lock) để lưu Refresh Token mới mỗi lần gia hạn."
    }
  ],
  "workflowSteps": [
    {
      "stepTitle": "Xây dựng Token Manager an toàn cho Zalo OAuth v4",
      "actions": [
        "Lưu Access Token (TTL ~24h) và Refresh Token trong Redis/DB; dùng distributed lock (mutex) khi gọi API refresh để tránh 2 worker cùng làm mới làm hỏng Refresh Token.",
        "Ngay khi nhận response từ /v4/oa/access_token, ghi đè ngay cả access_token và refresh_token mới vào kho lưu trữ (vì Refresh Token cũ bị hủy ngay lập tức)."
      ]
    },
    {
      "stepTitle": "Chuẩn hóa số điện thoại và dữ liệu Template",
      "actions": [
        "Chuyển đổi số điện thoại Việt Nam (09x, 03x, +849x...) sang định dạng 84xxxxxxxxx theo yêu cầu của ZNS.",
        "Kiểm tra độ dài và định dạng từng tham số trong template_data (ví dụ chuỗi tối đa 30-100 ký tự tùy loại biến, ngày tháng theo dd/MM/yyyy) trước khi gửi."
      ]
    },
    {
      "stepTitle": "Gửi tin nhắn ZNS kèm tracking_id chống trùng",
      "actions": [
        "Truyền tracking_id duy nhất trong body request /message/template để đối soát và chống gửi lặp.",
        "Với môi trường dev/staging chưa muốn tốn phí, bật tham số mode: 'development' khi gửi cho tài khoản admin OA."
      ]
    },
    {
      "stepTitle": "Phân loại mã lỗi ZNS và kích hoạt kênh dự phòng",
      "actions": [
        "Nếu gặp lỗi -108 (số điện thoại không tồn tại trên Zalo) hoặc -114 (người dùng chặn nhận ZNS), đánh dấu ngay để chuyển sang SMS Brandname.",
        "Nếu gặp lỗi -124 (Access Token hết hạn), tự động refresh token một lần và retry request; nếu lỗi -109 (thiếu tiền tài khoản ZCA), bắn cảnh báo khẩn cấp cho vận hành."
      ]
    },
    {
      "stepTitle": "Lắng nghe Webhook trạng thái nhận tin ZNS",
      "actions": [
        "Tiếp nhận sự kiện user_received_message từ Zalo Webhook để xác nhận tin đã đến máy người dùng thực tế.",
        "Lưu log lịch sử gửi tin (msg_id, sent_time, status, error_code) phục vụ thống kê tỷ lệ thành công và đối soát cước."
      ]
    }
  ],
  "rules": [
    "Chuẩn số điện thoại ZNS: '84' + số điện thoại bỏ số 0 đầu (tổng độ dài 11 ký tự với thuê bao di động 10 số Việt Nam).",
    "Refresh Token Zalo OAuth v4 là single-use: gọi refresh thành công sẽ vô hiệu hóa token cũ ngay lập tức, bắt buộc phải khóa đồng bộ (lock) khi refresh.",
    "Giá trị biến trong template_data không được chứa ký tự xuống dòng hoặc vượt quá giới hạn ký tự đã đăng ký với Zalo."
  ],
  "pitfalls": [
    "Chạy nhiều instance backend cùng gọi refresh token một lúc gây race condition làm mất hiệu lực Refresh Token, phải quét QR cấp lại thủ công.",
    "Gửi nguyên số điện thoại dạng '0912345678' hoặc '+84912345678' khiến ZNS báo lỗi định dạng số điện thoại.",
    "Không xử lý fallback khi khách hàng không dùng Zalo (mã lỗi -108/-114) dẫn đến khách không nhận được mã OTP."
  ],
  "checklist": [
    "ZaloTokenService có distributed lock đảm bảo refresh token an toàn trên nhiều node.",
    "ZnsClient hỗ trợ gửi tin theo template_id, tracking_id và chuẩn hóa số điện thoại 84xxx.",
    "Bảng ánh xạ mã lỗi ZNS (-108, -114, -109, -124...) sang hành động retry hoặc failover SMS.",
    "Dashboard/log theo dõi tỷ lệ gửi thành công và cảnh báo số dư ZCA."
  ]
}""")


def build_template() -> Dict[str, str]:
    """Create starter JSON keyed by every required field."""
    return {item["field"]: "" for item in SKILL_SPEC["inputsRequired"]}


def validate_payload(payload: Dict[str, Any]) -> Dict[str, Any]:
    """Validate input JSON against required fields."""
    missing: List[str] = []
    present: List[str] = []
    for item in SKILL_SPEC["inputsRequired"]:
        field = item["field"]
        val = payload.get(field)
        if val is None or (isinstance(val, str) and not val.strip()):
            missing.append(field)
        else:
            present.append(field)
    total = len(SKILL_SPEC["inputsRequired"])
    score = round((len(present) / total) * 100, 1) if total else 100.0
    return {
        "skill": SKILL_SPEC["slug"],
        "ready": len(missing) == 0,
        "readinessPercent": score,
        "presentFields": present,
        "missingFields": missing,
    }


def render_runbook(payload: Dict[str, Any]) -> str:
    """Render structured Markdown runbook from supplied inputs."""
    lines = [
        f"# Runbook: [{SKILL_SPEC['id']}] {SKILL_SPEC['title']}",
        f"- Category: {SKILL_SPEC['category']}",
        "",
        "## Provided Inputs",
    ]
    for item in SKILL_SPEC["inputsRequired"]:
        field = item["field"]
        lines.append(f"- **{field}**: {payload.get(field, '<missing>')}")
    lines.append("")
    lines.append("## Workflow Steps")
    for idx, step in enumerate(SKILL_SPEC["workflowSteps"], start=1):
        lines.append(f"{idx}. **{step['stepTitle']}**")
        for act in step["actions"]:
            lines.append(f"   - {act}")
    lines.append("")
    lines.append("## Checklist")
    for chk in SKILL_SPEC["checklist"]:
        lines.append(f"- [ ] {chk}")
    return "\n".join(lines)


def main() -> int:
    parser = argparse.ArgumentParser(description=f"Runner for {SKILL_SPEC['slug']}")
    parser.add_argument("--info", action="store_true")
    parser.add_argument("--checklist", action="store_true")
    parser.add_argument("--template", metavar="FILE")
    parser.add_argument("--validate", metavar="FILE")
    parser.add_argument("--runbook", metavar="FILE")
    args = parser.parse_args()

    if args.template:
        out_path = Path(args.template)
        out_path.write_text(json.dumps(build_template(), indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"Wrote starter input template to {out_path}")
        return 0
    if args.validate:
        data = json.loads(Path(args.validate).read_text(encoding="utf-8"))
        report = validate_payload(data)
        print(json.dumps(report, indent=2, ensure_ascii=False))
        return 0 if report["ready"] else 2
    if args.runbook:
        data = json.loads(Path(args.runbook).read_text(encoding="utf-8"))
        print(render_runbook(data))
        return 0
    if args.checklist:
        for idx, chk in enumerate(SKILL_SPEC["checklist"], start=1):
            print(f"{idx}. [ ] {chk}")
        return 0

    print(json.dumps({
        "id": SKILL_SPEC["id"],
        "slug": SKILL_SPEC["slug"],
        "title": SKILL_SPEC["title"],
        "category": SKILL_SPEC["category"],
        "requiredInputCount": len(SKILL_SPEC["inputsRequired"]),
        "workflowStepCount": len(SKILL_SPEC["workflowSteps"]),
    }, indent=2, ensure_ascii=False))
    return 0


if __name__ == "__main__":
    sys.exit(main())
