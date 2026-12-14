# Changelog

## Sau bản build nội bộ 0.1.0 · TASK-31

- Thay đổi tương thích khi ghi đơn và batch. Ứng dụng phải mở transaction trước khi gọi helper. Xem hướng dẫn chuyển đổi trong README.
- Thêm PostCommitCleanupError cho lỗi thu hồi kết nối sau commit thành công. Chặn commit khi thoát transaction từ luồng khác.

## 0.1.0 (chưa phát hành)

- Khởi tạo package `oracle_db_helper` theo cấu trúc `src/` với setuptools và dependency `oracledb`.
- Pool theo alias, Thin/Thick, query, streaming, batch, transaction và savepoint.
- Procedure/function với named binds và REF CURSOR, LOB có giới hạn và DML RETURNING.
- Health check, thống kê pool, logging có correlation ID và retry khi acquire.
- Bổ sung test Oracle Free local, kiểm tra tải nhỏ, ví dụ MES/FastAPI và hướng dẫn cài wheel offline.
