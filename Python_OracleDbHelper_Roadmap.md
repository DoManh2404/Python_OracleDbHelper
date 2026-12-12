# Python_OracleDbHelper — Roadmap & Codex Tasks

**Mục tiêu:** thư viện Python dùng chung cho Oracle, MES, FastAPI và chương trình test nhà máy.  
**Máy phát triển:** Mac mini M2 Pro, 16 GB RAM.  
**Trạng thái:** TASK-00 đã hoàn thành theo xác nhận của người dùng (chưa kiểm chứng độc lập); TASK-01–30 chưa xác nhận hoàn thành.  
**Source C# tham chiếu:** /Users/manhdx/Documents/GitHub/DotNet_WebAPI/WebApi/DbHelper  
**Repo Python:** /Users/manhdx/Documents/GitHub/Python_OracleDbHelper

## Cách sử dụng với Codex Plus

1. Chạy từng TASK theo thứ tự; chỉ copy khối prompt của task đang làm.
2. TASK-01 và 02 chỉ phân tích, chưa code. Review kiến trúc trước TASK-03. Giữ lại báo cáo hai task này để TASK-04 lưu vào docs.
3. Từ TASK-04, Codex đọc AGENTS.md, docs/PROGRESS.md và phần contract liên quan; không đọc lại cả repo hoặc cả roadmap.
4. Review diff và kết quả test; tự commit hoặc yêu cầu Codex commit riêng sau khi duyệt. Không tự push.
5. Task lớn có thể chia thêm, ví dụ TASK-17A/17B; không làm task tiếp theo khi task phụ thuộc chưa đạt.
6. Reasoning Low/Medium/High là khuyến nghị, không phải cam kết quota. Ưu tiên unit test mock; chỉ bật Oracle khi cần integration test.
7. Nếu source C# hoặc DB test chưa truy cập được, báo cáo blocker; không giả định thành công.

## Baseline kỹ thuật (chốt lại ở TASK-02)

- Python 3.12+ tương thích phiên bản đã cài; python-oracledb; sync API v1; Thin mặc định, Thick tùy Oracle version/tính năng; mode cấp process.
- Package oracle-db-helper; import oracle_db_helper; class OracleDbHelper; src layout, setuptools, dataclasses, logging chuẩn, pytest, Ruff, mypy.
- Native pool, mỗi operation/transaction có ownership rõ, không global connection; nhiều alias; bind parameters; raw SQL, không ORM bắt buộc.
- Độc lập FastAPI/GUI; Windows/macOS/Linux; dependency tối thiểu; private Git + wheel.
- Oracle Free ARM64 local qua Colima, chỉ localhost; dùng tài khoản test riêng. Không thay bằng PostgreSQL để kiểm thử driver Oracle. Phiên bản Oracle thực tế của nhà máy cần xác minh trước production.

## Quy tắc chung (đưa vào AGENTS.md ở TASK-04)

- Chỉ thực hiện task được giao; không sửa file ngoài phạm vi, không đổi contract hoặc thêm dependency vô cớ.
- Type hints cho public API, docstrings tiếng Anh; composition, clean code, tránh over-engineering.
- Bind SQL values; validate tên động; không hardcode/log credentials, không log bind values mặc định; giữ nguyên nguyên nhân exception.
- Bảo đảm cleanup cursor/connection và transaction từ lần triển khai đầu; không trì hoãn tính an toàn đến phase Reliability.
- Không retry DML khi chưa biết kết quả commit; không chia sẻ transaction/connection đồng thời giữa thread.
- Không kết nối production DB, không xóa data/container có sẵn, không commit/push nếu chưa được yêu cầu.
- Unit test mỗi task; chạy test/lint/typecheck liên quan khi công cụ đã có; ghi kết quả thực tế, kể cả skip/fail.
- Cập nhật PROGRESS.md sau mỗi task từ khi file tồn tại; ghi quyết định mới vào DECISIONS.md.
- Báo cáo ngắn: task ID, status, files, tests, known issues/blockers, suggested commit message và next task ID. Không in toàn bộ source; dừng sau task.

## Roadmap

| Phase | Task | Mốc đề xuất |
|---|---|---|
| Local environment | 00 | Đã cài |
| Planning & Foundation | 01–04 | v0.1.0 |
| Connection Management | 05–08 | v0.2.0 |
| SQL Execution | 09–13 | v0.3.0 |
| Transaction Management | 14–16 | v0.4.0 |
| Oracle Advanced Features | 17–20 | v0.5.0 |
| Enterprise Reliability | 21–25 | v0.6.0 |
| Testing & Release | 26–30 | v0.9.0 → v1.0.0 nếu đạt |

## Checklist
- [x] TASK-00 — Local Oracle Environment
- [ ] TASK-01 — Analyze C# DbHelper
- [ ] TASK-02 — Architecture & API contracts
- [ ] TASK-03 — Initialize repository
- [ ] TASK-04 — Development rules & documentation
- [ ] TASK-05 — Database Configuration
- [ ] TASK-06 — Connection Manager
- [ ] TASK-07 — Native Connection Pool
- [ ] TASK-08 — Multiple Database
- [ ] TASK-09 — Query Executor
- [ ] TASK-10 — Result Mapping
- [ ] TASK-11 — DML Executor
- [ ] TASK-12 — Batch Execution
- [ ] TASK-13 — Streaming Query
- [ ] TASK-14 — Transaction Manager
- [ ] TASK-15 — Transaction Integration
- [ ] TASK-16 — Savepoints
- [ ] TASK-17 — Stored Procedure
- [ ] TASK-18 — Oracle Function
- [ ] TASK-19 — REF CURSOR
- [ ] TASK-20 — Oracle Types & Returning
- [ ] TASK-21 — Exception Handling
- [ ] TASK-22 — Retry & Recovery
- [ ] TASK-23 — Logging
- [ ] TASK-24 — Security Review
- [ ] TASK-25 — Health Check
- [ ] TASK-26 — Unit Test Review
- [ ] TASK-27 — Oracle Integration Test
- [ ] TASK-28 — Concurrency & Reliability
- [ ] TASK-29 — Documentation & Examples
- [ ] TASK-30 — Packaging & Release

## Prompt từng task

### TASK-00 — Local Oracle Environment

**Reasoning:** Low | **Trạng thái:** Đã cài — kiểm tra tùy nhu cầu

```text
TASK-00: Local Oracle Environment
Project: Python_OracleDbHelper
Path: /Users/manhdx/Documents/GitHub/Python_OracleDbHelper

Context:
Chỉ kiểm tra khi người dùng yêu cầu; không cài lại môi trường đã có.

Scope:
Đã cài theo xác nhận của người dùng. Chỉ kiểm tra nếu cần, không cài lại. Kiểm tra Colima, Docker, ARM64 Oracle Free, volume, localhost:1521, service FREEPDB1 và tài khoản test riêng.

Acceptance criteria:
SELECT 1 FROM DUAL bằng Thin Mode; ghi nhận phiên bản Oracle và tài nguyên nếu chưa có kết quả. Không tự nhận đã xác minh.

Constraints:
- Chỉ thực hiện TASK-00, không tự thực hiện task tiếp theo.
- Không tự ý đổi kiến trúc, public API hoặc thêm dependency ngoài phạm vi.
- Không ghi credentials vào code/log, không truy cập production DB, không xóa dữ liệu hiện có.
- Giữ kết quả để dùng ở task sau; chỉ tạo/sửa file đúng phạm vi được giao.
- Không commit, push hoặc publish nếu chưa được yêu cầu.
- Nếu blocker, báo cáo chính xác, không giả lập kết quả thành công.

Completion report: Task ID, status, files changed, tests/results, known issues, suggested commit message, next task ID. Báo cáo ngắn gọn rồi dừng.
```

