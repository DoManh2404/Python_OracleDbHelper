# Changelog

## 0.2.0 · Bản nội bộ · 2026-12-14

- Thay đổi tương thích khi ghi đơn và batch. Ứng dụng phải mở transaction trước khi gọi helper. Xem hướng dẫn chuyển đổi trong README.
- Thêm PostCommitCleanupError cho lỗi thu hồi kết nối sau commit thành công. Chặn commit khi thoát transaction từ luồng khác.
- Hỗ trợ kiểm tra lỗi từng dòng với `tx.execute_many(..., allow_partial=True)` trước khi ứng dụng quyết định commit.

## 0.1.0 · Bản nội bộ

- Khởi tạo package `oracle_db_helper` theo cấu trúc `src/` với setuptools và dependency `oracledb`.
- Pool theo alias, Thin/Thick, query, streaming, batch, transaction và savepoint.
- Procedure/function với named binds và REF CURSOR, LOB có giới hạn và DML RETURNING.
- Health check, thống kê pool, logging có correlation ID và retry khi acquire.
- Bổ sung test Oracle Free local, kiểm tra tải nhỏ, ví dụ MES/FastAPI và hướng dẫn cài wheel offline.
