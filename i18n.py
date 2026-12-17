"""Complete UI copy and answer-language policy for Vietnamese, English and Chinese."""
import re
import unicodedata

LANGUAGES = {'vi': 'Tiếng Việt', 'en': 'English', 'zh': '中文'}
LANGUAGE_NAMES = {'vi': 'Vietnamese (Tiếng Việt)', 'en': 'English', 'zh': 'Chinese (中文)'}

# Keeping the three versions together makes missing translations easy to audit.
COPY = {
    'answer_options': ('Tùy chọn trả lời', 'Answer options', '回答选项'),
    'retry': ('Thử xử lý lại', 'Retry processing', '重试处理'),
    'upload_first': ('Tải tài liệu để bắt đầu', 'Upload documents to begin', '上传文档即可开始'),
    'upload_auto': ('Tải tài liệu lên là có thể tra cứu. Không cần chọn ngôn ngữ hay chuẩn bị thủ công.', 'Upload documents to start searching. No input language selection or manual preparation.', '上传文档即可检索，无需选择文档语言或手动准备。'),
    'page_title': ('FinLens | Phân tích tài liệu tài chính', 'FinLens | Financial document analysis', 'FinLens | 财务文档分析'),
    'interface_language': ('Ngôn ngữ giao diện', 'Interface language', '界面语言'),
    'answer_language': ('Ngôn ngữ trả lời', 'Answer language', '回答语言'),
    'follow_interface': ('Theo ngôn ngữ giao diện', 'Use the interface language', '与界面语言一致'),
    'language_help': ('Yêu cầu ngôn ngữ trong câu hỏi được ưu tiên hơn lựa chọn này. Ví dụ: “Hãy trả lời bằng tiếng Anh”.', 'A language requested in your question overrides this setting. Example: “Please answer in Chinese.”', '问题中明确指定的语言优先于此设置。例如：“请用越南语回答。”'),
    'workspace': ('Thiết lập phiên làm việc', 'Workspace settings', '工作区设置'),
    'mode': ('Phương thức xử lý', 'Processing method', '处理方式'),
    'local_mode': ('Tra cứu', 'Search', '检索'),
    'rag_mode': ('Hỏi đáp cùng với AI và RAG', 'Questions with AI and RAG', 'AI与RAG问答'),
    'mode_help': ('Tra cứu nguyên văn tìm các đoạn liên quan. Chế độ AI đọc nguồn và tổng hợp câu trả lời theo ngôn ngữ bạn yêu cầu.', 'Source-text retrieval finds relevant passages. AI mode reads the evidence and produces an answer in your requested language.', '原文检索查找相关段落。AI模式依据原文分析，并使用您指定的语言回答。'),
    'ai_settings': ('Cấu hình dịch vụ AI', 'AI service settings', 'AI服务设置'),
    'api_key': ('Khóa API OpenAI', 'OpenAI API key', 'OpenAI API密钥'),
    'model': ('Mô hình trả lời', 'Answer model', '回答模型'),
    'api_notice': ('Chế độ AI gửi văn bản và câu hỏi đến OpenAI; chi phí được tính theo tài khoản API của bạn.', 'AI mode sends document text and questions to OpenAI. Usage is billed to your API account.', 'AI模式会将文档文本及问题发送至OpenAI，费用计入您的API账户。'),
    'consent': ('Cho phép xử lý văn bản qua API', 'Allow text processing through the API', '允许通过API处理文本'),
    'local_notice': ('Xử lý trên máy; không yêu cầu API key.', 'Runs locally; no API key is required.', '本地处理，无需API密钥。'),
    'documents_heading': ('Tài liệu đầu vào', 'Source documents', '来源文档'),
    'upload': ('Chọn tài liệu tài chính', 'Select financial documents', '选择财务文档'),
    'upload_help': ('Văn bản UTF-8 ở bất kỳ ngôn ngữ nào hoặc PDF có lớp chữ; không hỗ trợ ảnh/PDF scan. Tối đa 10 tệp, 10 MB/tệp và 30 MB tổng. Chất lượng tra cứu tùy ngôn ngữ và nội dung.', 'UTF-8 text in any language or text-based PDF; images/scans are not supported. Up to 10 files, 10 MB each and 30 MB total. Retrieval quality varies by language and content.', '支持任意语言的UTF-8文本或含文字层PDF，不支持图片或扫描件。最多10个文件，单个10 MB，总计30 MB。检索质量因语言和内容而异。'),
    'demo': ('Sử dụng báo cáo minh họa An Phú', 'Use the An Phu sample report', '使用安富示例报告'),
    'demo_language': ('Ngôn ngữ tài liệu minh họa', 'Sample document language', '示例文档语言'),
    'demo_badge': ('Dữ liệu giả lập | Năm tài chính 2025', 'Fictional data | Financial year 2025', '虚构数据 | 2025财年'),
    'retrieval_settings': ('Thiết lập truy xuất', 'Retrieval settings', '检索设置'),
    'top_k': ('Số đoạn nguồn cần tìm', 'Number of source passages', '检索段落数量'),
    'threshold': ('Ngưỡng tương đồng ngữ nghĩa', 'Semantic similarity threshold', '语义相似度阈值'),
    'chunk_size': ('Độ dài đoạn văn bản', 'Text chunk length', '文本分块长度'),
    'chunk_help': ('Đơn vị: ký tự. Các đoạn chồng lấn 120 ký tự để hạn chế mất ngữ cảnh. Ngưỡng tương đồng chỉ áp dụng trong chế độ AI.', 'Measured in characters, with a 120-character overlap to preserve context. The similarity threshold applies only to AI mode.', '单位为字符；相邻块重叠120个字符，以保留上下文。相似度阈值仅用于AI模式。'),
    'build': ('Chuẩn bị tài liệu', 'Prepare documents', '准备文档'),
    'reset': ('Xóa phiên làm việc', 'Clear workspace', '清空工作区'),
    'reset_help': ('Xóa chỉ mục, nội dung trao đổi và tệp tải lên của phiên hiện tại.', 'Removes the current session’s index, conversation and uploaded files.', '清除当前会话的索引、对话及上传文件。'),
    'building': ('Đang trích xuất và lập chỉ mục tài liệu…', 'Extracting and indexing the documents…', '正在提取文档并建立索引……'),
    'built': ('Tài liệu đã sẵn sàng để tra cứu.', 'The documents are ready for analysis.', '文档已准备就绪，可以开始检索。'),
    'masthead': ('TÀI CHÍNH VÀ DỮ LIỆU', 'FINANCE AND DATA', '财务与数据'),
    'title': ('Phân tích tài liệu tài chính', 'Financial document analysis', '财务文档分析'),
    'deck': ('Tra cứu số liệu, phân tích kết quả kinh doanh và nhận diện rủi ro dựa trên tài liệu do người dùng cung cấp. Mỗi phản hồi đều có phần nguồn để đối chiếu.', 'Examine financial figures, operating performance and risk disclosures using the documents you provide. Source passages accompany each response for verification.', '基于您提供的文档，查询财务数据、分析经营表现并识别披露的风险。每条回复均附有原文依据，便于核查。'),
    'metric_documents': ('Tài liệu', 'Documents', '文档'),
    'metric_chunks': ('Đoạn văn bản', 'Text passages', '文本段落'),
    'metric_questions': ('Câu hỏi', 'Questions', '问题'),
    'stale': ('Tài liệu đang chờ xử lý. Kiểm tra tệp và cấu hình dịch vụ nếu có lỗi.', 'Documents are awaiting processing. Check files and service settings if an error appears.', '文档等待处理。如有错误，请检查文件及服务设置。'),
    'ready': ('Tài liệu sẵn sàng · {time}.', 'Documents prepared at {time}.', '文档准备时间：{time}。'),
    'start': ('Kéo thả hoặc tải tài liệu ở phía trên, sau đó nhập câu hỏi. Ứng dụng tự đọc và xử lý văn bản.', 'Drop or upload documents above, then enter a question. Text is processed automatically.', '在上方拖放或上传文档，然后输入问题。系统会自动读取并处理文本。'),
    'tab_chat': ('Hỏi đáp', 'Analysis', '问答'),
    'tab_docs': ('Tài liệu', 'Documents', '文档'),
    'tab_guide': ('Hướng dẫn', 'Guide', '指南'),
    'scope': ('Phạm vi tài liệu', 'Document scope', '文档范围'),
    'sources': ('Tài liệu được sử dụng', 'Documents in scope', '使用的文档'),
    'scope_help': ('Câu hỏi tiếp theo chỉ được xử lý dựa trên các tài liệu đã chọn.', 'Only the selected documents will be used to answer your next question.', '下一个问题仅依据已选择的文档进行处理。'),
    'local_caption': ('Chế độ Tra cứu hiển thị nguyên văn nguồn. Chọn “Hỏi đáp cùng với AI và RAG” để tổng hợp, phân tích hoặc dịch theo ngôn ngữ yêu cầu.', 'Search displays source excerpts. Select “Questions with AI and RAG” for analysis, synthesis or translation into your requested language.', '检索模式显示原文摘录。如需分析、综合或按指定语言翻译，请选择“AI与RAG问答”。'),
    'chat_heading': ('Hỏi đáp tài liệu tài chính', 'Discuss the financial evidence', '围绕文档内容提问'),
    'chat_deck': ('Nêu rõ doanh nghiệp, chỉ tiêu và kỳ báo cáo. Bạn có thể yêu cầu ngôn ngữ trả lời ngay trong câu hỏi.', 'Specify the company, financial measure and reporting period. You may request an answer language in the question itself.', '请明确公司、财务指标及报告期间。您也可以在问题中直接指定回答语言。'),
    'empty_title': ('Nội dung phân tích', 'Areas of analysis', '分析内容'),
    'empty_body': ('Các câu hỏi có thể tập trung vào doanh thu, lợi nhuận, cơ cấu nguồn vốn, khả năng thanh toán, lưu chuyển tiền tệ và rủi ro được công bố. Kết luận phải gắn với số liệu, đơn vị và kỳ báo cáo trong tài liệu.', 'Questions may address revenue, profitability, capital structure, liquidity, cash flows and disclosed risks. Conclusions must retain the figures, units and reporting periods stated in the source.', '可围绕营业收入、盈利能力、资本结构、偿债能力、现金流量及已披露风险提问。结论应与原文中的数据、计量单位及报告期间保持一致。'),
    'sample_intro': ('Câu hỏi tham khảo từ báo cáo minh họa:', 'Example questions for the sample report:', '示例报告的参考问题：'),
    'sample_revenue': ('Doanh thu thuần năm 2025 của An Phú đạt bao nhiêu?', 'What was An Phu’s net revenue in 2025?', '安富公司2025年的营业收入是多少？'),
    'sample_liquidity': ('Hệ số thanh toán hiện hành cuối năm 2025 của An Phú là bao nhiêu?', 'What was An Phu’s current ratio at the end of 2025?', '安富公司2025年末的流动比率是多少？'),
    'sample_cashflow': ('Dòng tiền kinh doanh và đầu tư năm 2025 của An Phú có đặc điểm gì?', 'What do An Phu’s operating and investing cash flows show for 2025?', '安富公司2025年的经营活动及投资活动现金流量反映了什么情况？'),
    'sample_risks': ('Báo cáo An Phú công bố những rủi ro tài chính nào?', 'Which financial risks are disclosed in An Phu’s report?', '安富公司的报告披露了哪些财务风险？'),
    'input': ('Nhập câu hỏi hoặc yêu cầu phân tích tài liệu…', 'Enter a question or a document-analysis request…', '请输入问题或文档分析要求……'),
    'no_sources': ('Chọn ít nhất một tài liệu trong “Phạm vi tài liệu” để tiếp tục.', 'Select at least one document in “Document scope” to continue.', '请在“文档范围”中至少选择一个文档。'),
    'need_ai': ('Điền API key, tên mô hình và quyền xử lý văn bản trong phần cấu hình AI để tiếp tục.', 'Complete the API key, model name and text-processing permission in AI settings to continue.', '请在AI设置中填写API密钥、模型名称并允许文本处理，以便继续。'),
    'answering': ('Đang truy xuất bằng chứng và xử lý câu hỏi…', 'Retrieving evidence and processing your question…', '正在检索原文依据并处理问题……'),
    'method_local': ('Trích dẫn nguyên văn', 'Verbatim source excerpts', '原文摘录'),
    'method_rag': ('Phân tích bằng AI', 'AI analysis', 'AI分析'),
    'question_not_saved': ('Câu hỏi chưa được lưu. Bạn có thể gửi lại sau khi khắc phục lỗi.', 'The question was not saved. You can submit it again after resolving the error.', '问题尚未保存。修正错误后可重新提交。'),
    'download_chat': ('Tải nội dung trao đổi và nguồn', 'Download conversation and sources', '下载对话及原文依据'),
    'new_chat': ('Bắt đầu trao đổi mới', 'Start a new discussion', '开始新对话'),
    'question_label': ('Câu hỏi {number:02d}', 'Question {number:02d}', '问题 {number:02d}'),
    'analysis_label': ('Phản hồi dựa trên tài liệu', 'Response based on the documents', '基于文档的回复'),
    'evidence': ('Đối chiếu {count} đoạn nguồn', 'Review {count} source passages', '核查{count}个原文段落'),
    'txt_source': ('Văn bản TXT', 'TXT document', 'TXT文本'),
    'page': ('Trang {number}', 'Page {number}', '第{number}页'),
    'chunk': ('Đoạn {number}', 'Passage {number}', '第{number}段'),
    'score': ('Mức liên quan {score:.3f}', 'Relevance {score:.3f}', '相关性 {score:.3f}'),
    'score_help': ('Mức liên quan phục vụ xếp hạng nguồn, không thể hiện xác suất câu trả lời đúng. Trích đoạn được giữ nguyên ngôn ngữ để kiểm tra.', 'Relevance ranks source passages; it is not the probability that an answer is correct. Excerpts retain their original language for verification.', '相关性分数用于排序，并非回答正确的概率。摘录保留原语言，以便核查。'),
    'docs_heading': ('Danh mục tài liệu trong phiên', 'Documents in this workspace', '当前工作区文档'),
    'library_empty': ('Chưa có tài liệu sẵn sàng. Tải tệp lên để ứng dụng tự xử lý.', 'No documents ready. Upload files for automatic processing.', '尚无可用文档。上传文件后将自动处理。'),
    'library_time': ('Chỉ mục được tạo lúc {time}. Nội dung được lưu trong bộ nhớ của phiên hiện tại.', 'The index was created at {time}. Content is stored in this session’s memory.', '索引创建于{time}。内容保存在当前会话的内存中。'),
    'doc_stats': ('{size:.1f} KB | {pages} trang/khối văn bản | {chunks} đoạn | {characters:,} ký tự', '{size:.1f} KB | {pages} pages/text blocks | {chunks} passages | {characters:,} characters', '{size:.1f} KB | {pages}页/文本块 | {chunks}段 | {characters:,}个字符'),
    'view_text': ('Xem văn bản đã trích xuất', 'View extracted text', '查看提取的文本'),
    'old_library': ('Danh mục bên dưới thuộc chỉ mục trước lần thay đổi gần nhất.', 'The library below belongs to the index created before your most recent changes.', '下方文档库属于最近一次更改之前的索引。'),
    'sample_report': ('Báo cáo minh họa An Phú', 'An Phu sample report', '安富示例报告'),
    'sample_description': ('Dữ liệu giả lập cho năm 2025, so sánh với 2024; đơn vị: tỷ đồng. Ba bản ngôn ngữ có cùng số liệu để kiểm tra hỏi đáp xuyên ngôn ngữ.', 'Fictional 2025 data with 2024 comparisons, measured in billion VND. The three language versions contain the same figures for cross-language testing.', '虚构的2025年数据，与2024年对比；单位为十亿越南盾。三种语言版本的数据一致，可用于跨语言问答测试。'),
    'download_sample': ('Tải tài liệu minh họa', 'Download the sample document', '下载示例文档'),
    'guide_heading': ('Quy trình đọc và phân tích tài liệu', 'Document-analysis workflow', '文档阅读与分析流程'),
    'guide_1_title': ('Tiếp nhận và chuẩn hóa văn bản', 'Read and prepare the text', '读取并整理文本'),
    'guide_1': ('Tải TXT UTF-8 hoặc PDF có lớp chữ lên là có thể bắt đầu. Ứng dụng tự đọc, chia đoạn và lập chỉ mục; không cần khai báo ngôn ngữ đầu vào. Tên tài liệu và số trang được giữ để đối chiếu.', 'Upload UTF-8 TXT or text-based PDFs to begin. The app reads, chunks and indexes text automatically, without an input language setting. Document names and page numbers are retained.', '上传UTF-8 TXT或含文字层PDF即可开始。系统自动读取、分块并建立索引，无需设置输入语言，并保留文档名及页码。'),
    'guide_2_title': ('Truy xuất bằng chứng liên quan', 'Retrieve relevant evidence', '检索相关依据'),
    'guide_2': ('Chế độ AI dùng embedding đa ngôn ngữ và độ tương đồng cosine. Tra cứu cục bộ kết hợp từ khóa với thuật ngữ tài chính Việt–Anh–Trung, nhưng không tự dịch nguồn.', 'AI mode uses multilingual embeddings and cosine similarity. Local retrieval combines keywords with a Vietnamese–English–Chinese financial glossary, without translating the source.', 'AI模式使用多语言嵌入及余弦相似度。本地检索结合关键词与越南语、英语和中文财务术语表，但不翻译原文。'),
    'guide_3_title': ('Tổng hợp câu trả lời và kiểm tra nguồn', 'Answer and verify against sources', '生成回答并核对原文'),
    'guide_3': ('Trong chế độ AI, ngôn ngữ được yêu cầu trong câu hỏi có ưu tiên cao nhất, sau đó đến lựa chọn ngôn ngữ trả lời và cuối cùng là ngôn ngữ giao diện. Nguồn gốc vẫn giữ nguyên văn.', 'In AI mode, a language requested in the question has the highest priority, followed by the answer-language setting and then the interface language. Source excerpts remain unchanged.', 'AI模式优先使用问题中明确要求的语言，其次使用回答语言设置，最后使用界面语言。来源摘录始终保持原文。'),
    'limitations': ('Phạm vi xử lý và giới hạn', 'Scope and limitations', '处理范围与限制'),
    'limitations_body': ('Mỗi câu hỏi được xử lý độc lập. Chưa hỗ trợ OCR, ảnh hoặc phân tích cấu trúc bảng phức tạp. Câu trả lời AI cần được đối chiếu; nguồn trích dẫn hợp lệ không bảo đảm mọi nhận định đều chính xác.', 'Each question is processed independently. OCR, images and complex table structures are not supported. AI responses require verification: a valid citation does not guarantee that every claim is correct.', '每个问题均独立处理。目前不支持OCR、图片及复杂表格结构分析。AI回复需核查；引用标记有效并不保证所有结论正确。'),
    'footer': ('FinLens | Phân tích tài liệu tài chính có dẫn nguồn', 'FinLens | Financial document analysis with source evidence', 'FinLens | 附原文依据的财务文档分析'),
    'no_evidence': ('Không đủ thông tin trong tài liệu để trả lời câu hỏi này.', 'The documents do not contain enough information to answer this question.', '文档中的信息不足以回答此问题。'),
    'no_matches': ('Chưa tìm thấy đoạn văn bản phù hợp. Hãy nêu rõ chỉ tiêu tài chính và kỳ báo cáo.', 'No relevant passage was found. Please specify the financial measure and reporting period.', '未找到相关段落。请明确财务指标及报告期间。'),
    'excerpt_heading': ('Trích đoạn liên quan nhất từ tài liệu:', 'The most relevant excerpt from the document:', '文档中最相关的摘录：'),
    'excerpt_language': ('Nội dung dưới đây được giữ nguyên ngôn ngữ gốc. Chế độ AI hỗ trợ tổng hợp và dịch theo ngôn ngữ yêu cầu.', 'The text below retains its original language. AI mode supports analysis and translation into the requested language.', '下方内容保留原语言。AI模式可按指定语言分析并翻译。'),
    'invalid_citation': ('Phản hồi chưa có trích dẫn hợp lệ. Vui lòng đối chiếu các đoạn nguồn hoặc đặt lại câu hỏi.', 'The response has no valid source citation. Please review the source passages or ask the question again.', '回复未提供有效引用。请核对原文段落或重新提问。'),
    'export_title': ('NỘI DUNG TRAO ĐỔI VỀ TÀI LIỆU TÀI CHÍNH', 'FINANCIAL DOCUMENT DISCUSSION', '财务文档问答记录'),
    'export_user': ('Người dùng', 'User', '用户'),
    'export_assistant': ('Trợ lý', 'Assistant', '助手'),
    'err_file_size': ('Mỗi tài liệu tối đa 10 MB.', 'Each document must be no larger than 10 MB.', '单个文档不得超过10 MB。'),
    'err_password': ('Vui lòng sử dụng PDF không có mật khẩu.', 'Please use a PDF without a password.', '请使用未加密的PDF。'),
    'err_pages': ('Mỗi PDF tối đa 200 trang.', 'Each PDF is limited to 200 pages.', '每个PDF最多200页。'),
    'err_length': ('Tài liệu quá dài. Hãy chia nhỏ trước khi tải lên.', 'The document is too long. Please split it before uploading.', '文档过长，请拆分后上传。'),
    'err_pdf': ('Không đọc được PDF. Hãy kiểm tra tệp hoặc xuất lại thành TXT.', 'The PDF could not be read. Check the file or export it as TXT.', '无法读取PDF，请检查文件或另存为TXT。'),
    'err_encoding': ('Tệp TXT phải sử dụng mã hóa UTF-8.', 'TXT files must use UTF-8 encoding.', 'TXT文件必须使用UTF-8编码。'),
    'err_type': ('Chỉ hỗ trợ TXT UTF-8 và PDF có lớp văn bản.', 'Only UTF-8 TXT and text-based PDF files are supported.', '仅支持UTF-8 TXT及含文字层的PDF。'),
    'err_empty': ('Không tìm thấy văn bản. PDF dạng ảnh cần được OCR trước.', 'No text was found. Image-based PDFs require OCR first.', '未找到文本。扫描版PDF需先进行OCR。'),
    'err_chunk': ('Kích thước đoạn phải từ 50 ký tự; chồng lấn nhỏ hơn nửa đoạn.', 'Chunks must contain at least 50 characters; overlap must be less than half a chunk.', '每块至少50个字符，重叠部分须小于分块长度的一半。'),
    'err_no_files': ('Chọn ít nhất một tài liệu để bắt đầu.', 'Select at least one document to begin.', '请至少选择一个文档。'),
    'err_total_size': ('Giới hạn 10 tài liệu và tổng dung lượng 30 MB.', 'The limit is 10 documents and 30 MB in total.', '最多10个文档，总大小不超过30 MB。'),
    'err_duplicate': ('Có tài liệu trùng tên. Hãy đổi tên để phân biệt nguồn.', 'Some documents have the same name. Rename them to distinguish the sources.', '存在同名文档，请重命名以区分来源。'),
    'err_key': ('Cần API key để sử dụng chế độ hỏi đáp bằng AI.', 'An API key is required for AI questions and analysis.', 'AI问答与分析需要API密钥。'),
    'err_chunks': ('Chỉ mục vượt 500 đoạn. Hãy giảm số tệp hoặc tăng độ dài đoạn.', 'The index exceeds 500 passages. Reduce the documents or increase the chunk length.', '索引超过500段，请减少文档或增加分块长度。'),
    'err_vector': ('Dữ liệu vector không hợp lệ. Hãy chuẩn bị lại tài liệu.', 'The vector data is invalid. Please prepare the documents again.', '向量数据无效，请重新准备文档。'),
    'err_query': ('Câu hỏi phải có nội dung và không vượt quá 2.000 ký tự.', 'Questions must contain text and must not exceed 2,000 characters.', '问题不能为空，且不得超过2,000个字符。'),
    'err_401': ('API key không hợp lệ.', 'The API key is invalid.', 'API密钥无效。'),
    'err_403': ('Tài khoản chưa được cấp quyền sử dụng mô hình.', 'The account does not have access to this model.', '当前账户无权使用此模型。'),
    'err_404': ('Không tìm thấy mô hình. Hãy kiểm tra tên trong cấu hình AI.', 'The model was not found. Check its name in AI settings.', '未找到模型，请检查AI设置中的名称。'),
    'err_429': ('API bị giới hạn hoặc hết hạn mức. Hãy kiểm tra tài khoản và thử lại.', 'The API is rate-limited or has no remaining quota. Check the account and try again.', 'API请求受限或额度不足，请检查账户后重试。'),
    'err_service': ('Dịch vụ AI tạm thời không khả dụng. Vui lòng thử lại sau.', 'The AI service is temporarily unavailable. Please try again later.', 'AI服务暂时不可用，请稍后重试。'),
    'err_network': ('Không kết nối được dịch vụ AI hoặc hết thời gian chờ.', 'The AI service could not be reached or the request timed out.', '无法连接AI服务，或请求已超时。'),
    'err_response': ('Dịch vụ AI chưa trả được dữ liệu hợp lệ. Vui lòng thử lại.', 'The AI service did not return valid data. Please try again.', 'AI服务未返回有效数据，请重试。'),
    'err_consent': ('Cho phép xử lý văn bản qua API trong cấu hình AI để tiếp tục.', 'Allow API text processing in AI settings to continue.', '请在AI设置中允许通过API处理文本。'),
    'err_model': ('Vui lòng nhập tên mô hình trả lời.', 'Please enter the answer-model name.', '请输入回答模型名称。'),
    'err_generic': ('Không thể hoàn tất thao tác. Hãy kiểm tra tài liệu và thử lại.', 'The operation could not be completed. Check the documents and try again.', '无法完成操作，请检查文档后重试。'),
    'preview_source': ('Chọn nguồn đối chiếu', 'Select a source', '选择核查来源'),
    'preview_mode': ('Cách xem tài liệu', 'Document view', '文档视图'),
    'preview_original': ('Trang gốc', 'Original page', '原始页面'),
    'preview_text': ('Văn bản', 'Text', '文本'),
    'preview_page': ('Trang đang xem', 'Page to view', '查看页码'),
    'preview_section': ('Phần văn bản', 'Text section', '文本部分'),
    'preview_legend': ('Vùng vàng thể hiện câu hoặc số liệu trong nguồn có liên quan đến nội dung đối chiếu. Ở chế độ Văn bản, các con số trong vùng này được in đậm.', 'Yellow highlights identify relevant source sentences or figures. In Text view, numbers within these highlights are bold.', '黄色标注表示相关的原文句子或数据。在文本视图中，标注区域的数字以粗体显示。'),
    'preview_image_zoom': ('Có thể mở hình ở chế độ toàn màn hình để xem rõ số liệu.', 'Open the image in fullscreen to examine the figures.', '可全屏打开图像查看数据。'),
    'preview_unmatched': ('Chưa định vị được chính xác vùng minh chứng trên trang gốc. Bạn vẫn có thể đối chiếu ở chế độ Văn bản.', 'The evidence could not be located precisely on the original page. You can still review it in Text view.', '无法在原始页面准确定位依据，仍可通过文本视图核查。'),
    'preview_no_marks': ('Trang này không có đoạn minh chứng đang được chọn.', 'This page does not contain the selected evidence passage.', '此页不包含当前选择的依据段落。'),
    'preview_no_alignment': ('Chưa xác định được câu minh chứng để tô vàng. Đoạn truy xuất nguyên văn vẫn được hiển thị bên dưới.', 'No evidence sentence could be aligned for highlighting. The retrieved passage is still shown below.', '尚无法对齐需要标注的依据句子，下方仍显示检索到的原文段落。'),
    'preview_failed': ('Không dựng được hình trang PDF. Bản xem văn bản được hiển thị thay thế.', 'The PDF page image could not be rendered. A text preview is shown instead.', '无法生成PDF页面图像，改为显示文本预览。'),
    'preview_excerpt': ('Đoạn văn bản được truy xuất', 'Retrieved source passage', '检索到的原文段落'),
    'preview_download': ('Tải tài liệu gốc', 'Download original document', '下载原始文档'),
    'preview_download_marked': ('Tải trang có tô vàng', 'Download highlighted page', '下载标注页面'),
    'preview_zoom': ('Sử dụng thanh công cụ trong khung PDF để phóng to, thu nhỏ và đọc rõ số liệu.', 'Use the PDF toolbar to zoom in or out and examine the figures.', '可使用PDF工具栏放大或缩小，以便查看数据。'),
    'preview_pdf_single': ('Khung dưới hiển thị riêng trang {page} của tài liệu gốc.', 'The viewer below shows page {page} of the original document.', '下方预览仅显示原始文档的第{page}页。'),
    'preview_expand': ('Mở rộng bản xem trước', 'Expand document preview', '展开文档预览'),
    'preview_dialog': ('Đối chiếu tài liệu', 'Review source document', '核查来源文档'),
    'preview_unused': ('Nguồn này được truy xuất để tham khảo nhưng chưa được dẫn trực tiếp trong phản hồi.', 'This passage was retrieved for reference but was not cited directly in the response.', '此段落作为参考被检索到，但未在回复中直接引用。'),
    'source_navigation': ('Tài liệu và thiết lập được quản lý trong thanh bên. Trên màn hình nhỏ, mở thanh bên bằng nút ở góc trên bên trái.', 'Documents and settings are managed in the sidebar. On smaller screens, open it using the button in the upper-left corner.', '文档及设置位于侧栏。小屏幕上可点击左上角按钮打开侧栏。'),
}


