"""
Обработка произвольного текста: схожесть с FAQ или контакты менеджера.
Роутер подключается последним, чтобы не перехватывать кнопки меню («Актуальные туры», «Ближайшие даты» и т.д.).
"""
import logging
from difflib import SequenceMatcher

from aiogram import F, Router
from aiogram.types import Message

from bot.data.faq_contacts import FAQ_ITEMS, FALLBACK_CONTACTS_MESSAGE
from bot.keyboards.main_menu import get_main_menu_keyboard

logger = logging.getLogger(__name__)

router = Router(name="fallback")


def _faq_similarity(a: str, b: str) -> float:
    """Схожесть двух строк (0..1)."""
    a = " ".join(a.lower().split())
    b = " ".join(b.lower().split())
    return SequenceMatcher(None, a, b).ratio()


def _word_overlap_score(user: str, question: str) -> float:
    """Доля слов из вопроса, присутствующих в тексте пользователя (0..1)."""
    q_words = set(question.lower().split())
    u_words = set(user.lower().split())
    if not q_words:
        return 0.0
    return len(q_words & u_words) / len(q_words)


def _best_faq_match(user_text: str, threshold: float = 0.38) -> int | None:
    """Индекс вопроса в FAQ, наиболее похожего на user_text, или None."""
    if not user_text or len(user_text) < 3:
        return None
    best_i, best_r = None, threshold
    for i, (q, _) in enumerate(FAQ_ITEMS):
        r = _faq_similarity(user_text, q)
        w = _word_overlap_score(user_text, q)
        r = max(r, w * 0.9)
        if r > best_r:
            best_r, best_i = r, i
    return best_i


@router.message(F.text)
async def fallback_any_text(message: Message) -> None:
    """
    Любой текст, не попавший в другие роутеры: проверяем схожесть с FAQ;
    если похож — ответ из FAQ и меню, иначе — контакты менеджера и меню.
    """
    text = (message.text or "").strip()
    faq_i = _best_faq_match(text)
    if faq_i is not None:
        q, a = FAQ_ITEMS[faq_i]
        await message.answer(
            f"❓ <b>{q}</b>\n\n{a}",
            reply_markup=get_main_menu_keyboard(),
        )
        return
    await message.answer(
        FALLBACK_CONTACTS_MESSAGE,
        reply_markup=get_main_menu_keyboard(),
    )
