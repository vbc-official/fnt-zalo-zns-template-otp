# Tích hợp gửi thông báo chăm sóc và mã OTP qua Zalo ZNS chính thống

> **Nhóm chuyên môn:** Tích hợp Web/App & Fintech Việt Nam | **Kho độc lập:** `vbc-official/fnt-zalo-zns-template-otp` | **Giấy phép:** MIT

Triển khai hệ thống gửi tin nhắn thông báo giao dịch, xác nhận đơn hàng và mã OTP qua Zalo Notification Service (ZNS) chính thống, quản lý vòng đời Access/Refresh Token OA và xử lý mã lỗi trả về.

---

## 1. Chức năng cốt lõi của Skill

Skill này giúp AI Agent và người dùng thực hiện trọn vẹn nghiệp vụ **Tích hợp gửi thông báo chăm sóc và mã OTP qua Zalo ZNS chính thống** theo quy trình chuẩn hóa:
1. **Kiểm tra & thu thập đủ đầu vào bắt buộc:** Tự động rà soát 4 trường dữ liệu đầu vào trước khi xử lý.
2. **Thực thi theo quy trình 5 bước chuẩn:** Dẫn dắt từng bước từ phân tích điều kiện, áp dụng căn cứ pháp lý đến hoàn thiện hồ sơ/kết quả đầu ra.
3. **Kiểm soát rủi ro & nghiệm thu:** Áp dụng các quy tắc kiểm soát bắt buộc, cảnh báo lỗi thường gặp và xuất checklist nghiệm thu 4 điểm.

## 2. Khi nào kích hoạt & Câu lệnh gọi mẫu

- Doanh nghiệp cần gửi mã OTP đăng nhập/xác thực giao dịch hoặc thông báo trạng thái đơn hàng với chi phí tối ưu hơn SMS Brandname.
- Cần tích hợp API Zalo OA & ZNS vào backend có cơ chế tự động gia hạn OAuth2 Refresh Token không bị gián đoạn.
- Cần xử lý các trường hợp số điện thoại khách hàng chưa kích hoạt Zalo để chuyển sang kênh dự phòng.

**Ví dụ câu lệnh gọi AI Agent (Prompt mẫu):**
- *"Áp dụng skill `fnt-zalo-zns-template-otp` để thực hiện: Tích hợp gửi thông báo chăm sóc và mã OTP qua Zalo ZNS chính thống."*
- *"Kiểm tra dữ liệu đầu vào và lập checklist nghiệm thu cho nghiệp vụ Tích hợp gửi thông báo chăm sóc và mã OTP qua Zalo ZNS chính thống."*
- *"Hướng dẫn chi tiết từng bước và cảnh báo lỗi thường gặp khi làm Tích hợp gửi thông báo chăm sóc và mã OTP qua Zalo ZNS chính thống."*

## 3. Căn cứ pháp lý & Chuẩn nghiệp vụ

- Tài liệu kỹ thuật Zalo Notification Service (ZNS) API v2.0 (business.openapi.zalo.me/message/template).
- Cơ chế xác thực Zalo OAuth v4 (oauth.zaloapp.com/v4/oa/access_token) với Access Token (25 giờ) và Refresh Token (3 tháng, dùng 1 lần).
- Quy định của Zalo về kiểm duyệt Template ZNS (mẫu OTP, mẫu giao dịch, hậu mãi) và giới hạn tần suất gửi tin (rate limit).

## 4. Dữ liệu đầu vào cần chuẩn bị

| Trường dữ liệu | Mô tả & Yêu cầu cụ thể |
| :--- | :--- |
| **Thông tin Zalo App & OA** | App ID, Secret Key, OA ID và cặp Access Token / Refresh Token khởi tạo ban đầu. |
| **Template ID đã duyệt** | Mã template_id trên trang quản trị ZNS kèm danh sách tên biến (template_data) và kiểu dữ liệu từng biến. |
| **Số điện thoại người nhận** | Số điện thoại chuẩn hóa định dạng quốc tế bỏ dấu '+' (ví dụ 84912345678). |
| **Cơ chế lưu trữ Token tập trung** | Redis hoặc bảng DB có khóa phân tán (distributed lock) để lưu Refresh Token mới mỗi lần gia hạn. |

**Mẫu JSON đầu vào (`input.json`):**
```json
{
  "Thông tin Zalo App & OA": "<App ID, Secret Key, OA ID và cặp Access Token / >",
  "Template ID đã duyệt": "<Mã template_id trên trang quản trị ZNS kèm danh >",
  "Số điện thoại người nhận": "<Số điện thoại chuẩn hóa định dạng quốc tế bỏ dấu>",
  "Cơ chế lưu trữ Token tập trung": "<Redis hoặc bảng DB có khóa phân tán (distributed>"
}
```

## 5. Quy trình thực hiện chi tiết từng bước

### Bước 1: Xây dựng Token Manager an toàn cho Zalo OAuth v4
  - Lưu Access Token (TTL ~24h) và Refresh Token trong Redis/DB; dùng distributed lock (mutex) khi gọi API refresh để tránh 2 worker cùng làm mới làm hỏng Refresh Token.
  - Ngay khi nhận response từ /v4/oa/access_token, ghi đè ngay cả access_token và refresh_token mới vào kho lưu trữ (vì Refresh Token cũ bị hủy ngay lập tức).

