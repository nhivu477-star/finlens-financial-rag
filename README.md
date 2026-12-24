# FinLens · Tra cứu tài liệu tài chính Anh–Việt

FinLens là ứng dụng Streamlit giúp tìm bằng chứng trong tài liệu tài chính tiếng Việt và tiếng Anh, trả về trích đoạn kèm vị trí nguồn để người đọc đối chiếu. Tài liệu được xử lý cục bộ bằng truy xuất từ khóa BM25; phiên bản hiện tại không sử dụng LLM, embedding hay dịch vụ sinh văn bản, dù tên repo còn giữ hậu tố `financial-rag`.

## Chức năng

- Giao diện **Tiếng Việt / English**; ngôn ngữ câu trả lời theo câu hỏi, độc lập với ngôn ngữ giao diện.
- Đọc TXT UTF-8 và PDF có lớp chữ; tự chia đoạn và lập lại chỉ mục khi dữ liệu thay đổi.
- Hai tài liệu tài chính mẫu Anh–Việt được nạp sẵn, có thể tải về để học tập và thử nghiệm.
- Trích dẫn tên tệp, trang và số đoạn; xem bằng chứng, tô sáng nội dung và tải nguồn gốc.
- Lọc tài liệu được phép truy xuất, điều chỉnh số đoạn tìm kiếm và độ dài đoạn.
- Xuất hội thoại TXT UTF-8 có BOM, kèm các đoạn nguồn; có bản xem trước nội dung xuất.
- Sidebar thu gọn, ba trang Hỏi đáp / Tài liệu / Hướng dẫn và giao diện theo phong cách doFiin.

## Công nghệ

| Thành phần | Công nghệ |
| --- | --- |
| Giao diện | Python, Streamlit 1.64.0 |
| Đọc và xem PDF | PyMuPDF, streamlit-pdf |
| Truy xuất | BM25 triển khai trong `rag.py`, chuẩn hóa từ khóa và quy tắc bằng chứng |
| Ngôn ngữ | Từ điển giao diện và nhận diện câu hỏi Anh–Việt trong `i18n.py` |
| Kiểm thử | unittest, Streamlit AppTest |

Không cần OpenAI API key, Ollama, model local hoặc database. “Cục bộ” ở đây là xử lý văn bản và truy xuất trên máy chạy ứng dụng, không phải chạy mô hình AI sinh câu trả lời.

## Chạy local

Chuẩn bị Python 3.12, `pip` và `venv`. Cần Internet để cài các thư viện; luồng tra cứu không cần dịch vụ mô hình bên ngoài.

```bash
git clone https://github.com/nhivu477-star/finlens-financial-rag.git
cd finlens-financial-rag
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py --server.port 8502
```

