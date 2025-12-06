from openpyxl import Workbook, load_workbook
from pathlib import Path
# from logging_setup import setup_colored_logging
# import chardet  # For automatic encoding detection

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
    """_summary_
    Check if header row is valid (not all None and no None in middle)
    example:
        [None, None, "A", "B"] -> False
        [None, "A", "B", None] -> False
        ["A", None, "B", None] -> False
        ["A", "B", None, None] -> True
    Args:
        cells_header (list[str]): _description_

    Returns:
        bool: _description_
    """
    def first_non_none_index(cells):
        for idx, cell in enumerate(cells):
            if cell is not None:
                return idx
        return -1
    def last_non_none_index(cells):
        for idx in range(len(cells)-1, -1, -1):
            if cells[idx] is not None:
                return idx
        return -1
    first_index = first_non_none_index(cells_header)
    last_index = last_non_none_index(cells_header)
    if first_index == -1 or last_index == -1:
        return False
    for i in range(first_index, last_index + 1):
        if cells_header[i] is None:
            return False
    return True
    

def is_vaild_row(cells_row: tuple) -> bool:
    count = 0
    for cell in cells_row:
        if cell is None or str(cell).strip() == "":
            count += 1
    return count != len(cells_row)

def fix_encoding_issues(text: str) -> str:
    """
    Fix encoding issues by detecting and re-encoding text
    
    This function attempts to fix text that was incorrectly encoded/decoded
    by trying different encoding combinations.
    """
    if not text:
        return text
    
    result = str(text)
    
    # Method 1: Try to detect and fix mojibake (encoding corruption)
    try:
        # Common issue: text was encoded as UTF-8 but decoded as Latin-1/CP1252
        # Try to reverse the process
        
        # First, encode back to latin-1 to get original bytes
        bytes_data = result.encode('latin-1')
        
        # Then decode with UTF-8
        fixed_text = bytes_data.decode('utf-8')
        
        # Verify the fix made sense (no weird control characters)
        if '\x00' not in fixed_text and '\ufffd' not in fixed_text:
            # logger.info(f"Fixed encoding: '{result[:50]}...' -> '{fixed_text[:50]}...'")
            return fixed_text
    except (UnicodeDecodeError, UnicodeEncodeError):
        # If method 1 fails, try other combinations
        pass
    
    # Method 2: Try UTF-8 -> CP1252 -> UTF-8
    try:
        bytes_data = result.encode('cp1252')
        fixed_text = bytes_data.decode('utf-8')
        if '\x00' not in fixed_text and '\ufffd' not in fixed_text:
            # logger.info(f"Fixed encoding (CP1252): '{result[:50]}...' -> '{fixed_text[:50]}...'")
            return fixed_text
    except (UnicodeDecodeError, UnicodeEncodeError):
        pass
    
    # Method 3: If automatic detection fails, use manual replacements as fallback
    replacements = {
        ' à ': ' -> ',
        '\tà\t': '\t->\t', 
        '\nà\n': '\n->\n',
        'à commad': '-> command',
        'à truy': '-> truy',
        # Common Vietnamese encoding issues
        'Ã ': 'à',  # à incorrectly displayed
        'Ã¡': 'á',
        'Ã¢': 'â',
        'Ã£': 'ã',
        'Ã¨': 'è',
        'Ã©': 'é',
        'Ã¬': 'ì',
        'Ã­': 'í',
        'Ã²': 'ò',
        'Ã³': 'ó',
        'Ã´': 'ô',
        'Ã¹': 'ù',
        'Ãº': 'ú',
        'Ã½': 'ý',
    }
    
    for wrong, correct in replacements.items():
        result = result.replace(wrong, correct)
    
    return result


def answer(row: tuple, header: list[str], col_question: int, col_index_dropped: list[int] = [0]) -> str:
    token_answers = []
    for i in range(len(header)):
        if i != col_question and i not in col_index_dropped:
            if(header[i] is None):
                if(row[i] is not None and str(row[i]).strip() != ""):
                    # Apply encoding fix
                    fixed_text = fix_encoding_issues(str(row[i]))
                    token_answers.append(f"{fixed_text}")
            else:
                # Apply encoding fix
                fixed_header = fix_encoding_issues(str(header[i]))
                fixed_value = fix_encoding_issues(str(row[i]))
                token_answers.append(f"{fixed_header}:\n{fixed_value}")
    
    return "\n\n".join(token_answers)

