from src.infrastructure.repositories import UserRepository, TransactionRepository
from src.infrastructure.redis_cache import cache_manager
from src.infrastructure.nlp.preprocessor import preprocessor
from src.infrastructure.nlp.ner_engine import ner_engine
from src.infrastructure.nlp.classifier import classifier_engine
from src.domain.entities import Transaction, User
from src.config.settings import settings
from typing import Dict, Any, Tuple
import pandas as pd
import os
from datetime import datetime

class ExpenseManagementUseCase:
    def __init__(self, user_repo: UserRepository, tx_repo: TransactionRepository):
        self.user_repo = user_repo
        self.tx_repo = tx_repo

    async def process_input_message(self, telegram_id: int, username: str, raw_text: str) -> Tuple[str, dict]:
        # Kalau user baru, auto register dulu
        user = await self.user_repo.get_by_id(telegram_id)
        if not user:
            user = User(telegram_id=telegram_id, username=username)
            await self.user_repo.save(user)

        # Bersihin teks dulu
        clean_text = preprocessor.normalize(raw_text)

        # Ekstrak nominal uangnya
        amount, status_ner = ner_engine.extract_money(clean_text)
        if not amount:
            return "Gagal memproses pencatatan. Sistem tidak mendeteksi nominal uang dalam pesan Anda. Contoh: 'makan bakso 25rb'", {}

        # Tentuin kategorinya
        category, confidence = classifier_engine.predict_category(clean_text)

        # Kalau confidence rendah, minta konfirmasi dulu
        if confidence < settings.AI_CONFIDENCE_THRESHOLD:
            session_payload = {
                "user_id": str(telegram_id),
                "amount": str(amount),
                "description": raw_text,
                "category_proposed": category,
                "state": "AWAITING_CLARIFICATION"
            }
            await cache_manager.save_session_context(telegram_id, session_payload)
            
            msg = f"Saya mendeteksi transaksi sebesar Rp{amount:,} untuk '{raw_text}'. Apakah ini masuk kategori *{category}*?"
            return msg, {"require_inline_keyboard": True, "category": category}

        # Kalau confidence tinggi, langsung simpan
        transaction = Transaction(user_id=telegram_id, amount=amount, description=raw_text, category=category)
        await self.tx_repo.save(transaction)

        response_msg = f"✅ *Pengeluaran Tercatat!*\n\n• Kategori: {category}\n• Nominal: Rp{amount:,}\n• Deskripsi: \"{raw_text}\""
        return response_msg, {}

    async def execute_clarification(self, telegram_id: int, approved: bool, chosen_category: str = None) -> str:
        session = await cache_manager.get_session_context(telegram_id)
        if not session:
            return "Sesi klarifikasi telah kedaluwarsa."

        amount = int(session["amount"])
        description = session["description"]
        category = chosen_category if not approved else session["category_proposed"]

        transaction = Transaction(user_id=telegram_id, amount=amount, description=description, category=category)
        await self.tx_repo.save(transaction)
        await cache_manager.clear_session_context(telegram_id)

        return f"✅ Berhasil dikonfirmasi!\nTransaksi sebesar Rp{amount:,} dimasukkan ke kategori *{category}*."

    async def export_transactions_to_excel(self, user_id: int) -> str:
        # Ambil semua data transaksi
        transactions = await self.tx_repo.get_all_transactions_raw(user_id)
        
        if not transactions:
            return ""

        # Ubah ke format list dict buat pandas
        data_list = []
        for tx in transactions:
            data_list.append({
                "Tanggal": tx.created_at.strftime("%Y-%m-%d %H:%M") if tx.created_at else "",
                "Deskripsi": tx.description,
                "Kategori": tx.category,
                "Nominal (Rp)": tx.amount
            })

        # Jadiin dataframe pandas
        df = pd.DataFrame(data_list)

        # Tentuin nama file
        filename = f"Laporan_Pengeluaran_{user_id}_{datetime.now().strftime('%Y%m%d')}.xlsx"
        filepath = os.path.join(os.getcwd(), filename)

        # Export ke excel
        df.to_excel(filepath, index=False, sheet_name="Data Pengeluaran")
        
        return filepath