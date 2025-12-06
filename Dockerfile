# Sử dụng ảnh cơ sở Python 3.11.9 slim để có kích thước ảnh nhỏ hơn
FROM python:3.11.14-slim

# Thiết lập thư mục làm việc trong container
WORKDIR /app

# Sao chép tệp requirements.txt và cài đặt các phụ thuộc
# Sử dụng COPY riêng cho requirements.txt để tận dụng Docker cache
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt

# Sao chép toàn bộ mã nguồn ứng dụng vào thư mục làm việc
COPY . .

# Mở cổng mà Streamlit sẽ chạy
EXPOSE 8501

# Lệnh để chạy ứng dụng Streamlit
# --server.port 8501: Đảm bảo Streamlit chạy trên cổng 8501
# --server.enableCORS false --server.enableXsrfProtection false: Thường cần thiết khi chạy Streamlit trong Docker để tránh các vấn đề về CORS/XSRF
CMD ["streamlit", "run", "main.py", "--server.port", "8501", "--server.enableCORS", "false", "--server.enableXsrfProtection", "false"]