def convert_sheet_to_sheet_Q_A(wb: Workbook, 
                               sheet_name: str, 
                               col_question: int = 0,
                               col_index_dropped: list[int] = [0]) -> list[Sheet_QA]:
    
    if(col_question in col_index_dropped):
        logger.error(f"col_question {col_question} không được nằm trong col_index_dropped")
        raise ValueError("col_question không được nằm trong col_index_dropped")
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
                # Apply encoding fix to question
                question_text = fix_encoding_issues(str(row[col_question]).strip())
                question = f"{header[col_question]} (sheet: {sheet_name}): {question_text}"
                
                answer_text = answer(row, header, col_question, col_index_dropped)
                sheet_qa = Sheet_QA(question=question, answer=answer_text)
                result.append(sheet_qa)
        if count_row_is_not_valid > 0:
            logger.warning(f"Có {count_row_is_not_valid} dòng không hợp lệ trong sheet {sheet_name}")
    return result

def process_excel_to_qa(file_path: str, 
                        col_index_question: int,
                        col_index_dropped: list[int] = [0]) -> str:
    """
    Process Excel file to extract Q&A pairs and save to new file
    
    Args:
        file_path (str): Path to input Excel file
        col_index_question (int): Index of column containing questions
        
    Returns:
        str: Path to output Excel file containing Q&A pairs
    """
    if col_index_question in col_index_dropped:
        logger.error(f"col_index_question {col_index_question} không được nằm trong col_index_dropped: {col_index_dropped}")
        raise ValueError("col_index_question không được nằm trong col_index_dropped")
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
            res = convert_sheet_to_sheet_Q_A(wb=wb, sheet_name=sheet, 
                                             col_question=col_index_question, 
                                             col_index_dropped=col_index_dropped)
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

def convert_qa_excel_to_markdown(qa_excel_path: str, output_md_path: str = None) -> str:
    """
    Convert Q&A Excel file to Markdown format with proper encoding
    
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
    
    # Load workbook without read_only to ensure proper encoding handling
    wb = load_workbook(filename=qa_excel_path, data_only=True)
    
    # Open file with UTF-8 BOM to ensure proper encoding
    with open(output_md_path, 'w', encoding='utf-8-sig', newline='\n') as md_file:
        for sheet_name in wb.sheetnames:
            sheet = wb[sheet_name]
            rows = list(sheet.rows)
            
            # Skip header row
            for row in rows:
                question_cell = row[0].value
                answer_cell = row[1].value
                
                if question_cell and answer_cell:
                    # Convert to string and apply encoding fix
                    question = fix_encoding_issues(str(question_cell)) if question_cell else ""
                    answer = fix_encoding_issues(str(answer_cell)) if answer_cell else ""
                    
                    # Write to markdown with proper formatting
                    md_file.write(f"# Q: {question}\n")
                    md_file.write(f"**Answer**:\n{answer}\n\n")
    
    wb.close()
    logger.info(f"Converted Q&A to Markdown: {output_md_path}")
    return str(output_md_path)


# Alternative function if the issue persists - uses pandas for better encoding handling
def convert_qa_excel_to_markdown_pandas(qa_excel_path: str, output_md_path: str = None) -> str:
    """
    Convert Q&A Excel file to Markdown format using pandas for better encoding
    
    Requires: pip install pandas openpyxl
    """
    try:
        import pandas as pd
    except ImportError:
        logger.error("Pandas not installed. Use: pip install pandas")
        raise
    
    path = Path(qa_excel_path)
    if not path.exists() or not path.is_file():
        raise FileExistsError("Q&A Excel file not found")
        
    if output_md_path is None:
        output_md_path = path.with_suffix('.md')
    
    # Read all sheets
    excel_file = pd.ExcelFile(qa_excel_path, engine='openpyxl')
    
    with open(output_md_path, 'w', encoding='utf-8-sig', newline='\n') as md_file:
        for sheet_name in excel_file.sheet_names:
            df = pd.read_excel(excel_file, sheet_name=sheet_name)
            
            # Iterate through rows
            for _, row in df.iterrows():
                question = row.iloc[0]
                answer = row.iloc[1]
                
                if pd.notna(question) and pd.notna(answer):
                    # Convert to string
                    question_str = str(question)
                    answer_str = str(answer)
                    
                    md_file.write(f"# Q: {question_str}\n\n")
                    md_file.write(f"** Answer **: \n{answer_str}\n\n")
                    md_file.write("---\n\n")
    
    logger.info(f"Converted Q&A to Markdown using pandas: {output_md_path}")
    return str(output_md_path)


# Example usage in main:
if __name__ == "__main__":
    file_path = "datas/t24.xlsx"
    col_index_question = 1
    
    # Process Excel to Q&A
    qa_excel = process_excel_to_qa(file_path, col_index_question)
    
    # Convert Q&A Excel to Markdown
    # Try the default method first
    try:
        md_file = convert_qa_excel_to_markdown(qa_excel)
        print(f"Markdown file created at: {md_file}")
    except Exception as e:
        logger.error(f"Default method failed: {e}")
        # Try pandas method if available
        try:
            md_file = convert_qa_excel_to_markdown_pandas(qa_excel)
            print(f"Markdown file created with pandas at: {md_file}")
        except Exception as e2:
            logger.error(f"Pandas method also failed: {e2}")
            raise