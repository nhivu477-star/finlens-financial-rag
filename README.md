# FinLens

Ứng dụng đọc và hỏi đáp tài liệu tài chính bằng tiếng Việt, tiếng Anh và tiếng Trung, xây dựng với Streamlit. Người dùng có thể tra cứu nội dung, đặt câu hỏi và đối chiếu câu trả lời với đoạn văn hoặc trang PDF liên quan.

## Chức năng

- Đọc tệp TXT UTF-8 và PDF có lớp văn bản.
- Tra cứu bằng từ khóa hoặc hỏi đáp bằng RAG.
- Chọn ngôn ngữ giao diện và câu trả lời; không cần khai báo ngôn ngữ đầu vào.
- Tô vàng đoạn đối chiếu trong văn bản và trên trang PDF.
- Lọc tài liệu khi đặt câu hỏi, tải hội thoại và tải trang PDF đã tô vàng.

| Chế độ | Cách hoạt động | API key |
| --- | --- | --- |
| Tra cứu | Tìm đoạn văn bằng BM25, hỗ trợ thuật ngữ tài chính Việt–Anh–Trung | Không cần |
| Hỏi đáp cùng với AI và RAG | Tìm đoạn liên quan bằng embedding, sau đó tạo câu trả lời dựa trên nội dung tìm được | Cần OpenAI API key |

## Cài đặt và chạy

Tải dự án và mở thư mục:

```bash
git clone https://github.com/nhivu477-star/finlens-financial-rag.git
cd finlens-financial-rag
```

### Windows (PowerShell)

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Những lần sau có thể chạy:

```powershell
powershell -ExecutionPolicy Bypass -File .\run.ps1
```

### macOS / Linux

```bash
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py
```

Truy cập [localhost:8501](http://localhost:8501) sau khi ứng dụng khởi động.

## Hướng dẫn sử dụng

1. Kéo thả hoặc tải tài liệu TXT/PDF vào khu vực **Tài liệu đầu vào** ngay trên trang chính. Không cần chọn ngôn ngữ; ứng dụng tự đọc và lập chỉ mục.
2. Nhập câu hỏi sau khi tài liệu được xử lý xong. Chế độ mặc định là **Tra cứu**, không cần API key.
3. Nếu cần tổng hợp hoặc dịch câu trả lời, chọn **Hỏi đáp cùng với AI và RAG** ở thanh bên, điền API key và cho phép xử lý qua API. Tài liệu tự được cập nhật cho chế độ này.
4. Mở **Tùy chọn trả lời** khi cần đổi ngôn ngữ trả lời hoặc giới hạn phạm vi tài liệu.
5. Mở **Đối chiếu đoạn nguồn** và chọn nhãn `[S1]`, `[S2]`… để kiểm tra đoạn liên quan. Có thể tải hội thoại sau khi hỏi đáp.

Báo cáo mẫu An Phú gồm ba bản Việt–Anh–Trung với cùng số liệu giả lập, dùng để thử ứng dụng. Bộ văn bản mở rộng nằm trong thư mục `van_ban_ba_ngon_ngu/`, gồm ba bản PDF cùng nội dung, mỗi bản 4 trang A4, kèm bản TXT để chỉnh sửa và tải vào ứng dụng.

### Ngôn ngữ câu trả lời

Trong chế độ RAG, ứng dụng ưu tiên yêu cầu ngôn ngữ viết trực tiếp trong câu hỏi, tiếp theo là lựa chọn **Ngôn ngữ trả lời**, cuối cùng là ngôn ngữ giao diện nếu chọn **Theo ngôn ngữ giao diện**. Ví dụ: “Hãy trả lời bằng tiếng Anh: doanh thu năm 2025 là bao nhiêu?”.

Đổi ngôn ngữ giao diện hoặc câu trả lời không làm xử lý lại tài liệu. Các đoạn trích giữ nguyên ngôn ngữ của tài liệu. Chế độ Tra cứu trả về đoạn trích và không tự dịch nội dung.

### Xem tài liệu và đối chiếu

Với TXT, ứng dụng mở phần văn bản chứa đoạn liên quan, tô vàng câu đối chiếu và in đậm số liệu trong vùng đó. Với PDF, ứng dụng hiển thị trang gốc, cho phép chuyển trang, phóng to, xem bản văn bản hoặc tải trang đã tô vàng. Nếu không định vị được đoạn trên PDF, người dùng vẫn có thể xem bản văn bản.

Khi thay tài liệu, chế độ xử lý hoặc kích thước đoạn, ứng dụng tự cập nhật chỉ mục. Nếu xử lý lỗi, nhấn **Thử xử lý lại** sau khi khắc phục. Mỗi câu hỏi được xử lý độc lập, nên ghi rõ doanh nghiệp và kỳ báo cáo cần tra cứu.

## Cấu trúc dự án

```text
finlens-financial-rag/
├── app.py                  # Giao diện chính và quản lý phiên
├── rag.py                  # Đọc tài liệu, chia đoạn, truy xuất và tạo câu trả lời
├── ui.py                   # Thành phần giao diện và hiển thị trích dẫn
├── i18n.py                 # Nội dung và xử lý ngôn ngữ Việt–Anh–Trung
├── preview.py              # Định vị và tô vàng đoạn đối chiếu
├── requirements.txt        # Các thư viện cần cài
├── run.ps1                 # Khởi động trên Windows
├── .streamlit/config.toml  # Cấu hình Streamlit
├── assets/                 # Logo và CSS
├── data/                   # Báo cáo mẫu
├── van_ban_ba_ngon_ngu/     # Báo cáo 4 trang bằng Việt, Anh và Trung
└── tests/                  # Kiểm thử
```

Luồng xử lý: tải tài liệu → đọc văn bản → chia đoạn → tạo chỉ mục → truy xuất theo câu hỏi → hiển thị đoạn trích hoặc tạo câu trả lời → đối chiếu với tài liệu.

Chế độ RAG dùng `text-embedding-3-small` để tạo embedding và mặc định dùng `gpt-4o-mini` để trả lời. Mô hình trả lời có thể đổi trong phần cấu hình.

## Giới hạn

- Tối đa 10 tệp, 10 MB mỗi tệp và 30 MB tổng dung lượng; PDF tối đa 200 trang, chỉ mục tối đa 500 đoạn.
- Chưa hỗ trợ PDF scan cần OCR, ảnh hoặc trích xuất cấu trúc bảng.
- Tài liệu và hội thoại được lưu trong bộ nhớ phiên. Tải lại trang có thể tạo phiên mới; **Xóa phiên làm việc** xóa dữ liệu của phiên hiện tại.
- Chế độ RAG gửi nội dung tài liệu và câu hỏi đến OpenAI, có thể phát sinh phí API. Không đưa API key vào tệp mã hoặc commit lên GitHub.
- Câu trả lời và vùng tô vàng hỗ trợ đối chiếu; người dùng cần kiểm tra lại số liệu và kết luận trước khi sử dụng.

## Kiểm thử

Sau khi cài thư viện, chạy trong môi trường ảo:

```bash
python -m unittest discover -s tests -v
```

Bộ kiểm thử kiểm tra xử lý tài liệu, truy xuất, trích dẫn, xem trước, ngôn ngữ và thao tác giao diện. Các lời gọi API được giả lập; chất lượng câu trả lời thực tế cần được kiểm tra riêng bằng API key.
