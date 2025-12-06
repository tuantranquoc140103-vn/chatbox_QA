import logging
import colorlog

# Một biến global để kiểm tra xem handler đã được cấu hình chưa
# Điều này giúp tránh việc cấu hình handler và formatter nhiều lần
_colored_handler = None

def setup_colored_logging(name: str = __name__):
    """
    Cấu hình và trả về một logger có màu sắc cho module hiện tại.
    """
    global _colored_handler

    logger = logging.getLogger(name)
    logger.setLevel(logging.DEBUG) # Đặt cấp độ logging phù hợp cho logger này

    # Chỉ cấu hình handler một lần
    if _colored_handler is None:
        # Tạo một ColoredFormatter
        formatter = colorlog.ColoredFormatter(
            '%(log_color)s%(asctime)s - %(name)s - %(levelname)s - %(message)s',
            log_colors={
                'DEBUG': 'cyan',
                'INFO': 'green',
                'WARNING': 'yellow',
                'ERROR': 'red',
                'CRITICAL': 'bold_red',
            },
            datefmt='%Y-%m-%d %H:%M:%S' # Định dạng ngày giờ
        )

        # Tạo console handler
        _colored_handler = logging.StreamHandler()
        _colored_handler.setLevel(logging.DEBUG) # Đặt cấp độ cho handler
        _colored_handler.setFormatter(formatter)
    
    # Thêm handler vào logger hiện tại nếu nó chưa có
    # Kiểm tra để tránh thêm cùng một handler nhiều lần vào cùng một logger
    if _colored_handler not in logger.handlers:
        logger.addHandler(_colored_handler)

    return logger

# Loại bỏ dòng gọi hàm và gán biến global cũ
# colored_logger = setup_colored_logging() 