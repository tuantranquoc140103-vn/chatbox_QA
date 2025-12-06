# **Tài Liệu Đặc Tả Kỹ Thuật: Ứng Dụng Chatbox RAG**

## **1. Tổng quan về Ứng dụng**

Đây là một ứng dụng web được xây dựng bằng Streamlit, triển khai một hệ thống Chatbox dựa trên kiến trúc **RAG (Retrieval-Augmented Generation)**. Mục tiêu chính của ứng dụng là cho phép người dùng đặt câu hỏi và nhận câu trả lời từ một mô hình ngôn ngữ lớn (LLM), với các câu trả lời được bổ sung thông tin ngữ cảnh từ một cơ sở dữ liệu vector (Qdrant).

Người dùng có thể tải lên tài liệu (Markdown, Excel), xử lý (chia chunks, chuyển đổi định dạng), và lưu trữ chúng vào Qdrant. Sau đó, họ có thể tương tác với chatbot để hỏi đáp về nội dung của các tài liệu đã tải lên.

## **2. Kiến trúc tổng thể**

Ứng dụng được cấu thành từ các thành phần chính sau:

*   **Giao diện người dùng (UI):** Xây dựng bằng `Streamlit`. `main.py` chịu trách nhiệm chính trong việc render các thành phần UI như sidebar, vùng chat, modal, các nút bấm và input.
*   **Quản lý Trạng thái:** `st.session_state` được sử dụng rộng rãi để lưu trữ trạng thái của ứng dụng giữa các lần tương tác, ví dụ: cấu hình, lịch sử chat, danh sách collection, nội dung file đã xử lý.
*   **Orchestrator (Bộ điều phối):** Lớp `ChatHandler` đóng vai trò trung tâm, điều phối luồng xử lý khi người dùng gửi một câu hỏi.
*   **Các Services (Dịch vụ lõi):**
    *   `SearchService`: Chịu trách nhiệm tìm kiếm và truy xuất thông tin liên quan từ Qdrant.
    *   `ResponseGenerator`: Chịu trách nhiệm sinh câu trả lời từ LLM.
    *   `QdrantService`: Cung cấp một lớp trừu tượng để giao tiếp với CSDL vector Qdrant (tạo collection, thêm embedding, tìm kiếm).
    *   `OpenAIService`: Đóng gói các lệnh gọi đến API của OpenAI để tạo embedding và sinh văn bản.
    *   `File Processing Services`: Các module (`file_markdown.py`, `file_excel.py`) để xử lý và chuẩn bị dữ liệu đầu vào.

## **3. Luồng xử lý chính (RAG - Retrieval-Augmented Generation)**

Khi người dùng nhập một câu hỏi, luồng xử lý sau sẽ diễn ra:

1.  **Nhận Input:** `main.py` nhận `user_input` từ `st.chat_input`.
2.  **Điều phối:** `ChatHandler.handle_user_input` được gọi.
3.  **Truy xuất (Retrieval):**
    a. `ChatHandler` gọi `SearchService` với câu hỏi của người dùng.
    b. `SearchService` sử dụng `OpenAIService` để chuyển câu hỏi thành một vector embedding.
    c. Vector này sau đó được gửi đến `QdrantService` để thực hiện tìm kiếm tương đồng (similarity search) trong collection đã chọn.
    d. `QdrantService` trả về các "chunks" văn bản có liên quan nhất (gọi là `citations` hoặc ngữ cảnh).
4.  **Tăng cường (Augmentation):**
    a. `ChatHandler` tập hợp các chunks văn bản truy xuất được.
    b. Nó xây dựng một "system prompt" mới, bao gồm câu hỏi gốc của người dùng và phần ngữ cảnh vừa tìm được. Ví dụ: *"Dựa vào thông tin sau: [ngữ cảnh từ Qdrant], hãy trả lời câu hỏi: [câu hỏi người dùng]"*.
5.  **Sinh (Generation):**
    a. Prompt đã được tăng cường này được chuyển đến `ResponseGenerator`.
    b. `ResponseGenerator` gọi `OpenAIService` (lần này là mô hình LLM như GPT-4) để sinh ra câu trả lời cuối cùng.
