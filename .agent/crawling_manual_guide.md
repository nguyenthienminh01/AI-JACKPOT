# Hướng dẫn chạy Crawling Manual

## File: `run_crawling_manual.sh`

### ⚠️ CẢNH BÁO QUAN TRỌNG

**KHÔNG, chạy file này sẽ chạy ở chế độ CONTINUOUS (liên tục), KHÔNG phải crawl 1 lần rồi dừng!**

---

## Phân tích

### 1. File `run_crawling_manual.sh` làm gì?

```bash
# Dòng 32: Chạy main_crawling.py KHÔNG có tham số --single
python3 vn_crawling/src/main_crawling.py
```

**Kết quả**: Chạy `main_crawling.py` **KHÔNG có flag `--single`**

---

### 2. Hành vi của `main_crawling.py`

File `main_crawling.py` có 2 chế độ:

#### Chế độ 1: Single (crawl 1 lần rồi dừng)
```bash
python3 main_crawling.py --single
```
- Crawl 1 lần
- Lưu dữ liệu
- Thoát chương trình

#### Chế độ 2: Continuous (crawl liên tục)
```bash
python3 main_crawling.py
# HOẶC không có flag --single
```
- Crawl lần đầu
- Đợi theo interval (59 phút theo config)
- Crawl lại
- Lặp lại mãi mãi cho đến khi bạn nhấn Ctrl+C

**Code kiểm tra (dòng 227-270)**:
```python
if args.single:
    # Chạy 1 lần rồi dừng
    print("Running in single cycle mode...")
    ...
else:
    # Chạy liên tục
    await run_continuous_crawling(config_path, enabled_symbols, database_config)
```

---

### 3. Khi bạn chạy `run_crawling_manual.sh`

**Điều sẽ xảy ra:**

1. ✅ Script kích hoạt virtual environment (nếu có)
2. ✅ Chạy `python3 vn_crawling/src/main_crawling.py` (KHÔNG có `--single`)
3. 🔄 **Chương trình chạy ở chế độ CONTINUOUS**:
   - Crawl tất cả symbols enabled (theo config)
   - Đợi 59 phút (theo config: `interval_minutes: 59`)
   - Crawl lại
   - Lặp lại mãi mãi...
4. ⏸️ Chương trình chỉ dừng khi bạn nhấn **Ctrl+C**

---

### 4. Config Interval hiện tại

**File**: `configs/vn_crawling_config.json`

```json
{
  "crawling": {
    "interval_minutes": 59,
    "random_interval": false
  }
}
```

**Nghĩa là**: Sau mỗi lần crawl, đợi **59 phút** rồi crawl lại.

---

## Tóm tắt

| Câu hỏi | Trả lời |
|---------|---------|
| Chạy `run_crawling_manual.sh` có tự động crawl không? | ✅ CÓ |
| Crawl 1 lần rồi dừng? | ❌ KHÔNG - Chạy liên tục |
| Crawl bao lâu 1 lần? | 🔄 Mỗi 59 phút |
| Khi nào dừng? | ⏸️ Khi bạn nhấn Ctrl+C |
| Có sử dụng proxy? | ❌ KHÔNG (như đã phân tích trước) |

---

## Khuyến nghị

### Nếu bạn muốn crawl 1 lần rồi dừng:

**Cách 1**: Sửa file `run_crawling_manual.sh`
```bash
# Dòng 32: Thêm flag --single
python3 vn_crawling/src/main_crawling.py --single
```

**Cách 2**: Chạy trực tiếp với flag
```bash
python3 vn_crawling/src/main_crawling.py --single
```

### Nếu bạn muốn crawl liên tục:

Giữ nguyên như hiện tại, nhưng lưu ý:
- Chương trình sẽ chạy mãi mãi
- Cần nhấn Ctrl+C để dừng
- Mỗi 59 phút crawl 1 lần

---

## Kết luận

**TÊN FILE GÂY HIỂU LẦM!** 

File tên là `run_crawling_manual.sh` (nghe như crawl thủ công 1 lần) nhưng thực tế nó chạy **continuous mode** (tự động crawl liên tục mỗi 59 phút).

**Đề xuất đổi tên**:
- `run_crawling_manual.sh` → `run_crawling_continuous.sh`
- Tạo file mới `run_crawling_once.sh` với flag `--single`
