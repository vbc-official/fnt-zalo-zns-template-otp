import fs from "node:fs";
import path from "node:path";

export interface SkillInputSpec {
  field: string;
  detail: string;
}

export interface WorkflowStepSpec {
  stepTitle: string;
  actions: string[];
}

export interface SkillSpecification {
  id: string;
  slug: string;
  title: string;
  description: string;
  category: string;
  language: string;
  inputsRequired: SkillInputSpec[];
  workflowSteps: WorkflowStepSpec[];
  rules: string[];
  pitfalls: string[];
  checklist: string[];
}

export interface ValidationSummary {
  slug: string;
  ready: boolean;
  readinessPercent: number;
  presentFields: string[];
  missingFields: string[];
}

export const SKILL_SPEC: SkillSpecification = {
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
};

export function createInputTemplate(): Record<string, string> {
  const template: Record<string, string> = {};
  for (const item of SKILL_SPEC.inputsRequired) {
    template[item.field] = "";
  }
  return template;
}

export function validateSkillInput(payload: Record<string, unknown>): ValidationSummary {
  const presentFields: string[] = [];
  const missingFields: string[] = [];
  for (const item of SKILL_SPEC.inputsRequired) {
    const raw = payload[item.field];
    const hasValue = raw !== undefined && raw !== null && String(raw).trim().length > 0;
    if (hasValue) presentFields.push(item.field);
    else missingFields.push(item.field);
  }
  const total = SKILL_SPEC.inputsRequired.length;
  const readinessPercent = total > 0 ? Math.round((presentFields.length / total) * 1000) / 10 : 100;
  return { slug: SKILL_SPEC.slug, ready: missingFields.length === 0, readinessPercent, presentFields, missingFields };
}

function runCli(): void {
  const args = process.argv.slice(2);
  if (args.includes("--checklist")) {
    console.log(SKILL_SPEC.checklist.map((item, idx) => `${idx + 1}. [ ] ${item}`).join("\n"));
    return;
  }
  const tplIdx = args.indexOf("--template");
  if (tplIdx !== -1 && args[tplIdx + 1]) {
    const outPath = path.resolve(args[tplIdx + 1]);
    fs.writeFileSync(outPath, JSON.stringify(createInputTemplate(), null, 2) + "\n", "utf8");
    console.log("Wrote template:", outPath);
    return;
  }
  const valIdx = args.indexOf("--validate");
  if (valIdx !== -1 && args[valIdx + 1]) {
    const parsed = JSON.parse(fs.readFileSync(path.resolve(args[valIdx + 1]), "utf8")) as Record<string, unknown>;
    const result = validateSkillInput(parsed);
    console.log(JSON.stringify(result, null, 2));
    if (!result.ready) process.exitCode = 2;
    return;
  }
  console.log(JSON.stringify({
    id: SKILL_SPEC.id,
    slug: SKILL_SPEC.slug,
    title: SKILL_SPEC.title,
    category: SKILL_SPEC.category,
    inputs: SKILL_SPEC.inputsRequired.map((x) => x.field),
  }, null, 2));
}

if (process.argv[1] && process.argv[1].endsWith("skill_runner.ts")) {
  runCli();
}
