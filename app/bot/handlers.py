from aiogram import Router, F
from aiogram.filters import CommandStart, Command
from aiogram.types import Message, CallbackQuery, User, location
from aiogram.fsm.state import StatesGroup, State
from aiogram.fsm.context import FSMContext
import app.bot.keyboards as kb
import app.database.requests as rq
from datetime import datetime, date, timedelta, time
from app.database.models import PriorityType, Task
from typing import Any
from aiogram.exceptions import TelegramBadRequest
import re

router = Router()

class EventEditing(StatesGroup):
    editing = State()

class Event(StatesGroup):
    start_date=State()
    priority=State()
    title=State()
    end_date=State()
    repeat_days=State()
    reminder_datetime=State()
    note=State()

class LifeCalendar(StatesGroup):
    review = State()
    generation = State()

class Form(StatesGroup):
    timezone = State()
    birth_date = State()

class Reg(StatesGroup):
    birth_date = State()
    timezone = State()

# Команда Start
@router.message(CommandStart())
async def command_start(message: Message, state: FSMContext):
    if await rq.get_user(message.from_user.id):
        await start_menu(message, state)
    else:
        await message.answer(f"Привет {message.from_user.first_name} {"" if message.from_user.last_name==None else message.from_user.last_name}, нужно пройти короткую регистрацию прежде чем начнем.")
        await start_reg_timezone(message, state) 


async def start_menu(message: Message, state: FSMContext):
    state.clear()
    await message.answer(f"Меню ваш ID: {message.from_user.id}", reply_markup=kb.kay_manu)

# Регистрация
# Ввод часового пояса
async def start_reg_timezone(message: Message, state: FSMContext):
    await state.set_state(Reg.timezone)
    await message.answer(f"Введите свой часовой пояс види разници с Москвой числом (например, -7)")

@router.message(Reg.timezone)
async def input_reg_timezone(message: Message,  state: FSMContext):
    try:
        timezone = int(message.text)+3
        if -12 <= timezone <= 14:
            await state.update_data(timezone=timezone)
            await start_reg_birth_date(message, state)
        else:
            raise Exception
    except Exception:
        await message.answer("Введите правельно")

# Ввод даты рождения
async def start_reg_birth_date(message: Message, state: FSMContext):
        await state.set_state(Reg.birth_date)
        await message.answer("Введите дату рождения в формате: ДД.ММ.ГГГГ (например, 01.01.2000)", reply_markup=kb.kay_birth_date)

@router.message(Reg.birth_date)
async def input_reg_birth_date(message: Message, state: FSMContext):
    try:
        birth_date = datetime.strptime(message.text, "%d.%m.%Y").date()
        await state.update_data(birth_date=birth_date)
        await create_user(message.from_user.id, state)
        await message.answer(f"Мы успешно прошли регистрацию, поздравляю!!!\nРекомендую примуществено пользоватся веб версией")
        await start_menu(message, state)
    except Exception as e:
        print(e)
        await message.answer("Некорректный формат даты! Введите дату в формате: ДД.ММ.ГГГГ (например, 01.01.2000)")

@router.callback_query(Reg.birth_date, F.data == "btn_birth_date_back")
async def back_reg_birth_date(callback: CallbackQuery, state: FSMContext):
    await callback.answer("Вы вернулись назад")
    await start_reg_timezone(callback.message, state)

# Спомогательный функций регистраций
# Создания запеси в БД
async def create_user(user_id, state):
    data = await state.get_data()
    await rq.create_user(
        tg_id = user_id,
        timezone=data.get("timezone"),
        birth_date=data.get("birth_date"))