### TASK-01 — Analyze C# DbHelper

**Reasoning:** High | **Trạng thái:** Chưa thực hiện

```text
TASK-01: Analyze C# DbHelper
Project: Python_OracleDbHelper
Path: /Users/manhdx/Documents/GitHub/Python_OracleDbHelper

Context:
Không sửa source C# hoặc kết nối DB. Chỉ phân tích.

Scope:
Chỉ đọc /Users/manhdx/Documents/GitHub/DotNet_WebAPI/WebApi/DbHelper và dependency liên quan. Liệt kê file/class/interface/public methods; phân tích connection, pool, SQL parameters, transaction, procedure/function, dữ liệu, exception/logging, thread safety, security, performance; mapping C# → Python; giữ/cải tiến/loại bỏ. Trích dẫn đường dẫn và dòng source. Không viết implementation, không sửa C#.

Acceptance criteria:
Báo cáo phân tích phân biệt dữ kiện và đề xuất, nêu dependency và câu hỏi còn mở. Nếu chưa có repo Python, giữ báo cáo để chuyển sang TASK-02.

Constraints:
- Chỉ thực hiện TASK-01, không tự thực hiện task tiếp theo.
- Không tự ý đổi kiến trúc, public API hoặc thêm dependency ngoài phạm vi.
- Không ghi credentials vào code/log, không truy cập production DB, không xóa dữ liệu hiện có.
- Giữ kết quả để dùng ở task sau; chỉ tạo/sửa file đúng phạm vi được giao.
- Không commit, push hoặc publish nếu chưa được yêu cầu.
- Nếu blocker, báo cáo chính xác, không giả lập kết quả thành công.

Completion report: Task ID, status, files changed, tests/results, known issues, suggested commit message, next task ID. Báo cáo ngắn gọn rồi dừng.
```

### TASK-02 — Architecture & API contracts

**Reasoning:** High | **Trạng thái:** Chưa thực hiện

```text
TASK-02: Architecture & API contracts
Project: Python_OracleDbHelper
Path: /Users/manhdx/Documents/GitHub/Python_OracleDbHelper

Context:
Đọc kết quả TASK-01. Không viết implementation.

Scope:
Dựa trên TASK-01, thiết kế module, class, public API, input/output, C# mapping, lifecycle pool/connection/cursor, ownership transaction, commit policy, exception hierarchy, security, thread safety, testing; xác định Oracle version mục tiêu và giới hạn Thin/Thick. Chỉ thiết kế, chưa code.

Acceptance criteria:
Bản thiết kế và các quyết định cần duyệt; thống nhất API sync, connection ownership, mode cấp process, kiểu kết quả, lỗi commit không rõ. Chờ duyệt trước TASK-03.

Constraints:
- Chỉ thực hiện TASK-02, không tự thực hiện task tiếp theo.
- Không tự ý đổi kiến trúc, public API hoặc thêm dependency ngoài phạm vi.
- Không ghi credentials vào code/log, không truy cập production DB, không xóa dữ liệu hiện có.
- Giữ kết quả để dùng ở task sau; chỉ tạo/sửa file đúng phạm vi được giao.
- Không commit, push hoặc publish nếu chưa được yêu cầu.
- Nếu blocker, báo cáo chính xác, không giả lập kết quả thành công.

Completion report: Task ID, status, files changed, tests/results, known issues, suggested commit message, next task ID. Báo cáo ngắn gọn rồi dừng.
```

### TASK-03 — Initialize repository

**Reasoning:** Low | **Trạng thái:** Chưa thực hiện

```text
TASK-03: Initialize repository
Project: Python_OracleDbHelper
Path: /Users/manhdx/Documents/GitHub/Python_OracleDbHelper

Context:
Dựa trên kiến trúc TASK-02 đã duyệt; không kết nối Oracle.

Scope:
Tạo repo tại đường dẫn mục tiêu nếu chưa tồn tại; kiểm tra Python hiện có, dùng venv riêng, src layout, pyproject.toml (oracle-db-helper, import oracle_db_helper, 0.1.0), README, CHANGELOG, gitignore, .env.example, tests/docs/examples, Git nếu chưa có. Cài dependency tối thiểu trong venv; không ghi đè file.

Acceptance criteria:
Import package được trong venv; không có credentials, không tạo module rỗng hàng loạt.

Constraints:
- Chỉ thực hiện TASK-03, không tự thực hiện task tiếp theo.
- Không tự ý đổi kiến trúc, public API hoặc thêm dependency ngoài phạm vi.
- Không ghi credentials vào code/log, không truy cập production DB, không xóa dữ liệu hiện có.
- Giữ kết quả để dùng ở task sau; chỉ tạo/sửa file đúng phạm vi được giao.
- Không commit, push hoặc publish nếu chưa được yêu cầu.
- Nếu blocker, báo cáo chính xác, không giả lập kết quả thành công.

Completion report: Task ID, status, files changed, tests/results, known issues, suggested commit message, next task ID. Báo cáo ngắn gọn rồi dừng.
```

### TASK-04 — Development rules & documentation

**Reasoning:** Medium | **Trạng thái:** Chưa thực hiện

```text
TASK-04: Development rules & documentation
Project: Python_OracleDbHelper
Path: /Users/manhdx/Documents/GitHub/Python_OracleDbHelper

Context:
Dùng quy tắc chung và kết quả TASK-01–03; chưa triển khai Oracle connection.

Scope:
Tạo AGENTS.md từ quy tắc chung trong tài liệu này; lưu kết quả TASK-01/02 vào docs, tạo ARCHITECTURE.md, API_CONTRACT.md, ROADMAP.md, PROGRESS.md, DECISIONS.md; cấu hình pytest, Ruff, mypy; smoke test. Ghi nhận TASK-00 do người dùng xác nhận.

Acceptance criteria:
Smoke test, lint, typecheck đạt; tài liệu ghi rõ contract và trạng thái; không triển khai business logic.

Constraints:
- Chỉ thực hiện TASK-04, không tự thực hiện task tiếp theo.
- Không tự ý đổi kiến trúc, public API hoặc thêm dependency ngoài phạm vi.
- Không ghi credentials vào code/log, không truy cập production DB, không xóa dữ liệu hiện có.
- Giữ kết quả để dùng ở task sau; chỉ tạo/sửa file đúng phạm vi được giao.
- Không commit, push hoặc publish nếu chưa được yêu cầu.
- Nếu blocker, báo cáo chính xác, không giả lập kết quả thành công.

Completion report: Task ID, status, files changed, tests/results, known issues, suggested commit message, next task ID. Báo cáo ngắn gọn rồi dừng.
```

