"""FSM-сценарий бронирования (3.7), создание заявки (3.8), уведомление админа (3.9)."""
import logging

from aiogram import F, Router
from aiogram.types import (
    CallbackQuery,
    Message,
    ReplyKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardRemove,
    InlineKeyboardMarkup,
    InlineKeyboardButton,
)
from aiogram.fsm.context import FSMContext

from bot.keyboards.admin_booking import admin_booking_keyboard
from bot.keyboards.inline_tours import dates_list_keyboard, tours_list_keyboard
from bot.keyboards.main_menu import get_main_menu_keyboard
from bot.states.booking import BookingStates
from config import get_settings
from database.repositories import (
    ToursRepository,
    TourDatesRepository,
    BookingsRepository,
    UsersRepository,
)

logger = logging.getLogger(__name__)

router = Router(name="booking")


def _phone_keyboard() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [
                KeyboardButton(
                    text="📱 Отправить контакт",
                    request_contact=True,
                    style="primary",
                )
            ],
        ],
        resize_keyboard=True,
        one_time_keyboard=True,
    )


@router.callback_query(F.data.startswith("quickbook_"))
async def quick_book_from_date(callback: CallbackQuery, state: FSMContext, pool) -> None:
    """
    Пользователь нажал «Забронировать» после выбора даты в «Ближайшие даты».
    Тур и дата уже известны — переходим сразу к вводу имени (ФИО).
    """
    try:
        date_id = int(callback.data.split("_")[1])
    except (IndexError, ValueError):
        await callback.answer("Ошибка. Начните с меню «Забронировать».", show_alert=True)
        return
    dates_repo = TourDatesRepository(pool)
    date_row = await dates_repo.get_by_id(date_id)
    if not date_row:
        await callback.answer("Эта дата больше недоступна.", show_alert=True)
        return
    await state.clear()
    await state.update_data(tour_id=date_row["tour_id"], date_id=date_id)
    await state.set_state(BookingStates.entering_name)
    await callback.message.answer(
        "Тур и дата уже выбраны. Введите, пожалуйста, ваше имя (ФИО):",
        reply_markup=ReplyKeyboardRemove(),
    )
    await callback.answer()


@router.message(F.text == "✅ Забронировать")
@router.message(F.text.lower().in_({"забронировать", "бронь", "оставить заявку", "хочу забронировать", "оформить заявку"}))
async def start_booking(message: Message, state: FSMContext, pool) -> None:
    """
    Старт сценария бронирования из главного меню.
    Шаг 1: выбор тура.
    """
    await state.clear()
    tours_repo = ToursRepository(pool)
    tours = await tours_repo.get_all(active_only=True)
    if not tours:
        await message.answer(
            "Сейчас нет доступных туров для бронирования. Попробуйте позже или напишите нам в разделе «Контакты».",
            reply_markup=get_main_menu_keyboard(),
        )
        return
    await state.set_state(BookingStates.choosing_tour)
    await message.answer(
        "Какой тур вы хотите забронировать?",
        reply_markup=get_main_menu_keyboard(),
    )
    await message.answer(
        "Выберите тур:",
        reply_markup=tours_list_keyboard(tours),
    )


@router.callback_query(BookingStates.choosing_tour, F.data.startswith("tour_"))
async def booking_choose_tour(callback: CallbackQuery, state: FSMContext, pool) -> None:
    """
    Пользователь выбрал тур в рамках сценария бронирования.
    Шаг 2: выбор даты (списком).
    """
    tour_id = int(callback.data.split("_")[1])
    dates_repo = TourDatesRepository(pool)
    tours_repo = ToursRepository(pool)
    tour = await tours_repo.get_by_id(tour_id)
    if not tour:
        await callback.answer("Тур не найден.")
        return
    dates = await dates_repo.get_visible_by_tour(tour_id)
    if not dates:
        await callback.answer("Для этого тура пока нет доступных дат.")
        return
    await state.update_data(tour_id=tour_id)
    await state.set_state(BookingStates.choosing_date)
    tour_name = tour["name"]
    await callback.message.answer(
        f"Вы выбрали тур: <b>{tour_name}</b>.\nТеперь выберите дату:", reply_markup=get_main_menu_keyboard()
    )
    await callback.message.answer(
        "Доступные даты:",
        reply_markup=dates_list_keyboard(dates, {tour_id: tour_name}),
    )
    await callback.answer()


