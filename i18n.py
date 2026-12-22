"""Vietnamese/English interface copy and automatic question-language detection."""
import re
import unicodedata

LANGUAGES = {'vi': 'Tiếng Việt', 'en': 'English'}

COPY = {
    'export_preview': ('Xem nội dung xuất hội thoại', 'Review conversation export'),
    'export_preview_help': ('Bản xem trước đầy đủ gồm câu hỏi, phản hồi và nguồn. Trình duyệt có thể áp dụng chính sách riêng cho thao tác tải file.', 'The full preview includes questions, answers and sources. Browser policies may independently restrict file downloads.'),
    'answer_options': ('Tùy chọn trả lời', 'Answer options'),
    'retry': ('Thử xử lý lại', 'Retry processing'),
    'upload_first': ('Tải tài liệu để bắt đầu', 'Upload documents to begin'),
    'upload_auto': ('Tải tài liệu lên là có thể tra cứu. Không cần chọn ngôn ngữ hay chuẩn bị thủ công.', 'Upload documents to start searching. No input language selection or manual preparation.'),
    'page_title': ('FinLens | Phân tích tài liệu tài chính', 'FinLens | Financial document analysis'),
    'interface_language': ('Ngôn ngữ giao diện', 'Interface language'),
    'workspace': ('Thiết lập phiên làm việc', 'Workspace settings'),
    'local_notice': ('Tra cứu cục bộ Anh–Việt; không cần API key.', 'English–Vietnamese local search; no API key required.'),
    'documents_heading': ('Tài liệu đầu vào', 'Source documents'),
    'upload': ('Chọn tài liệu tài chính', 'Select financial documents'),
    'upload_help': ('Văn bản UTF-8 ở bất kỳ ngôn ngữ nào hoặc PDF có lớp chữ; không hỗ trợ ảnh/PDF scan. Tối đa 10 tệp, 10 MB/tệp và 30 MB tổng. Chất lượng tra cứu tùy ngôn ngữ và nội dung.', 'UTF-8 text in any language or text-based PDF; images/scans are not supported. Up to 10 files, 10 MB each and 30 MB total. Retrieval quality varies by language and content.'),
    'demo': ('Sử dụng bộ dữ liệu tài chính Anh–Việt có sẵn', 'Use the built-in English–Vietnamese finance dataset'),
    'demo_badge': ('Dữ liệu giả lập | Năm tài chính 2025', 'Fictional data | Financial year 2025'),
    'retrieval_settings': ('Thiết lập truy xuất', 'Retrieval settings'),
    'top_k': ('Số đoạn nguồn cần tìm', 'Number of source passages'),
    'chunk_size': ('Độ dài đoạn văn bản', 'Text chunk length'),
    'chunk_help': ('Đơn vị: ký tự. Các đoạn chồng lấn 120 ký tự để giữ ngữ cảnh.', 'Measured in characters; passages overlap by 120 characters to retain context.'),
    'build': ('Chuẩn bị tài liệu', 'Prepare documents'),
    'reset': ('Xóa phiên làm việc', 'Clear workspace'),
    'reset_help': ('Xóa chỉ mục, nội dung trao đổi và tệp tải lên của phiên hiện tại.', 'Removes the current session’s index, conversation and uploaded files.'),
    'building': ('Đang trích xuất và lập chỉ mục tài liệu…', 'Extracting and indexing the documents…'),
    'built': ('Tài liệu đã sẵn sàng để tra cứu.', 'The documents are ready for analysis.'),
    'masthead': ('TÀI CHÍNH VÀ DỮ LIỆU', 'FINANCE AND DATA'),
    'title': ('Phân tích tài liệu tài chính', 'Financial document analysis'),
    'deck': ('Tra cứu số liệu, phân tích kết quả kinh doanh và nhận diện rủi ro dựa trên tài liệu do người dùng cung cấp. Mỗi phản hồi đều có phần nguồn để đối chiếu.', 'Examine financial figures, operating performance and risk disclosures using the documents you provide. Source passages accompany each response for verification.'),
    'metric_documents': ('Tài liệu', 'Documents'),
    'metric_chunks': ('Đoạn văn bản', 'Text passages'),
    'metric_questions': ('Câu hỏi', 'Questions'),
    'stale': ('Tài liệu đang chờ xử lý. Kiểm tra tệp và cấu hình dịch vụ nếu có lỗi.', 'Documents are awaiting processing. Check files and service settings if an error appears.'),
    'ready': ('Tài liệu sẵn sàng · {time}.', 'Documents prepared at {time}.'),
    'start': ('Kéo thả hoặc tải tài liệu ở phía trên, sau đó nhập câu hỏi. Ứng dụng tự đọc và xử lý văn bản.', 'Drop or upload documents above, then enter a question. Text is processed automatically.'),
    'tab_chat': ('Hỏi đáp', 'Analysis'),
    'tab_docs': ('Tài liệu', 'Documents'),
    'tab_guide': ('Hướng dẫn', 'Guide'),
    'scope': ('Phạm vi tài liệu', 'Document scope'),
    'sources': ('Tài liệu được sử dụng', 'Documents in scope'),
    'scope_help': ('Câu hỏi tiếp theo chỉ được xử lý dựa trên các tài liệu đã chọn.', 'Only the selected documents will be used to answer your next question.'),
    'chat_heading': ('Hỏi đáp tài liệu tài chính', 'Discuss the financial evidence'),
    'chat_deck': ('Hỏi tiếng Việt, nhận trích đoạn tiếng Việt; hỏi tiếng Anh, nhận trích đoạn tiếng Anh. Mỗi câu trả lời kèm tên tài liệu và số đoạn để đối chiếu.', 'Ask in English for English excerpts, or in Vietnamese for Vietnamese excerpts. Every answer identifies the source document and passage.'),
    'empty_title': ('Nội dung phân tích', 'Areas of analysis'),
    'empty_body': ('Các câu hỏi có thể tập trung vào doanh thu, lợi nhuận, cơ cấu nguồn vốn, khả năng thanh toán, lưu chuyển tiền tệ và rủi ro được công bố. Kết luận phải gắn với số liệu, đơn vị và kỳ báo cáo trong tài liệu.', 'Questions may address revenue, profitability, capital structure, liquidity, cash flows and disclosed risks. Conclusions must retain the figures, units and reporting periods stated in the source.'),
    'sample_intro': ('Câu hỏi tham khảo từ báo cáo minh họa:', 'Example questions for the sample report:'),
    'sample_revenue': ('Doanh thu thuần năm 2025 của An Phú đạt bao nhiêu?', 'What was An Phu’s net revenue in 2025?'),
    'sample_liquidity': ('Hệ số thanh toán hiện hành cuối năm 2025 của An Phú là bao nhiêu?', 'What was An Phu’s current ratio at the end of 2025?'),
    'sample_cashflow': ('Dòng tiền kinh doanh và đầu tư năm 2025 của An Phú có đặc điểm gì?', 'What do An Phu’s operating and investing cash flows show for 2025?'),
    'sample_risks': ('Báo cáo An Phú công bố những rủi ro tài chính nào?', 'Which financial risks are disclosed in An Phu’s report?'),
    'input': ('Nhập câu hỏi hoặc yêu cầu phân tích tài liệu…', 'Enter a question or a document-analysis request…'),
    'no_sources': ('Chọn ít nhất một tài liệu trong “Phạm vi tài liệu” để tiếp tục.', 'Select at least one document in “Document scope” to continue.'),
    'answering': ('Đang truy xuất bằng chứng và xử lý câu hỏi…', 'Retrieving evidence and processing your question…'),
    'method_local': ('Trích dẫn nguyên văn', 'Verbatim source excerpts'),
    'question_not_saved': ('Câu hỏi chưa được lưu. Bạn có thể gửi lại sau khi khắc phục lỗi.', 'The question was not saved. You can submit it again after resolving the error.'),
    'download_chat': ('Tải nội dung trao đổi và nguồn', 'Download conversation and sources'),
    'new_chat': ('Bắt đầu trao đổi mới', 'Start a new discussion'),
    'question_label': ('Câu hỏi {number:02d}', 'Question {number:02d}'),
    'analysis_label': ('Phản hồi dựa trên tài liệu', 'Response based on the documents'),
    'evidence': ('Đối chiếu {count} đoạn nguồn', 'Review {count} source passages'),
    'txt_source': ('Văn bản TXT', 'TXT document'),
    'page': ('Trang {number}', 'Page {number}'),
    'chunk': ('Đoạn {number}', 'Passage {number}'),
    'score': ('Mức liên quan {score:.3f}', 'Relevance {score:.3f}'),
    'score_help': ('Mức liên quan phục vụ xếp hạng nguồn, không thể hiện xác suất câu trả lời đúng. Trích đoạn được giữ nguyên ngôn ngữ để kiểm tra.', 'Relevance ranks source passages; it is not the probability that an answer is correct. Excerpts retain their original language for verification.'),
    'docs_heading': ('Danh mục tài liệu trong phiên', 'Documents in this workspace'),
    'library_empty': ('Chưa có tài liệu sẵn sàng. Tải tệp lên để ứng dụng tự xử lý.', 'No documents ready. Upload files for automatic processing.'),
    'library_time': ('Chỉ mục được tạo lúc {time}. Nội dung được lưu trong bộ nhớ của phiên hiện tại.', 'The index was created at {time}. Content is stored in this session’s memory.'),
    'doc_stats': ('{size:.1f} KB | {pages} trang/khối văn bản | {chunks} đoạn | {characters:,} ký tự', '{size:.1f} KB | {pages} pages/text blocks | {chunks} passages | {characters:,} characters'),
    'view_text': ('Xem văn bản đã trích xuất', 'View extracted text'),
    'old_library': ('Danh mục bên dưới thuộc chỉ mục trước lần thay đổi gần nhất.', 'The library below belongs to the index created before your most recent changes.'),
    'sample_report': ('Hai tài liệu tài chính mẫu', 'Two sample finance documents'),
    'sample_description': ('Hai tệp TXT Anh–Việt có nội dung tương ứng: báo cáo An Phú giả định và kiến thức tài chính. Văn bản thuần, không có bảng. Số liệu minh họa, không phải báo cáo thực tế.', 'Two matching English–Vietnamese TXT files: a fictional An Phu report and financial knowledge. Plain text without tables. Illustrative figures, not a real financial report.'),
    'download_sample': ('Tải tài liệu minh họa', 'Download the sample document'),
    'guide_heading': ('Quy trình đọc và phân tích tài liệu', 'Document-analysis workflow'),
    'guide_1_title': ('Tiếp nhận và chuẩn hóa văn bản', 'Read and prepare the text'),
    'guide_1': ('Tải TXT UTF-8 hoặc PDF có lớp chữ lên là có thể bắt đầu. Ứng dụng tự đọc, chia đoạn và lập chỉ mục; không cần khai báo ngôn ngữ đầu vào. Tên tài liệu và số trang được giữ để đối chiếu.', 'Upload UTF-8 TXT or text-based PDFs to begin. The app reads, chunks and indexes text automatically, without an input language setting. Document names and page numbers are retained.'),
    'guide_2_title': ('Truy xuất bằng chứng liên quan', 'Retrieve relevant evidence'),
    'guide_2': ('Ứng dụng xếp hạng đoạn văn bằng BM25 và từ điển thuật ngữ tài chính Anh–Việt. Chỉ sử dụng nguồn cùng ngôn ngữ câu hỏi trong phạm vi tài liệu đã chọn.', 'The app ranks passages using BM25 and an English–Vietnamese financial glossary. Only sources matching the question language are used within the selected document scope.'),
    'guide_3_title': ('Tổng hợp câu trả lời và kiểm tra nguồn', 'Answer and verify against sources'),
    'guide_3': ('Ngôn ngữ câu hỏi được nhận diện tự động, độc lập với ngôn ngữ giao diện. Câu trả lời là trích đoạn nguồn cùng ngôn ngữ, có tên tệp, trang và số đoạn. Có thể mở phần đối chiếu để xem nguyên văn và vùng tô vàng.', 'The question language is detected automatically, independently of the interface. Answers quote same-language sources and identify the filename, page and passage. Open evidence review to see the original text and highlights.'),
    'limitations': ('Phạm vi xử lý và giới hạn', 'Scope and limitations'),
    'limitations_body': ('Mỗi câu hỏi được tra cứu độc lập. Không sử dụng mô hình sinh văn bản, không tự dịch hoặc suy diễn ngoài nguồn. Nếu chỉ có tài liệu khác ngôn ngữ, hãy tải thêm bản cùng ngôn ngữ câu hỏi. Chưa hỗ trợ OCR, ảnh hoặc cấu trúc bảng phức tạp.', 'Each question is searched independently. No generative model, automatic translation or claims beyond the sources are used. If only other-language documents are available, upload a version matching the question language. OCR, images and complex tables are not supported.'),
    'footer': ('FinLens | Phân tích tài liệu tài chính có dẫn nguồn', 'FinLens | Financial document analysis with source evidence'),
    'no_evidence': ('Không đủ thông tin trong tài liệu để trả lời câu hỏi này.', 'The documents do not contain enough information to answer this question.'),
    'no_matches': ('Chưa tìm thấy bằng chứng phù hợp bằng tiếng Việt trong tài liệu đã chọn. Hãy kiểm tra chỉ tiêu, kỳ báo cáo hoặc tải thêm nguồn tiếng Việt.', 'No relevant English evidence was found in the selected documents. Check the measure and reporting period, or upload an English source.'),
    'excerpt_heading': ('Trích đoạn liên quan nhất từ tài liệu:', 'The most relevant excerpt from the document:'),
    'excerpt_language': ('Trích đoạn giữ nguyên văn nguồn; ngôn ngữ câu trả lời theo câu hỏi.', 'Excerpts preserve the source wording; the answer language follows the question.'),
    'invalid_citation': ('Phản hồi chưa có trích dẫn hợp lệ. Vui lòng đối chiếu các đoạn nguồn hoặc đặt lại câu hỏi.', 'The response has no valid source citation. Please review the source passages or ask the question again.'),
    'export_title': ('NỘI DUNG TRAO ĐỔI VỀ TÀI LIỆU TÀI CHÍNH', 'FINANCIAL DOCUMENT DISCUSSION'),
    'export_user': ('Người dùng', 'User'),
    'export_assistant': ('Trợ lý', 'Assistant'),
    'err_file_size': ('Mỗi tài liệu tối đa 10 MB.', 'Each document must be no larger than 10 MB.'),
    'err_password': ('Vui lòng sử dụng PDF không có mật khẩu.', 'Please use a PDF without a password.'),
    'err_pages': ('Mỗi PDF tối đa 200 trang.', 'Each PDF is limited to 200 pages.'),
    'err_length': ('Tài liệu quá dài. Hãy chia nhỏ trước khi tải lên.', 'The document is too long. Please split it before uploading.'),
    'err_pdf': ('Không đọc được PDF. Hãy kiểm tra tệp hoặc xuất lại thành TXT.', 'The PDF could not be read. Check the file or export it as TXT.'),
    'err_encoding': ('Tệp TXT phải sử dụng mã hóa UTF-8.', 'TXT files must use UTF-8 encoding.'),
    'err_type': ('Chỉ hỗ trợ TXT UTF-8 và PDF có lớp văn bản.', 'Only UTF-8 TXT and text-based PDF files are supported.'),
    'err_empty': ('Không tìm thấy văn bản. PDF dạng ảnh cần được OCR trước.', 'No text was found. Image-based PDFs require OCR first.'),
    'err_chunk': ('Kích thước đoạn phải từ 50 ký tự; chồng lấn nhỏ hơn nửa đoạn.', 'Chunks must contain at least 50 characters; overlap must be less than half a chunk.'),
    'err_no_files': ('Chọn ít nhất một tài liệu để bắt đầu.', 'Select at least one document to begin.'),
    'err_total_size': ('Giới hạn 10 tài liệu và tổng dung lượng 30 MB.', 'The limit is 10 documents and 30 MB in total.'),
    'err_duplicate': ('Có tài liệu trùng tên. Hãy đổi tên để phân biệt nguồn.', 'Some documents have the same name. Rename them to distinguish the sources.'),
    'err_chunks': ('Chỉ mục vượt 500 đoạn. Hãy giảm số tệp hoặc tăng độ dài đoạn.', 'The index exceeds 500 passages. Reduce the documents or increase the chunk length.'),
    'err_query': ('Câu hỏi phải có nội dung và không vượt quá 2.000 ký tự.', 'Questions must contain text and must not exceed 2,000 characters.'),
    'err_generic': ('Không thể hoàn tất thao tác. Hãy kiểm tra tài liệu và thử lại.', 'The operation could not be completed. Check the documents and try again.'),
    'preview_source': ('Chọn nguồn đối chiếu', 'Select a source'),
    'preview_mode': ('Cách xem tài liệu', 'Document view'),
    'preview_original': ('Trang gốc', 'Original page'),
    'preview_text': ('Văn bản', 'Text'),
    'preview_page': ('Trang đang xem', 'Page to view'),
    'preview_section': ('Phần văn bản', 'Text section'),
    'preview_legend': ('Vùng vàng thể hiện câu hoặc số liệu trong nguồn có liên quan đến nội dung đối chiếu. Ở chế độ Văn bản, các con số trong vùng này được in đậm.', 'Yellow highlights identify relevant source sentences or figures. In Text view, numbers within these highlights are bold.'),
    'preview_image_zoom': ('Có thể mở hình ở chế độ toàn màn hình để xem rõ số liệu.', 'Open the image in fullscreen to examine the figures.'),
    'preview_unmatched': ('Chưa định vị được chính xác vùng minh chứng trên trang gốc. Bạn vẫn có thể đối chiếu ở chế độ Văn bản.', 'The evidence could not be located precisely on the original page. You can still review it in Text view.'),
    'preview_no_marks': ('Trang này không có đoạn minh chứng đang được chọn.', 'This page does not contain the selected evidence passage.'),
    'preview_no_alignment': ('Chưa xác định được câu minh chứng để tô vàng. Đoạn truy xuất nguyên văn vẫn được hiển thị bên dưới.', 'No evidence sentence could be aligned for highlighting. The retrieved passage is still shown below.'),
    'preview_failed': ('Không dựng được hình trang PDF. Bản xem văn bản được hiển thị thay thế.', 'The PDF page image could not be rendered. A text preview is shown instead.'),
    'preview_excerpt': ('Đoạn văn bản được truy xuất', 'Retrieved source passage'),
    'preview_download': ('Tải tài liệu gốc', 'Download original document'),
    'preview_download_marked': ('Tải trang có tô vàng', 'Download highlighted page'),
    'preview_zoom': ('Sử dụng thanh công cụ trong khung PDF để phóng to, thu nhỏ và đọc rõ số liệu.', 'Use the PDF toolbar to zoom in or out and examine the figures.'),
    'preview_pdf_single': ('Khung dưới hiển thị riêng trang {page} của tài liệu gốc.', 'The viewer below shows page {page} of the original document.'),
    'preview_expand': ('Mở rộng bản xem trước', 'Expand document preview'),
    'preview_dialog': ('Đối chiếu tài liệu', 'Review source document'),
    'preview_unused': ('Nguồn này được truy xuất để tham khảo nhưng chưa được dẫn trực tiếp trong phản hồi.', 'This passage was retrieved for reference but was not cited directly in the response.'),
    'source_navigation': ('Tài liệu và thiết lập được quản lý trong thanh bên. Trên màn hình nhỏ, mở thanh bên bằng nút ở góc trên bên trái.', 'Documents and settings are managed in the sidebar. On smaller screens, open it using the button in the upper-left corner.'),
    'sample_loaded': ('Hai tài liệu mẫu được lập chỉ mục trên máy, không phải huấn luyện mô hình.', 'Both sample documents are indexed locally; this does not train a model.'),
}