### TASK-05 — Database Configuration

**Reasoning:** Medium | **Trạng thái:** Chưa thực hiện

```text
TASK-05: Database Configuration
Project: Python_OracleDbHelper
Path: /Users/manhdx/Documents/GitHub/Python_OracleDbHelper

Context:
Đọc AGENTS.md, docs/PROGRESS.md và phần API_CONTRACT/ARCHITECTURE liên quan. Kiểm tra task phụ thuộc đã hoàn thành. Không đọc toàn repo nếu không cần.

Scope:
OracleConfig dùng dataclasses; DSN, SID, service name, TNS alias, pool settings, timeout; kiểm tra giá trị và masking credentials. Không đọc secret từ log.

Acceptance criteria:
Test cấu hình hợp lệ/sai, thiếu dữ liệu, timeout units, repr không lộ secret.

Constraints:
- Chỉ thực hiện TASK-05, không tự thực hiện task tiếp theo.
- Không tự ý đổi kiến trúc, public API hoặc thêm dependency ngoài phạm vi.
- Không ghi credentials vào code/log, không truy cập production DB, không xóa dữ liệu hiện có.
- Viết/cập nhật unit test liên quan; chạy test, Ruff, mypy phù hợp; cập nhật docs/PROGRESS.md và DECISIONS.md nếu cần.
- Không commit, push hoặc publish nếu chưa được yêu cầu.
- Nếu blocker, báo cáo chính xác, không giả lập kết quả thành công.

Completion report: Task ID, status, files changed, tests/results, known issues, suggested commit message, next task ID. Báo cáo ngắn gọn rồi dừng.
```

### TASK-06 — Connection Manager

**Reasoning:** High | **Trạng thái:** Chưa thực hiện

```text
TASK-06: Connection Manager
Project: Python_OracleDbHelper
Path: /Users/manhdx/Documents/GitHub/Python_OracleDbHelper

Context:
Đọc AGENTS.md, docs/PROGRESS.md và phần API_CONTRACT/ARCHITECTURE liên quan. Kiểm tra task phụ thuộc đã hoàn thành. Không đọc toàn repo nếu không cần.

Scope:
Standalone connection context manager; Thin/Thick initialization cấp process; cấu hình call timeout; đóng connection khi lỗi; không tự chuyển mode trong cùng process.

Acceptance criteria:
Test open/close, mode conflict, connection failure và cleanup; dùng mock.

Constraints:
- Chỉ thực hiện TASK-06, không tự thực hiện task tiếp theo.
- Không tự ý đổi kiến trúc, public API hoặc thêm dependency ngoài phạm vi.
- Không ghi credentials vào code/log, không truy cập production DB, không xóa dữ liệu hiện có.
- Viết/cập nhật unit test liên quan; chạy test, Ruff, mypy phù hợp; cập nhật docs/PROGRESS.md và DECISIONS.md nếu cần.
- Không commit, push hoặc publish nếu chưa được yêu cầu.
- Nếu blocker, báo cáo chính xác, không giả lập kết quả thành công.

Completion report: Task ID, status, files changed, tests/results, known issues, suggested commit message, next task ID. Báo cáo ngắn gọn rồi dừng.
```

### TASK-07 — Native Connection Pool

**Reasoning:** High | **Trạng thái:** Chưa thực hiện

```text
TASK-07: Native Connection Pool
Project: Python_OracleDbHelper
Path: /Users/manhdx/Documents/GitHub/Python_OracleDbHelper

Context:
Đọc AGENTS.md, docs/PROGRESS.md và phần API_CONTRACT/ARCHITECTURE liên quan. Kiểm tra task phụ thuộc đã hoàn thành. Không đọc toàn repo nếu không cần.

Scope:
Dùng native pool python-oracledb; acquire/release, bounded wait, lifecycle, shutdown, thread safety; không tự viết pool. Kiểm soát ownership và lỗi connection.

Acceptance criteria:
Test pool init, acquire/release, timeout, concurrent init, shutdown và lỗi.

Constraints:
- Chỉ thực hiện TASK-07, không tự thực hiện task tiếp theo.
- Không tự ý đổi kiến trúc, public API hoặc thêm dependency ngoài phạm vi.
- Không ghi credentials vào code/log, không truy cập production DB, không xóa dữ liệu hiện có.
- Viết/cập nhật unit test liên quan; chạy test, Ruff, mypy phù hợp; cập nhật docs/PROGRESS.md và DECISIONS.md nếu cần.
- Không commit, push hoặc publish nếu chưa được yêu cầu.
- Nếu blocker, báo cáo chính xác, không giả lập kết quả thành công.

Completion report: Task ID, status, files changed, tests/results, known issues, suggested commit message, next task ID. Báo cáo ngắn gọn rồi dừng.
```

### TASK-08 — Multiple Database

**Reasoning:** Medium | **Trạng thái:** Chưa thực hiện

```text
TASK-08: Multiple Database
Project: Python_OracleDbHelper
Path: /Users/manhdx/Documents/GitHub/Python_OracleDbHelper

Context:
Đọc AGENTS.md, docs/PROGRESS.md và phần API_CONTRACT/ARCHITECTURE liên quan. Kiểm tra task phụ thuộc đã hoàn thành. Không đọc toàn repo nếu không cần.

Scope:
Registry quản lý pool theo alias, lazy initialization đồng bộ, cấu hình độc lập; đóng riêng hoặc toàn bộ; không dùng global connection.

Acceptance criteria:
Test alias trùng/không tồn tại, concurrent init, close, isolation.

Constraints:
- Chỉ thực hiện TASK-08, không tự thực hiện task tiếp theo.
- Không tự ý đổi kiến trúc, public API hoặc thêm dependency ngoài phạm vi.
- Không ghi credentials vào code/log, không truy cập production DB, không xóa dữ liệu hiện có.
- Viết/cập nhật unit test liên quan; chạy test, Ruff, mypy phù hợp; cập nhật docs/PROGRESS.md và DECISIONS.md nếu cần.
- Không commit, push hoặc publish nếu chưa được yêu cầu.
- Nếu blocker, báo cáo chính xác, không giả lập kết quả thành công.

Completion report: Task ID, status, files changed, tests/results, known issues, suggested commit message, next task ID. Báo cáo ngắn gọn rồi dừng.
```

### TASK-09 — Query Executor

**Reasoning:** Medium | **Trạng thái:** Chưa thực hiện

