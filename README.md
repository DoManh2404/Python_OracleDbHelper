# Python_OracleDbHelper

Thư viện đồng bộ cho ứng dụng MES và trạm test. Mỗi alias có một pool riêng. Một tiến trình có thể dùng chung helper giữa các luồng. Mỗi session, transaction và REF CURSOR chỉ được dùng trên luồng đã mở nó.

## Cài đặt và kiểm tra kết nối

Package nội bộ `oracle-db-helper` yêu cầu Python 3.12+ và `oracledb>=3.0`. Để phát triển, chạy từ thư mục repo với Python 3.12 trở lên:

```sh
python3 -m venv .venv-dev
.venv-dev/bin/python -m pip install -e '.[dev]'
.venv-dev/bin/python -m pytest
```

Thin là mặc định. Với Thick, truyền `DriverConfig(mode="thick", lib_dir=...)` lúc tạo helper, chuẩn bị Oracle Client đúng kiến trúc và chọn mode trước lần kết nối đầu tiên của tiến trình. Ma trận đã kiểm tra và hướng dẫn cài offline nằm trong [hướng dẫn phát hành](docs/RELEASE.md).

Cấp `ORACLE_USER`, `ORACLE_PASSWORD` và `ORACLE_DSN` cho tiến trình qua secret manager hoặc môi trường chạy. Ví dụ cho TASK-00 dùng DSN `127.0.0.1:1521/FREEPDB1`. Từ repo chạy `.venv-dev/bin/python -m examples.mes` để thử SELECT. Xem [cách quản lý Oracle local](infra/oracle-local/README.md).

Máy MES và trạm test dùng Windows x64 có thể cài offline với [hướng dẫn cho Python 3.12 và 3.13](deploy/windows/README.md).

## Chuyển từ 0.1.0 sang 0.2.0

Rà soát các chỗ gọi `db.execute()` và `db.execute_many()` trước khi nâng cấp. Mở transaction cho cả lệnh ghi đơn lẻ. Các lệnh gọi trực tiếp `db.execute()` và `db.execute_many()` bên ngoài transaction sẽ báo `TransactionError`. Trong transaction, hai hàm này dùng chung kết nối với `tx` trên cùng luồng và alias.

```python
with db.transaction("mes") as tx:
    tx.execute(
        "insert into station_log(event_id) values (:id)",
        {"id": event_id},
    )
```

Thoát khối thành công sẽ commit một lần. Để hủy các dòng thành công của batch dùng `allow_partial=True`, hãy để ngoại lệ thoát khỏi khối. Khi nhận `PostCommitCleanupError`, Oracle đã xác nhận commit. Ghi nhận lỗi thu hồi kết nối và tránh gửi lại dữ liệu.

## Ví dụ sử dụng

- [Query và transaction tại trạm test](examples/mes.py). Hàm ghi dùng hai bảng ứng dụng, `station_events(event_id PRIMARY KEY, voltage)` và `station_log(event_id)`. Một giao dịch ghi cả kết quả đo lẫn nhật ký. Trạm lưu event ID trước khi gửi. Nếu gặp `CommitOutcomeUnknownError`, đối soát ID bằng session mới trước khi quyết định xử lý tiếp.
- [FastAPI](examples/fastapi_app.py). Cài riêng `fastapi` và `uvicorn` trong venv của web app. Từ repo chạy `uvicorn examples.fastapi_app:app` rồi gọi `GET /ready`. Mỗi worker sở hữu một helper. Endpoint đồng bộ chạy trên worker thread và trả HTTP 503 khi pool hoặc DB chưa sẵn sàng.
- [API reference](docs/API_CONTRACT.md) mô tả binds, batch, streaming, routine, kiểu trả về, lỗi và vòng đời. [Thiết kế](docs/ARCHITECTURE.md) mô tả các thành phần.

## Chẩn đoán

| Triệu chứng | Cách kiểm tra |
|---|---|
| `pool_timeout` | Đọc `pool_stats(alias)`, so sánh busy với maximum, kiểm tra session/stream bị giữ lâu. |
| Lỗi khi chọn Thin/Thick | Kiểm tra Oracle Client, kiến trúc và mode đã chọn trong tiến trình. Khởi động lại tiến trình khi đổi mode. |
| Kết nối local thất bại | Kiểm tra Colima profile, trạng thái healthy của container, port và service FREEPDB1 theo hướng dẫn local. |
| Kết quả commit chưa rõ | Đối soát bằng mã nghiệp vụ duy nhất. Phát lại DML có thể tạo kết quả trùng. |
| Lỗi sau khi rời scope hoặc đổi luồng | Mở session trong luồng sử dụng và tiêu thụ REF CURSOR trước khi rời transaction. |

Khi ghi log chẩn đoán, chỉ lưu mã lỗi, alias an toàn và correlation ID. Driver exception gốc có thể chứa thông tin nhạy cảm.
