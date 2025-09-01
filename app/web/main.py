from fastapi import FastAPI, Request, Depends, HTTPException, Form, Query
from fastapi.responses import HTMLResponse, RedirectResponse
from fastapi.staticfiles import StaticFiles
from fastapi.templating import Jinja2Templates
from sqlalchemy.ext.asyncio import AsyncSession
from datetime import date, timedelta, datetime
from typing import AsyncGenerator
from typing import Optional
from enum import Enum

import os
from dotenv import load_dotenv

from app.database import models
from app.database.connection import async_session
from app.database.requests import get_user, get_tasks, get_task_by_id, update_task, delete_task, create_task


load_dotenv()

WEB_URL = os.getenv("WEB_URL", "http://localhost:8080")

app = FastAPI(
    title="Life Calendar Web",
    servers=[{"url": WEB_URL, "description": "Production server"}]
)
app.mount("/static", StaticFiles(directory="app/web/static"), name="static")
templates = Jinja2Templates(directory="app/web/templates")

class PriorityType(str, Enum):
    HARD = "HARD"
    NORMAL = "NORMAL"
    EASY = "EASY"

async def get_db() -> AsyncGenerator[AsyncSession, None]:
    async with async_session() as session:
        yield session

@app.get("/", response_class=HTMLResponse)
async def read_root(
    request: Request,
    tg_id: int = Query(None),
    db: AsyncSession = Depends(get_db)
):
    if not tg_id:
        return templates.TemplateResponse("index.html", {"request": request})
    
    user = await get_user(tg_id, db)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    tasks = await get_tasks(tg_id, db)
    
    return templates.TemplateResponse(
        "dashboard.html",
        {
            "request": request,
            "user": user,
            "tasks": tasks,
            "today": date.today()
        }
    )

@app.get("/create-task", response_class=HTMLResponse)
async def create_task_page(
    request: Request,
    tg_id: int = Query(..., alias="tg_id"),
    db: AsyncSession = Depends(get_db)
):
    user = await get_user(tg_id, db)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    return templates.TemplateResponse(
        "create_task.html",
        {
            "request": request,
            "tg_id": tg_id
        }
    )

@app.post("/create-task")
async def create_task_endpoint(
    tg_id: int = Form(...),
    title: str = Form(...),
    priority: PriorityType = Form(...),
    start_date: str = Form(...),  # Принимаем как строку
    end_date: str = Form(...),    # Принимаем как строку
    note: Optional[str] = Form(None),
    repeat_days: Optional[str] = Form(None),  # Принимаем как строку
    db: AsyncSession = Depends(get_db)
):
    try:
        # Преобразуем даты из формата YYYY-MM-DD (HTML5 date input)
        start_date_obj = datetime.strptime(start_date, "%Y-%m-%d").date()
        end_date_obj = datetime.strptime(end_date, "%Y-%m-%d").date()
        
        # Обрабатываем repeat_days
        repeat_days_int = int(repeat_days) if repeat_days and repeat_days.isdigit() else None
        
        if start_date_obj > end_date_obj:
            raise HTTPException(status_code=400, detail="Дата начала не может быть позже даты окончания")
        
        task = await create_task(
            tg_id=tg_id,
            title=title,
            priority=priority,
            start_date=start_date_obj,
            end_date=end_date_obj,
            note=note,
            repeat_days=repeat_days_int,
            session=db
        )
        
        if task:
            return RedirectResponse(url=f"/?tg_id={tg_id}", status_code=303)
        else:
            raise HTTPException(status_code=500, detail="Ошибка при создании задачи")
            
    except ValueError as e:
        raise HTTPException(status_code=400, detail=f"Неверный формат данных: {str(e)}")

@app.get("/life-calendar", response_class=HTMLResponse)
async def life_calendar_page(
    request: Request,
    tg_id: int = Query(..., alias="tg_id"),
    unit: str = Query("Г", alias="unit"),
    db: AsyncSession = Depends(get_db)
):
    user = await get_user(tg_id, db)
    if not user:
        raise HTTPException(status_code=404, detail="User not found")
    
    start_date = user.birth_date
    end_date = start_date + timedelta(days=365*100)
    tasks = await get_tasks(tg_id, db)
    
    periods = await calculate_life_periods(start_date, end_date, unit)
    calendar_text = await generate_life_symbols(periods, tasks)
    
    return templates.TemplateResponse(
        "life_calendar.html",
        {
            "request": request,
            "user": user,
            "calendar_text": calendar_text,
            "unit": unit,
            "start_date": start_date.strftime("%d.%m.%Y"),
            "end_date": end_date.strftime("%d.%m.%Y")
        }
    )

@app.post("/complete-task/{task_id}")
async def complete_task(
    task_id: int,
    db: AsyncSession = Depends(get_db)
):
    task = await get_task_by_id(task_id, db)
    if not task:
        raise HTTPException(status_code=404, detail="Task not found")
    
    await update_task(
        task_id,
        {"completed_date": date.today()},
        db
    )
    
    if task.repeat_days and task.repeat_days > 0:
        new_start = task.start_date + timedelta(days=task.repeat_days)
        new_end = task.end_date + timedelta(days=task.repeat_days)
        
        new_task = models.Task(
            user_id=task.user_id,
            title=task.title,
            priority=task.priority,
            repeat_days=task.repeat_days,
            start_date=new_start,
            end_date=new_end,
            note=task.note
        )
        db.add(new_task)
        await db.commit()
    
    return {"status": "success"}

@app.delete("/delete-task/{task_id}")
async def delete_task_endpoint(
    task_id: int,
    db: AsyncSession = Depends(get_db)
):
    success = await delete_task(task_id, db)
    if not success:
        raise HTTPException(status_code=404, detail="Task not found")
    return {"status": "success"}

async def calculate_life_periods(start_date: date, end_date: date, unit: str) -> list:
    if start_date > end_date:
        start_date, end_date = end_date, start_date
        
    delta_map = {
        "Д": timedelta(days=1),
        "Н": timedelta(weeks=1),
        "М": timedelta(days=30),
        "Г": timedelta(days=365)}
    
    periods = []
    current_date = start_date
    delta = delta_map.get(unit, delta_map["Г"])
    
    while current_date <= end_date:
        period_end = min(current_date + delta - timedelta(days=1), end_date)
        periods.append((current_date, period_end))
        current_date = period_end + timedelta(days=1)
        
    return periods

async def generate_life_symbols(periods: list, events: list) -> str:
    today = date.today()
    symbols = []
    
    for start, end in periods:
        has_event = any(
            (start <= event.start_date <= end) or 
            (start <= event.end_date <= end) or 
            (event.start_date <= start and end <= event.end_date)
            for event in events
        )
        
        if end < today:
            symbol = "=" if has_event else "."
        else:
            symbol = "*" if has_event else "#"
        
        symbols.append(symbol)
    
    return " ".join(symbols)