### Bước 2: Chuẩn hóa số điện thoại và dữ liệu Template
  - Chuyển đổi số điện thoại Việt Nam (09x, 03x, +849x...) sang định dạng 84xxxxxxxxx theo yêu cầu của ZNS.
  - Kiểm tra độ dài và định dạng từng tham số trong template_data (ví dụ chuỗi tối đa 30-100 ký tự tùy loại biến, ngày tháng theo dd/MM/yyyy) trước khi gửi.

### Bước 3: Gửi tin nhắn ZNS kèm tracking_id chống trùng
  - Truyền tracking_id duy nhất trong body request /message/template để đối soát và chống gửi lặp.
  - Với môi trường dev/staging chưa muốn tốn phí, bật tham số mode: 'development' khi gửi cho tài khoản admin OA.

### Bước 4: Phân loại mã lỗi ZNS và kích hoạt kênh dự phòng
  - Nếu gặp lỗi -108 (số điện thoại không tồn tại trên Zalo) hoặc -114 (người dùng chặn nhận ZNS), đánh dấu ngay để chuyển sang SMS Brandname.
  - Nếu gặp lỗi -124 (Access Token hết hạn), tự động refresh token một lần và retry request; nếu lỗi -109 (thiếu tiền tài khoản ZCA), bắn cảnh báo khẩn cấp cho vận hành.

### Bước 5: Lắng nghe Webhook trạng thái nhận tin ZNS
  - Tiếp nhận sự kiện user_received_message từ Zalo Webhook để xác nhận tin đã đến máy người dùng thực tế.
  - Lưu log lịch sử gửi tin (msg_id, sent_time, status, error_code) phục vụ thống kê tỷ lệ thành công và đối soát cước.

## 6. Công thức, Định mức & Quy tắc kiểm soát

- Chuẩn số điện thoại ZNS: '84' + số điện thoại bỏ số 0 đầu (tổng độ dài 11 ký tự với thuê bao di động 10 số Việt Nam).
- Refresh Token Zalo OAuth v4 là single-use: gọi refresh thành công sẽ vô hiệu hóa token cũ ngay lập tức, bắt buộc phải khóa đồng bộ (lock) khi refresh.
- Giá trị biến trong template_data không được chứa ký tự xuống dòng hoặc vượt quá giới hạn ký tự đã đăng ký với Zalo.

## 7. Lỗi thường gặp & Checklist nghiệm thu

### Lỗi thực tế cần tránh
- [!] Chạy nhiều instance backend cùng gọi refresh token một lúc gây race condition làm mất hiệu lực Refresh Token, phải quét QR cấp lại thủ công.
- [!] Gửi nguyên số điện thoại dạng '0912345678' hoặc '+84912345678' khiến ZNS báo lỗi định dạng số điện thoại.
- [!] Không xử lý fallback khi khách hàng không dùng Zalo (mã lỗi -108/-114) dẫn đến khách không nhận được mã OTP.

### Checklist đầu ra bắt buộc
- [ ] ZaloTokenService có distributed lock đảm bảo refresh token an toàn trên nhiều node.
- [ ] ZnsClient hỗ trợ gửi tin theo template_id, tracking_id và chuẩn hóa số điện thoại 84xxx.
- [ ] Bảng ánh xạ mã lỗi ZNS (-108, -114, -109, -124...) sang hành động retry hoặc failover SMS.
- [ ] Dashboard/log theo dõi tỷ lệ gửi thành công và cảnh báo số dư ZCA.

## 8. Hướng dẫn Cài đặt & Cấu trúc Kho

### Cài đặt trực tiếp vào dự án / công cụ AI
```bash
git clone https://github.com/vbc-official/fnt-zalo-zns-template-otp.git
```

- **Antigravity Plugin:** chép thư mục này vào `%USERPROFILE%\.gemini\config\plugins\fnt-zalo-zns-template-otp` (Windows) hoặc `~/.gemini/config/plugins/fnt-zalo-zns-template-otp` (macOS/Linux).
- **Standalone Skill (Antigravity / Claude Code / Codex / Cursor / Gemini CLI):** chép `skills/fnt-zalo-zns-template-otp/` vào `.agents/skills/fnt-zalo-zns-template-otp` hoặc `.claude/skills/fnt-zalo-zns-template-otp`.

### Cấu trúc tệp trong Repository
```text
fnt-zalo-zns-template-otp/
├── SKILL.md                              # Hướng dẫn chuẩn cho AI Agent (YAML + 6 mục)
├── skills/fnt-zalo-zns-template-otp/SKILL.md         # Bản tương thích Plugin/Agents
├── plugin.json                           # Metadata Antigravity Plugin
├── README.md                             # Tài liệu hướng dẫn đầy đủ
└── assets/icon.svg
```

## Giấy phép

MIT License - Copyright (c) 2026 Vietnam Enterprise Community Development Co., Ltd. (VBC).
