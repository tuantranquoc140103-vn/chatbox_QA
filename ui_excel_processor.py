import streamlit as st
import os
from pathlib import Path
from datetime import datetime
import logging
from services.file_excel import process_excel_to_qa, convert_qa_excel_to_markdown

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger(__name__)

def main():
    st.set_page_config(
        page_title="Excel to QA Converter",
        page_icon="📊",
        layout="centered"
    )

    st.title("📊 Excel to QA Converter")
    st.markdown("Upload an Excel file to convert it into a QA Markdown format.")

    # File Uploader
    uploaded_file = st.file_uploader("Choose an Excel file", type=['xlsx'])

    if uploaded_file:
        st.subheader("⚙️ Configuration")
        col1, col2 = st.columns(2)
        
        with col1:
            col_index_question = st.number_input(
                "Question Column Index (1-based)", 
                min_value=1, 
                value=1,
                help="The column number containing the questions."
            )
        
        with col2:
            col_index_dropped_str = st.text_input(
                "Dropped Column Indices (comma-separated)", 
                value="",
                help="e.g., 1, 3, 5. Leave empty if none."
            )

        # Parse dropped columns
        if col_index_dropped_str.strip() == "":
            col_index_dropped = []
        else:
            try:
                col_index_dropped = [int(idx.strip()) for idx in col_index_dropped_str.split(",") if idx.strip().isdigit()]
            except ValueError:
                st.error("Invalid format for dropped columns. Please use comma-separated numbers.")
                col_index_dropped = []

        if st.button("🚀 Process File", type="primary"):
            try:
                with st.spinner("Processing file..."):
                    # Create tmp_excel directory if it doesn't exist
                    tmp_dir = Path("tmp_excel")
                    tmp_dir.mkdir(exist_ok=True)
                    
                    # Create a timestamped filename to avoid conflicts
                    timestamp = datetime.now().strftime("%Y%m%d_%H%M%S")
                    tmp_excel_path = tmp_dir / f"tmp_{timestamp}_{uploaded_file.name}"
                    
                    # Save uploaded file to tmp_excel directory
                    with open(tmp_excel_path, 'wb') as f:
                        f.write(uploaded_file.getvalue())
                    
                    # Process Excel to QA format using the temp file
                    qa_excel_path = process_excel_to_qa(
                        str(tmp_excel_path), 
                        col_index_question,
                        col_index_dropped=col_index_dropped
                    )
                    
                    # Convert QA Excel to Markdown
                    md_path = convert_qa_excel_to_markdown(qa_excel_path)
                    
                    st.success("✅ Processing complete!")
                    
                    # Create download button for markdown file
                    with open(md_path, 'rb') as f:
                        md_content = f.read()
                        st.download_button(
                            label="📥 Download Markdown",
                            data=md_content,
                            file_name=f"QA_{uploaded_file.name.rsplit('.', 1)[0]}.md",
                            mime="text/markdown"
                        )
                    
                    # Cleanup logic
                    # We clean up immediately after offering the download, 
                    # but since Streamlit reruns on interaction, we need to be careful.
                    # Actually, for a simple tool, we can leave the files for a bit or clean up on next run.
                    # But the user requested "download --> delete temp file".
                    # A common pattern is to clean up previous runs or use a finally block if we were just processing.
                    # Since we need the file to be there for the download button callback (if it were a callback),
                    # but here the download button is rendered with data in memory (`md_content`), 
                    # so we CAN delete the files immediately after reading them.
                    
                    # Cleanup
                    if tmp_excel_path.exists():
                        tmp_excel_path.unlink()
                    if Path(qa_excel_path).exists():
                        Path(qa_excel_path).unlink()
                    if Path(md_path).exists():
                        Path(md_path).unlink()
                        
                    st.info("🧹 Temporary files have been cleaned up.")

            except Exception as e:
                st.error(f"❌ Error processing file: {str(e)}")
                logger.error(f"Error processing Excel: {str(e)}")

if __name__ == "__main__":
    main()
