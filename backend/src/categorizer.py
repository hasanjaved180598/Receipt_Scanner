
from langchain_community.llms import Ollama

CATEGORIES = ["Groceries", "Dining", "Transport", "Shopping", "Utilities", "Healthcare", "Entertainment", "Other"]


VENDOR_KEYWORDS = {
    "Groceries": ["walmart", "supercenter", "grocery", "mart", "supermarket", "carrefour", "metro"],
    "Dining": ["restaurant", "cafe", "coffee", "pizza", "kfc", "mcdonald", "burger", "food"],
    "Transport": ["uber", "careem", "fuel", "petrol", "gas station", "parking", "shell", "total"],
    "Shopping": ["mall", "store", "clothing", "electronics", "daraz", "outfitters"],
    "Utilities": ["electric", "wapda", "gas company", "internet", "telecom", "water board"],
    "Healthcare": ["pharmacy", "clinic", "hospital", "medical", "chemist"],
    "Entertainment": ["cinema", "cinepax", "netflix", "spotify", "games"],
}

CATEGORY_PROMPT = """Classify this receipt into exactly ONE of these categories:
Groceries, Dining, Transport, Shopping, Utilities, Healthcare, Entertainment, Other.
Respond with ONLY the category name, nothing else.

Vendor: {vendor}
Receipt text: {text}

Category:"""


class ExpenseCategorizer:
    def __init__(self, model_name: str = "llama3"):
        self.llm = Ollama(model=model_name, temperature=0.0)

    def _keyword_match(self, vendor: str) -> str:
        vendor_lower = vendor.lower()
        for category, keywords in VENDOR_KEYWORDS.items():
            if any(keyword in vendor_lower for keyword in keywords):
                return category
        return None

    def categorize(self, vendor: str, raw_text: str) -> str:
        keyword_result = self._keyword_match(vendor)
        if keyword_result:
            return keyword_result


        prompt = CATEGORY_PROMPT.format(vendor=vendor, text=raw_text[:300])
        result = self.llm.invoke(prompt).strip()

        return result if result in CATEGORIES else "Other"


if __name__ == "__main__":
    categorizer = ExpenseCategorizer()
    print(categorizer.categorize("Walmart Supercenter", "milk bread total 6.48"))
