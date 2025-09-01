from aiogram.types import InlineKeyboardButton, InlineKeyboardMarkup
import os
from dotenv import load_dotenv

load_dotenv()

WEB_URL = os.getenv("WEB_URL", "http://localhost:8000")


kay_manu_dates = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="Изменить: Часавой пояс", callback_data="btn_dates_timezone")], 
    [InlineKeyboardButton(text="Изменить: Дата рождения", callback_data="btn_dates_birth_date")],
    [InlineKeyboardButton(text="Вернутся обратно", callback_data='btn_dates_back')]],
    input_field_placeholder = "Выберете пункт")


kay_manu = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="Открыть веб версию", url=WEB_URL)],
    [InlineKeyboardButton(text="Создать ивент", callback_data="btn_events_create")],
    [InlineKeyboardButton(text="Доска жизни", callback_data="btn_manu_life_calendar")], 
    [InlineKeyboardButton(text="Управления данными", callback_data="btn_manu_dates")]],
    input_field_placeholder = "Выберете пункт")


kay_life_calendar = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="100 Лет", callback_data="btn_life_calendar_year")],
    [InlineKeyboardButton(text="Ближайшый Месец", callback_data="btn_life_calendar_month")],
    [InlineKeyboardButton(text="Ближайшый Неделя", callback_data="btn_life_calendar_week")],
    [InlineKeyboardButton(text="Ближайшый День", callback_data="btn_life_calendar_day")]],
    input_field_placeholder = "Выберете пункт или ведите свой диопазон")


kay_life_calendar_review = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="Создать ивент", callback_data="btn_events_create")],
    [InlineKeyboardButton(text="Вернутся назад", callback_data="btn_life_calendar_review_back")]],
    input_field_placeholder = "Выберете пункт")


kay_events = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="Выполнить", callback_data="btn_events_completed")],
    [InlineKeyboardButton(text="Изменить", callback_data="btn_events_edit")],
    [InlineKeyboardButton(text="Удалить", callback_data="btn_events_delete")]],
    input_field_placeholder = "Выберете пункт")

async def get_event_keyboard(event_id: int) -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[
            [InlineKeyboardButton(text="Выполнить", callback_data=f"btn_events_completed_{event_id}")],
            [InlineKeyboardButton(text="Удалить", callback_data=f"btn_events_delete_{event_id}")]
        ]
    )

kay_birth_date = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="Вернутся обратно", callback_data='btn_birth_date_back')]],
    input_field_placeholder = "Введите дату рождения")


kay_priority = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="Не важно", callback_data="btn_priority_easy")],
    [InlineKeyboardButton(text="Важнол", callback_data="btn_priority_normal")],
    [InlineKeyboardButton(text="Срочно", callback_data="btn_priority_hard")],
    [InlineKeyboardButton(text="Вернутся обратно", callback_data='btn_priority_back')]],
    input_field_placeholder = "Выберете пункт")

kay_reminder_time = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="Не нужно", callback_data="btn_reminder_time_skip")],
    [InlineKeyboardButton(text="Вернутся обратно", callback_data='btn_reminder_time_back')]],
    input_field_placeholder = "Выберете пункт или ведите свой значения")


kay_repeat_days = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="Не нужно", callback_data="btn_repeat_days_skip")],
    [InlineKeyboardButton(text="Вернутся обратно", callback_data='btn_repeat_days_back')]],
    input_field_placeholder = "Выберете пункт или ведите свой значения")

kay_start_date = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="Вернутся обратно", callback_data='btn_start_date_back')]],
    input_field_placeholder = "Выберете пункт или ведите свой значения")


kay_end_date = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="Не нужно", callback_data="btn_end_date_skip")],
    [InlineKeyboardButton(text="Вернутся обратно", callback_data='btn_end_date_back')]],
    input_field_placeholder = "Выберете пункт или ведите свой значения")


kay_node = InlineKeyboardMarkup(inline_keyboard=[
    [InlineKeyboardButton(text="Не нужно", callback_data="btn_node_skip")],
    [InlineKeyboardButton(text="Вернутся обратно", callback_data='btn_node_back')]],
    input_field_placeholder = "Выберете пункт или ведите свой значения")