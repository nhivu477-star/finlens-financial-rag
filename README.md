# FinLens

Ứng dụng Streamlit đọc và hỏi đáp tài liệu tài chính thuần văn bản bằng tiếng Việt, tiếng Anh và tiếng Trung. Giao diện được biên tập theo văn phong báo chí tài chính, nền trắng, đỏ chủ đạo và điểm nhấn vàng. Góc trên hiển thị “Hà Nhi-Nhóm 2”.

## Ngôn ngữ giao diện, tài liệu và câu trả lời

Ba lựa chọn hoạt động độc lập. Giao diện tiếng Việt vẫn tải được tài liệu tiếng Trung hoặc tiếng Anh. Đổi ngôn ngữ giao diện hay ngôn ngữ trả lời không yêu cầu tạo lại chỉ mục.

Thứ tự ưu tiên của ngôn ngữ trả lời trong chế độ AI:

1. Yêu cầu rõ trong câu hỏi, chẳng hạn “Hãy trả lời bằng tiếng Anh”, “Please answer in Chinese”, “请用越南语回答”.
2. Lựa chọn trong ô **Ngôn ngữ trả lời**.
3. Ngôn ngữ giao diện nếu ô trả lời đặt **Theo ngôn ngữ giao diện**.

Nguồn trích dẫn luôn giữ nguyên ngôn ngữ gốc để đối chiếu. Mô hình được yêu cầu viết thành các đoạn phân tích hoàn chỉnh, dẫn nguồn, giữ đúng số liệu, tiền tệ, đơn vị và kỳ báo cáo khi dịch. Việc tuân thủ và độ đúng tài chính vẫn phải được kiểm chứng trên mô hình thực tế.

Ba bản báo cáo An Phú đi kèm có cùng số liệu bằng Việt–Anh–Trung. Chọn **Ngôn ngữ tài liệu minh họa** độc lập với giao diện để thử quy trình xuyên ngôn ngữ. Dữ liệu là giả lập, không phải báo cáo doanh nghiệp thực tế.

## Chạy ứng dụng

Mở PowerShell tại thư mục `financial_rag`:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r requirements.txt
.\.venv\Scripts\python.exe -m streamlit run app.py
```

Sau khi đã cài, có thể chạy `powershell -ExecutionPolicy Bypass -File .\run.ps1`.

Mở http://localhost:8501.

## Sử dụng

1. Chọn **Tra cứu** hoặc **Hỏi đáp cùng với AI và RAG** trong thanh bên.
2. Tải TXT UTF-8/PDF có lớp chữ hoặc bật báo cáo mẫu An Phú (giả lập).
3. Nhấn **Chuẩn bị tài liệu**.
4. Chọn phạm vi tài liệu, nhập câu hỏi hoặc dùng các gợi ý.
5. Mở **Đối chiếu đoạn nguồn**, chọn nguồn [S1], [S2]… và xem tài liệu với minh chứng được tô vàng; tải hội thoại nếu cần.

## Đối chiếu và xem trước nguồn

- TXT: xem toàn văn theo các phần tối đa 6.000 ký tự, tự mở phần chứa đoạn nguồn. Câu minh chứng được tô vàng; con số trong vùng này được in đậm. Nội dung tài liệu được escape trước khi hiển thị, không thực thi HTML từ tệp.
- PDF: xem trang gốc với vùng tô vàng bằng tọa độ văn bản thực trong trình đọc PDF có chức năng phóng to/thu nhỏ. Có thể chuyển trang, chuyển sang bản xem văn bản, mở rộng bản xem trước, tải tài liệu gốc hoặc tải riêng trang đã tô vàng. Nếu trình đọc PDF không hoạt động, ứng dụng dùng bản dựng hình của trang.
- Minh chứng được chọn dựa trên đoạn truy xuất, số liệu trong phản hồi và nội dung câu hỏi. Vùng vàng giúp đối chiếu, không phải cơ chế xác minh tính đúng của mọi kết luận. Nếu không tìm được vị trí chính xác trên PDF, ứng dụng báo rõ và vẫn cho xem bản văn bản.
- Bản gốc không bị thay đổi. Dữ liệu nguồn và bản xem trước chỉ ở trong bộ nhớ phiên. Bản xem PDF chỉ dựng khi mở phần đối chiếu; bộ nhớ đệm riêng mỗi phiên giới hạn sáu bản xem.

## Bố cục và màn hình

FinLens được cố định ở góc trên bên trái, giữ nguyên khi đóng/mở thanh bên. Bộ chọn ngôn ngữ giao diện nằm trên cùng, gần khu vực Deploy. Ngôn ngữ trả lời nằm trong khu vực hỏi đáp. Thanh bên quản lý tài liệu và phương thức xử lý. Nền giấy ấm, khối tiêu đề viền đỏ, điểm nhấn vàng và thẻ nội dung trắng tạo phân cấp; khoảng trống đầu trang được thu gọn. Các nhóm điều khiển tự xuống hàng, bản xem tài liệu co theo màn hình. Có stylesheet riêng khi in để giữ màu, đường viền, logo và bố cục nội dung; ẩn thanh công cụ và thanh bên.

**Tra cứu** dùng BM25, tách ký tự đôi tiếng Trung và đối chiếu thuật ngữ tài chính Việt–Anh–Trung; không cần khóa, không gọi AI và không tự dịch nguồn. **Hỏi đáp cùng với AI và RAG** tạo embedding đa ngôn ngữ, truy xuất bằng cosine và sinh câu trả lời hoặc bản dịch theo ngôn ngữ được yêu cầu. Chế độ này cần API key, mô hình hỗ trợ Chat Completions và quyền gửi văn bản qua API trong phần cấu hình dịch vụ AI. Có thể dùng biến môi trường `OPENAI_API_KEY`. Không ghi khóa vào mã nguồn.

## Tổ chức mã nguồn

```text
financial_rag/
  app.py                  # Điều phối giao diện và trạng thái phiên
  rag.py                  # Đọc tệp, chia đoạn, chỉ mục, truy xuất, gọi AI
  ui.py                   # Thành phần trình bày và nguồn trích dẫn
  i18n.py                 # Nội dung giao diện, lỗi và quy tắc ngôn ngữ Việt–Anh–Trung
  preview.py              # Định vị minh chứng, tô vàng văn bản và trang PDF
  run.ps1                 # Lệnh bật ứng dụng trên Windows
  requirements.txt        # Phiên bản thư viện đã kiểm thử
  .streamlit/config.toml  # Theme trắng, đỏ, vàng và cấu hình cục bộ
  assets/                 # Logo và CSS cho thanh ngôn ngữ, bản xem nguồn
  data/                   # Tài liệu minh họa
  tests/                  # Kiểm thử logic và giao diện
