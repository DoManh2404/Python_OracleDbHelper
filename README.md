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

## Oracle 26ai Free Lite trên macOS ARM64

Chạy lệnh từ thư mục chứa compose.yaml. Profile oracle-helper dùng 2 vCPU, RAM 4 GiB và data disk 30 GiB. Colima quản lý thêm root disk cho hệ điều hành. Khi bật máy, khởi động môi trường bằng tay.

## Khởi động và vận hành

```sh
cd ~/Documents/GitHub/Python_OracleDbHelper
colima start oracle-helper --activate=false --arch aarch64 --cpus 2 --memory 4 --disk 30 --vm-type vz --binfmt=false --mount none
docker --context colima-oracle-helper compose up -d --wait --wait-timeout 600
docker --context colima-oracle-helper compose ps
```

Lần đầu với volume mới, chạy `./create-test-user.sh` sau khi database sẵn sàng. Chỉ chạy bước tạo user một lần. Script tạo mật khẩu ngẫu nhiên trong `secrets/test-password` với quyền 600 và cấp CREATE SESSION tại FREEPDB1. Dùng SQL*Plus qua xác thực hệ điều hành trong container cho tác vụ quản trị. Image tự sinh mật khẩu quản trị. Compose tắt lưu stdout của container để tránh lưu mật khẩu do image sinh trong log.

Khởi động lại database bằng `docker --context colima-oracle-helper compose restart db`. Chờ healthy trước khi kết nối. Dừng và giải phóng RAM bằng hai lệnh sau. Volume giữ nguyên dữ liệu.

```sh
docker --context colima-oracle-helper compose stop db
colima stop oracle-helper
```

## Kết nối

DBeaver Community: chọn Oracle, host 127.0.0.1, port 1521, loại Service name, FREEPDB1, user ORACLE_HELPER_TEST, role Normal. Nhập mật khẩu từ file riêng hoặc dùng `pbcopy < secrets/test-password` rồi dán trong DBeaver. Xóa clipboard bằng `pbcopy < /dev/null`. DBeaver có thể yêu cầu tải JDBC driver ở lần đầu.

Python: dùng `.venv/bin/python`, import oracledb, DSN `127.0.0.1:1521/FREEPDB1`, cùng user và mật khẩu. Chạy `.venv/bin/python check_connection.py` để xác minh Thin Mode. Tạo lại venv trên máy khác bằng Python 3 phù hợp và cài `oracledb` trong venv. File .env.example mô tả các trường kết nối cho ứng dụng.

## Backup lạnh

Đóng các phiên ứng dụng, chạy từ thư mục môi trường. Dừng sạch Oracle trước khi đọc volume. Bản sao gồm toàn bộ dữ liệu và cần bảo vệ như database. Giữ mật khẩu ứng dụng ở nơi an toàn riêng.

```sh
(
  set -eu
  umask 077
  mkdir -p backups
  file="backups/oradata-$(date +%Y%m%d-%H%M%S).tar.gz"
  docker --context colima-oracle-helper compose stop -t 180 db
  trap 'docker --context colima-oracle-helper compose up -d db' EXIT
  cid=$(docker --context colima-oracle-helper compose ps -aq db)
  test "$(docker --context colima-oracle-helper inspect -f '{{.State.ExitCode}}' "$cid")" = 0
  image=$(docker --context colima-oracle-helper inspect -f '{{.Image}}' "$cid")
  docker --context colima-oracle-helper run --rm --network none --read-only --user 0 \
    -v oracle-helper-local-oradata:/data:ro --entrypoint tar "$image" \
    -czf - -C /data . > "$file.partial"
  gzip -t "$file.partial"
  mv "$file.partial" "$file"
  shasum -a 256 "$file"
)
```

Để diễn tập khôi phục, giải nén archive vào volume mới với quyền sở hữu file được bảo toàn, rồi khởi động image cùng phiên bản với volume đó trong môi trường riêng. Giữ volume đang dùng nguyên vẹn.
