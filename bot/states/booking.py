"""Состояния FSM для сценария бронирования тура."""
from aiogram.fsm.state import State, StatesGroup


class BookingStates(StatesGroup):
    choosing_tour = State()
    choosing_date = State()
    entering_name = State()
    entering_phone = State()
    entering_people_count = State()
    confirming_request = State()