```text
TASK-09: Query Executor
Project: Python_OracleDbHelper
Path: /Users/manhdx/Documents/GitHub/Python_OracleDbHelper

Context:
Đọc AGENTS.md, docs/PROGRESS.md và phần API_CONTRACT/ARCHITECTURE liên quan. Kiểm tra task phụ thuộc đã hoàn thành. Không đọc toàn repo nếu không cần.

Scope:
query, query_one, query_scalar theo contract; bind parameters, đóng cursor và release connection; phân biệt empty/NULL/error.

Acceptance criteria:
Test binding, empty result, NULL, cursor failure, cleanup.

Constraints:
- Chỉ thực hiện TASK-09, không tự thực hiện task tiếp theo.
- Không tự ý đổi kiến trúc, public API hoặc thêm dependency ngoài phạm vi.
- Không ghi credentials vào code/log, không truy cập production DB, không xóa dữ liệu hiện có.
- Viết/cập nhật unit test liên quan; chạy test, Ruff, mypy phù hợp; cập nhật docs/PROGRESS.md và DECISIONS.md nếu cần.
- Không commit, push hoặc publish nếu chưa được yêu cầu.
- Nếu blocker, báo cáo chính xác, không giả lập kết quả thành công.

Completion report: Task ID, status, files changed, tests/results, known issues, suggested commit message, next task ID. Báo cáo ngắn gọn rồi dừng.
```

### TASK-10 — Result Mapping

**Reasoning:** Medium | **Trạng thái:** Chưa thực hiện

```text
TASK-10: Result Mapping
Project: Python_OracleDbHelper
Path: /Users/manhdx/Documents/GitHub/Python_OracleDbHelper

Context:
Đọc AGENTS.md, docs/PROGRESS.md và phần API_CONTRACT/ARCHITECTURE liên quan. Kiểm tra task phụ thuộc đã hoàn thành. Không đọc toàn repo nếu không cần.

Scope:
Mapping tuple/dict, column naming, duplicate columns policy, Decimal, datetime, NULL; không mất precision hoặc silently overwrite.

Acceptance criteria:
Test duplicate columns, NUMBER/Decimal, datetime, NULL và empty result.

Constraints:
- Chỉ thực hiện TASK-10, không tự thực hiện task tiếp theo.
- Không tự ý đổi kiến trúc, public API hoặc thêm dependency ngoài phạm vi.
- Không ghi credentials vào code/log, không truy cập production DB, không xóa dữ liệu hiện có.
- Viết/cập nhật unit test liên quan; chạy test, Ruff, mypy phù hợp; cập nhật docs/PROGRESS.md và DECISIONS.md nếu cần.
- Không commit, push hoặc publish nếu chưa được yêu cầu.
- Nếu blocker, báo cáo chính xác, không giả lập kết quả thành công.

Completion report: Task ID, status, files changed, tests/results, known issues, suggested commit message, next task ID. Báo cáo ngắn gọn rồi dừng.
```

### TASK-11 — DML Executor

**Reasoning:** Medium | **Trạng thái:** Chưa thực hiện

```text
TASK-11: DML Executor
Project: Python_OracleDbHelper
Path: /Users/manhdx/Documents/GitHub/Python_OracleDbHelper

Context:
Đọc AGENTS.md, docs/PROGRESS.md và phần API_CONTRACT/ARCHITECTURE liên quan. Kiểm tra task phụ thuộc đã hoàn thành. Không đọc toàn repo nếu không cần.

Scope:
execute INSERT/UPDATE/DELETE/MERGE, trả rowcount; thao tác độc lập commit theo contract, lỗi rollback; đặt nền ownership cho TASK-14/15. Không retry DML.

Acceptance criteria:
Test rowcount, bind, commit/rollback, lỗi commit và cleanup.

Constraints:
- Chỉ thực hiện TASK-11, không tự thực hiện task tiếp theo.
- Không tự ý đổi kiến trúc, public API hoặc thêm dependency ngoài phạm vi.
- Không ghi credentials vào code/log, không truy cập production DB, không xóa dữ liệu hiện có.
- Viết/cập nhật unit test liên quan; chạy test, Ruff, mypy phù hợp; cập nhật docs/PROGRESS.md và DECISIONS.md nếu cần.
- Không commit, push hoặc publish nếu chưa được yêu cầu.
- Nếu blocker, báo cáo chính xác, không giả lập kết quả thành công.

Completion report: Task ID, status, files changed, tests/results, known issues, suggested commit message, next task ID. Báo cáo ngắn gọn rồi dừng.
```

### TASK-12 — Batch Execution

**Reasoning:** Medium | **Trạng thái:** Chưa thực hiện

```text
TASK-12: Batch Execution
Project: Python_OracleDbHelper
Path: /Users/manhdx/Documents/GitHub/Python_OracleDbHelper

Context:
Đọc AGENTS.md, docs/PROGRESS.md và phần API_CONTRACT/ARCHITECTURE liên quan. Kiểm tra task phụ thuộc đã hoàn thành. Không đọc toàn repo nếu không cần.

Scope:
execute_many sử dụng executemany, chunk size, batch errors; atomic mặc định, partial success chỉ opt-in rõ ràng; không commit giữa chunk nếu atomic.

Acceptance criteria:
Test empty batch, chunking, partial errors, rollback, rowcount.

Constraints:
- Chỉ thực hiện TASK-12, không tự thực hiện task tiếp theo.
- Không tự ý đổi kiến trúc, public API hoặc thêm dependency ngoài phạm vi.
- Không ghi credentials vào code/log, không truy cập production DB, không xóa dữ liệu hiện có.
- Viết/cập nhật unit test liên quan; chạy test, Ruff, mypy phù hợp; cập nhật docs/PROGRESS.md và DECISIONS.md nếu cần.
- Không commit, push hoặc publish nếu chưa được yêu cầu.
- Nếu blocker, báo cáo chính xác, không giả lập kết quả thành công.

Completion report: Task ID, status, files changed, tests/results, known issues, suggested commit message, next task ID. Báo cáo ngắn gọn rồi dừng.
```

### TASK-13 — Streaming Query

**Reasoning:** Medium | **Trạng thái:** Chưa thực hiện

```text
TASK-13: Streaming Query
Project: Python_OracleDbHelper
Path: /Users/manhdx/Documents/GitHub/Python_OracleDbHelper

Context:
Đọc AGENTS.md, docs/PROGRESS.md và phần API_CONTRACT/ARCHITECTURE liên quan. Kiểm tra task phụ thuộc đã hoàn thành. Không đọc toàn repo nếu không cần.

Scope:
query_iterator bằng fetchmany với context manager/close rõ ràng; connection giữ đến khi stream kết thúc; đóng sớm và exception cleanup.

Acceptance criteria:
Test exhaustion, early close, exception, bounded memory.

Constraints:
- Chỉ thực hiện TASK-13, không tự thực hiện task tiếp theo.
- Không tự ý đổi kiến trúc, public API hoặc thêm dependency ngoài phạm vi.
- Không ghi credentials vào code/log, không truy cập production DB, không xóa dữ liệu hiện có.
- Viết/cập nhật unit test liên quan; chạy test, Ruff, mypy phù hợp; cập nhật docs/PROGRESS.md và DECISIONS.md nếu cần.
- Không commit, push hoặc publish nếu chưa được yêu cầu.
- Nếu blocker, báo cáo chính xác, không giả lập kết quả thành công.

Completion report: Task ID, status, files changed, tests/results, known issues, suggested commit message, next task ID. Báo cáo ngắn gọn rồi dừng.
```