@router.callback_query(BookingStates.choosing_date, F.data.startswith("seldate_"))
async def booking_choose_date(callback: CallbackQuery, state: FSMContext, pool) -> None:
    """
    Пользователь выбрал дату в рамках сценария бронирования.
    Шаг 3: запрос имени.
    """
    date_id = int(callback.data.split("_")[1])
    dates_repo = TourDatesRepository(pool)
    date_row = await dates_repo.get_by_id(date_id)
    if not date_row:
        await callback.answer("Дата недоступна.")
        return
    await state.update_data(date_id=date_id)
    await state.set_state(BookingStates.entering_name)
    dt = date_row["date_start"]
    date_str = dt.strftime("%d.%m.%Y") if hasattr(dt, "strftime") else str(dt)[:10]
    await callback.message.answer(
        f"Вы выбрали дату: <b>{date_str}</b>.\n\nВведите, пожалуйста, ваше имя:", reply_markup=ReplyKeyboardRemove()
    )
    await callback.answer()


def _normalize_phone(raw: str) -> str:
    """Оставляем только цифры."""
    return "".join(c for c in raw if c.isdigit())


def _is_valid_phone(phone: str) -> bool:
    """11 цифр, первая 7 или 8 (без плюса). Пример: 79188887766."""
    digits = _normalize_phone(phone)
    if len(digits) != 11:
        return False
    return digits[0] in ("7", "8")


@router.message(BookingStates.entering_name)
async def booking_enter_name(message: Message, state: FSMContext) -> None:
    """
    Шаг 4: сохранение имени, запрос телефона.
    """
    name = message.text.strip()
    await state.update_data(name=name)
    await state.set_state(BookingStates.entering_phone)
    await message.answer(
        "Отправьте номер телефона: кнопкой «Отправить контакт» или введите вручную.\n\n"
        "Формат: 11 цифр, начинается с 7 или 8. Пример: 79188887766",
        reply_markup=_phone_keyboard(),
    )


@router.message(BookingStates.entering_phone)
async def booking_enter_phone(message: Message, state: FSMContext) -> None:
    """
    Шаг 5: телефон — через контакт (без проверки) или текст (11 цифр, 7 или 8).
    """
    phone = None
    if message.contact and message.contact.phone_number:
        phone = message.contact.phone_number
    elif message.text:
        raw = message.text.strip()
        digits = _normalize_phone(raw)
        if not _is_valid_phone(digits):
            await message.answer(
                "Нужен номер из 11 цифр, начинающийся с 7 или 8. Пример: 79188887766",
                reply_markup=_phone_keyboard(),
            )
            return
        phone = digits
    if not phone:
        await message.answer("Не удалось распознать номер. Повторите, пожалуйста.", reply_markup=_phone_keyboard())
        return
    await state.update_data(phone=phone)
    await state.set_state(BookingStates.entering_people_count)
    await message.answer(
        "На сколько человек оформить заявку? Введите число (например, 2).",
        reply_markup=ReplyKeyboardRemove(),
    )


def _confirmation_kb() -> InlineKeyboardMarkup:
    """Клавиатура подтверждения заявки."""
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [
                InlineKeyboardButton(text="✅ Подтвердить", callback_data="confirm_booking", style="success"),
                InlineKeyboardButton(text="❌ Отменить", callback_data="cancel_booking", style="danger"),
            ]
        ]
    )


def _confirmation_text(name: str, phone: str, people_count: int) -> str:
    """Текст экрана подтверждения заявки."""
    return (
        "Пожалуйста, подтвердите заявку:\n\n"
        f"Имя: {name}\n"
        f"Телефон: {phone}\n"
        f"Количество человек: {people_count}\n\n"
        "Заявка — это запрос на бронь. Окончательное подтверждение места — после оплаты."
    )


@router.message(BookingStates.entering_people_count)
async def booking_enter_people_count(message: Message, state: FSMContext, pool) -> None:
    """
    Шаг 6: количество человек. Проверяем, что на дату хватает мест; иначе предлагаем забронировать доступное число или отменить.
    """
    try:
        people_count = int(message.text.strip())
        if people_count <= 0:
            raise ValueError
    except Exception:
        await message.answer("Введите положительное число — количество человек (например: 1, 2, 3).")
        return

    data = await state.get_data()
    date_id = data.get("date_id")
    if not date_id:
        await message.answer("Ошибка: дата не выбрана. Начните бронирование заново из меню.", reply_markup=get_main_menu_keyboard())
        await state.clear()
        return

    dates_repo = TourDatesRepository(pool)
    date_row = await dates_repo.get_by_id(date_id)
    if not date_row:
        await message.answer("Эта дата больше недоступна. Начните бронирование заново.", reply_markup=get_main_menu_keyboard())
        await state.clear()
        return

    free_slots = date_row["total_slots"] - date_row["confirmed_slots"]
    if people_count > free_slots:
        word = "место" if free_slots == 1 else "мест" if free_slots < 5 else "мест"
        text = (
            f"На эту дату осталось только <b>{free_slots}</b> {word}. Вы запросили {people_count}.\n\n"
            "Выберите: забронировать на доступное количество мест или отменить бронирование."
        )
        buttons = [
            InlineKeyboardButton(
                text=f"✅ Забронировать {free_slots} {word}" if free_slots == 1 else f"✅ Забронировать {free_slots} мест",
                callback_data=f"adjust_people_{free_slots}",
                style="success",
            ),
            InlineKeyboardButton(text="❌ Отменить бронирование", callback_data="cancel_booking_flow", style="danger"),
        ]
        await message.answer(text, reply_markup=InlineKeyboardMarkup(inline_keyboard=[buttons]))
        return

    await state.update_data(people_count=people_count)
    data = await state.get_data()
    name = data.get("name")
    phone = data.get("phone")
    await state.set_state(BookingStates.confirming_request)
    await message.answer(
        _confirmation_text(name, phone, people_count),
        reply_markup=_confirmation_kb(),
    )