def tr(lang, key, **values):
    index = {'vi': 0, 'en': 1}.get(lang, 0)
    return COPY[key][index].format(**values)


class UserError(ValueError):
    def __init__(self, code, source=''):
        self.code, self.source = code, source
        super().__init__(tr('vi', code))


def error_text(exc, lang):
    code = getattr(exc, 'code', 'err_generic')
    text = tr(lang, code if code in COPY else 'err_generic')
    source = getattr(exc, 'source', '')
    return f'{source}: {text}' if source else text


def normalize(text):
    value = unicodedata.normalize('NFKD', text.casefold().replace('đ', 'd'))
    return ''.join(c for c in value if unicodedata.category(c) != 'Mn')


def detect_language(text, fallback=None):
    """Small deterministic EN/VI detector; handles common unaccented questions."""
    if re.search(r'[\u3400-\u9fff]', text):
        return None
    vi_chars = re.findall(r'[ăâđêôơưàáảãạằắẳẵặầấẩẫậèéẻẽẹềếểễệìíỉĩịòóỏõọồốổỗộờớởỡợùúủũụừứửữựỳýỷỹỵ]', text.casefold())
    words = set(re.findall(r'[a-z]+', normalize(text)))
    vi = len(words & {'toi','la','gi','cua','va','bao','nhieu','nam','doanh','thu','loi','nhuan','tai','san','von','no','rui','ro','dong','tien','co','phieu','trai','phai','tra','he','so','nhu','nao','tai','sao','khong','trong'})
    en = len(words & {'what','how','why','which','when','where','is','are','was','were','the','in','of','and','for','revenue','profit','assets','liabilities','equity','risk','cash','flow','dividend','bond','stock','inventory','ratio','margin','return','liquidity','receivables','explain','define','summarize','summarise','profitability','drawdown','diversification','compare','calculate','earnings','duration','coupon','bonds','stocks','eps','roe','roa'})
    if vi_chars and (vi or len(vi_chars) > 2):
        return 'vi'
    if vi > en:
        return 'vi'
    if en:
        return 'en'
    # Unaccented English words outside the glossary must not follow the UI.
    if re.search(r'[A-Za-z]{2,}', text) and text.isascii():
        return 'en'
    return fallback


def resolve_answer_language(question, preferred='auto', interface='vi'):
    return detect_language(question, interface if interface in LANGUAGES else 'vi') or 'vi'