### TASK-14 — Transaction Manager

**Reasoning:** High | **Trạng thái:** Chưa thực hiện

```text
TASK-14: Transaction Manager
Project: Python_OracleDbHelper
Path: /Users/manhdx/Documents/GitHub/Python_OracleDbHelper

Context:
Đọc AGENTS.md, docs/PROGRESS.md và phần API_CONTRACT/ARCHITECTURE liên quan. Kiểm tra task phụ thuộc đã hoàn thành. Không đọc toàn repo nếu không cần.

Scope:
Transaction context manager sở hữu một connection; commit khi thành công, rollback khi lỗi; không che lỗi gốc; phân biệt unknown commit outcome. Exception/ownership cơ bản phải có ngay, không đợi TASK-21.

Acceptance criteria:
Test commit, rollback, commit failure, rollback failure, release.

Constraints:
- Chỉ thực hiện TASK-14, không tự thực hiện task tiếp theo.
- Không tự ý đổi kiến trúc, public API hoặc thêm dependency ngoài phạm vi.
- Không ghi credentials vào code/log, không truy cập production DB, không xóa dữ liệu hiện có.
- Viết/cập nhật unit test liên quan; chạy test, Ruff, mypy phù hợp; cập nhật docs/PROGRESS.md và DECISIONS.md nếu cần.
- Không commit, push hoặc publish nếu chưa được yêu cầu.
- Nếu blocker, báo cáo chính xác, không giả lập kết quả thành công.

Completion report: Task ID, status, files changed, tests/results, known issues, suggested commit message, next task ID. Báo cáo ngắn gọn rồi dừng.
```

### TASK-15 — Transaction Integration

**Reasoning:** High | **Trạng thái:** Chưa thực hiện

```text
TASK-15: Transaction Integration
Project: Python_OracleDbHelper
Path: /Users/manhdx/Documents/GitHub/Python_OracleDbHelper

Context:
Đọc AGENTS.md, docs/PROGRESS.md và phần API_CONTRACT/ARCHITECTURE liên quan. Kiểm tra task phụ thuộc đã hoàn thành. Không đọc toàn repo nếu không cần.

Scope:
Tích hợp query, DML, batch với cùng transaction connection; không acquire lại hoặc auto commit bên trong; không dùng transaction đồng thời nhiều thread.

Acceptance criteria:
Test same connection, atomic rollback, batch, ownership và cross-thread misuse.

Constraints:
- Chỉ thực hiện TASK-15, không tự thực hiện task tiếp theo.
- Không tự ý đổi kiến trúc, public API hoặc thêm dependency ngoài phạm vi.
- Không ghi credentials vào code/log, không truy cập production DB, không xóa dữ liệu hiện có.
- Viết/cập nhật unit test liên quan; chạy test, Ruff, mypy phù hợp; cập nhật docs/PROGRESS.md và DECISIONS.md nếu cần.
- Không commit, push hoặc publish nếu chưa được yêu cầu.
- Nếu blocker, báo cáo chính xác, không giả lập kết quả thành công.

Completion report: Task ID, status, files changed, tests/results, known issues, suggested commit message, next task ID. Báo cáo ngắn gọn rồi dừng.
```

### TASK-16 — Savepoints

**Reasoning:** High | **Trạng thái:** Chưa thực hiện

```text
TASK-16: Savepoints
Project: Python_OracleDbHelper
Path: /Users/manhdx/Documents/GitHub/Python_OracleDbHelper

Context:
Đọc AGENTS.md, docs/PROGRESS.md và phần API_CONTRACT/ARCHITECTURE liên quan. Kiểm tra task phụ thuộc đã hoàn thành. Không đọc toàn repo nếu không cần.

Scope:
savepoint, rollback_to, validate identifier; nested transaction policy theo contract; ghi rõ Oracle DDL implicit commit và procedure tự commit không được bảo đảm rollback.

Acceptance criteria:
Test rollback từng phần, nested semantics, invalid identifiers.

Constraints:
- Chỉ thực hiện TASK-16, không tự thực hiện task tiếp theo.
- Không tự ý đổi kiến trúc, public API hoặc thêm dependency ngoài phạm vi.
- Không ghi credentials vào code/log, không truy cập production DB, không xóa dữ liệu hiện có.
- Viết/cập nhật unit test liên quan; chạy test, Ruff, mypy phù hợp; cập nhật docs/PROGRESS.md và DECISIONS.md nếu cần.
- Không commit, push hoặc publish nếu chưa được yêu cầu.
- Nếu blocker, báo cáo chính xác, không giả lập kết quả thành công.

Completion report: Task ID, status, files changed, tests/results, known issues, suggested commit message, next task ID. Báo cáo ngắn gọn rồi dừng.
```

### TASK-17 — Stored Procedure

**Reasoning:** Medium | **Trạng thái:** Chưa thực hiện

```text
TASK-17: Stored Procedure
Project: Python_OracleDbHelper
Path: /Users/manhdx/Documents/GitHub/Python_OracleDbHelper

Context:
Đọc AGENTS.md, docs/PROGRESS.md và phần API_CONTRACT/ARCHITECTURE liên quan. Kiểm tra task phụ thuộc đã hoàn thành. Không đọc toàn repo nếu không cần.

Scope:
call_procedure hỗ trợ IN/OUT/IN OUT, typed parameters, Oracle Package; tuân transaction ownership, sizing output, không tự retry.

Acceptance criteria:
Test parameter directions, output mapping, invalid types, procedure failure.

Constraints:
- Chỉ thực hiện TASK-17, không tự thực hiện task tiếp theo.
- Không tự ý đổi kiến trúc, public API hoặc thêm dependency ngoài phạm vi.
- Không ghi credentials vào code/log, không truy cập production DB, không xóa dữ liệu hiện có.
- Viết/cập nhật unit test liên quan; chạy test, Ruff, mypy phù hợp; cập nhật docs/PROGRESS.md và DECISIONS.md nếu cần.
- Không commit, push hoặc publish nếu chưa được yêu cầu.
- Nếu blocker, báo cáo chính xác, không giả lập kết quả thành công.

Completion report: Task ID, status, files changed, tests/results, known issues, suggested commit message, next task ID. Báo cáo ngắn gọn rồi dừng.
```

### TASK-18 — Oracle Function

**Reasoning:** Medium | **Trạng thái:** Chưa thực hiện

