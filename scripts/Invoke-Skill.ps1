<#
.SYNOPSIS
PowerShell runner for standalone skill repository fnt-zalo-zns-template-otp.
#>
[CmdletBinding()]
param(
    [ValidateSet('Info', 'Checklist', 'Template', 'Validate', 'InstallLocal')]
    [string]$Mode = 'Info',
    [string]$Path = '',
    [string]$TargetDir = '.agents/skills/fnt-zalo-zns-template-otp'
)

$ErrorActionPreference = 'Stop'
$SkillId = '408'
$SkillSlug = 'fnt-zalo-zns-template-otp'
$RepoUrl = 'https://github.com/vbc-official/fnt-zalo-zns-template-otp.git'

$RequiredInputs = @(
    @{ Field = 'Thông tin Zalo App & OA'; Detail = 'App ID, Secret Key, OA ID và cặp Access Token / Refresh Token khởi tạo ban đầu.' },
    @{ Field = 'Template ID đã duyệt'; Detail = 'Mã template_id trên trang quản trị ZNS kèm danh sách tên biến (template_data) và kiểu dữ liệu từng biến.' },
    @{ Field = 'Số điện thoại người nhận'; Detail = 'Số điện thoại chuẩn hóa định dạng quốc tế bỏ dấu ''+'' (ví dụ 84912345678).' },
    @{ Field = 'Cơ chế lưu trữ Token tập trung'; Detail = 'Redis hoặc bảng DB có khóa phân tán (distributed lock) để lưu Refresh Token mới mỗi lần gia hạn.' }
)
$Checklist = @(
    'ZaloTokenService có distributed lock đảm bảo refresh token an toàn trên nhiều node.',
    'ZnsClient hỗ trợ gửi tin theo template_id, tracking_id và chuẩn hóa số điện thoại 84xxx.',
    'Bảng ánh xạ mã lỗi ZNS (-108, -114, -109, -124...) sang hành động retry hoặc failover SMS.',
    'Dashboard/log theo dõi tỷ lệ gửi thành công và cảnh báo số dư ZCA.'
)

switch ($Mode) {
    'Info' {
        [PSCustomObject]@{
            Id = $SkillId
            Slug = $SkillSlug
            Title = 'Tích hợp gửi thông báo chăm sóc và mã OTP qua Zalo ZNS chính thống'
            Category = 'Tích hợp Web/App & Fintech Việt Nam'
            RequiredInputs = $RequiredInputs.Count
            ChecklistItems = $Checklist.Count
            CloneCommand = "git clone $RepoUrl $TargetDir"
        } | Format-List
    }
    'Checklist' {
        for ($i = 0; $i -lt $Checklist.Count; $i++) {
            Write-Output ("{0}. [ ] {1}" -f ($i + 1), $Checklist[$i])
        }
    }
    'Template' {
        $outPath = if ($Path) { $Path } else { "$SkillSlug-input.json" }
        $tpl = [ordered]@{}
        foreach ($item in $RequiredInputs) { $tpl[$item.Field] = '' }
        $tpl | ConvertTo-Json -Depth 4 | Set-Content -Path $outPath -Encoding UTF8
        Write-Output "Created template at $outPath"
    }
    'Validate' {
        if (-not $Path -or -not (Test-Path $Path)) { throw "Provide an existing JSON file via -Path." }
        $payload = Get-Content -Path $Path -Raw -Encoding UTF8 | ConvertFrom-Json
        $missing = @()
        $present = @()
        foreach ($item in $RequiredInputs) {
            $f = $item.Field
            $val = $payload.$f
            if ($null -eq $val -or [string]::IsNullOrWhiteSpace([string]$val)) { $missing += $f } else { $present += $f }
        }
        [PSCustomObject]@{ Skill = $SkillSlug; Ready = ($missing.Count -eq 0); Present = $present; Missing = $missing } | ConvertTo-Json -Depth 4
        if ($missing.Count -gt 0) { exit 2 }
    }
    'InstallLocal' {
        git clone $RepoUrl $TargetDir
    }
}
