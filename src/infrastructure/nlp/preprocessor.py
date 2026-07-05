import re

class IndonesianSlangPreprocessor:
    def __init__(self):
        self.slang_map = {
            r"\b(rb|rebu)\b": "ribu",
            r"\b(perak|peraq)\b": "",
            r"\bk\b": "000",
            r"\b(mksn|mksg)\b": "makan siang",
            r"\b(skr|skrg)\b": "sekarang"
        }

    def normalize(self, text: str) -> str:
        # Biar aman dari injection
        clean_text = re.sub(r"[\';\"\-]", "", text.lower().strip())
        for pattern, replacement in self.slang_map.items():
            clean_text = re.sub(pattern, replacement, clean_text)
        return clean_text

preprocessor = IndonesianSlangPreprocessor()