```text
TASK-18: Oracle Function
Project: Python_OracleDbHelper
Path: /Users/manhdx/Documents/GitHub/Python_OracleDbHelper

Context:
Đọc AGENTS.md, docs/PROGRESS.md và phần API_CONTRACT/ARCHITECTURE liên quan. Kiểm tra task phụ thuộc đã hoàn thành. Không đọc toàn repo nếu không cần.

Scope:
call_function hỗ trợ return type, bind parameters, package functions, NULL; không mặc định function là read-only.

Acceptance criteria:
Test scalar/NULL, return types, lỗi và transaction policy.

Constraints:
- Chỉ thực hiện TASK-18, không tự thực hiện task tiếp theo.
- Không tự ý đổi kiến trúc, public API hoặc thêm dependency ngoài phạm vi.
- Không ghi credentials vào code/log, không truy cập production DB, không xóa dữ liệu hiện có.
- Viết/cập nhật unit test liên quan; chạy test, Ruff, mypy phù hợp; cập nhật docs/PROGRESS.md và DECISIONS.md nếu cần.
- Không commit, push hoặc publish nếu chưa được yêu cầu.
- Nếu blocker, báo cáo chính xác, không giả lập kết quả thành công.

Completion report: Task ID, status, files changed, tests/results, known issues, suggested commit message, next task ID. Báo cáo ngắn gọn rồi dừng.
```

### TASK-19 — REF CURSOR

**Reasoning:** High | **Trạng thái:** Chưa thực hiện

```text
TASK-19: REF CURSOR
Project: Python_OracleDbHelper
Path: /Users/manhdx/Documents/GitHub/Python_OracleDbHelper

Context:
Đọc AGENTS.md, docs/PROGRESS.md và phần API_CONTRACT/ARCHITECTURE liên quan. Kiểm tra task phụ thuộc đã hoàn thành. Không đọc toàn repo nếu không cần.

Scope:
Hỗ trợ SYS_REFCURSOR từ procedure/function; mapping kết quả và đóng mọi cursor trước release connection; nếu streaming cần scope rõ ràng.

Acceptance criteria:
Test multiple cursors, empty, cleanup khi lỗi một cursor.

Constraints:
- Chỉ thực hiện TASK-19, không tự thực hiện task tiếp theo.
- Không tự ý đổi kiến trúc, public API hoặc thêm dependency ngoài phạm vi.
- Không ghi credentials vào code/log, không truy cập production DB, không xóa dữ liệu hiện có.
- Viết/cập nhật unit test liên quan; chạy test, Ruff, mypy phù hợp; cập nhật docs/PROGRESS.md và DECISIONS.md nếu cần.
- Không commit, push hoặc publish nếu chưa được yêu cầu.
- Nếu blocker, báo cáo chính xác, không giả lập kết quả thành công.

Completion report: Task ID, status, files changed, tests/results, known issues, suggested commit message, next task ID. Báo cáo ngắn gọn rồi dừng.
```

### TASK-20 — Oracle Types & Returning

**Reasoning:** High | **Trạng thái:** Chưa thực hiện

```text
TASK-20: Oracle Types & Returning
Project: Python_OracleDbHelper
Path: /Users/manhdx/Documents/GitHub/Python_OracleDbHelper

Context:
Đọc AGENTS.md, docs/PROGRESS.md và phần API_CONTRACT/ARCHITECTURE liên quan. Kiểm tra task phụ thuộc đã hoàn thành. Không đọc toàn repo nếu không cần.

Scope:
CLOB/BLOB, NUMBER, TIMESTAMP, RETURNING INTO, Unicode và NULL; materialize LOB trước release hoặc có scope streaming rõ ràng.

Acceptance criteria:
Test precision, binary, Unicode, datetime, NULL, returning, LOB lifetime.

Constraints:
- Chỉ thực hiện TASK-20, không tự thực hiện task tiếp theo.
- Không tự ý đổi kiến trúc, public API hoặc thêm dependency ngoài phạm vi.
- Không ghi credentials vào code/log, không truy cập production DB, không xóa dữ liệu hiện có.
- Viết/cập nhật unit test liên quan; chạy test, Ruff, mypy phù hợp; cập nhật docs/PROGRESS.md và DECISIONS.md nếu cần.
- Không commit, push hoặc publish nếu chưa được yêu cầu.
- Nếu blocker, báo cáo chính xác, không giả lập kết quả thành công.

Completion report: Task ID, status, files changed, tests/results, known issues, suggested commit message, next task ID. Báo cáo ngắn gọn rồi dừng.
```

### TASK-21 — Exception Handling

**Reasoning:** Medium | **Trạng thái:** Chưa thực hiện

```text
TASK-21: Exception Handling
Project: Python_OracleDbHelper
Path: /Users/manhdx/Documents/GitHub/Python_OracleDbHelper

Context:
Đọc AGENTS.md, docs/PROGRESS.md và phần API_CONTRACT/ARCHITECTURE liên quan. Kiểm tra task phụ thuộc đã hoàn thành. Không đọc toàn repo nếu không cần.

Scope:
Hoàn thiện exception hierarchy và mapping ORA/DPY/DPI; giữ cause/error code; phân biệt timeout, integrity, configuration, unknown commit; không lộ secrets.

Acceptance criteria:
Test error mapping, unknown errors, chaining và masking.

Constraints:
- Chỉ thực hiện TASK-21, không tự thực hiện task tiếp theo.
- Không tự ý đổi kiến trúc, public API hoặc thêm dependency ngoài phạm vi.
- Không ghi credentials vào code/log, không truy cập production DB, không xóa dữ liệu hiện có.
- Viết/cập nhật unit test liên quan; chạy test, Ruff, mypy phù hợp; cập nhật docs/PROGRESS.md và DECISIONS.md nếu cần.
- Không commit, push hoặc publish nếu chưa được yêu cầu.
- Nếu blocker, báo cáo chính xác, không giả lập kết quả thành công.

Completion report: Task ID, status, files changed, tests/results, known issues, suggested commit message, next task ID. Báo cáo ngắn gọn rồi dừng.
```

### TASK-22 — Retry & Recovery

**Reasoning:** High | **Trạng thái:** Chưa thực hiện

```text
TASK-22: Retry & Recovery
Project: Python_OracleDbHelper
Path: /Users/manhdx/Documents/GitHub/Python_OracleDbHelper

Context:
Đọc AGENTS.md, docs/PROGRESS.md và phần API_CONTRACT/ARCHITECTURE liên quan. Kiểm tra task phụ thuộc đã hoàn thành. Không đọc toàn repo nếu không cần.

Scope:
Retry giới hạn, exponential backoff/jitter, chỉ thao tác an toàn được xác định; không retry DML/procedure hoặc commit chưa rõ kết quả; recovery connection không replay transaction.

Acceptance criteria:
Test transient/permanent, limits, backoff bằng mock, unsafe retry, unknown outcome.

Constraints:
- Chỉ thực hiện TASK-22, không tự thực hiện task tiếp theo.
- Không tự ý đổi kiến trúc, public API hoặc thêm dependency ngoài phạm vi.
- Không ghi credentials vào code/log, không truy cập production DB, không xóa dữ liệu hiện có.
- Viết/cập nhật unit test liên quan; chạy test, Ruff, mypy phù hợp; cập nhật docs/PROGRESS.md và DECISIONS.md nếu cần.
- Không commit, push hoặc publish nếu chưa được yêu cầu.
- Nếu blocker, báo cáo chính xác, không giả lập kết quả thành công.

Completion report: Task ID, status, files changed, tests/results, known issues, suggested commit message, next task ID. Báo cáo ngắn gọn rồi dừng.
```

### TASK-23 — Logging

