
import re
from datetime import datetime
from langchain_community.llms import Ollama

AMOUNT_PATTERNS = [
    r"grand total[:\s]*(?:rs\.?|pkr|\$)?\s*([\d,]+\.?\d{0,2})",
    r"(?:total|amount due|balance due)[:\s]*(?:rs\.?|pkr|\$)?\s*([\d,]+\.?\d{0,2})",
]

DATE_PATTERNS = [
    r"(\d{1,2}[/-]\d{1,2}[/-]\d{2,4})",
    r"(\d{4}[/-]\d{1,2}[/-]\d{1,2})",
]

VENDOR_PROMPT = """The text below was OCR-extracted from a photo of a receipt. Identify
just the store or vendor name — usually one of the first lines. Respond with ONLY the
vendor name, nothing else. If you cannot confidently identify it, respond with "Unknown".

Receipt text:
\"\"\"{text}\"\"\"

Vendor name:"""


class ReceiptExtractor:
    def __init__(self, model_name: str = "llama3"):
        self.llm = Ollama(model=model_name, temperature=0.0)

    def _extract_amount(self, text: str) -> float:
        text_lower = text.lower()
        for pattern in AMOUNT_PATTERNS:
            match = re.search(pattern, text_lower, re.IGNORECASE)
            if match:
                amount_str = match.group(1).replace(",", "")
                try:
                    return float(amount_str)
                except ValueError:
                    continue
        return 0.0

    def _extract_date(self, text: str) -> str:
        for pattern in DATE_PATTERNS:
            match = re.search(pattern, text)
            if match:
                return match.group(1)
        return datetime.now().strftime("%Y-%m-%d")

    def _extract_vendor(self, text: str) -> str:

        top_lines = "\n".join(text.strip().splitlines()[:6])
        prompt = VENDOR_PROMPT.format(text=top_lines)
        vendor = self.llm.invoke(prompt).strip()
        return vendor if vendor and vendor.lower() != "unknown" else "Unknown Vendor"

    def extract(self, raw_text: str) -> dict:
        return {
            "vendor": self._extract_vendor(raw_text),
            "amount": self._extract_amount(raw_text),
            "date": self._extract_date(raw_text),
            "raw_text": raw_text,
        }


if __name__ == "__main__":
    sample_text = """WALMART SUPERCENTER
    123 Main St
    Date: 03/15/2024
    Milk         3.99
    Bread        2.49
    Total        6.48"""

    extractor = ReceiptExtractor()
    print(extractor.extract(sample_text))
