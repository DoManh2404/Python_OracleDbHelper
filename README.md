# Python_OracleDbHelper

Package `oracle-db-helper` dùng Python 3.12+ và driver `python-oracledb` (tên cài đặt là `oracledb`). TASK-03 khởi tạo cấu trúc package cho thư viện đồng bộ dùng trong MES và chương trình test.

## Cài thư viện để phát triển

Từ thư mục gốc của repository, dùng Python 3.12 trở lên để tạo venv riêng và cài package ở chế độ editable:

```sh
python3.12 -m venv .venv-dev
.venv-dev/bin/python -m pip install -e .
.venv-dev/bin/python -c "import oracle_db_helper; from importlib.metadata import version; print(version('oracle-db-helper'))"
```

Có thể thay `python3.12` bằng interpreter mới hơn đã cài. Trên máy này, môi trường phát triển dùng Python 3.13 và được quản lý bằng `uv`. Để cập nhật cài đặt, chạy `uv pip install --python .venv-dev/bin/python -e .`.

## Oracle local

Cấu hình Compose, script tạo tài khoản test và kiểm tra Thin Mode nằm trong `infra/oracle-local/`. Xem [hướng dẫn khởi động, kết nối và backup](infra/oracle-local/README.md).
