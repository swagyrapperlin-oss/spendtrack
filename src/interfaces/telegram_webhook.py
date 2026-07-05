from fastapi import APIRouter, Depends, HTTPException, status, Request
from sqlalchemy.ext.asyncio import AsyncSession
from src.infrastructure.database import get_db_session
from src.infrastructure.repositories import UserRepository, TransactionRepository
from src.infrastructure.redis_cache import cache_manager
from src.services.expense_manager import ExpenseManagementUseCase
from src.config.settings import settings
import httpx
import os

router = APIRouter(tags=["Webhook Controller"])

@router.post("/webhook")
async def handle_telegram_webhook(request: Request, db: AsyncSession = Depends(get_db_session)):
    payload = await request.json()
    
    # Cek payload telegram
    if "message" not in payload and "callback_query" not in payload:
        return {"status": "ignored"}

    user_repo = UserRepository(db)
    tx_repo = TransactionRepository(db)
    use_case = ExpenseManagementUseCase(user_repo, tx_repo)

    # Handle callback query buat inline keyboard
    if "callback_query" in payload:
        cb = payload["callback_query"]
        user_id = cb["from"]["id"]
        data = cb["data"]  # format: "clarify_yes" atau "clarify_no"
        
        if data == "clarify_yes":
            reply = await use_case.execute_clarification(user_id, approved=True)
        else:
            reply = await use_case.execute_clarification(user_id, approved=False, chosen_category="Belanja")

        await send_telegram_reply(user_id, reply)
        return {"status": "success"}

    # Handle pesan teks masuk
    msg_obj = payload["message"]
    user_id = msg_obj["from"]["id"]
    username = msg_obj["from"].get("username", "User")
    text = msg_obj.get("text", "")

    if not text:
        return {"status": "empty_text"}

    # =========================================================================
    # DI-BYPASS DULU (REDIS MATI)
    # =========================================================================
    # if not await cache_manager.check_rate_limit(user_id):
    #     await send_telegram_reply(user_id, "⚠️ Batas permintaan terlampaui (Max 15 pesan/menit). Silakan coba beberapa saat lagi.")
    #     raise HTTPException(status_code=status.HTTP_429_TOO_MANY_REQUESTS, detail="Rate limit exceeded")

    # if not await cache_manager.is_idempotent(user_id, text):
    #     return {"status": "duplicate_request_dropped"}
    # =========================================================================

    # Cek command bot
    if text.startswith("/"):
        await handle_commands(text, user_id, user_repo, tx_repo, use_case)
        return {"status": "command_executed"}

    # Proses NLP/NER
    reply, meta = await use_case.process_input_message(user_id, username, text)
    
    if meta.get("require_inline_keyboard"):
        await send_inline_keyboard(user_id, reply)
    else:
        await send_telegram_reply(user_id, reply)

    return {"status": "processed"}

async def handle_commands(command: str, user_id: int, user_repo: UserRepository, tx_repo: TransactionRepository, use_case: ExpenseManagementUseCase):
    if command == "/start":
        msg = "Selamat datang di *SpendTrack AI*.\nKetik langsung pengeluaran Anda menggunakan bahasa sehari-hari.\n\nContoh:\n`makan siang bakso 25rb`\n`kopi starbucks 45k`\n`bayar internet 350 ribu`"
        await send_telegram_reply(user_id, msg)
    elif command == "/help":
        msg = "❓ **Cara Menggunakan SpendTrack Bot**\n\nYuk, catat pengeluaran kamu dengan bahasa kasual sehari-hari!\n\n📌 **Contoh Input:**\n• `siomay 15 ribu` \n• `beli kopi 18k` \n• `bensin 15k` \n\n📊 **Menu Perintah:**\n• /laporan_harian - Ringkasan pengeluaran hari ini\n• /download_excel - Unduh semua riwayat transaksi (.xlsx)\n• /budget - Overview limit budget per kategori\n• /help - Menampilkan pesan bantuan ini\n\nSemua data pengeluaranmu akan otomatis tercatat dan dikelompokkan secara rapi! 💰✨"
        await send_telegram_reply(user_id, msg)
    elif command == "/budget":
        msg = "🎯 *SpendTrack Budget Limit Overview*\n\n• 🍔 **Food & Drink:** Rp 0 / Rp 200.000\n• 🚗 **Transportasi:** Rp 0 / No Limit\n• 🛍️ **Belanja:** Rp 0 / Rp 500.000\n• 🧾 **Tagihan:** Rp 0 / No Limit\n• 🎮 **Hiburan:** Rp 0 / No Limit\n• 🏥 **Kesehatan:** Rp 0 / No Limit\n• 📦 **Lainnya:** Rp 0 / No Limit\n\n_Set limit dan periode aktif dapat disesuaikan secara dinamis melalui dashboard web terintegrasi._"
        await send_telegram_reply(user_id, msg)
    elif command == "/laporan_harian":
        summary = await tx_repo.get_daily_summary(user_id)
        if not summary:
            await send_telegram_reply(user_id, "Belum ada transaksi yang tercatat hari ini.")
            return
        msg = "*Laporan Pengeluaran Hari Ini:*\n" + "\n".join([f"• {r['category']}: Rp{r['total']:,}" for r in summary])
        await send_telegram_reply(user_id, msg)
    elif command == "/download_excel":
        # Export excel
        filepath = await use_case.export_transactions_to_excel(user_id)
        
        if not filepath or not os.path.exists(filepath):
            # Kalau data kosong
            await send_telegram_reply(user_id, "Kamu belum memiliki riwayat transaksi untuk diekspor.")
        else:
            # Kirim file excel ke telegram
            url = f"https://api.telegram.org/bot{settings.TELEGRAM_BOT_TOKEN}/sendDocument"
            
            async with httpx.AsyncClient() as client:
                with open(filepath, "rb") as file_data:
                    files = {"document": (os.path.basename(filepath), file_data)}
                    data = {"chat_id": user_id, "caption": "Ini dia laporan pengeluaran kamu dalam format Excel! 📊"}
                    await client.post(url, data=data, files=files)
            
            # Hapus file temporary
            if os.path.exists(filepath):
                os.remove(filepath)
    elif command == "/delete_my_account":
        # Hapus semua data user (UU PDP)
        await user_repo.delete_user_data(user_id)
        # Redis mati, skip dulu
        # await cache_manager.clear_session_context(user_id)
        await send_telegram_reply(user_id, "🚨 *Kepatuhan UU PDP:* Seluruh data pribadi, akun, dan riwayat finansial Anda telah dihapus secara permanen (*hard-delete*) dari server cloud SpendTrack.")

async def send_telegram_reply(chat_id: int, text: str):
    url = f"https://api.telegram.org/bot{settings.TELEGRAM_BOT_TOKEN}/sendMessage"
    async with httpx.AsyncClient() as client:
        await client.post(url, json={"chat_id": chat_id, "text": text, "parse_mode": "Markdown"})

async def send_inline_keyboard(chat_id: int, text: str):
    url = f"https://api.telegram.org/bot{settings.TELEGRAM_BOT_TOKEN}/sendMessage"
    keyboard = {
        "inline_keyboard": [
            [
                {"text": "Ya, Benar", "callback_data": "clarify_yes"},
                {"text": "Bukan, Ubah ke Belanja", "callback_data": "clarify_no"}
            ]
        ]
    }
    async with httpx.AsyncClient() as client:
        await client.post(url, json={"chat_id": chat_id, "text": text, "reply_markup": keyboard, "parse_mode": "Markdown"})