def tr(lang, key, **values):
    index = {'vi': 0, 'en': 1, 'zh': 2}.get(lang, 0)
    return COPY[key][index].format(**values)


class UserError(ValueError):
    def __init__(self, code, source=''):
        self.code, self.source = code, source
        super().__init__(tr('vi', code))


class ServiceError(RuntimeError):
    def __init__(self, code):
        self.code = code
        super().__init__(tr('vi', code))


def error_text(exc, lang):
    code = getattr(exc, 'code', 'err_generic')
    text = tr(lang, code if code in COPY else 'err_generic')
    source = getattr(exc, 'source', '')
    return f'{source}: {text}' if source else text


def normalize(text):
    value = unicodedata.normalize('NFKD', text.casefold().replace('đ', 'd'))
    return ''.join(c for c in value if unicodedata.category(c) != 'Mn')


def explicit_answer_language(question):
    """Only explicit instructions override the selector, not incidental mentions."""
    text = normalize(question)
    aliases = {
        'vi': r'(?:tieng\s*viet|vietnamese|越南语|越南語)',
        'en': r'(?:tieng\s*anh|english|英语|英語|英文)',
        'zh': r'(?:tieng\s*(?:trung|hoa)|chinese|mandarin|中文|汉语|漢語|普通话|普通話)',
    }
    candidates = []
    for lang, alias in aliases.items():
        patterns = [
            rf'(?:tra loi|phan hoi|giai thich|trinh bay|viet cau tra loi|dich)\s*(?:(?:cho toi|giup toi|toi|lai)\s*)?(?:bang|sang|ra)?\s*{alias}',
            rf'(?:answer|respond|reply|explain|write|translate)(?:\s+\w+){{0,4}}?\s+(?:in|into|to)\s+{alias}',
            rf'(?:请|請)?(?:用|使用|以){alias}(?:来|來|进行|進行)?(?:回答|回复|回覆|解答|解释|解釋|说明|說明)',
            rf'(?:回答|回复|回覆|翻译|翻譯)(?:请用|請用|成|为|為|使用|用){alias}',
            rf'(?:^|[.!?]\s*)in\s+{alias}(?:,?\s*please)?[.!?\s]*$',
            rf'^in\s+{alias}\s*[,，:]',
        ]
        for pattern in patterns:
            for match in re.finditer(pattern, text):
                # Do not honor an immediately negated request.
                prefix = text[max(0, match.start() - 14):match.start()]
                if re.search(r"(?:khong(?: can)?|not|do not|don't|dont|不要|别)\s*$", prefix):
                    continue
                candidates.append((match.start(), lang))
    return max(candidates)[1] if candidates else None


def resolve_answer_language(question, preferred='auto', interface='vi'):
    return explicit_answer_language(question) or (preferred if preferred in LANGUAGES else interface)