```

## Logic và giới hạn

- Chỉ thay chỉ mục sau khi toàn bộ quá trình chuẩn bị thành công. Thay tài liệu, chế độ hoặc kích thước đoạn sẽ khóa hỏi đáp cho đến khi chuẩn bị lại.
- Đổi mô hình trả lời/top-k/ngưỡng không phải tạo lại embedding. Bộ lọc nguồn áp dụng trước xếp hạng, không chỉ ẩn nguồn sau khi tìm.
- Mỗi câu hỏi độc lập; nêu đầy đủ doanh nghiệp và kỳ báo cáo. Nguồn của từng câu trả lời được lưu cùng hội thoại.
- 10 tệp, 10 MB/tệp, 30 MB tổng; PDF tối đa 200 trang, chỉ mục tối đa 500 đoạn.
- TXT UTF-8; PDF có lớp chữ. Chưa hỗ trợ OCR, ảnh, trích xuất cấu trúc bảng hoặc lưu kho nhiều người dùng.
- Kiểm tra định dạng và số chiều vector; không gọi mô hình nếu không có bằng chứng đạt ngưỡng. Câu trả lời thiếu nhãn nguồn hoặc nhãn ngoài tập truy xuất sẽ bị chặn. Kiểm tra nhãn không thay thế kiểm chứng nội dung số liệu.
- Dữ liệu chỉ lưu trong RAM phiên; tải lại trang có thể tạo phiên mới. **Xóa phiên làm việc** loại bỏ chỉ mục, hội thoại và tệp tải lên khỏi phiên hiện tại.
- Dùng API sẽ gửi tài liệu/câu hỏi đến OpenAI và phát sinh phí. Cần API key để kiểm chứng chất lượng đầu cuối trên mô hình thật.

## Kiểm thử

```powershell
python -m unittest discover -s tests -v
```

Kiểm thử bao phủ chia đoạn, nguồn trang, bộ lọc tài liệu, chỉ mục hết hiệu lực, vector không hợp lệ, nhãn trích dẫn, thao tác hỏi đáp/xóa phiên, ba ngôn ngữ giao diện, đọc/tìm văn bản Trung, thứ tự ưu tiên ngôn ngữ trả lời và phân cấp cỡ chữ H1 ≥ H2. API trong kiểm thử được giả lập; không phát sinh phí và không chứng minh chất lượng dịch hay phân tích của mô hình thật. Cần khóa API để kiểm chứng đầu cuối.

Embedding dùng `text-embedding-3-small`; tham khảo [hướng dẫn embedding đa ngôn ngữ của OpenAI](https://developers.openai.com/api/docs/guides/embeddings).
