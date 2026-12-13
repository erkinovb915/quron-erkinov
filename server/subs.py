"""Majburiy obuna: kanallarni qo'shish va foydalanuvchi obunasini tekshirish."""
import os
import time

from . import db
from . import telegram as tg

ADMIN_IDS = {int(x) for x in os.environ.get("ADMIN_IDS", "").replace(" ", "").split(",") if x.strip().lstrip("-").isdigit()}
_cache: dict[tuple, tuple[float, bool]] = {}
_bot_id = None
_bot_username = None


class ChannelError(Exception):
    """Admin panelga ko'rsatiladigan tushunarli xato."""


def is_admin_user(user: dict | None) -> bool:
    if not user:
        return False
    return bool(user.get("is_admin")) or (user.get("tg_id") is not None and int(user["tg_id"]) in ADMIN_IDS)


async def bot_id() -> int:
    global _bot_id, _bot_username
    if _bot_id is None:
        me = await tg.call("getMe")
        _bot_id, _bot_username = me["id"], me.get("username")
    return _bot_id


async def is_member(chat_id: str, user_id: int) -> bool:
    key = (chat_id, user_id)
    hit = _cache.get(key)
    if hit and hit[0] > time.time():
        return hit[1]
    try:
        m = await tg.call("getChatMember", chat_id=chat_id, user_id=user_id)
        ok = m.get("status") in ("creator", "administrator", "member") or (m.get("status") == "restricted" and m.get("is_member"))
    except tg.TgError:
        ok = True  # bot kanalda admin bo'lmasa foydalanuvchini to'sib qo'ymaymiz
    _cache[key] = (time.time() + (300 if ok else 20), ok)
    return ok


async def missing_channels(user_id: int, fresh: bool = False) -> list[dict]:
    channels = await db.list_channels()
    if not channels:
        return []
    if fresh:
        for c in channels:
            _cache.pop((c["chat_id"], user_id), None)
    return [c for c in channels if not await is_member(c["chat_id"], user_id)]


async def resolve_channel(ref: str):
    """@username, t.me havola yoki -100... ID bo'yicha kanalni topadi va bot adminligini tekshiradi."""
    ref = (ref or "").strip().rstrip("/")
    if not ref:
        raise ChannelError("Kanal nomini yozing: @kanal_nomi, t.me/kanal_nomi yoki -100... ID")
    for prefix in ("https://t.me/", "http://t.me/", "t.me/", "https://telegram.me/", "telegram.me/"):
        if ref.lower().startswith(prefix):
            ref = ref[len(prefix):].split("/")[0].split("?")[0]
            if ref.startswith("+") or ref.lower() == "joinchat":
                raise ChannelError("Yopiq kanal havolasi (t.me/+...) bilan topib bo'lmaydi. Kanal ID raqamini (-100...) yozing.")
            ref = "@" + ref
    if not ref.startswith("@") and not ref.lstrip("-").isdigit():
        ref = "@" + ref
    if ref.lstrip("-").isdigit() and not ref.startswith("-"):
        ref = "-100" + ref  # foydalanuvchi ID'ni -100'siz yozgan bo'lsa

    me = await bot_id()
    bot_name = f"@{_bot_username}" if _bot_username else "bot"
    try:
        chat = await tg.call("getChat", chat_id=ref)
    except tg.TgError as e:
        raise ChannelError(f"Kanal topilmadi ({ref}). {bot_name} ni kanalga admin qilib qo'shing, keyin qayta urinib ko'ring. [{e.description}]")
    if chat.get("type") == "private":
        raise ChannelError(
            f"{ref} — bu kanal emas, bot yoki foydalanuvchi. Majburiy obunaga faqat kanal yoki guruh qo'shiladi: "
            "kanalingiz nomini yozing (masalan @TopqirUz).")
    try:
        member = await tg.call("getChatMember", chat_id=chat["id"], user_id=me)
        status = member.get("status")
    except tg.TgError as e:
        status = f"xato: {e.description}"
    if status not in ("administrator", "creator"):
        raise ChannelError(
            f"{bot_name} «{chat.get('title') or ref}» kanalida admin emas (holati: {status}). "
            f"Kanal → Administratorlar → Admin qo'shish → {bot_name} ni tanlang va saqlang. "
            "Boshqa botni emas, aynan shu botni admin qiling.")

    if chat.get("username"):
        link = f"https://t.me/{chat['username']}"
    else:
        link = chat.get("invite_link")
        if not link:
            try:
                link = (await tg.call("createChatInviteLink", chat_id=chat["id"], name="Quron bot"))["invite_link"]
            except tg.TgError:
                raise ChannelError(f"Yopiq kanal uchun havola yaratib bo'lmadi: {bot_name} ga «Foydalanuvchilarni taklif qilish» huquqini bering.")
    return str(chat["id"]), chat.get("title") or ref, link


def subscribe_markup(channels: list[dict], lang: str) -> dict:
    rows = [[{"text": f"📢 {c['title']}", "url": c["link"]}] for c in channels]
    rows.append([{"text": "✅ Obuna bo'ldim" if lang != "ru" else "✅ Я подписался", "callback_data": "checksub"}])
    return {"inline_keyboard": rows}


def subscribe_text(lang: str) -> str:
    if lang == "ru":
        return "📢 Чтобы пользоваться ботом, подпишитесь на каналы ниже и нажмите «✅ Я подписался»."
    return "📢 Botdan foydalanish uchun quyidagi kanallarga obuna bo'ling va «✅ Obuna bo'ldim» tugmasini bosing."
