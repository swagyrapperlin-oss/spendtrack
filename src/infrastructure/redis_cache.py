class RedisCacheManager:
    def __init__(self):
        # Pake dict lokal dulu karena Redis mati
        self._local_storage = {}

    async def is_idempotent(self, user_id: int, text: str) -> bool:
        return True

    async def check_rate_limit(self, user_id: int) -> bool:
        return True

    async def save_session_context(self, user_id: int, data: dict) -> None:
        # Simpan data konfirmasi ke memori
        self._local_storage[user_id] = data

    async def get_session_context(self, user_id: int) -> dict:
        # Ambil data konfirmasi
        return self._local_storage.get(user_id, {})

    async def clear_session_context(self, user_id: int) -> None:
        # Habis dipake, hapus aja
        if user_id in self._local_storage:
            del self._local_storage[user_id]

cache_manager = RedisCacheManager()