from openpyxl import Workbook, load_workbook
from pathlib import Path
# from logging_setup import setup_colored_logging
import logging

logging.basicConfig(
    level=logging.INFO,
    format='%(asctime)s - %(name)s - %(levelname)s - %(message)s'
)
logger = logging.getLogger(__name__)

class Sheet_QA:
    def __init__(self, question: str, answer: str):
        self.question = question
        self.answer = answer

def is_valid_header(cells_header: list[str]) -> bool:
    tmp = cells_header[0]
    count = 0
    for cell in cells_header:
        if cell is None:
            count += 1
        else:
            if tmp is None:
                return False
        tmp = cell
    return count != len(cells_header)

def is_vaild_row(cells_row: tuple) -> bool:
    count = 0
    for cell in cells_row:
        if cell is None or str(cell).strip() == "":
            count += 1
    return count != len(cells_row)

def answer(row: tuple, header: list[str], col_question: int) -> str:
    token_answers = []
    for i in range(len(header)):
        if i != col_question:
            if(header[i] is None):
                if(row[i] is not None and str(row[i]).strip() != ""):
                    token_answers.append(f"{row[i]}")
            else:
                token_answers.append(f"{header[i]}: {row[i]}")
    
    return "\n\n".join(token_answers)

def convert_sheet_to_sheet_Q_A(wb: Workbook, sheet_name: str, col_question: int = 0) -> list[Sheet_QA]:
    sheet = wb[sheet_name]
    
    rows = list(sheet.iter_rows(min_row=1, max_row=1, values_only=True))
    if(not rows):
        logger.error(f"Sheet {sheet_name} không có dữ liệu")
        return []
    header = list(sheet.iter_rows(min_row=1, max_row=1, values_only=True))[0]

    if(col_question < 0 or col_question >= len(header)):
        logger.error(f"col_question {col_question} không hợp lệ trong sheet {sheet_name}")
        return []
    result = []
    count_row_is_not_valid = 0

    if not is_valid_header(header):
        logger.error(f"Sheet {sheet_name} không có header hợp lệ")
        return []
    else:
        logger.info(f"Sheet {sheet_name} có header hợp lệ")
        print(f"Header: {header}") 
        for row in sheet.iter_rows(min_row=2, values_only=True, max_col=len(header)):
            if not is_vaild_row(row):
                count_row_is_not_valid += 1
                continue
            else:
                question = f"Q: {header[col_question]} (sheet: {sheet_name}): {str(row[col_question]).strip()}"
                answer_text = answer(row, header, col_question)
                sheet_qa = Sheet_QA(question=question, answer=answer_text)
                result.append(sheet_qa)
        if count_row_is_not_valid > 0:
            logger.warning(f"Có {count_row_is_not_valid} dòng không hợp lệ trong sheet {sheet_name}")
    return result

def process_excel_to_qa(file_path: str, col_index_question: int) -> str:
    """
    Process Excel file to extract Q&A pairs and save to new file
    
    Args:
        file_path (str): Path to input Excel file
        col_index_question (int): Index of column containing questions
        
    Returns:
        str: Path to output Excel file containing Q&A pairs
    """
    path = Path(file_path)
    
    if not path.exists() or not path.is_file():
        raise FileExistsError("File not found")
        
    wb = load_workbook(filename=file_path, data_only=True, read_only=True)
    
    try: # Thêm khối try ở đây
        list_sheets = wb.sheetnames
        
        wb_save = Workbook()
        wb_save.remove(wb_save.active)
        
        total_qa = 0
        for sheet in list_sheets:
            logger.info(f"Processing: {sheet}")
            res = convert_sheet_to_sheet_Q_A(wb=wb, sheet_name=sheet, col_question=col_index_question)
            logger.info(f"Total Q&A in sheet {sheet}: {len(res)}")
            
            if len(res) == 0:
                continue
                
            total_qa += len(res)
            ws = wb_save.create_sheet(title=sheet)
            logger.info(f"Create sheet {sheet} in workbook to save")
            # ws.append(["Question", "Answer"])
            
            for qa in res:
                ws.append([qa.question, qa.answer])
        
        output_filename = f"QA_{path.stem}.xlsx"
        output_path = path.parent / output_filename # Kết hợp thư mục gốc với tên file mới
        wb_save.save(output_path)
        logger.info(f"Total Q&A in all sheets: {total_qa}")
        return str(output_path) # Đảm bảo trả về chuỗi
    finally: # Thêm khối finally ở đây để đóng workbook
        wb.close()


# ...existing code...

def convert_qa_excel_to_markdown(qa_excel_path: str, output_md_path: str = None) -> str:
    """
    Convert Q&A Excel file to Markdown format
    
    Args:
        qa_excel_path (str): Path to Q&A Excel file
        output_md_path (str, optional): Path for output markdown file. 
                                      If None, will use same name as excel file
    
    Returns:
        str: Path to output markdown file
    """
    path = Path(qa_excel_path)
    if not path.exists() or not path.is_file():
        raise FileExistsError("Q&A Excel file not found")
        
    if output_md_path is None:
        output_md_path = path.with_suffix('.md')
    
    wb = load_workbook(filename=qa_excel_path, data_only=True, read_only=True)
    
    try:
        with open(output_md_path, 'w', encoding='utf-8') as md_file:
            for sheet_name in wb.sheetnames:
                sheet = wb[sheet_name]
                rows = list(sheet.rows)
                
                # Skip header row
                for row in rows:
                    question = row[0].value
                    answer = row[1].value
                    
                    if question and answer:
                        md_file.write(f"# {question}\n")
                        md_file.write(f"Answer:\n{answer}\n\n")
                separator = "-"*50
                md_file.write(separator)  # Separator between Q&As
                md_file.write("\n\n")
    finally:
        # Ensure the workbook is closed to release the file handle
        wb.close()
    logger.info(f"Converted Q&A to Markdown: {output_md_path}")
    return str(output_md_path)

# Example usage in main:
if __name__ == "__main__":
    file_path = "datas/t24.xlsx"
    col_index_question = 1
    
    # Process Excel to Q&A
    # qa_excel = process_excel_to_qa(file_path, col_index_question)
    qa_excel = "QA_t24.xlsx"  # Assuming the file is already created for demonstration
    # Convert Q&A Excel to Markdown
    md_file = convert_qa_excel_to_markdown(qa_excel)
    print(f"Markdown file created at: {md_file}")

# # Example usage in main:
# if __name__ == "__main__":
#     file_path = "datas/t24.xlsx"
#     col_index_question = 1
    
#     # Process Excel to Q&A
#     qa_excel = process_excel_to_qa(file_path, col_index_question)
    
#     # Convert Q&A Excel to Markdown
#     md_file = convert_qa_excel_to_markdown(qa_excel)
#     print(f"Markdown file created at: {md_file}")

# # Example usage:
# if __name__ == "__main__":
#     file_path = "datas/t24.xlsx"
#     col_index_question = 1
#     output_file = process_excel_to_qa(file_path, col_index_question)
#     print(f"Output saved to: {output_file}")