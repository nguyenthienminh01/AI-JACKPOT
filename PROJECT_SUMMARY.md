# AI-Jackpot: Vietlott Power 6/55 Prediction System

## 1. Mục Tiêu (Goal)
Xây dựng hệ thống AI mô phỏng và dự đoán kết quả xổ số Vietlott Power 6/55 dựa trên:
-   **Dữ liệu lịch sử**: Crawl từ website `ketquadientoan.com`.
-   **Kiến thức xác suất**: Sử dụng kỹ thuật RAG (Retrieval-Augmented Generation) để AI "đọc" và áp dụng các thuật toán/lý thuyết từ sách xác suất (PDF, DOCX, TXT) do người dùng cung cấp.

## 2. Kiến Trúc Hệ Thống (Architecture)

### A. Thu Thập Dữ Liệu (Data Collection)
-   **Nguồn**: `https://www.ketquadientoan.com/tat-ca-ky-xo-so-power-655.html`
-   **Công cụ**: `crawler.py` (Refactored: OOP, Logging, Error Handling).
-   **Cấu hình**: `config.yaml` cho phép chọn khoảng thời gian (start_date, end_date).
-   **Đầu ra**: File `data/power655_results.csv`.
-   **Kiểm thử**: `test_crawler.py` để kiểm tra dữ liệu đầu ra.

### B. Bộ Não Kiến Thức (Knowledge Brain - RAG)
-   **Đầu vào**: Thư mục `knowledge/` chứa các file sách/tài liệu (.pdf, .txt, .docx).
-   **Xử lý**: `rag_ingest.py` (Refactored: OOP, Logging, Deduplication) đọc file, chia nhỏ văn bản (chunking) và tạo vector embedding.
-   **Lưu trữ**: Vector Database cục bộ (`brain/` folder) sử dụng `ChromaDB`.

### C. Dự Đoán (Prediction Engine)
-   **Script**: `rag_predict.py` (Implemented: OOP, Simulation Mode).
-   **Luồng xử lý**:
    1.  Load dữ liệu lịch sử gần nhất từ CSV.
    2.  Truy vấn Vector DB (`brain`) để tìm kiến thức.
    3.  Tổng hợp Context (Lịch sử + Kiến thức sách).
    4.  Gửi Prompt đến LLM (Simulation: Random numbers + Reasoning).

### D. Đa Chiến Thuật (Multi-Strategy AI)
-   **Cấu trúc mới**:
    -   **Agent**: Định nghĩa bởi LLM Model (ví dụ: Llama-3 qua Groq, Gemini Flash qua Google).
    -   **Chiến thuật**: Mỗi Agent sẽ chạy lần lượt các chiến thuật:
        1.  **MonteCarlo**: Giả lập ngẫu nhiên.
        2.  **Frequency**: Phân tích tần suất.
        3.  **RAG**: Sử dụng kiến thức sách.
    -   **Kết quả**: Lưu riêng từng Agent vào `results/agents/`.
    -   **Ensemble**: Tổng hợp số chung nhất từ tất cả chiến thuật.

## 3. Tiến Độ Hiện Tại (Current Status)
-   [x] **Dọn dẹp dự án**: Đã xóa bỏ toàn bộ code liên quan đến chứng khoán (stock trader) cũ.
-   [x] **Crawler**:
    -   Hoàn thiện `crawler.py` (OOP, Logging, Error Handling).
    -   Đã có `test_crawler.py` kiểm thử dữ liệu.
    -   Config ngày tháng hoạt động tốt.
-   [x] **RAG Setup**:
    -   Hoàn thiện `rag_ingest.py` (OOP, Logging, Deduplication).
    -   Hỗ trợ đọc file PDF, TXT, DOCX.
    -   Đã có `run_ingest.bat`.
-   [x] **Prediction Engine**:
    -   Hoàn thiện `rag_predict.py` (OOP, Simulation Mode).
    -   Chế độ Simulation hoạt động tốt (tạo số ngẫu nhiên + lý luận giả lập).
    -   Chế độ RAG đã code xong (đang chờ cài đủ thư viện `langchain`, `chromadb`...).

## 4. Hướng Dẫn Sử Dụng (How to Run)

### Bước 1: Thu thập dữ liệu
Chạy file `run_crawl.bat` (hoặc `python main.py crawl`).
-> Kết quả lưu tại `data/power655_results.csv`.
-> Kiểm tra nhanh: `python test_crawler.py`.

### Bước 2: Nạp kiến thức (Train Brain)
1.  Bỏ file sách (PDF, DOCX, TXT) vào thư mục `knowledge/`.
2.  Chạy file `run_ingest.bat`.
-> Dữ liệu sẽ được vector hóa và lưu vào thư mục `brain/`.

### Bước 3: Dự đoán (Predict)
Chạy lệnh:
```bash
python rag_predict.py
```
-> Nếu có đủ thư viện: Hệ thống tìm kiến thức trong `brain` và đưa ra dự đoán.
-> Nếu thiếu thư viện/API: Hệ thống chạy chế độ Simulation (mô phỏng).

## 5. Kế Hoạch Tiếp Theo (Next Steps)
-   Tích hợp API Key thật (OpenAI/Gemini) vào `rag_predict.py` để AI thực sự "suy luận" thay vì simulation.
-   Tối ưu hóa câu query RAG để tìm kiếm chính xác hơn các công thức toán học.
-   Xây dựng giao diện (UI) đơn giản nếu cần.