**Reasoning:** Medium | **Trạng thái:** Chưa thực hiện

```text
TASK-23: Logging
Project: Python_OracleDbHelper
Path: /Users/manhdx/Documents/GitHub/Python_OracleDbHelper

Context:
Đọc AGENTS.md, docs/PROGRESS.md và phần API_CONTRACT/ARCHITECTURE liên quan. Kiểm tra task phụ thuộc đã hoàn thành. Không đọc toàn repo nếu không cần.

Scope:
Standard logging, alias, execution time, slow query, correlation ID, error code; không log bind values/password mặc định; không tự cấu hình root logger.

Acceptance criteria:
Test masking, log levels, correlation, slow query và secret leakage.

Constraints:
- Chỉ thực hiện TASK-23, không tự thực hiện task tiếp theo.
- Không tự ý đổi kiến trúc, public API hoặc thêm dependency ngoài phạm vi.
- Không ghi credentials vào code/log, không truy cập production DB, không xóa dữ liệu hiện có.
- Viết/cập nhật unit test liên quan; chạy test, Ruff, mypy phù hợp; cập nhật docs/PROGRESS.md và DECISIONS.md nếu cần.
- Không commit, push hoặc publish nếu chưa được yêu cầu.
- Nếu blocker, báo cáo chính xác, không giả lập kết quả thành công.

Completion report: Task ID, status, files changed, tests/results, known issues, suggested commit message, next task ID. Báo cáo ngắn gọn rồi dừng.
```

### TASK-24 — Security Review

**Reasoning:** High | **Trạng thái:** Chưa thực hiện

```text
TASK-24: Security Review
Project: Python_OracleDbHelper
Path: /Users/manhdx/Documents/GitHub/Python_OracleDbHelper

Context:
Đọc AGENTS.md, docs/PROGRESS.md và phần API_CONTRACT/ARCHITECTURE liên quan. Kiểm tra task phụ thuộc đã hoàn thành. Không đọc toàn repo nếu không cần.

Scope:
Review SQL injection, bind parameters, dynamic identifiers allowlist, credentials, TCPS/wallet config nếu contract yêu cầu, least privilege; chỉ sửa lỗi liên quan.

Acceptance criteria:
Test malicious identifiers, binding, log leakage; ghi finding và giới hạn còn lại.

Constraints:
- Chỉ thực hiện TASK-24, không tự thực hiện task tiếp theo.
- Không tự ý đổi kiến trúc, public API hoặc thêm dependency ngoài phạm vi.
- Không ghi credentials vào code/log, không truy cập production DB, không xóa dữ liệu hiện có.
- Viết/cập nhật unit test liên quan; chạy test, Ruff, mypy phù hợp; cập nhật docs/PROGRESS.md và DECISIONS.md nếu cần.
- Không commit, push hoặc publish nếu chưa được yêu cầu.
- Nếu blocker, báo cáo chính xác, không giả lập kết quả thành công.

Completion report: Task ID, status, files changed, tests/results, known issues, suggested commit message, next task ID. Báo cáo ngắn gọn rồi dừng.
```

### TASK-25 — Health Check

**Reasoning:** Medium | **Trạng thái:** Chưa thực hiện

```text
TASK-25: Health Check
Project: Python_OracleDbHelper
Path: /Users/manhdx/Documents/GitHub/Python_OracleDbHelper

Context:
Đọc AGENTS.md, docs/PROGRESS.md và phần API_CONTRACT/ARCHITECTURE liên quan. Kiểm tra task phụ thuộc đã hoàn thành. Không đọc toàn repo nếu không cần.

Scope:
ping, pool statistics, readiness, graceful shutdown; timeout hữu hạn; không tạo kết nối vô hạn khi DB down.

Acceptance criteria:
Test healthy/unhealthy, pool exhaustion, shutdown và gọi lặp.

Constraints:
- Chỉ thực hiện TASK-25, không tự thực hiện task tiếp theo.
- Không tự ý đổi kiến trúc, public API hoặc thêm dependency ngoài phạm vi.
- Không ghi credentials vào code/log, không truy cập production DB, không xóa dữ liệu hiện có.
- Viết/cập nhật unit test liên quan; chạy test, Ruff, mypy phù hợp; cập nhật docs/PROGRESS.md và DECISIONS.md nếu cần.
- Không commit, push hoặc publish nếu chưa được yêu cầu.
- Nếu blocker, báo cáo chính xác, không giả lập kết quả thành công.

Completion report: Task ID, status, files changed, tests/results, known issues, suggested commit message, next task ID. Báo cáo ngắn gọn rồi dừng.
```

### TASK-26 — Unit Test Review

**Reasoning:** Medium | **Trạng thái:** Chưa thực hiện

```text
TASK-26: Unit Test Review
Project: Python_OracleDbHelper
Path: /Users/manhdx/Documents/GitHub/Python_OracleDbHelper

Context:
Đọc AGENTS.md, docs/PROGRESS.md và phần API_CONTRACT/ARCHITECTURE liên quan. Kiểm tra task phụ thuộc đã hoàn thành. Không đọc toàn repo nếu không cần.

Scope:
Review toàn bộ public API, bổ sung test thiếu và failure paths, mock driver; không refactor ngoài phạm vi cần thiết.

Acceptance criteria:
Chạy toàn bộ unit test, Ruff, mypy; báo cáo coverage thực đo, không bịa kết quả.

Constraints:
- Chỉ thực hiện TASK-26, không tự thực hiện task tiếp theo.
- Không tự ý đổi kiến trúc, public API hoặc thêm dependency ngoài phạm vi.
- Không ghi credentials vào code/log, không truy cập production DB, không xóa dữ liệu hiện có.
- Viết/cập nhật unit test liên quan; chạy test, Ruff, mypy phù hợp; cập nhật docs/PROGRESS.md và DECISIONS.md nếu cần.
- Không commit, push hoặc publish nếu chưa được yêu cầu.
- Nếu blocker, báo cáo chính xác, không giả lập kết quả thành công.

Completion report: Task ID, status, files changed, tests/results, known issues, suggested commit message, next task ID. Báo cáo ngắn gọn rồi dừng.
```

### TASK-27 — Oracle Integration Test

**Reasoning:** High | **Trạng thái:** Chưa thực hiện

