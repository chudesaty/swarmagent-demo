## SwarmAgent Demo (Streamlit)

Мини‑веб‑демо на базе ваших CSV из `Airtable jsons/`. Интерфейс на русском. Можно локально запустить или выкатить в Streamlit Community Cloud и делиться ссылкой.

### Что внутри
- Страницы: Inbox, Synergy, Risks, Cross, Overview, Match (Explain/Act)
- Строгие карточки матчей с A/B задачами, сигналами и действиями
- Действия `/act`: создают записи в `airtable_meetings.csv` и `airtable_adr_drafts.csv`, `dismiss` помечает матч в `airtable_matches_precomputed.csv`

### Локальный запуск
```bash
cd 05_projects/Swarm/demo_app
python -m venv .venv && source .venv/bin/activate
pip install -r requirements.txt
streamlit run app.py
```

Приложение ожидает папку данных рядом: `../Airtable jsons/`.

### Деплой (Streamlit Community Cloud)
1. Залейте репозиторий в GitHub (без секретов).
2. В Streamlit Cloud создайте новое приложение, укажите `05_projects/Swarm/demo_app/app.py`.
3. Убедитесь, что папка `05_projects/Swarm/Airtable jsons/` доступна в репозитории (CSV с демо‑данными).
4. После билда получите публичную ссылку и поделитесь с заинтересованными.

### Безопасность
- Секретов нет. Используются только локальные CSV‑файлы.
- Для любых ключей/токенов используйте `.env` (см. `.env.example`) и не коммитьте реальные значения.

### Известные ограничения демо
- Запись в CSV на облачном хостинге может быть эфемерной и не сохраниться между перезапусками.
- Матчи читаются из предрасчитанного файла; онлайн‑LLM не используется в этом демо.