6.  **Hiển thị:** `ChatHandler` nhận câu trả lời, cập nhật lịch sử chat (`st.session_state.conversation_history`), và hiển thị kết quả (câu trả lời và các `citations`) lên giao diện Streamlit.

## **4. Chi tiết các Services và Logic xử lý**

### **4.1. `main.py` - Tầng Giao diện và Điều phối chính**

Đây là file khởi chạy ứng dụng, có vai trò "gắn kết" tất cả các thành phần lại với nhau.

*   **`init_session_state()`**: Khởi tạo tất cả các biến trạng thái cần thiết trong `st.session_state`. Đây là bước quan trọng để đảm bảo ứng dụng hoạt động ổn định, lưu trữ cấu hình OpenAI, Qdrant, lịch sử chat, v.v.
*   **Khởi tạo Services**: Tạo các instance của `SearchService`, `ResponseGenerator`, `ChatHandler` với các cấu hình ban đầu.
*   **Quản lý Collection Qdrant**:
    *   Sử dụng `asyncio.run()` để gọi các hàm bất đồng bộ của `QdrantService` như `list_collections` và `create_collection`.
    *   Logic `_create_and_refresh_collection` đảm bảo sau khi tạo mới một collection, danh sách collection trên UI được cập nhật ngay lập tức và collection mới được chọn làm collection hiện tại.
*   **Render Sidebar (`st.sidebar`)**:
    *   Gọi `render_primary_sidebar` để hiển thị các tùy chọn chính: cấu hình Qdrant, tải file, xử lý file.
    *   **Logic xử lý file (Markdown)**: Khi người dùng nhấn nút "Process", file được đọc, nội dung được lưu vào `session_state`, sau đó hàm `chunk_markdown_file` được gọi để chia nhỏ file. Kết quả (danh sách các chunks) được lưu lại và một modal (`show_chunk_modal`) được bật lên để preview.
    *   **Logic xử lý file (Excel)**: Khi nhấn "Convert to MD", file Excel được lưu tạm vào thư mục `tmp_excel`. Sau đó, `process_excel_to_qa` được gọi để chuẩn hóa file (chọn cột câu hỏi, bỏ các cột không cần thiết), rồi `convert_qa_excel_to_markdown` biến nó thành định dạng Markdown Q&A. Cuối cùng, một nút download cho file Markdown được tạo ra và các file tạm được dọn dẹp.
*   **Modal Preview Chunks**:
    *   Hiển thị các chunks đã được chia nhỏ, cho phép người dùng xem trước (Previous/Next).
    *   **Logic "Save to Qdrant"**: Đây là bước quan trọng. Khi nhấn nút, ứng dụng sẽ:
        1.  Dùng `openai_service.create_embeddings` để tạo embedding cho **toàn bộ** các chunks (theo batch để tối ưu).
        2.  Chuẩn bị metadata cho mỗi chunk (ví dụ: `source`, `chunk_index`).
        3.  Gọi `qdrant_service.add_embeddings` để lưu đồng thời embeddings, nội dung text của chunks, và metadata vào collection đã chọn.
*   **Giao diện Chat (`_render_main_chat_interface`)**:
    *   Hiển thị lịch sử chat từ `st.session_state.conversation_history`. Đặc biệt, nó kiểm tra `message.citations` để hiển thị các nguồn tham khảo trong một `st.expander`.
    *   Khi người dùng gửi tin nhắn, nó cập nhật lại các cấu hình (`rag_config`, `openai_service`) từ `session_state` và gọi `chat_handler.handle_user_input`.

### **4.2. `ChatHandler` (services/chatBox.py)**

Lớp này là "bộ não" của quá trình RAG.

*   **`handle_user_input()`**:
    1.  Thêm tin nhắn của người dùng vào lịch sử chat và hiển thị lên UI.
    2.  Hiển thị một spinner "Thinking...".
    3.  Gọi `self.search_service.search()` để lấy về các `citations`.
    4.  Xây dựng `system_prompt` bằng cách kết hợp prompt mẫu, ngữ cảnh từ `citations`, và câu hỏi người dùng.
    5.  Gọi `self.response_generator.generate_response_stream()` (giả định là streaming để có trải nghiệm tốt hơn) với prompt đã xây dựng.
    6.  Khi nhận được các token từ LLM, nó cập nhật dần câu trả lời trên UI.
    7.  Sau khi hoàn tất, nó cập nhật tin nhắn của bot trong `session_state` với nội dung đầy đủ và các `citations` đã tìm được.