```text
TASK-27: Oracle Integration Test
Project: Python_OracleDbHelper
Path: /Users/manhdx/Documents/GitHub/Python_OracleDbHelper

Context:
Đọc AGENTS.md, docs/PROGRESS.md và phần API_CONTRACT/ARCHITECTURE liên quan. Kiểm tra task phụ thuộc đã hoàn thành. Không đọc toàn repo nếu không cần.

Scope:
Dùng Oracle Free local đã cài TASK-00, schema test riêng, dữ liệu synthetic; kiểm thử CRUD/pool/transaction/procedure/function/ref cursor/LOB/RETURNING. Test fixtures tự dọn đúng object được tạo; skip khi thiếu cấu hình; không dùng production.

Acceptance criteria:
Báo cáo Oracle version, driver mode, test pass/fail/skip; xác minh target trước khi ghi dữ liệu.

Constraints:
- Chỉ thực hiện TASK-27, không tự thực hiện task tiếp theo.
- Không tự ý đổi kiến trúc, public API hoặc thêm dependency ngoài phạm vi.
- Không ghi credentials vào code/log, không truy cập production DB, không xóa dữ liệu hiện có.
- Viết/cập nhật unit test liên quan; chạy test, Ruff, mypy phù hợp; cập nhật docs/PROGRESS.md và DECISIONS.md nếu cần.
- Không commit, push hoặc publish nếu chưa được yêu cầu.
- Nếu blocker, báo cáo chính xác, không giả lập kết quả thành công.

Completion report: Task ID, status, files changed, tests/results, known issues, suggested commit message, next task ID. Báo cáo ngắn gọn rồi dừng.
```

### TASK-28 — Concurrency & Reliability

**Reasoning:** High | **Trạng thái:** Chưa thực hiện

```text
TASK-28: Concurrency & Reliability
Project: Python_OracleDbHelper
Path: /Users/manhdx/Documents/GitHub/Python_OracleDbHelper

Context:
Đọc AGENTS.md, docs/PROGRESS.md và phần API_CONTRACT/ARCHITECTURE liên quan. Kiểm tra task phụ thuộc đã hoàn thành. Không đọc toàn repo nếu không cần.

Scope:
Test multi-thread, pool exhaustion, resource leak, failure recovery, latency/throughput; tải nhỏ tăng dần trên local; chỉ mô phỏng mất mạng trong môi trường test được phép, không phá container/data.

Acceptance criteria:
Báo cáo môi trường, tải, p50/p95, throughput, lỗi, số connection trước/sau; không suy diễn production capacity.

Constraints:
- Chỉ thực hiện TASK-28, không tự thực hiện task tiếp theo.
- Không tự ý đổi kiến trúc, public API hoặc thêm dependency ngoài phạm vi.
- Không ghi credentials vào code/log, không truy cập production DB, không xóa dữ liệu hiện có.
- Viết/cập nhật unit test liên quan; chạy test, Ruff, mypy phù hợp; cập nhật docs/PROGRESS.md và DECISIONS.md nếu cần.
- Không commit, push hoặc publish nếu chưa được yêu cầu.
- Nếu blocker, báo cáo chính xác, không giả lập kết quả thành công.

Completion report: Task ID, status, files changed, tests/results, known issues, suggested commit message, next task ID. Báo cáo ngắn gọn rồi dừng.
```

### TASK-29 — Documentation & Examples

**Reasoning:** Low | **Trạng thái:** Chưa thực hiện

```text
TASK-29: Documentation & Examples
Project: Python_OracleDbHelper
Path: /Users/manhdx/Documents/GitHub/Python_OracleDbHelper

Context:
Đọc AGENTS.md, docs/PROGRESS.md và phần API_CONTRACT/ARCHITECTURE liên quan. Kiểm tra task phụ thuộc đã hoàn thành. Không đọc toàn repo nếu không cần.

Scope:
Hoàn thiện README, API reference, installation, troubleshooting, ví dụ basic query, transaction, FastAPI (sync DB call phù hợp), test station; hướng dẫn offline wheel + dependencies, version compatibility.

Acceptance criteria:
Ví dụ khớp API, không có secrets, chạy smoke test phù hợp; nêu giới hạn Oracle Free so với nhà máy.

Constraints:
- Chỉ thực hiện TASK-29, không tự thực hiện task tiếp theo.
- Không tự ý đổi kiến trúc, public API hoặc thêm dependency ngoài phạm vi.
- Không ghi credentials vào code/log, không truy cập production DB, không xóa dữ liệu hiện có.
- Viết/cập nhật unit test liên quan; chạy test, Ruff, mypy phù hợp; cập nhật docs/PROGRESS.md và DECISIONS.md nếu cần.
- Không commit, push hoặc publish nếu chưa được yêu cầu.
- Nếu blocker, báo cáo chính xác, không giả lập kết quả thành công.

Completion report: Task ID, status, files changed, tests/results, known issues, suggested commit message, next task ID. Báo cáo ngắn gọn rồi dừng.
```

### TASK-30 — Packaging & Release

**Reasoning:** Medium | **Trạng thái:** Chưa thực hiện

```text
TASK-30: Packaging & Release
Project: Python_OracleDbHelper
Path: /Users/manhdx/Documents/GitHub/Python_OracleDbHelper

Context:
Đọc AGENTS.md, docs/PROGRESS.md và phần API_CONTRACT/ARCHITECTURE liên quan. Kiểm tra task phụ thuộc đã hoàn thành. Không đọc toàn repo nếu không cần.

Scope:
Build wheel/sdist, clean venv install/import, CI unit/lint/typecheck, integration opt-in; release checklist, CHANGELOG, chuẩn bị v1.0.0 chỉ nếu đạt tiêu chí. Không push/tag/publish nếu chưa được phép.

Acceptance criteria:
Build/install thành công; báo cáo blocker, test thật trên Oracle version nhà máy hoặc ghi rõ chưa đủ điều kiện production. Không tuyên bố production-ready nếu thiếu xác minh.

Constraints:
- Chỉ thực hiện TASK-30, không tự thực hiện task tiếp theo.
- Không tự ý đổi kiến trúc, public API hoặc thêm dependency ngoài phạm vi.
- Không ghi credentials vào code/log, không truy cập production DB, không xóa dữ liệu hiện có.
- Viết/cập nhật unit test liên quan; chạy test, Ruff, mypy phù hợp; cập nhật docs/PROGRESS.md và DECISIONS.md nếu cần.
- Không commit, push hoặc publish nếu chưa được yêu cầu.
- Nếu blocker, báo cáo chính xác, không giả lập kết quả thành công.

Completion report: Task ID, status, files changed, tests/results, known issues, suggested commit message, next task ID. Báo cáo ngắn gọn rồi dừng.
```

## Release gate — không bỏ qua

- [ ] Không leak cursor/connection; concurrent access, pool timeout và graceful shutdown đã kiểm thử.
- [ ] Commit/rollback, batch, savepoint và unknown commit outcome đúng contract; không replay write mù.
- [ ] Procedure, function, REF CURSOR, Oracle types và multiple DB đã kiểm thử.
- [ ] Không lộ credentials; bind parameters và dynamic identifier policy đạt.
- [ ] Unit/integration test, lint/typecheck, load test đạt mục tiêu đã thống nhất; mọi skip/fail được ghi rõ.
- [ ] Kiểm thử trên đúng Oracle version và driver mode của nhà máy trong môi trường được cấp phép; nếu chưa có, chỉ phát hành nội bộ thử nghiệm.
- [ ] Tài liệu, ví dụ, wheel/sdist, clean install, offline dependencies và rollback phiên bản được xác minh.
- [ ] MES nghiệp vụ phải có idempotency key/unique constraint phù hợp; thư viện DB không tự bảo đảm exactly-once.

**Bắt đầu ngay:** TASK-01. TASK-00 không cần thực hiện lại.