Mở [http://127.0.0.1:8502](http://127.0.0.1:8502). Dừng bằng `Ctrl+C`.

Trên Windows PowerShell, dùng `py -3.12 -m venv .venv` và `.venv\Scripts\Activate.ps1` để tạo/kích hoạt môi trường, rồi chạy các lệnh `python -m ...` như trên. Có thể gọi trực tiếp `.venv\Scripts\python.exe` nếu không kích hoạt môi trường.

Repo cũng có [run.ps1](run.ps1), chạy bằng `./run.ps1` trong PowerShell sau khi cài thư viện. Script này dùng cổng **8501**, khác cổng 8502 trong hướng dẫn trên; nếu doFiin đã dùng 8501, hãy dùng lệnh Streamlit với `--server.port 8502`.

## Bắt đầu với dữ liệu mẫu

App mặc định nạp cả hai nguồn:

| Tệp | Ngôn ngữ |
| --- | --- |
| [data/bao_cao_minh_hoa.txt](data/bao_cao_minh_hoa.txt) | Tiếng Việt |
| [data/sample_report_en.txt](data/sample_report_en.txt) | English |

Đây là văn bản thuần về **công ty An Phú giả định**, kỳ 2025 với số đối chiếu 2024, đơn vị tỷ đồng. Nội dung gồm kết quả kinh doanh, tài sản/nợ/vốn, dòng tiền, rủi ro và kiến thức về tỷ số tài chính, cổ phiếu, trái phiếu, quản trị danh mục. Số liệu phục vụ học tập, không phải báo cáo của doanh nghiệp thực tế.

1. Mở trang **Hỏi đáp**; chờ chỉ mục sẵn sàng.
2. Hỏi: **“Doanh thu thuần năm 2025 là bao nhiêu?”** hoặc **“What was net revenue in 2025?”**.
3. Đối chiếu trích đoạn về doanh thu **1.250 tỷ đồng / 1,250 billion VND** và nhãn nguồn `[S1]`.
4. Mở phần bằng chứng để kiểm tra tên tệp, trang/khối văn bản và số đoạn.

Thay đổi ngôn ngữ giao diện không dịch câu trả lời hoặc thay đổi ngôn ngữ nguồn đã dùng. Tệp trong `van_ban_ba_ngon_ngu/` là tài liệu cũ; app hiện tại chỉ tự nạp hai tệp trong bảng trên.

## Các trang và điều khiển

| Trang | Nội dung |
| --- | --- |
| **Hỏi đáp** | Đặt câu hỏi, đọc trích đoạn và nguồn, chọn phạm vi tài liệu, xuất hoặc bắt đầu hội thoại mới |
| **Tài liệu** | Tải nguồn đầu vào, xem thư viện và văn bản đã đọc, tải hai tài liệu mẫu |
| **Hướng dẫn** | Quy trình sử dụng, giải thích phạm vi xử lý và giới hạn |

Nút đầu sidebar thu gọn thành icon hoặc mở rộng. Phần **Tài liệu đầu vào** được mở sẵn trên trang Tài liệu; widget tải tệp vẫn được giữ khi chuyển trang để bảo toàn nguồn trong phiên.

Các tùy chọn truy xuất ở sidebar:

- **Số đoạn tìm kiếm:** từ 1 đến 8, mặc định 4.
- **Độ dài đoạn:** 600, 900, 1.200 hoặc 1.500 ký tự; mặc định 900, phần chồng lấn 120 ký tự.
- **Phạm vi nguồn:** chỉ tìm trong những tệp được chọn. Không chọn nguồn nào sẽ khóa ô hỏi đáp.

Thay đổi nguồn hoặc cấu hình chia đoạn sẽ tạo lại chỉ mục và xóa hội thoại cũ để tránh trích dẫn sai nguồn. Đổi ngôn ngữ giao diện không tự tạo lại chỉ mục.

## Sử dụng tài liệu riêng

Tải tài liệu trong phần **Tài liệu đầu vào**. Khi có tệp tải lên, app tắt nguồn mẫu để không trộn dữ liệu của bạn với dữ liệu minh họa.

| Giới hạn | Giá trị |
| --- | --- |
| Định dạng | `.txt` UTF-8, `.pdf` có lớp chữ |
| Số tệp | Tối đa 10 |
| Dung lượng mỗi tệp | Tối đa 10 MB |
| Tổng dung lượng | Tối đa 30 MB |
| PDF | Tối đa 200 trang/tệp; không hỗ trợ PDF yêu cầu mật khẩu |
| Chỉ mục | Tối đa 500 đoạn |
| Câu hỏi | Tối đa 2.000 ký tự |

Tên tệp không được trùng nhau khi so sánh không phân biệt hoa thường. PDF scan chỉ có ảnh cần OCR trước; app chưa có OCR hoặc bộ phân tích bảng phức tạp. Tài liệu và hội thoại nằm trong bộ nhớ phiên; tải lại trang có thể tạo phiên mới, không có lưu trữ bền vững trong database.

Nếu xử lý nguồn thất bại, app báo lỗi và có nút thử lại; không âm thầm dùng chỉ mục cũ để trả lời tài liệu mới.

## Truy xuất, ngôn ngữ và trích dẫn

```text
TXT / PDF → Trích văn bản → Chuẩn hóa và chia đoạn → Chỉ mục cục bộ
                                                           ↓
Câu hỏi → Nhận diện Anh–Việt → Lọc nguồn, kỳ, doanh nghiệp và chỉ tiêu
                                                           ↓
                       Xếp hạng BM25 → Trích nguyên văn + dẫn nguồn
```

App ưu tiên bằng chứng cùng ngôn ngữ câu hỏi. Khi chỉ có tài liệu Anh mà hỏi Việt, hoặc ngược lại, app thông báo thiếu bằng chứng cùng ngôn ngữ; không tự dịch hoặc tạo số liệu.

Khi câu hỏi nêu kỳ, doanh nghiệp hoặc chỉ tiêu cụ thể, truy xuất kiểm tra các điều kiện tương ứng trước khi chọn trích đoạn. Kỳ và chỉ tiêu phải xuất hiện trong cùng đoạn nguồn; văn cảnh được mở rộng đến ranh giới đoạn văn để tránh tách định nghĩa khỏi số liệu.

Câu trả lời hiển thị trích đoạn `[S1]` từ nguồn phù hợp nhất. Các bằng chứng truy xuất bổ sung có thể được xem trong phần đối chiếu và bản xuất hội thoại, với tên tệp, trang, số đoạn và điểm truy xuất. TXT được xem là một trang/khối văn bản; PDF giữ số trang nguồn.

Phần xem bằng chứng cho phép tô sáng trích đoạn, chuyển trang PDF hoặc phần văn bản dài, tải nguồn gốc và tải bản PDF được đánh dấu khi tùy chọn đó có sẵn. Điểm BM25 là điểm xếp hạng truy xuất, không phải xác suất câu trả lời đúng.

“Chuẩn bị bộ dữ liệu” là đọc, chia đoạn và lập chỉ mục, không phải huấn luyện hay fine-tune mô hình. Mỗi câu hỏi được tra cứu độc lập; hội thoại hiển thị lịch sử nhưng không cung cấp bộ nhớ suy luận nhiều lượt.

## Cấu trúc dự án

```text
app.py                 Điều hướng, tải tài liệu, trạng thái phiên và hội thoại
rag.py                 Đọc nguồn, chia đoạn, BM25, kiểm tra bằng chứng, xuất hội thoại
i18n.py                Nội dung giao diện, nhận diện ngôn ngữ và lỗi Anh–Việt
ui.py                  Thư viện tài liệu, câu trả lời và bảng đối chiếu nguồn
preview.py             Xác định vị trí trích đoạn, tô sáng văn bản/PDF
theme.py               Font và thành phần giao diện
assets/                CSS và font local
data/                  Hai tài liệu tài chính mẫu hiện hành
.streamlit/config.toml Theme, địa chỉ localhost và giới hạn tải lên
tests/                 Test truy xuất, Anh–Việt, dẫn nguồn, preview và điều hướng
run.ps1                Launcher PowerShell, cổng mặc định 8501
```

## Kiểm thử

Sau khi cài dependencies, chạy tại thư mục gốc:

```bash
python -B -m unittest discover -s tests -v
```

Bộ test kiểm tra truy xuất tài chính, từ chối khi thiếu bằng chứng, lọc nguồn, phản hồi Anh–Việt, dẫn nguồn, vị trí tô sáng, xuất UTF-8, xử lý nguồn lỗi và giữ trạng thái khi chuyển trang. Có kiểm tra hỏi đáp không truy cập mạng.

## Giới hạn và xử lý sự cố

| Hiện tượng | Kiểm tra |
| --- | --- |
| Không đủ thông tin | Chọn đúng nguồn, kiểm tra ngôn ngữ, chỉ tiêu, năm và tên doanh nghiệp thực sự có trong tài liệu |
| PDF không đọc được | Dùng PDF có lớp chữ và không yêu cầu mật khẩu; kiểm tra giới hạn trang/dung lượng |
| Nguồn mới chưa sẵn sàng | Đọc lỗi xử lý, chỉnh tài liệu hoặc bấm thử lại; hỏi đáp chỉ bật khi chỉ mục khớp nguồn hiện tại |
| Mất dữ liệu sau tải lại trang | Đây là dữ liệu theo phiên; xuất hội thoại và giữ tệp nguồn trước khi kết thúc phiên |
| Chrome báo “Blocked by your organization” | App có bản xem trước nội dung xuất; cần kiểm tra chính sách trình duyệt/môi trường, app không vô hiệu hóa cơ chế chặn |
| Câu quá ngắn hoặc trộn Anh–Việt | Viết rõ chỉ tiêu và kỳ bằng một ngôn ngữ; nhận diện ngôn ngữ và truy xuất từ khóa có giới hạn |

FinLens không phải hệ thống suy luận tài chính tổng quát: không tự tính chỉ tiêu chưa có trong nguồn, không tự tra giá thị trường và không bảo đảm hiểu các câu hỏi phức tạp hoặc thuật ngữ ngoài từ điển. Hãy đọc bằng chứng gốc trước khi sử dụng kết quả.

Repo hiện có cấu hình chạy localhost, chưa có cấu hình triển khai production được xác nhận. Nếu chạy trên server, tài liệu được xử lý tại server đó; không nên hiểu “local” là tài liệu luôn nằm trên máy của người truy cập từ xa.

## Đóng góp và giấy phép

Bổ sung test khi thay đổi quy tắc truy xuất, ngôn ngữ hoặc dẫn nguồn; dùng tài liệu tổng hợp trong test, không commit báo cáo riêng của người dùng.

Repo chưa có tệp giấy phép chung cho mã nguồn. Giấy phép font đi kèm tại [assets/fonts](assets/fonts); các thư viện có điều khoản sử dụng riêng.
