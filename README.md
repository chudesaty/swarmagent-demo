# SwarmAgent Demo (Streamlit)

Мини‑веб‑демо для поиска синергий/дубликатов/конфликтов между задачами команд.
Интерфейс на русском. Данные — из CSV (`Airtable jsons/`).

## Что в репозитории
- `demo_app/` — приложение Streamlit (основной файл: `demo_app/app.py`)
- `Airtable jsons/` — демо‑данные CSV

## Локальный запуск
```bash
cd demo_app
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

## Деплой в Streamlit Community Cloud
- Main file path: `demo_app/app.py`
- Python version: 3.11+
- Requirements file: `demo_app/requirements.txt`

## Примечания
- В демо используются предрасчитанные матчи из CSV.
- Действия создают записи в CSV; на облачном хостинге это может быть эфемерно.
- Без секретов/ключей; для будущих интеграций см. `demo_app/SECURITY.md`.
