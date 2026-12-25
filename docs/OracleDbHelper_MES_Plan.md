# OracleDbHelper và MES nhà máy — Kế hoạch giao việc và nghiệm thu

[Mục lục](README.md) · [Kết quả kiểm thử](PROGRESS.md#acceptance-review) · [Hướng dẫn tại trạm](../deploy/windows/HUONG_DAN.md)

**Mục tiêu** · Từ lúc trạm kiểm tra SN đến khi MES xác nhận kết quả, mỗi lượt test hợp lệ phải truy vết được, có đủ dữ liệu và chỉ chuyển trạng thái sản phẩm một lần khi chốt kết quả. Khi mất phản hồi, trạm phải phân biệt được kết quả đã lưu, chưa lưu và còn phải đối soát.

**Tiếp theo.** DEV-008, DEV-009 và DEV-010 đã hoàn tất. Nhóm thư viện và QA tiếp tục nghiệm thu TASK-33 tại trạm. Nhóm MES và trạm thống nhất khóa chống ghi trùng của DEV-011 rồi dựng luồng tối thiểu của DEV-016 để QA có thể thử lỗi sớm.

## 1. Phạm vi và thứ tự giao việc

[Phiên bản hiện tại](../pyproject.toml) là **0.2.2**. Sau DEV-010, Python 3.12 và 3.13 đều đạt 228 bài offline, coverage tính cả nhánh 96,62% và 8 bài Oracle Thin chạy riêng. Xem [nhật ký kiểm thử](PROGRESS.md).

Bảng sắp theo thứ tự triển khai. Các việc cùng đợt có thể chạy song song khi đủ đầu vào. **Khẩn cấp** là nguy cơ sai dữ liệu cần xử lý trước thử nghiệm tại trạm. **Cao** là phần cần xác minh trước khi mở rộng. **Trung bình** và **Thấp** là mức ảnh hưởng của từng việc. Vai trò dưới đây là đề xuất phân công.

| Đợt | Mã                  | Việc cần bàn giao                        | Ưu tiên         | Chủ trì             | Điều kiện bắt đầu hoặc hoàn tất                |
| --- | ------------------- | ---------------------------------------- | --------------- | ------------------- | ---------------------------------------------- |
| 1   | [DEV-008](#dev-008) | Chọn đúng transaction khi ghi xen kẽ     | Trung bình      | Python              | Đã hoàn thành 0.2.2                               |
| 1   | [DEV-009](#dev-009) | Chặn timeout sai trước khi đóng pool     | Thấp            | Python              | Đã hoàn thành 0.2.2                              |
| 1   | [DEV-010](#dev-010) | Rà soát hướng dẫn cho agent đã cập nhật  | Cao             | Python và QA        | Đã đối chiếu DEV-008 và DEV-009          |
| 1   | [TASK-33](#task-33) | Nghiệm thu cài offline trên Windows x64  | Cao             | QA Windows          | Đã build, chờ nghiệm thu tại trạm |
| 2   | [DEV-011](#dev-011) | Chống ghi trùng và đối soát kết quả      | **Khẩn cấp**    | MES API             | Khởi động cùng đợt 1, nghiệm thu đợt 2         |
| 2   | DEV-012 | Cô lập trạng thái Oracle giữa hai trạm   | Cao             | Python và DBA       | Có schema thử và quy ước trạng thái phiên      |
| 2   | DEV-015 | Kiểm thử sự cố và phục hồi               | Cao             | QA và DBA           | Có DEV-011 và luồng tối thiểu DEV-016          |
| 3   | DEV-013 | Xác định ngân sách kết nối theo DB       | Cao             | DBA và vận hành     | Có sơ đồ process, alias và tải dự kiến         |
| 3   | DEV-014 | Theo dõi vận hành và cảnh báo            | Trung bình      | MES API và vận hành | Đo tối thiểu trước DEV-018                     |
| 3   | DEV-018 | Đo tải, tìm giới hạn và kiểm tra dài hạn | Cao             | QA hiệu năng        | Có 013, số đo từ 014 và luồng thử từ 016       |
| 4   | DEV-016 | Nghiệm thu toàn tuyến SN đến kết quả     | Cao             | MES API và trạm     | Dựng bản nhỏ từ đợt 2, hoàn tất sau kiểm thử   |
| 4   | DEV-017 | Lưu và đồng bộ kết quả khi gián đoạn     | Cao nếu áp dụng | Phần mềm trạm       | Theo quy định nhà máy và hợp đồng DEV-011      |

**Ranh giới triển khai**

- **OracleDbHelper** quản lý kết nối, transaction, thực thi SQL, phân loại lỗi và số đo DB. Giữ nghiệp vụ SN, bảng sản xuất, hàng đợi và phụ thuộc web ở tầng ứng dụng.
- **MES API** quản lý quyền thao tác, tuyến công đoạn, lượt test, chống ghi trùng, đối soát và lịch sử. **Trạm** lưu định danh bền vững, thực hiện test, gửi kết quả và hiển thị tình trạng xác nhận.
- **DBA** phụ trách schema thử, giới hạn kết nối và môi trường Oracle. **QA** xác minh dữ liệu qua phiên đọc độc lập. Chỉ thử tải, ngắt kết nối hoặc khởi động lại trên môi trường thử được phép. Giữ nguyên dữ liệu và dịch vụ sản xuất.

## 2. Chốt bản vá và môi trường Windows

### DEV-008

**Cô lập transaction khi hai generator chạy xen kẽ** · Python phụ trách, QA kiểm tra dữ liệu.

**Hiện trạng.** [Helper](../src/oracle_db_helper/helper.py) chọn transaction trong cùng của thread và asyncio task hiện tại. Hai generator cùng chủ sở hữu và alias có thể dùng nhầm transaction qua `yield`. [Ví dụ MES](../examples/mes.py) đã gọi trực tiếp `tx.execute()`. Giữ cách dùng này.

**Phạm vi đã kiểm tra**

1. Thêm hai biến thể dùng `db.execute()` và `tx.execute()` vào [test_transaction_stream.py](../tests/test_transaction_stream.py). Mở A, ghi A1, tạm dừng A. Mở B, ghi B1, tạm dừng B. Cho A ghi A2 khi B còn mở. Đóng B thành công rồi gây lỗi ở A.
2. Ghi nhận `db.execute()` có thể đưa A2 vào B khi chạy xen kẽ. Truyền `tx` vào hàm ghi con. Kiểm tra cả `tx.execute()` và `tx.execute_many()`. Hạn chế giữ transaction qua `yield` và giải phóng mọi scope khi generator kết thúc sớm.
3. Giữ tương thích với [hợp đồng API](API_CONTRACT.md). Từ 0.2.2, `strict_transaction` mặc định tắt. Khi bật và có nhiều scope trên cùng helper của cùng chủ sở hữu, chặn cả hai hàm ghi ngầm trước khi chạy SQL hoặc đọc phần tử batch đầu tiên.

**Tiêu chí nghiệm thu**

- [x] Khi dùng `tx` trực tiếp, mock cho thấy A ghi A1 và A2, rollback một lần, không commit. B chỉ nhận B1 và commit một lần. Trên Oracle, sau khi hai scope đóng, phiên độc lập chỉ thấy B1.
- [x] Kiểm tra giao dịch lồng bình thường, sai alias, đóng sai thứ tự, sai thread, hai task và hủy trước commit. Kết thúc không còn giao dịch treo hoặc connection bận.
- [x] Đã thử cả hai chế độ. Khi bật strict, `TransactionError` xảy ra trước khi chạy SQL hoặc đọc batch.

**Bàn giao** · [Test mock](../tests/test_transaction_stream.py) xác nhận khi ghi A2 qua helper mặc định, B nhận cả B1 và A2. Dùng `tx` thì B chỉ commit B1 và A rollback A1, A2. [Test Oracle](../tests/integration/test_local.py) dùng một connection độc lập để xác minh B1 và kiểm tra số connection bận giảm từ 2 xuống 1 rồi 0.

### DEV-009

**Kiểm tra timeout trước khi đóng pool** · Python phụ trách. Xem [helper.py](../src/oracle_db_helper/helper.py) và [pool.py](../src/oracle_db_helper/pool.py).

**Phạm vi đã kiểm tra**

1. Dùng chung một hàm kiểm tra giây chờ cho `OracleDbHelper.close()`, `close_alias()` và `NativePool.close()`. Giá trị phải hữu hạn và thuộc `0 <= timeout <= threading.TIMEOUT_MAX`.
2. Kiểm tra trước khi tính hạn chờ hoặc cập nhật `_closed`, `_disabled`, `_closing`. Đầu vào sai phải gây `ValueError`. Giữ một ngân sách chờ chung khi đóng nhiều alias.
3. Bổ sung ca tham số hóa vào [test_helper.py](../tests/test_helper.py) và [test_pool.py](../tests/test_pool.py). Dùng mock hoặc pool rảnh để thử biên trên mà không chờ thật.

**Tiêu chí nghiệm thu**

- [x] `-1`, `NaN`, `+inf`, `-inf` và `TIMEOUT_MAX * 4` bị từ chối trên cả ba đường gọi. Không phát sinh `OverflowError`.
- [x] Thử khi đang có session bận. Sau đầu vào sai, giải phóng session cũ rồi mượn được session mới trên chính alias đó. Alias khác tiếp tục hoạt động.
- [x] `0`, `30` và `TIMEOUT_MAX` qua bước kiểm tra. Khi còn session bận, `timeout=0` gây `ShutdownTimeoutError` ngay. Sau khi trả session, gọi lại thao tác đóng thành công.

**Bàn giao** · Kết quả mock trên cả ba đường gọi được ghi trong [nhật ký](PROGRESS.md).

| Đầu vào | Kết quả | Sau khi trả session |
|---|---|---|
| Số âm, ±∞, NaN, vượt giới hạn | `ValueError` trước khi đổi trạng thái | Mượn lại được, alias khác vẫn hoạt động |
| 0 khi bận | `ShutdownTimeoutError` | Gọi đóng lại thành công |
| 0, 30, `TIMEOUT_MAX` khi rảnh | Đóng thành công | Pool đã đóng |

### DEV-010

**Đối chiếu hướng dẫn làm việc với bản vá** · Người duy trì thư viện và QA. [AGENTS.md](../AGENTS.md) đã được cập nhật. Đã đối chiếu với 0.2.2.

**Phạm vi đã kiểm tra**

1. Đối chiếu mục API, giao dịch, pool, lỗi, đóng gói với [API contract](API_CONTRACT.md), [source](../src/oracle_db_helper/), [CI](../.github/workflows/ci.yml) và quyết định cuối của DEV-008.
2. Kiểm tra ví dụ, liên kết và lệnh từ thư mục gốc. Khi có thay đổi hành vi được duyệt, cập nhật hướng dẫn sử dụng, [quyết định](DECISIONS.md) và [changelog](../CHANGELOG.md) trong phạm vi tương ứng.

**Tiêu chí nghiệm thu**

- [x] `query_one()` trả `None` khi rỗng. `query()` giữ metadata và `rows == ()`. `query_scalar()` phân biệt `NoDataError` với giá trị SQL `NULL`.
- [x] Tài liệu phân biệt chức năng đã triển khai với đề xuất. Không có hướng dẫn dùng tham số chưa tồn tại hoặc ghi nhận test chưa chạy là đạt.
- [x] Lệnh CI, ngưỡng coverage, quy tắc không tự phát lại DML và cách bàn giao khớp bản đang kiểm tra.

**Bàn giao** · Xem [quy trình phát hành](RELEASE.md) và [kết quả DEV-010](PROGRESS.md).

### TASK-33

**Xác minh bộ cài offline trên Windows x64** · QA Windows và kỹ sư đóng gói. [Roadmap](ROADMAP.md) vẫn để mở nghiệm thu tại trạm. [Windows CI](https://github.com/DoManh2404/Python_OracleDbHelper/actions/runs/51796597616) đã qua cp312 và cp313 tại commit `58c5d66`, gồm cả kiểm tra sai hash. Các mục dưới đây áp dụng cho gói thực tế bàn giao.

**Bộ cài đã chuẩn bị**

Hai gói cp312 và cp313 dùng chung wheel 0.2.2. Bộ QA chứa cả hai gói, pytest và 228 bài offline. Xem [SHA-256 và phạm vi kiểm tra](PROGRESS.md#windows-kits).

**Các bước tại trạm**

1. Đối chiếu SHA-256 của ZIP QA với nguồn bàn giao tin cậy trước khi giải nén. Chuẩn bị CPython x64 chuẩn và ngắt truy cập kho gói.
2. Làm theo [hướng dẫn tiếng Việt](../deploy/windows/HUONG_DAN.md). Chạy `py -3.12 -I verify.py` và `py -3.13 -I verify.py` trong thư mục QA đã giải nén. Ghi log riêng cho từng phiên bản. Lệnh tự tạo venv tạm, thử sai hash trên bản sao và dọn venv khi kết thúc.
3. Dùng ZIP con phù hợp và [install.py](../deploy/windows/install.py) để cài vào venv mới nếu cần giữ bản cài. Kiểm tra khởi động môi trường cũ trước khi chuyển cấu hình.

**Tiêu chí nghiệm thu**

- [ ] Cả hai môi trường cài thành công không tải gói, `pip check` đạt, import Thin thành công, đúng phiên bản và có `py.typed`. Bộ test offline chạy trên wheel đã cài.
- [ ] Bản sao có wheel bị chỉnh sửa bị từ chối do hash. Môi trường cũ vẫn khởi động được.
- [ ] Ghi riêng kết quả cài đặt Windows, kết nối Oracle thử và chạy tại trạm. Nếu dùng Thick, xác minh phiên bản Oracle Client, kiến trúc x64 và tải DLL ở process riêng. Dry-run trên macOS chưa đủ để đóng TASK-33.

**Biên bản nghiệm thu** · Ghi tên máy, ngày thử, SHA-256 và đường dẫn log cho từng dòng. Không đưa thông tin đăng nhập vào biên bản.

| Windows x64 | Cài và chạy 228 bài | Thử sai hash | Mở lại bản cũ | Oracle thử và MES |
|---|---|---|---|---|
| Python 3.12 | Chưa chạy | Chưa chạy | Chưa chạy | Chưa chạy |
| Python 3.13 | Chưa chạy | Chưa chạy | Chưa chạy | Chưa chạy |

## 3. Bảo toàn dữ liệu khi trạm và API gặp sự cố

### DEV-011

**Trạng thái** · Đề xuất chưa đủ thông tin để triển khai.

**Chống ghi trùng từ lúc tạo lượt test đến lúc trả kết quả** · MES API chủ trì, phối hợp trạm và DBA. Đây là việc ưu tiên cao nhất về toàn vẹn dữ liệu.
**Hiện trạng.** [record_measurement()](../examples/mes.py) ghi `station_events` và `station_log` trong cùng transaction. [Test mẫu](../tests/integration/test_local.py) kiểm tra một lần gửi thành công. Cần bổ sung tình huống gửi đồng thời, mất phản hồi và retest.

**Quy ước định danh đề xuất**

| Trường             | Nơi tạo và lưu                          | Khi gửi lại                  | Khi retest hợp lệ |
| ------------------ | --------------------------------------- | ---------------------------- | ----------------- |
| `sn`               | Trạm quét mã sản phẩm                   | Giữ nguyên                   | Có thể cùng SN    |
| `start_request_id` | Trạm lưu bền vững trước yêu cầu bắt đầu | Dùng lại để lấy đúng lượt cũ | Tạo mới           |

> Bản kế hoạch trong Git bị ngắt giữa bảng định danh của DEV-011. Hai dòng trên là phần đề xuất còn nguyên. DEV-012 đến DEV-018 hiện chỉ có nội dung tóm tắt ở mục 1. Cần đối chiếu bản đầy đủ trước khi chốt các tiêu chí nghiệm thu còn thiếu.
