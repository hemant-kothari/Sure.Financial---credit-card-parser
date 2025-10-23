import google.generativeai as genai
from pdf2image import convert_from_path
import json
import os
from dotenv import load_dotenv

load_dotenv()

class CreditCardParser:
    def __init__(self):
        genai.configure(api_key=os.getenv('GEMINI_API_KEY'))
        self.model = genai.GenerativeModel('gemini-1.5-flash')
    
    def parse_statement(self, pdf_path):
        """Parse credit card statement and extract 5 key data points"""
        try:
            # Convert PDF to image (first page only)
            images = convert_from_path(pdf_path, first_page=1, last_page=1)
            
            prompt = """
            Analyze this credit card statement and extract the following information in JSON format:
            
            {
                "card_last_4": "last 4 digits of card number",
                "statement_period": "statement period dates",
                "payment_due_date": "payment due date",
                "total_balance": "total balance or amount due",
                "minimum_payment": "minimum payment amount"
            }
            
            Rules:
            - Return ONLY valid JSON, no other text
            - If a field is not found, use "Not found"
            - Extract exact values as they appear
            """
            
            response = self.model.generate_content([prompt, images[0]])
            
            # Parse JSON from response
            result = json.loads(response.text.strip('```json\n').strip('```'))
            result['issuer'] = self._detect_issuer(pdf_path)
            result['status'] = 'success'
            
            return result
            
        except Exception as e:
            return {
                'status': 'error',
                'error': str(e),
                'issuer': self._detect_issuer(pdf_path)
            }
    
    def _detect_issuer(self, pdf_path):
        """Detect issuer from filename"""
        filename = pdf_path.lower()
        if 'chase' in filename:
            return 'Chase'
        elif 'amex' in filename or 'american' in filename:
            return 'American Express'
        elif 'citi' in filename:
            return 'Citi'
        elif 'capital' in filename:
            return 'Capital One'
        elif 'discover' in filename:
            return 'Discover'
        return 'Unknown'

if __name__ == "__main__":
    parser = CreditCardParser()
    
    # Test with sample statements
    test_files = [
        "sample_statements/chase.pdf",
        "sample_statements/amex.pdf",
        "sample_statements/citi.pdf",
        "sample_statements/capital_one.pdf",
        "sample_statements/discover.pdf"
    ]
    
    for pdf_file in test_files:
        if os.path.exists(pdf_file):
            print(f"\nParsing {pdf_file}...")
            result = parser.parse_statement(pdf_file)
            print(json.dumps(result, indent=2))