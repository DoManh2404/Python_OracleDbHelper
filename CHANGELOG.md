# Changelog

## 0.1.0 (chưa phát hành)

- Khởi tạo package `oracle_db_helper` theo cấu trúc `src/` với setuptools và dependency `oracledb`.
- Pool theo alias, Thin/Thick, query, streaming, batch, transaction và savepoint.
- Procedure/function với named binds và REF CURSOR, LOB có giới hạn và DML RETURNING.
- Health check, thống kê pool, logging có correlation ID và retry khi acquire.
- Bổ sung test Oracle Free local, kiểm tra tải nhỏ, ví dụ MES/FastAPI và hướng dẫn cài wheel offline.
