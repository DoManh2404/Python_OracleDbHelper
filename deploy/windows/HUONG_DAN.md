# OracleDbHelper 0.2.2 · Windows x64

Dùng PowerShell và CPython chuẩn x64 3.12 hoặc 3.13 có venv và ensurepip. Cài Python trước khi ngắt mạng. Bộ cài dùng Thin, không kèm Python, Oracle Client hoặc phần mềm MES. Không dùng Python ARM64, 32-bit hoặc bản free-threaded.

| Tệp có đuôi | Mục đích |
|---|---|
| `cp312-win_amd64.zip` | Cài lâu dài cho Python 3.12 |
| `cp313-win_amd64.zip` | Cài lâu dài cho Python 3.13 |
| `QA-win_amd64.zip` | Gồm cả hai ZIP trên, SHA-256, pytest và 228 bài offline |

## 1. Xác minh trước khi giải nén

Đặt ZIP và tệp cùng tên có thêm đuôi `.sha256` trong cùng thư mục. Đối chiếu mã SHA-256 với nguồn bàn giao tin cậy. Mở PowerShell trong thư mục này. Ví dụ dưới dùng bộ QA. Nếu chỉ cài một phiên bản, thay `QA` trong tên ZIP bằng `cp312` hoặc `cp313`, rồi chuyển đến bước 3.

```powershell
$zip = "oracle_db_helper-0.2.2-QA-win_amd64.zip"
$expected = ((Get-Content -LiteralPath "$zip.sha256" -Raw -ErrorAction Stop) -split '\s+')[0]
if ((Get-FileHash -LiteralPath $zip -Algorithm SHA256).Hash -ne $expected) { throw "Sai SHA-256" }
$dest = Join-Path $PWD ("Test station " + [IO.Path]::GetFileNameWithoutExtension($zip))
if (Test-Path -LiteralPath $dest) { throw "Chon thu muc moi" }
Expand-Archive -LiteralPath $zip -DestinationPath $dest -ErrorAction Stop
Set-Location -LiteralPath $dest
```

## 2. Kiểm thử offline bằng bộ QA

Ngắt truy cập kho gói. Chạy lệnh tương ứng với Python có trên trạm. Để nghiệm thu cả hai phiên bản, chạy cả hai lệnh trên máy có đủ hai bản Python hoặc trên hai máy phù hợp. Nếu không có lệnh `py`, thay `py -3.12` hoặc `py -3.13` bằng `& "đường dẫn tới python.exe"`.

```powershell
py -3.12 -I .\verify.py *> .\qa-312.log
if ($LASTEXITCODE -ne 0) { throw "Kiem tra qa-312.log" }
Get-Content .\qa-312.log -Tail 8
```

```powershell
py -3.13 -I .\verify.py *> .\qa-313.log
if ($LASTEXITCODE -ne 0) { throw "Kiem tra qa-313.log" }
Get-Content .\qa-313.log -Tail 8
```

Cần thấy `228 passed` và dòng cuối `PASS cp312` hoặc `PASS cp313`. Chương trình tự kiểm tra ZIP bên trong, tạo venv tạm, cài offline, chạy pip check, kiểm tra phiên bản 0.2.2, Thin và py.typed, chạy pytest rồi xác nhận pip từ chối bản sao wheel đã sửa. Thư mục tạm được dọn khi kết thúc. Không cần tài khoản Oracle. Không chạy trên thư mục đã bị sửa.

## 3. Cài lâu dài

Nếu dùng bộ QA, thực hiện lại bước 1 ngay trong thư mục QA đã giải nén, chọn ZIP cp312 hoặc cp313. Tại thư mục chứa `install.py`, chọn đúng một cặp lệnh. Mỗi lần cài cần đường dẫn venv mới.

```powershell
$venv = "$env:LOCALAPPDATA\MES\odh-022-py312"
py -3.12 -I .\install.py $venv
```

```powershell
$venv = "$env:LOCALAPPDATA\MES\odh-022-py313"
py -3.13 -I .\install.py $venv
```

Chỉ tiếp tục nếu lệnh cài trả về 0 và in đường dẫn Interpreter. Kiểm tra bằng chính interpreter mới.

```powershell
$python = Join-Path $venv "Scripts\python.exe"
& $python -I -m pip check
& $python -I -c "from importlib.metadata import version; import oracledb, oracle_db_helper; print(version('oracle-db-helper'), oracledb.is_thin_mode())"
```

Kết quả mong đợi là `No broken requirements found.` và `0.2.2 True`. Kiểm tra các phụ thuộc MES riêng trước khi chuyển cấu hình trạm.

## 4. Biên bản nghiệm thu và quay lại bản trước

Ghi tên trạm, ngày, phiên bản Python x64, SHA-256, kết quả cài, log QA và tình trạng khởi động của môi trường cũ. Giữ nguyên ứng dụng, cấu hình và venv cũ. Nếu lỗi, chuyển đường dẫn chạy về interpreter và ứng dụng cũ rồi kiểm tra khởi động. Không tự gửi lại dữ liệu sản xuất.

Ghi riêng kết quả kết nối Oracle thử và chạy MES tại trạm. Khi có quyền, dùng cấu hình thử đã được cấp để kiểm tra SELECT 1 FROM DUAL. Không lưu bí mật vào log. Nếu dùng Thick, kiểm tra Oracle Client x64 trong process riêng. Ghi “chưa kiểm thử” cho các bước chưa chạy.