@router.callback_query(BookingStates.entering_people_count, F.data.startswith("adjust_people_"))
async def booking_adjust_people(callback: CallbackQuery, state: FSMContext) -> None:
    """Пользователь выбрал «Забронировать N мест» — подставляем N и показываем подтверждение."""
    try:
        n = int(callback.data.split("_")[2])
    except (IndexError, ValueError):
        await callback.answer("Ошибка.")
        return
    if n <= 0:
        await callback.answer("Неверное количество.")
        return
    await state.update_data(people_count=n)
    await state.set_state(BookingStates.confirming_request)
    data = await state.get_data()
    name = data.get("name")
    phone = data.get("phone")
    await callback.message.edit_text(
        _confirmation_text(name, phone, n),
        reply_markup=_confirmation_kb(),
    )
    await callback.answer()


@router.callback_query(F.data == "cancel_booking_flow")
async def booking_cancel_flow(callback: CallbackQuery, state: FSMContext) -> None:
    """Отмена бронирования из любого шага (например, когда не хватает мест)."""
    await state.clear()
    try:
        await callback.message.edit_text("Бронирование отменено.")
    except Exception:
        pass
    await callback.message.answer("Выберите действие в меню:", reply_markup=get_main_menu_keyboard())
    await callback.answer()


@router.callback_query(BookingStates.confirming_request, F.data == "confirm_booking")
async def booking_confirm(callback: CallbackQuery, state: FSMContext, pool) -> None:
    """
    Создание заявки в БД (3.8) со статусом PENDING_PAYMENT. Проверяем наличие мест перед сохранением.
    """
    data = await state.get_data()
    tour_id = data.get("tour_id")
    date_id = data.get("date_id")
    name = data.get("name")
    phone = data.get("phone")
    people_count = data.get("people_count")

    if not all([tour_id, date_id, name, phone, people_count]):
        await callback.answer("Не хватает данных заявки. Начните бронирование заново из меню «Забронировать».", show_alert=True)
        await state.clear()
        return

    dates_repo = TourDatesRepository(pool)
    date_row = await dates_repo.get_by_id(date_id)
    if not date_row:
        await callback.answer("Эта дата больше недоступна.", show_alert=True)
        await state.clear()
        return
    free_slots = date_row["total_slots"] - date_row["confirmed_slots"]
    if people_count > free_slots:
        await callback.answer(
            f"К сожалению, на эту дату осталось только {free_slots} мест. Начните бронирование заново.",
            show_alert=True,
        )
        await state.clear()
        await callback.message.edit_text("Недостаточно мест на выбранную дату. Выберите другую дату или тур из меню.")
        await callback.message.answer(reply_markup=get_main_menu_keyboard())
        return

    bookings_repo = BookingsRepository(pool)
    users_repo = UsersRepository(pool)

    # Сохраняем/обновляем пользователя
    chat_id = callback.from_user.id
    await users_repo.get_or_create(chat_id=chat_id, name=name, phone=phone)

    booking = await bookings_repo.create(
        tour_id=tour_id,
        tour_date_id=date_id,
        user_name=name,
        phone=phone,
        people_count=people_count,
        status="PENDING_PAYMENT",
        chat_id=chat_id,
    )

    await state.clear()

    # Итоговое сообщение пользователю (5.2: ясное объяснение)
    await callback.message.edit_text(
        "🎉 Ваша заявка принята!\n\n"
        "Мы свяжемся с вами для согласования и оплаты.\n\n"
        "Важно: заявка — это запрос на бронь; место будет окончательно закреплено после оплаты."
    )
    # Меню снова видно — не пропадает после бронирования
    await callback.message.answer("Выберите действие в меню:", reply_markup=get_main_menu_keyboard())
    await callback.answer()

    # 3.9 — уведомление Снежане в личку
    settings = get_settings()
    if settings.ADMIN_CHAT_ID:
        tours_repo = ToursRepository(pool)
        dates_repo = TourDatesRepository(pool)
        tour = await tours_repo.get_by_id(tour_id)
        date_row = await dates_repo.get_by_id(date_id)
        tour_name = tour["name"] if tour else "—"
        dt = date_row["date_start"] if date_row else None
        date_str = dt.strftime("%d.%m.%Y") if dt and hasattr(dt, "strftime") else "—"
        admin_text = (
            "📩 <b>Новая заявка</b>\n\n"
            f"Тур: {tour_name}\n"
            f"Дата: {date_str}\n"
            f"Человек: {people_count}\n"
            f"Имя: {name}\n"
            f"Телефон: {phone}"
        )
        try:
            await callback.bot.send_message(
                settings.ADMIN_CHAT_ID,
                admin_text,
                reply_markup=admin_booking_keyboard(booking["id"]),
            )
        except Exception as e:
            logger.warning("Failed to notify admin: %s", e)