# Отоборажения календаря жизни
@router.callback_query(F.data == "btn_manu_life_calendar")
async def start_life_calendar(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    await state.set_state(LifeCalendar.generation)
    await callback.message.answer(
        "Выберите вариант отображения или введите в формате:\n"
        "ДД.ММ.ГГГГ-ДД.ММ.ГГГГ Д/Н/М/Г\n"
        "Пример: 01.01.2000-01.01.2100 Г",
        reply_markup=kb.kay_life_calendar)
    
@router.callback_query(LifeCalendar.generation, F.data.in_([
    "btn_life_calendar_year",
    "btn_life_calendar_month",
    "btn_life_calendar_week",
    "btn_life_calendar_day"
]))
async def input_life_periods(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    user = await rq.get_user(callback.from_user.id)
    today = date.today()
    
    config = {
        "btn_life_calendar_year": ("Г", user.birth_date, user.birth_date + timedelta(days=365*100)),
        "btn_life_calendar_month": ("М", today - timedelta(days=180), today + timedelta(days=180)),
        "btn_life_calendar_week": ("Н", today - timedelta(days=60), today + timedelta(days=60)),
        "btn_life_calendar_day": ("Д", today - timedelta(days=14), today + timedelta(days=14))
    }
    
    unit, start_date, end_date = config[callback.data]
    periods = await calculate_life_periods(start_date, end_date, unit)
    
    # Получаем события из БД как список объектов Task
    events = await rq.get_tasks(callback.from_user.id)
    events_with_dates = [task for task in events if hasattr(task, 'start_date')]
    
    message_text, keyboard = await generate_life_symbols(periods, events_with_dates)
    await callback.message.answer(message_text, reply_markup=keyboard)
    
    # Отправляем детали для каждого события в периоде
    for event in events_with_dates:
        # Проверяем, что событие входит в отображаемый период
        if any(start <= event.start_date <= end or start <= event.end_date <= end for _, (start, end) in periods):
            await send_event_details(event, callback.message)

@router.message(LifeCalendar.generation)
async def input_life_periods(message: Message, state: FSMContext):
    try:
        user = await rq.get_user(message.from_user.id)
        match = re.fullmatch(
            r'(\d{2}\.\d{2}\.\d{4})-(\d{2}\.\d{2}\.\d{4})\s*([ДНМГ])',
            message.text.strip()
        )
        if not match:
            raise ValueError
        
        start = datetime.strptime(match.group(1), "%d.%m.%Y").date()
        start = max(start, user.birth_date)
        end = datetime.strptime(match.group(2), "%d.%m.%Y").date()
        end = min(end, user.birth_date + timedelta(days=365*200))
        unit = match.group(3).upper()
        
        # Получаем события из БД как список объектов Task
        events = await rq.get_tasks(message.from_user.id)
        events_with_dates = [task for task in events if hasattr(task, 'start_date')]
        
        periods = await calculate_life_periods(start, end, unit)
        message_text, keyboard = await generate_life_symbols(periods, events_with_dates)
        await message.answer(message_text, reply_markup=keyboard)
        
        # Отправляем детали для каждого события в периоде
        for event in events_with_dates:
            # Проверяем, что событие входит в указанный период
            if start <= event.start_date <= end or start <= event.end_date <= end:
                await send_event_details(event, message)
        
    except Exception:
        await message.answer(
            "Некорректный формат. Введите:\n"
            "ДД.ММ.ГГГГ-ДД.ММ.ГГГГ Д/Н/М/Г\n"
            "Пример: 01.01.1990-01.01.2050 Г"
        )

# Спомогательный функций для отоборажения календаря жизни
async def calculate_life_periods(start_date: date, end_date: date, unit: str) -> list[tuple[str, tuple[date, date]]]:
    if start_date > end_date:
        start_date, end_date = end_date, start_date
        
    delta_map = {
        "Д": timedelta(days=1),
        "Н": timedelta(weeks=1),
        "М": timedelta(days=30),
        "Г": timedelta(days=365)}
    
    periods = []
    current_date = start_date
    delta = delta_map[unit]
    
    while current_date <= end_date:
        period_end = min(current_date + delta - timedelta(days=1), end_date)
        periods.append((unit, (current_date, period_end)))
        current_date = period_end + timedelta(days=1)
        
    return periods

async def generate_life_symbols(periods: list[tuple[str, tuple[date, date]]], events = None) -> tuple[str, Any]:
    events = events or []
    today = date.today()
    symbols = []
    # Словарь для хранения событий по последнему периоду
    period_events = {}
    
    if not periods:
        return "Нет данных для отображения", kb.kay_life_calendar_review
    
    unit = periods[0][0]
    unit_name = {"Д": "дни", "Н": "недели", "М": "месяцы", "Г": "годы"}.get(unit, "")
    
    # Собираем события по их последним периодам
    for event in events:
        event_start = event.start_date
        event_end = event.end_date
        event_title = event.title
        
        # Находим все периоды, которые пересекаются с событием
        event_periods = []
        for idx, (_, (period_start, period_end)) in enumerate(periods):
            # Проверяем пересечение периодов
            if (period_start <= event_end) and (period_end >= event_start):
                event_periods.append(idx)
        
        # Если есть пересекающиеся периоды, выбираем последний
        if event_periods:
            last_period_idx = max(event_periods)
            if last_period_idx not in period_events:
                period_events[last_period_idx] = []
            period_events[last_period_idx].append(event_title)
    
    # Формируем символы
    for idx, (_, (start, end)) in enumerate(periods):
        # Проверяем, есть ли событие в этом периоде
        has_event = False
        for event in events:
            event_start = event.start_date
            event_end = event.end_date
            if (start <= event_start <= end) or (start <= event_end <= end) or (event_start <= start and end <= event_end):
                has_event = True
                break
        
        # Выбираем символ в зависимости от времени
        if end < today:
            symbol = "=" if has_event else "."
        else:
            symbol = "*" if has_event else "#"
        
        # Добавляем названия событий для этого периода (если есть)
        if idx in period_events:
            event_names = ", ".join(period_events[idx])
            symbol += f"({event_names})"
        
        symbols.append(symbol)
    
    message_text = (
        f"📅 Календарь жизни ({unit_name}):\n"
        f"Период: {periods[0][1][0].strftime('%d.%m.%Y')} - {periods[-1][1][1].strftime('%d.%m.%Y')}\n\n"
        f"{' '.join(symbols)}\n\n"
        f". - прошлое | # - будущее\n"
        f"= - событие в прошлом | * - событие в будущем\n"
        f"Названия событий отображаются в конце периода события"
    )
    
    return message_text, kb.kay_life_calendar_review

async def send_event_details(event, message: Message):
    # Форматируем даты
    start_date = event.start_date.strftime("%d.%m.%Y")
    end_date = event.end_date.strftime("%d.%m.%Y")
    
    # Формируем текст сообщения
    message_text = (
        f"🎯 Название: {event.title}\n\n"
        f"📝 Описание:\n{event.note or 'Без описания'}\n"
        f"📅 Период: {start_date} - {end_date}\n"
        f"🏷️ Приоритет: {event.priority.name}\n"
    )
    
    # Добавляем информацию о повторении, если есть
    if event.repeat_days:
        message_text += f"🔁 Повторение: каждые {event.repeat_days} дней\n"
    
    if event.completed_date:
        message_text += f"✅ ВЫПОЛНЕНО: {event.completed_date}\n"
    # Отправляем сообщение через переданный объект Message
    await message.answer(
        text=message_text,
        reply_markup=await kb.get_event_keyboard(event.id)
    )

# Создание ивента
# Название ивента
@router.callback_query(F.data=="btn_events_create")
async def start_event_title(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    await state.set_state(Event.title)
    await callback.message.answer("Ведите названия задаче")

@router.message(Event.title)
async def input_event_title(message: Message, state: FSMContext):
    if len(message.text) == 64:
        await message.answer("Названия должно быть не дленей 64 символов")
    else:
        await state.update_data(title=message.text)
        await start_event_priority(message, state)

# Приоритет ивента
async def start_event_priority(message: Message, state: FSMContext):
    await state.set_state(Event.priority)
    await message.answer("Виберите приоритет", reply_markup=kb.kay_priority)

@router.callback_query(Event.priority, F.data.in_([
    "btn_priority_easy",
    "btn_priority_normal",
    "btn_priority_hard"]))
async def input_event_priority(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    config = {
        "btn_priority_easy": PriorityType.EASY,
        "btn_priority_normal": PriorityType.NORMAL,
        "btn_priority_hard": PriorityType.HARD}
    await state.update_data(priority=config[callback.data])
    await start_event_repeat_days(callback.message, state)

@router.callback_query(Event.priority, F.data == "btn_priority_back")
async def back_event_priority(callback: CallbackQuery, state: FSMContext):
    await callback.answer("Вы вернулись назад")
    await start_event_title(callback, state)

# Дни повторения
async def start_event_repeat_days(message: Message, state: FSMContext):
    await state.set_state(Event.repeat_days)
    await message.answer("Введите чериз какое количества дней после завершения повторять", reply_markup=kb.kay_repeat_days)

@router.message(Event.repeat_days)
async def input_event_repeat_days(message: Message, state: FSMContext):
    try:
        repeat_days =int(message.text)
        if 365*200 > repeat_days > 0:
            await state.update_data(repeat_days=repeat_days)
        else:
            raise Exception
        await start_event_start_datetime(message, state)
    except Exception:
        await message.answer("Введите число")

@router.callback_query(Event.repeat_days, F.data=="btn_repeat_days_skip")
async def skip_event_repeat_days(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    await state.update_data(repeat_days=None)
    await start_event_start_datetime(callback.message, state)

@router.callback_query(Event.repeat_days, F.data == "btn_repeat_days_back")
async def back_event_repeat_days(callback: CallbackQuery, state: FSMContext):
    await callback.answer("Вы вернулись назад")
    await start_event_priority(callback.message, state)

# Начало ивента
async def start_event_start_datetime(message: Message, state: FSMContext):
    await state.set_state(Event.start_date)
    await message.answer("Введите начало ивента в формате: ДД.ММ.ГГГГ (например, 01.01.2000)", reply_markup=kb.kay_start_date)

@router.message(Event.start_date)
async def input_event_start_date(message: Message, state: FSMContext):
    try:
        start_date = datetime.strptime(message.text, "%d.%m.%Y").date()
        await state.update_data(start_date=start_date)
        await start_event_end_date(message, state)
    except Exception:
        await message.answer("Некорректный формат даты! Введите дату в формате: ДД.ММ.ГГГГ (например, 01.01.2000)")

@router.callback_query(Event.start_date, F.data == "btn_start_date_back")
async def back_event_start_date(callback: CallbackQuery, state: FSMContext):
    await callback.answer("Вы вернулись назад")
    await start_event_repeat_days(callback.message, state)

#Канец ивента
async def start_event_end_date(message: Message, state: FSMContext):
    await state.set_state(Event.end_date)
    await message.answer("Введите конец ивента в формате: ДД.ММ.ГГГГ (например, 01.01.2000)", reply_markup=kb.kay_end_date)

@router.message(Event.end_date)
async def input_event_end_date(message: Message, state: FSMContext):
    try:
        end_date = datetime.strptime(message.text, "%d.%m.%Y").date()
        await state.update_data(end_date=end_date)
        await start_event_note(message, state)
    except Exception:
        await message.answer("Некорректный формат даты! Введите дату в формате: ДД.ММ.ГГГГ (например, 01.01.2000)")

@router.callback_query(Event.end_date, F.data=="btn_end_date_skip")
async def skip_event_end_date(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    data = await state.get_data()
    await state.update_data(end_date=data.get("start_date"))
    await start_event_note(callback.message, state)
    
@router.callback_query(Event.end_date, F.data == "btn_end_date_back")
async def back_event_end_date(callback: CallbackQuery, state: FSMContext):
    await callback.answer("Вы вернулись назад")
    await start_event_start_datetime(callback.message, state)

# Заметка ивента
async def start_event_note(message: Message, state: FSMContext):
    await state.set_state(Event.note)
    await message.answer("Вы можете сейчас заполнить заметку", reply_markup=kb.kay_node)

@router.message(Event.note)
async def input_event_note(message: Message, state: FSMContext):
    await state.update_data(note=message.text)
    await create_task(message.from_user.id, state)
    await message.answer("Успешно дабавлен ивент")
    await start_menu(message, state)

@router.callback_query(Event.note, F.data=="btn_node_skip")
async def skip_event_note(callback: CallbackQuery, state: FSMContext):
    await callback.answer()
    await create_task(callback.from_user.id, state)
    await callback.message.answer("Успешно дабавлен ивент")
    await start_menu(callback.message, state)
    
@router.callback_query(Event.note, F.data == "btn_node_back")
async def back_event_note(callback: CallbackQuery, state: FSMContext):
    await callback.answer("Вы вернулись назад")
    await start_event_end_date(callback.message, state)

# Спомогательный функций для cоздание ивента
# Создания запеси в БД
async def create_task(user_id, state):
    data = await state.get_data()
    await rq.create_task(
        tg_id=user_id,
        title=data.get("title"),
        priority=data.get("priority"),
        repeat_days=data.get("repeat_days"),
        start_date=data.get("start_date"),
        end_date=data.get("end_date"),
        note=data.get("note")
    )

@router.callback_query(F.data.startswith("btn_events_completed_"))
async def complete_event(callback: CallbackQuery):
    event_id = int(callback.data.split("_")[-1])
    event = await rq.get_task_by_id(event_id)
    await rq.update_task(event_id, completed_date=date.today())
    await callback.message.edit_text(
        text=callback.message.text + f"\n✅ ВЫПОЛНЕНО: {date.today()}",
        reply_markup=callback.message.reply_markup)

        
    # Создаем повторение если нужно
    if event.repeat_days and event.repeat_days > 0:
        new_start = event.start_date + timedelta(days=event.repeat_days)
        new_end = event.end_date + timedelta(days=event.repeat_days)
        
        new_task = await rq.create_task(
            tg_id=callback.from_user.id,
            title=event.title,
            priority=event.priority,
            repeat_days=event.repeat_days,
            start_date=new_start,
            end_date=new_end,
            note=event.note
        )
        
        if new_task:
            await callback.message.answer(
                f"🔄 Создана повторяющаяся задача: {new_start.strftime('%d.%m.%Y')} - {new_end.strftime('%d.%m.%Y')}"
            )
            events = await rq.get_tasks(callback.from_user.id)
            await send_event_details(events[-1], callback.message)
        await callback.answer("Событие отмечено как выполненное!")

@router.callback_query(F.data.startswith("btn_events_delete_"))
async def delete_event(callback: CallbackQuery):
    # Извлекаем ID события из callback data
    event_id = int(callback.data.split("_")[-1])
    
    # Выполняем удаление
    success = await rq.delete_task(event_id)
    
    if success:
        # Удаляем сообщение с информацией о событии
        await callback.message.delete()
        await callback.answer("Событие удалено!")
    else:
        await callback.answer("Ошибка при удалении события!")



@router.callback_query(F.data == "btn_manu_dates")
async def start_manu_dates(callback: CallbackQuery, state: State):
    await callback.answer()
    await callback.message.answer("Что бы вы хотели изменить", reply_markup=kb.kay_manu_dates)

@router.callback_query(F.data == "btn_dates_timezone")
async def start_manu_dates_timezone(callback: CallbackQuery, state: State):
    await callback.answer()
    await state.set_state(Form.timezone)
    await callback.message.answer(f"Введите свой часовой пояс види разници с Москвой числом (например, -7)")

@router.message(Form.timezone)
async def input_manu_dates_timezone(message: Message, state: State):
    try:
        timezone = int(message.text)+3
        if -12 <= timezone <= 14:
            await rq.update_user(message.from_user.id, timezone=timezone)
            await message.answer("Мы успешно поменяли часовой пояс")
            await start_menu(message, state)
        else:
            raise Exception
    except Exception:
        await message.answer("Введите правельно")
    
@router.callback_query(F.data == "btn_dates_birth_date")
async def start_manu_dates_birth_date(callback: CallbackQuery, state: State):
    await callback.answer()
    await state.set_state(Form.birth_date)
    await callback.message.answer("Введите дату рождения в формате: ДД.ММ.ГГГГ (например, 01.01.2000)")

@router.message(Form.birth_date)
async def input_manu_dates_birth_date(message: Message, state: State):
    try:
        birth_date = datetime.strptime(message.text, "%d.%m.%Y").date()
        await rq.update_user(message.from_user.id, birth_date=birth_date)
        await message.answer("Мы успешно поменяли дату рождения")
        await start_menu(message, state)
    except Exception:
        await message.answer("Некорректный формат даты! Введите дату в формате: ДД.ММ.ГГГГ (например, 01.01.2000)")


@router.callback_query(F.data == "btn_dates_back")
async def back_manu_dates(callback: CallbackQuery, state: State):
    await start_menu(callback.message, state)


@router.callback_query(F.data == "btn_life_calendar_review_back")
async def back_life_calendar_review(callback: CallbackQuery, state: State):
    await callback.answer()
    await start_menu(callback.message, state)