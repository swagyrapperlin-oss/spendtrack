import re
from typing import Tuple, Optional

class FinancialNEREngine:
    def __init__(self):
        self.numeric_pattern = re.compile(r'(\d+[\d\.,\s]*)')

    def extract_money(self, raw_text: str) -> Tuple[Optional[int], str]:
        normalized = raw_text.lower().replace('.', '').replace(',', '')
        text_for_regex = raw_text.lower()
        
        if 'rb' in text_for_regex:
            match = re.search(r'(\d+)\s*rb', text_for_regex)
            if match:
                return int(match.group(1)) * 1000, "Ekstraksi nominal sukses"
        if 'k' in text_for_regex:
            match = re.search(r'(\d+)\s*k', text_for_regex)
            if match:
                return int(match.group(1)) * 1000, "Ekstraksi nominal sukses"
                
        numbers = self.numeric_pattern.findall(normalized)
        if not numbers:
            return None, "Tidak ada entitas nominal uang terdeteksi"
            
        amount_str = ''.join(c for c in numbers[0] if c.isdigit())
        if not amount_str:
            return None, "Gagal mengurai angka numerik"
            
        amount = int(amount_str)
        if "ribu" in normalized:
            if amount < 1000:
                amount *= 1000
                
        return amount, "Ekstraksi nominal sukses"

ner_engine = FinancialNEREngine()