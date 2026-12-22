# FinLens — Tra cứu tài chính Anh–Việt

Ứng dụng Streamlit tra cứu tài liệu tài chính trên máy, hỗ trợ **Tiếng Việt và English**. Không có chế độ RAG + AI, embedding, API key hoặc kết nối dịch vụ sinh văn bản.

## Chạy local

Dùng Python 3.12 trở lên:

```sh
python3 -m venv .venv
source .venv/bin/activate
python -m pip install -r requirements.txt
python -m streamlit run app.py --server.port 8502
```

## Hai bộ nguồn có sẵn

- `data/bao_cao_minh_hoa.txt`: bản tiếng Việt.
- `data/sample_report_en.txt`: bản tiếng Anh có nội dung và số liệu tương ứng.

Hai tệp đều là văn bản thuần, không có bảng. Nội dung gồm báo cáo An Phú giả định năm 2025, kết quả kinh doanh, tài sản/nợ/vốn, dòng tiền, rủi ro, các tỷ số tài chính, cổ phiếu, trái phiếu và quản trị danh mục. Số liệu tự xây dựng phục vụ học tập, không phải báo cáo thực tế. App mặc định nạp cả hai tệp; có thể tải từng bản trong trang Tài liệu.

“Chuẩn bị bộ dữ liệu” ở đây là đọc, chia đoạn và lập chỉ mục BM25 cục bộ, không phải huấn luyện hay fine-tune mô hình. Khi đổi nội dung hoặc độ dài đoạn, app tự lập lại chỉ mục.

## Ngôn ngữ và dẫn nguồn

Ngôn ngữ trả lời tự động theo câu hỏi, độc lập với giao diện. Ví dụ, câu hỏi “Doanh thu thuần năm 2025 là bao nhiêu?” lấy nguồn Việt; “What was net revenue in 2025?” lấy nguồn Anh. Không có lựa chọn ngôn ngữ trả lời thủ công ghi đè câu hỏi.

Câu trả lời là trích đoạn nguyên văn, không phải câu trả lời được mô hình sinh hoặc dịch. Mỗi trích đoạn có nhãn `[S1]`, tên tệp, trang và số đoạn. Phần đối chiếu cho phép đọc nguồn, tô vàng chứng cứ và tải tệp gốc; TXT là trang/khối văn bản 1. Bản tải hội thoại chứa đầy đủ các đoạn nguồn.

Khi chỉ tải nguồn Anh nhưng hỏi Việt (hoặc ngược lại), app thông báo chưa có bằng chứng cùng ngôn ngữ, không dịch tự động hoặc bịa dữ liệu. Bộ lọc nguồn được tôn trọng; hãy chọn cả hai tài liệu để hỏi bằng cả hai tiếng. Chất lượng truy xuất từ khóa và nhận diện ngôn ngữ có giới hạn với câu quá ngắn, câu trộn ngôn ngữ hoặc yêu cầu tính toán/suy luận; không khẳng định kết quả ngoài nguồn.

## Tài liệu tải lên

Hỗ trợ TXT UTF-8 và PDF có lớp chữ: tối đa 10 tệp, 10 MB/tệp, 30 MB tổng, PDF tối đa 200 trang, chỉ mục tối đa 500 đoạn. Chưa hỗ trợ OCR hay bảng phức tạp. Khi tải tài liệu riêng, mẫu có sẵn được tắt để không trộn nguồn. Tài liệu và hội thoại nằm trong bộ nhớ phiên; tải lại trang có thể tạo phiên mới.

## Kiểm thử

```sh
python -m unittest discover -s tests -v
```


## Giao diện

FinLens sử dụng nền trắng, chữ navy, sidebar xám nhẹ và mục đang chọn màu kem theo phong cách doFiin. Font Geist/Space Grotesk đóng gói local kèm giấy phép trong `assets/fonts/`, không tải font từ dịch vụ ngoài.

Điều hướng sidebar gồm Hỏi đáp, Tài liệu và Hướng dẫn; nút đầu sidebar thu gọn thành icon hoặc mở rộng. Tải tài liệu qua phần Tài liệu đầu vào (mặc định mở trên trang Tài liệu). Các widget tải tệp vẫn được giữ khi chuyển trang để bảo toàn nguồn, bộ lọc và hội thoại trong phiên.

## Kiểm tra tính phù hợp của bằng chứng

Tra cứu kiểm tra chỉ tiêu tài chính cụ thể, kỳ được hỏi và tên doanh nghiệp được nêu rõ trước khi trả trích đoạn. Kỳ và chỉ tiêu phải xuất hiện trong cùng đoạn nguồn; chỉ trùng năm hay một từ thông thường không đủ. Đoạn ngữ cảnh được mở rộng đến ranh giới đoạn văn để giữ định nghĩa và số liệu đi kèm. Khi không đủ bằng chứng, app trả thông báo thiếu nguồn cùng ngôn ngữ.

Các quy tắc này chạy cục bộ, vẫn có giới hạn với câu phức tạp, nhiều doanh nghiệp trong một tài liệu, câu trộn ngôn ngữ hoặc thuật ngữ chưa có trong từ điển. Người dùng cần đối chiếu bằng chứng; đây không phải hệ thống suy luận tổng quát. Vùng tô vàng của câu trả lời trích nguyên văn khớp trực tiếp nội dung được trích, không tô câu khác chỉ vì trùng số.

Bản xuất hội thoại dùng TXT UTF-8 có BOM để giữ dấu tiếng Việt. Có thể xem toàn bộ bản xuất ngay dưới hội thoại. Nếu Chrome hiện “Blocked by your organization”, đó là thông báo chặn từ trình duyệt/môi trường; thay đổi mã xuất file không bảo đảm gỡ được chặn. App không sửa hay vô hiệu hóa chính sách trình duyệt.
