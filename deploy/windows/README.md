# OracleDbHelper 0.2.0 cho Windows x64

Gói dành cho CPython x64 tiêu chuẩn đã cài sẵn, có venv và ensurepip. Chọn cp312 cho Python 3.12 hoặc cp313 cho Python 3.13. Mỗi ZIP chứa thư viện, driver Thin và toàn bộ wheel phụ thuộc. Python, ứng dụng MES và Oracle Client cho Thick được quản lý riêng.

## Cài tại trạm test

1. Chuyển ZIP và lấy mã SHA-256 từ nơi phát hành nội bộ đáng tin cậy. Trong PowerShell, chạy `Get-FileHash .\oracle_db_helper-0.2.0-cp313-win_amd64.zip -Algorithm SHA256` và đối chiếu trước khi giải nén.
2. Giải nén vào thư mục mới. Mở PowerShell ở thư mục có install.py. Chạy một trong hai lệnh bên dưới tùy phiên bản. Có thể thay py bằng đường dẫn đầy đủ tới python.exe và bỏ tham số chọn phiên bản.

```powershell
py -3.13 -I .\install.py "$env:LOCALAPPDATA\MES\odh-020-py313"
```

```powershell
py -3.12 -I .\install.py "$env:LOCALAPPDATA\MES\odh-020-py312"
```

3. Trình cài chỉ lấy wheel trong gói, kiểm tra hash, chạy pip check và import Thin. Khi thành công, dòng Interpreter in đường dẫn python.exe. Bước này chạy offline, không cần tài khoản Oracle.
4. Để tích hợp vào ứng dụng, dùng venv mới đã kiểm tra đủ dependency của ứng dụng. Chuyển cấu hình khởi chạy sau khi xác minh trên trạm thử. Với dịch vụ Windows, chọn thư mục mà tài khoản dịch vụ có quyền đọc và chạy. Giữ lại cặp ứng dụng và venv cũ để khôi phục nếu cần.

Nếu cài thất bại giữa chừng, giữ venv cũ và chọn đường dẫn mới cho lần thử lại. Khi hash sai, lấy lại gói. Khi thiếu DLL, kiểm tra đúng bản Python x64 và các runtime được nhà máy phê duyệt. Từng lệnh ghi cần nằm trong `with db.transaction() as tx`. Ứng dụng cung cấp cấu hình và thông tin xác thực. Chỉ kiểm tra kết nối với Oracle test được cấp phép.

## Đóng gói từ repository

Tại thư mục gốc, dùng Python có pip và wheel 0.2.0 của TASK-32. Hai lệnh này tải wheel theo danh sách hash đã khóa và tạo ZIP trong dist/0.2.0/windows.

```powershell
python deploy/windows/bundle.py cp312 dist/0.2.0
python deploy/windows/bundle.py cp313 dist/0.2.0
```

Có thể thêm `--offline` kèm đường dẫn wheelhouse Windows tương ứng đã giải nén. Với bản build mới, kiểm tra lại SHA-256 của wheel thư viện trước khi phân phối.