@router.callback_query(BookingStates.confirming_request, F.data == "cancel_booking")
async def booking_cancel(callback: CallbackQuery, state: FSMContext) -> None:
    """
    Пользователь отменил заявку на этапе подтверждения.
    """
    await state.clear()
    await callback.message.edit_text("Заявка отменена.")
    await callback.answer()


# ----- 3.10: обработка «Оплачено» / «Отменить» из уведомления админу -----


@router.callback_query(F.data.regexp(r"^pay_\d+$"))
async def admin_confirm_paid(callback: CallbackQuery, pool) -> None:
    """
    Админ нажал «Отметить как оплачено»: статус CONFIRMED, +people_count к confirmed_slots, уведомление клиенту.
    """
    settings = get_settings()
    if callback.from_user.id != settings.ADMIN_CHAT_ID:
        await callback.answer("Доступно только администратору.")
        return
    booking_id = int(callback.data.split("_")[1])
    bookings_repo = BookingsRepository(pool)
    dates_repo = TourDatesRepository(pool)
    booking = await bookings_repo.get_by_id(booking_id)
    if not booking:
        await callback.answer("Заявка не найдена.")
        return
    if booking["status"] == "CONFIRMED":
        await callback.answer("Заявка уже отмечена как оплаченная.")
        return
    people_count = booking.get("people_count", 1)
    await bookings_repo.update_status(booking_id, "CONFIRMED")
    await dates_repo.increment_confirmed_slots(booking["tour_date_id"], people_count)
    try:
        await callback.message.edit_reply_markup(reply_markup=None)
        await callback.message.answer("✅ Заявка отмечена как оплаченная.")
    except Exception:
        pass
    chat_id = booking.get("chat_id")
    if chat_id:
        try:
            await callback.bot.send_message(
                chat_id,
                "✅ Ваша бронь подтверждена после оплаты. Хорошей поездки!",
            )
        except Exception as e:
            logger.warning("Failed to notify user (paid): %s", e)
    await callback.answer()


@router.callback_query(F.data.regexp(r"^cancel_\d+$"))
async def admin_cancel_booking(callback: CallbackQuery, pool) -> None:
    """
    Админ нажал «Отменить заявку»: статус CANCELED; если была CONFIRMED — уменьшаем confirmed_slots.
    Уведомление клиенту.
    """
    settings = get_settings()
    if callback.from_user.id != settings.ADMIN_CHAT_ID:
        await callback.answer("Доступно только администратору.")
        return
    booking_id = int(callback.data.split("_")[1])
    bookings_repo = BookingsRepository(pool)
    dates_repo = TourDatesRepository(pool)
    booking = await bookings_repo.get_by_id(booking_id)
    if not booking:
        await callback.answer("Заявка не найдена.")
        return
    was_confirmed = booking["status"] == "CONFIRMED"
    await bookings_repo.update_status(booking_id, "CANCELED")
    if was_confirmed:
        people_count = booking.get("people_count", 1)
        await dates_repo.increment_confirmed_slots(booking["tour_date_id"], -people_count)
    try:
        await callback.message.edit_reply_markup(reply_markup=None)
        await callback.message.answer("🗑 Заявка отменена.")
    except Exception:
        pass
    chat_id = booking.get("chat_id")
    if chat_id:
        try:
            await callback.bot.send_message(
                chat_id,
                "К сожалению, ваша заявка была отменена. Если вопрос остаётся актуальным — оформите заявку заново или свяжитесь с нами.",
            )
        except Exception as e:
            logger.warning("Failed to notify user (cancel): %s", e)
    await callback.answer()