### **4.3. `SearchService` (services/chatBox.py)**

Tập trung vào nhiệm vụ truy xuất thông tin.

*   **`search()`** (hoặc một phương thức tương tự):
    1.  Nhận `user_query` (string).
    2.  Gọi `self.openai_service.create_embeddings([user_query])` để lấy vector cho câu hỏi.
    3.  Gọi `self.qdrant_service.search_points()` với các tham số: `collection_name`, `query_vector`, `top_k`, `score_threshold`.
    4.  Xử lý kết quả trả về từ Qdrant (thường là danh sách các `ScoredPoint`) và định dạng lại thành một cấu trúc dữ liệu sạch hơn (ví dụ: danh sách các đối tượng `Citation`) trước khi trả về cho `ChatHandler`.

### **4.4. `ResponseGenerator` (services/chatBox.py)**

Chịu trách nhiệm tương tác với mô hình sinh ngôn ngữ.

*   **`generate_response()`** (hoặc `generate_response_stream`):
    1.  Nhận `system_prompt` và `history`.
    2.  Định dạng đầu vào theo yêu cầu của API OpenAI (ví dụ: `messages = [{"role": "system", "content": ...}, {"role": "user", ...}]`).
    3.  Gọi API Chat Completions của `openai_service`.
    4.  Xử lý và trả về kết quả. Nếu là streaming, nó sẽ `yield` từng phần của nội dung trả về.

### **4.5. `QdrantService` (services/qdrant_service.py)**

Lớp trừu tượng hóa việc giao tiếp với Qdrant.

*   **`create_collection(collection_name, vector_size)`**: Gửi yêu cầu đến Qdrant để tạo một collection mới với kích thước vector được chỉ định.
*   **`list_collections()`**: Lấy danh sách tất cả các collection hiện có.
*   **`add_embeddings(collection_name, embeddings, texts, metadata_list)`**: Đây là một hàm quan trọng, thực hiện việc "upsert" (update hoặc insert) các điểm dữ liệu vào Qdrant. Nó nhận một danh sách các embeddings, nội dung text gốc, và metadata tương ứng để tạo các `PointStruct` và gửi lên Qdrant.
*   **`search_points(collection_name, query_vector, top_k, score_threshold)`**: Gửi yêu cầu tìm kiếm đến Qdrant.

### **4.6. `OpenAIService` (services/openai_service.py)**

Wrapper cho các API của OpenAI.

*   **`create_embeddings(texts: List[str], batch_size: int)`**: Nhận một danh sách các đoạn văn bản. Nó sẽ chia danh sách này thành các batch nhỏ hơn (`batch_size`) và gửi yêu cầu tạo embedding cho từng batch để tránh lỗi giới hạn kích thước request của API.
*   **`generate_completion(...)`**: Gọi API Chat Completions của OpenAI với các tham số như `model`, `temperature`, `max_tokens`, `messages`.

### **4.7. `file_markdown.py` và `file_excel.py`**

Đây là các tiện ích tiền xử lý dữ liệu.

*   **`chunk_markdown_file()`**: Sử dụng các kỹ thuật chia văn bản (ví dụ: `RecursiveCharacterTextSplitter` từ LangChain hoặc một logic tương tự) để chia một văn bản lớn thành các chunks nhỏ hơn, có thể có sự chồng lấn (`overlap`) để đảm bảo ngữ cảnh không bị mất ở các điểm nối.
*   **`process_excel_to_qa()` & `convert_qa_excel_to_markdown()`**: Đây là một pipeline 2 bước để chuẩn hóa dữ liệu từ Excel. Bước đầu tiên đọc file Excel, giữ lại các cột cần thiết và có thể ghép chúng lại thành một định dạng Q&A trung gian. Bước thứ hai chuyển định dạng trung gian đó thành một file Markdown duy nhất, nơi mỗi cặp Q&A được định dạng theo một mẫu chuẩn (ví dụ: `# Q: [câu hỏi]
# A: [câu trả lời]`), sẵn sàng cho việc chia chunk.
