"""
Credit Card Statement Parser 
Extracts key data points from image-based PDFs (OCR via PyMuPDF + pytesseract)
"""

import fitz  
import pytesseract
from PIL import Image, ImageEnhance
import re
import json
from dataclasses import dataclass, asdict
from typing import Optional
import io

@dataclass
class StatementData:
    account_holder_name: Optional[str] = None
    account_number: Optional[str] = None
    card_last_4_digits: Optional[str] = None
    statement_duration: Optional[str] = None
    minimum_payment: Optional[str] = None
    issuer: Optional[str] = None


class CreditCardParser:
    ISSUER_PATTERNS = {
        'Axis Bank': r'axis\s*bank',
        'Chase': r'chase|jpmorgan',
        'American Express': r'american\s*express|amex',
        'Icici': r'icicibank|icici',
        'Capital One': r'capital\s*one',
        'HDFC': r'hdfcbank|HDFC'
    }

    def __init__(self, pdf_path: str):
        self.pdf_path = pdf_path
        self.text = ""
        self.issuer = None

    def extract_text_from_pdf(self) -> str:
        """Extract text from image-based PDF using OCR"""
        doc = fitz.open(self.pdf_path)
        full_text = []

        for page_num in range(len(doc)):
            page = doc[page_num]

            # Convert page to image with higher resolution to improve OCR
            pix = page.get_pixmap(matrix=fitz.Matrix(3, 3))
            img_data = pix.tobytes("png")
            img = Image.open(io.BytesIO(img_data))

            # Enhance image for OCR
            img = ImageEnhance.Contrast(img).enhance(1.5)
            img = ImageEnhance.Sharpness(img).enhance(1.4)

            # OCR
            page_text = pytesseract.image_to_string(img, config='--psm 6')
            full_text.append(page_text)

        doc.close()
        self.text = "\n".join(full_text)
        return self.text

    def identify_issuer(self) -> Optional[str]:
        """Identify the credit card issuer"""
        text_lower = self.text.lower()
        for issuer, pattern in self.ISSUER_PATTERNS.items():
            if re.search(pattern, text_lower):
                self.issuer = issuer
                return issuer
        return "Unknown"

    def _first_uppercase_name_line(self):
        """Find first all-caps-ish line that looks like a name."""
        for line in self.text.splitlines()[:40]:  # scan top lines
            line_s = line.strip()
            if len(line_s) < 6 or any(ch.isdigit() for ch in line_s) or '/' in line_s:
                continue
            words = line_s.split()
            if 2 <= len(words) <= 5:
                upper_ratio = sum(1 for c in line_s if c.isupper()) / max(1, len([c for c in line_s if c.isalpha()]))
                if upper_ratio > 0.5:
                    # remove weird characters
                    cleaned = re.sub(r'[^A-Z\s\.]', '', line_s).strip()
                    if len(cleaned) >= 4:
                        return cleaned
        return None

    def extract_account_holder_name(self) -> Optional[str]:
        """Extract account holder name using multiple heuristics"""
        # 1) Look for explicit phrases that often precede name in statements
        patterns = [
            r'Prepared\s+for[:\s\-]*([A-Z][A-Z\s\.]{2,80})',   # Prepared for <NAME>
            r'Prepared\s+for\s+Membership\s+Number[:\s\-]*([A-Z][A-Z\s\.]{2,80})',
            r'Name[:\s\-]+([A-Z][A-Z\s\.]{2,80})',
            r'Account\s+Holder[:\s\-]+([A-Z][A-Z\s\.]{2,80})',
            r'Cardholder[:\s\-]+([A-Z][A-Z\s\.]{2,80})',
            r'([A-Z]{2,}\s+[A-Z]{2,}(?:\s+[A-Z]{2,})?)'  # fallback: big uppercase words (2+ words)
        ]

        head = self.text[:2000]
        for pat in patterns:
            m = re.search(pat, head, re.MULTILINE)
            if m:
                candidate = m.group(1).strip()
                candidate = re.sub(r'[^A-Z\s\.]', '', candidate).strip()
                if len(candidate.split()) >= 2:
                    return candidate

        prep_match = re.search(r'(Prepared\s+for[:\s\-]*\n?\s*([^\n]{2,60}))', head, re.IGNORECASE)
        if prep_match:
            line = prep_match.group(2).strip()
            line = re.sub(r'[^A-Za-z\s\.]', '', line).strip()
            if len(line.split()) >= 2:
                return line.upper()

        candidate = self._first_uppercase_name_line()
        if candidate:
            return candidate

        return None

    def extract_account_number(self) -> Optional[str]:
        """Extract full or partial account/card number (masked allowed)"""
        patterns = [
            r'(\d{4}\s*\d{2}[X\*]{2}\s*[X\*]{4}\s*\d{4})',            # 4 2XX XXXX 4
            r'(\d{4}\s+\d{4}\s+\d{4}\s+\d{4})',                      # 4 groups of 4
            r'([X\*]{8,12}\d{4})',                                   # ************1060
            r'(\d{8}\*{4}\d{4})',                                    # 53346700****1060
            r'Membership\s*Number[:\s]*([A-Z0-9\-]{6,30})',          # sometimes membership number holds id
            r'Account\s*(?:Number|No)[:\s]*([X\*0-9]{8,20}\d{4})',
        ]

        for pat in patterns:
            m = re.search(pat, self.text, re.IGNORECASE)
            if m:
                acc = m.group(1).strip()
                acc = re.sub(r'\s+', '', acc)
                # sanitise trailing punctuation
                acc = acc.strip('.;:,')
                # If it's clearly not a card (like a long membership ID with letters), still return it — better than None
                if len(acc) >= 4:
                    return acc

        m2 = re.search(r'(\d{12,16})', self.text)
        if m2:
            return m2.group(1)

        return None

    def extract_last_4_digits(self) -> Optional[str]:
        """Extract last 4 digits. Prefer derived from account_number else look for patterns."""
        acc = self.extract_account_number()
        if acc:
            m = re.search(r'(\d{4})$', acc)
            if m:
                return m.group(1)

        patterns = [
            r'ending\s*(?:in)?\s*[:\-]?\s*(\d{4})',
            r'last\s*4\s*digits[:\s\-]*(\d{4})',
            r'\*{4,}(\d{4})',
            r'[xX]{4,}(\d{4})',
        ]
        for pat in patterns:
            m = re.search(pat, self.text, re.IGNORECASE)
            if m:
                return m.group(1)

        for keyword in ['card', 'account', 'membership', 'ending']:
            idx = self.text.lower().find(keyword)
            if idx != -1:
                window = self.text[max(0, idx - 100): idx + 140]
                m = re.search(r'(\d{4})', window)
                if m:
                    return m.group(1)

        return None

    def extract_statement_duration(self) -> Optional[str]:
        """Extract statement period / billing period"""
        patterns = [
            r'(Statement\s*Period[:\s]*)([A-Za-z0-9,\s/.-]+?(?:\d{4}))',  # Statement Period: <text including year>
            r'Billing\s*Period[:\s]*([A-Za-z0-9,\s/.-]+?(?:\d{4}))',
            r'(\d{1,2}/\d{1,2}/\d{2,4}\s*[-–to]+\s*\d{1,2}/\d{1,2}/\d{2,4})',
            r'from\s+(\d{1,2}/\d{1,2}/\d{2,4})\s+to\s+(\d{1,2}/\d{1,2}/\d{2,4})',
        ]
        for pat in patterns:
            m = re.search(pat, self.text, re.IGNORECASE)
            if m:
                if len(m.groups()) >= 2:
                    groups = [g for g in m.groups() if g]
                    if len(groups) >= 1:
                        candidate = groups[-1].strip()
                        return candidate
                return m.group(1).strip()

        date_pairs = re.findall(r'(\d{1,2}/\d{1,2}/\d{2,4})', self.text)
        if len(date_pairs) >= 2:
            return f"{date_pairs[0]} to {date_pairs[1]}"

        return None

    def extract_minimum_payment(self) -> Optional[str]:
        """Extract minimum payment amount"""
        patterns = [
            r'Minimum\s*Payment\s*(?:Due)?[:\s]*[Rs₹$]*\s*([\d,]+(?:\.\d{1,2})?)',
            r'Minimum\s*Amount\s*Due[:\s]*[Rs₹$]*\s*([\d,]+(?:\.\d{1,2})?)',
            r'Min\.?\s*Payment[:\s]*[Rs₹$]*\s*([\d,]+(?:\.\d{1,2})?)',
        ]
        for pat in patterns:
            m = re.search(pat, self.text, re.IGNORECASE)
            if m:
                amt = m.group(1).replace(',', '')
                if self.issuer and any(x in self.issuer.lower() for x in ['axis', 'hdfc', 'icici', 'sbi', 'american express']):
                    if re.search(r'(rs\.?|₹)', m.string, re.IGNORECASE):
                        return f"₹{amt}"
                    if 'axis' in (self.issuer or '').lower() or 'hdfc' in (self.issuer or '').lower() or 'icici' in (self.issuer or '').lower() or 'sbi' in (self.issuer or '').lower():
                        return f"₹{amt}"
                return f"${amt}"
        m2 = re.search(r'Minimum[:\s\S]{0,80}([₹Rs$]?\s?[\d,]+(?:\.\d{1,2})?)', self.text, re.IGNORECASE)
        if m2:
            amt = re.sub(r'[^\d.]', '', m2.group(1))
            return f"₹{amt}" if 'rs' in m2.group(1).lower() or '₹' in m2.group(1) else f"${amt}"

        return None

    def parse(self) -> StatementData:
        """Main parsing method"""
        print(f"Extracting text from {self.pdf_path}...")
        self.extract_text_from_pdf()

        # Show preview
        preview = self.text[:1000].strip()
        print(f"\nExtracted text preview:\n{preview}\n")

        print("Identifying issuer...")
        issuer = self.identify_issuer()
        print(f"Issuer identified: {issuer}")

        print("\nExtracting data points...")
        data = StatementData(
            account_holder_name=self.extract_account_holder_name(),
            account_number=self.extract_account_number(),
            card_last_4_digits=self.extract_last_4_digits(),
            statement_duration=self.extract_statement_duration(),
            minimum_payment=self.extract_minimum_payment(),
            issuer=issuer
        )

        return data


def main():
    import sys

    if len(sys.argv) < 2:
        print("Usage: python parser.py <pdf_file_path>")
        print("\nExample: python parser.py input/amex_sample.pdf")
        sys.exit(1)

    pdf_path = sys.argv[1]

    try:
        parser = CreditCardParser(pdf_path)
        result = parser.parse()

        print("\n" + "="*50)
        print("EXTRACTED DATA")
        print("="*50)

        result_dict = asdict(result)
        cleaned = {k: (v if v is not None else "Not Found") for k, v in result_dict.items()}

        print(json.dumps(cleaned, indent=2))

        output_file = pdf_path.replace('.pdf', '_extracted.json')
        with open(output_file, 'w') as f:
            json.dump(cleaned, f, indent=2)

        print(f"\n✓ Results saved to: {output_file}")

    except Exception as e:
        print(f"\n✗ Error: {str(e)}")
        import traceback
        traceback.print_exc()


if __name__ == "__main__":
    main()
