README:
🧾 Credit Card Statement Parser
This project extracts key information (like account holder name, account number, last 4 digits, billing duration, minimum payment, and issuer) from image-based PDF credit card statements using OCR (Optical Character Recognition) with PyMuPDF and pytesseract.

📂 Features
Extracts text from scanned or image-based PDF statements
Automatically detects card issuer (Axis Bank, Chase, Amex, etc.)
Identifies account holder name, account number, last 4 digits, statement duration, and minimum payment. Saves the extracted data in a clean JSON file.

🛠️ Requirements
Make sure you have the following installed:
1. Python Libraries
Install the required packages:
pip install pytesseract PyMuPDF Pillow

2. Tesseract OCR Engine
This project uses Tesseract for text extraction from images.
On Windows:
Download and install Tesseract from:
👉 https://github.com/UB-Mannheim/tesseract/wiki
After installation, note the path (e.g., C:\Program Files\Tesseract-OCR\tesseract.exe)
On macOS (Homebrew):
brew install tesseract
On Linux:
sudo apt install tesseract-ocr

🚀 How to Run
Place your PDF file (e.g., sample_statement.pdf) in the project directory.
Run the script using:
python parser.py sample_statement.pdf

The program will:
Extract text using OCR
Detect the issuer
Parse key details
Print the results
Save them to a JSON file (e.g., sample_statement_extracted.json)

📄 Example Output
Terminal Output:
Extracting text from sample_statement.pdf...
Issuer identified: American Express
EXTRACTED DATA
{
  "account_holder_name": "JOHN DOE",
  "account_number": "************1234",
  "card_last_4_digits": "1234",
  "statement_duration": "01/06/2023 to 30/06/2023",
  "minimum_payment": "₹2000",
  "issuer": "American Express"
}
✓ Results saved to: sample_statement_extracted.json

🧠 Notes
Works best with clear, high-quality scanned PDFs.
For multi-page statements, OCR is run on each page.
You can modify regex patterns in the class if your bank’s format differs.

👨‍💻 Author
Hemant Kothari
