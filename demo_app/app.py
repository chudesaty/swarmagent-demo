from __future__ import annotations

import os
from pathlib import Path
from typing import List, Optional

import pandas as pd
import streamlit as st
import plotly.express as px


st.set_page_config(page_title="SwarmAgent Demo", page_icon="🐝", layout="wide")


@st.cache_data(show_spinner=False)
def load_data() -> dict:
    """Загрузка CSV-данных из папки "Airtable jsons" рядом с приложением.

    Ожидаемые файлы:
      - airtable_tasks_bootstrap.csv
      - airtable_matches_precomputed.csv
      - airtable_people.csv
      - airtable_rules.csv
      - airtable_meetings.csv (может быть пустой)
      - airtable_adr_drafts.csv (может быть пустой)
    """

    base_swarm_dir = Path(__file__).resolve().parent.parent
    data_dir = base_swarm_dir / "Airtable jsons"

    def read_csv(name: str) -> pd.DataFrame:
        path = data_dir / name
        if not path.exists():
            return pd.DataFrame()
        return pd.read_csv(path, encoding="utf-8")

    tasks = read_csv("airtable_tasks_bootstrap.csv")
    matches = read_csv("airtable_matches_precomputed.csv")
    people = read_csv("airtable_people.csv")
    rules = read_csv("airtable_rules.csv")
    meetings = read_csv("airtable_meetings.csv")
    adrs = read_csv("airtable_adr_drafts.csv")

    # Приведение типов/полей
    if "signals" in matches.columns:
        matches["signals_list"] = (
            matches["signals"].fillna("").astype(str).apply(lambda s: [x.strip() for x in s.split(",") if x.strip()])
        )
    if "signals_count" in matches.columns:
        matches["signals_count"] = pd.to_numeric(matches["signals_count"], errors="coerce")
    if "score" in matches.columns:
        matches["score"] = pd.to_numeric(matches["score"], errors="coerce")

    # Преобразование дат в tasks
    for col in ("timeline_start", "timeline_end"):
        if col in tasks.columns:
            tasks[col] = pd.to_datetime(tasks[col], errors="coerce")

    # Индексы по id
    tasks_index = tasks.set_index("task_id") if "task_id" in tasks.columns else pd.DataFrame()

    return {
        "data_dir": data_dir,
        "tasks": tasks,
        "tasks_index": tasks_index,
        "matches": matches,
        "people": people,
        "rules": rules,
        "meetings": meetings,
        "adrs": adrs,
    }


def find_task(df_index: pd.DataFrame, task_id: str) -> Optional[pd.Series]:
    if df_index is None or df_index.empty:
        return None
    try:
        return df_index.loc[task_id]
    except Exception:
        return None


def task_brief_block(task: Optional[pd.Series]) -> None:
    if task is None or task.empty:
        st.markdown("**Задача не найдена**")
        return
    st.markdown(
        f"""
**{task.get('task_id','—')}** — {task.get('product','—')} · {task.get('team','—')}
**Владелец:** {task.get('owner_name','—')} ({task.get('owner_role','—')}, {task.get('owner_team','—')}) {task.get('owner_tg','')}
**KPI:** {task.get('kpi','—')} ({task.get('kpi_family','—')}, {task.get('kpi_direction','—')})
**Тема:** {task.get('theme','—')}
**Цель:** {task.get('goal','—')}
**Окно:** {task.get('timeline_start','—')} → {task.get('timeline_end','—')}
**Сегмент/Стадия/Регион:** {task.get('segment','—')} · {task.get('stage','—')} · {task.get('region','—')}
        """
    )


def render_match_card(row: pd.Series, tasks_index: pd.DataFrame, clickable: bool = True) -> None:
    match_type = str(row.get("type", "?")).strip()
    match_id = str(row.get("match_id", "?")).strip()
    cross = bool(row.get("cross_product", False))
    score = row.get("score")
    signals_list: List[str] = row.get("signals_list", []) or []
    signals_count = int(row.get("signals_count")) if pd.notna(row.get("signals_count")) else len(signals_list)

    st.markdown(
        f"### {match_type.upper()} · {match_id}  {'🔀 Кросс‑продукт' if cross else ''}"
    )

    col_a, col_b = st.columns(2)
    with col_a:
        task_a = find_task(tasks_index, str(row.get("a_id", "")))
        st.markdown("**A**")
        task_brief_block(task_a)
    with col_b:
        task_b = find_task(tasks_index, str(row.get("b_id", "")))
        st.markdown("**B**")
        task_brief_block(task_b)

    # Сигналы и метрики
    meta_cols = st.columns(3)
    with meta_cols[0]:
        st.markdown(f"**Сигналы:** {signals_count}")
    with meta_cols[1]:
        if pd.notna(score):
            st.markdown(f"**Score:** {int(score)}")
        else:
            st.markdown("**Score:** —")
    with meta_cols[2]:
        st.markdown(f"**Порог пройден:** {'да' if signals_count >= 2 else 'нет'}")

    if signals_list:
        st.markdown("**Почему (signals):** " + ", ".join(signals_list))

    # CTA
    if clickable:
        act_cols = st.columns(3)
        with act_cols[0]:
            if st.button("🗓 Создать встречу", key=f"meet_{match_id}"):
                handle_act_meet(match_id, row)
        with act_cols[1]:
            if st.button("📄 Черновик ADR", key=f"adr_{match_id}"):
                handle_act_adr(match_id, row)
        with act_cols[2]:
            if st.button("🙈 Скрыть (dismiss)", key=f"dismiss_{match_id}"):
                handle_act_dismiss(match_id)

    st.markdown("---")


def handle_act_meet(match_id: str, row: pd.Series) -> None:
    data = st.session_state.get("data")
    tasks_index = data["tasks_index"]
    a = find_task(tasks_index, str(row.get("a_id", "")))
    b = find_task(tasks_index, str(row.get("b_id", "")))

    participants = [x for x in [a.get("owner_tg") if a is not None else None, b.get("owner_tg") if b is not None else None] if x]
    title = f"Встреча по матчу {match_id}"

    meetings_df = data["meetings"].copy()
    new_id = f"MEET-{pd.Timestamp.utcnow().strftime('%Y%m%d%H%M%S')}"
    new_row = {
        "meeting_id": new_id,
        "match_id": match_id,
        "title": title,
        "participants": ", ".join(participants),
        "time_suggested": "",
        "notes": "",
    }
    meetings_df = pd.concat([meetings_df, pd.DataFrame([new_row])], ignore_index=True)
    persist_csv(meetings_df, data["data_dir"] / "airtable_meetings.csv")
    st.success(f"Создан черновик встречи: {new_id}")
    data["meetings"] = meetings_df
    st.session_state["data"] = data


def handle_act_adr(match_id: str, row: pd.Series) -> None:
    data = st.session_state.get("data")
    tasks_index = data["tasks_index"]
    a = find_task(tasks_index, str(row.get("a_id", "")))
    b = find_task(tasks_index, str(row.get("b_id", "")))

    title = f"ADR: медиация по матчу {match_id}"
    context = (
        f"A: {a.get('task_id','—')} {a.get('goal','—')} | "
        f"B: {b.get('task_id','—')} {b.get('goal','—')}"
        if a is not None and b is not None else ""
    )
    owner = (a.get("owner_name") if a is not None else "") or (b.get("owner_name") if b is not None else "")

    adrs_df = data["adrs"].copy()
    new_id = f"ADR-{pd.Timestamp.utcnow().strftime('%Y%m%d%H%M%S')}"
    new_row = {
        "adr_id": new_id,
        "match_id": match_id,
        "title": title,
        "context": context,
        "decision": "",
        "actions": "",
        "owner": owner,
    }
    adrs_df = pd.concat([adrs_df, pd.DataFrame([new_row])], ignore_index=True)
    persist_csv(adrs_df, data["data_dir"] / "airtable_adr_drafts.csv")
    st.success(f"Создан ADR-черновик: {new_id}")
    data["adrs"] = adrs_df
    st.session_state["data"] = data


def handle_act_dismiss(match_id: str) -> None:
    data = st.session_state.get("data")
    matches = data["matches"].copy()
    if "match_id" in matches.columns and "status" in matches.columns:
        matches.loc[matches["match_id"] == match_id, "status"] = "dismissed"
        persist_csv(matches, data["data_dir"] / "airtable_matches_precomputed.csv")
        st.info(f"Матч {match_id} скрыт (dismissed)")
        data["matches"] = matches
        st.session_state["data"] = data
    else:
        st.warning("Не удалось обновить статус: отсутствуют нужные поля")


def persist_csv(df: pd.DataFrame, path: Path) -> None:
    try:
        df.to_csv(path, index=False, encoding="utf-8")
    except Exception as e:
        st.warning(f"Не удалось сохранить изменения ({path.name}): {e}")


def page_inbox(data: dict) -> None:
    st.header("Входящие карточки (/inbox)")
    matches = data["matches"]
    tasks_index = data["tasks_index"]
    if matches.empty:
        st.write("Нет данных")
        return
    # Покажем первые 10, можно добавить сортировку по match_id
    for _, row in matches.head(10).iterrows():
        render_match_card(row, tasks_index)


def page_synergy(data: dict) -> None:
    st.header("Синергии и дубликаты (/synergy)")
    matches = data["matches"]
    tasks_index = data["tasks_index"]
    if matches.empty:
        st.write("Нет данных")
        return
    df = matches[matches["type"].isin(["synergy", "duplicate"])]
    if "score" in df.columns:
        df = df.sort_values(["type", "score"], ascending=[True, False])
    for _, row in df.head(10).iterrows():
        render_match_card(row, tasks_index)


def page_risks(data: dict) -> None:
    st.header("Конфликты (/risks)")
    matches = data["matches"]
    tasks_index = data["tasks_index"]
    if matches.empty:
        st.write("Нет данных")
        return
    df = matches[matches["type"] == "conflict"].copy()
    if "signals_count" in df.columns:
        df = df.sort_values("signals_count", ascending=False)
    for _, row in df.head(10).iterrows():
        render_match_card(row, tasks_index)


def page_cross(data: dict) -> None:
    st.header("Кросс‑продуктовые связи (/cross)")
    matches = data["matches"]
    tasks_index = data["tasks_index"]
    if matches.empty:
        st.write("Нет данных")
        return
    df = matches[matches.get("cross_product", False) == True]  # noqa: E712
    for _, row in df.head(10).iterrows():
        render_match_card(row, tasks_index)


def page_explain(data: dict) -> None:
    st.header("Объяснение матча (/explain)")
    matches = data["matches"]
    tasks_index = data["tasks_index"]
    if matches.empty:
        st.write("Нет данных")
        return
    options = matches["match_id"].astype(str).tolist()
    selected = st.selectbox("Выберите match_id", options)
    row = matches.loc[matches["match_id"].astype(str) == selected].iloc[0]
    render_match_card(row, tasks_index)


def page_overview(data: dict) -> None:
    st.header("Портфельный обзор (/overview)")
    tasks = data["tasks"]
    matches = data["matches"]

    if tasks.empty:
        st.write("Нет данных")
        return

    mode = st.radio("Срез", ["По продукту", "По команде"], horizontal=True)
    if mode == "По продукту":
        products = sorted([x for x in tasks["product"].dropna().unique().tolist()])
        selected = st.selectbox("Выберите продукт", products)
        tasks_f = tasks[tasks["product"] == selected]
        matches_f = matches[(matches["a_prod"] == selected) | (matches["b_prod"] == selected)] if not matches.empty else matches
    else:
        teams = sorted([x for x in tasks["team"].dropna().unique().tolist()])
        selected = st.selectbox("Выберите команду", teams)
        tasks_f = tasks[tasks["team"] == selected]
        matches_f = matches[(matches["a_team"] == selected) | (matches["b_team"] == selected)] if not matches.empty else matches

    # Агрегаты (бизнес‑смысл)
    today = pd.Timestamp.today().normalize()
    active_mask = (tasks_f["timeline_start"] <= today) & (tasks_f["timeline_end"] >= today)
    active_cnt = int(active_mask.sum()) if not tasks_f.empty else 0
    total_cnt = int(len(tasks_f))

    sy_cnt = int((matches_f["type"] == "synergy").sum()) if not matches_f.empty else 0
    du_cnt = int((matches_f["type"] == "duplicate").sum()) if not matches_f.empty else 0
    cf_cnt = int((matches_f["type"] == "conflict").sum()) if not matches_f.empty else 0

    # Доли задач, вовлечённых в матчи
    involved_tasks = set()
    for _, r in matches_f.iterrows():
        involved_tasks.add(str(r.get("a_id")))
        involved_tasks.add(str(r.get("b_id")))
    involved_ratio = (len(involved_tasks & set(tasks_f["task_id"].astype(str).tolist())) / total_cnt) if total_cnt else 0

    m1, m2, m3, m4 = st.columns(4)
    m1.metric("Задач", total_cnt, delta=None)
    m2.metric("Активны сейчас", active_cnt)
    m3.metric("В синергиях/дубликатах", sy_cnt + du_cnt)
    m4.metric("В конфликтах", cf_cnt)

    st.caption(f"Доля задач, затронутых связями: {involved_ratio:.0%}")

    # KPI‑семьи: лидеры синергий и конфликтов
    if not matches_f.empty:
        def kpi_side(df: pd.DataFrame, title: str, types: List[str]) -> None:
            rel = df[df["type"].isin(types)].copy()
            if rel.empty:
                st.write("Нет данных")
                return
            # Вытащим kpi_family из задач A/B и посчитаем
            idx = data["tasks_index"]
            fam = []
            for _, r in rel.iterrows():
                a = find_task(idx, str(r.get("a_id", "")))
                b = find_task(idx, str(r.get("b_id", "")))
                if a is not None and pd.notna(a.get("kpi_family")):
                    fam.append(a.get("kpi_family"))
                if b is not None and pd.notna(b.get("kpi_family")):
                    fam.append(b.get("kpi_family"))
            fam_df = pd.DataFrame({"kpi_family": fam}).value_counts().reset_index(name="count")
            fig = px.bar(fam_df.head(10), x="kpi_family", y="count", title=title)
            st.plotly_chart(fig, use_container_width=True)

        c1, c2 = st.columns(2)
        with c1:
            kpi_side(matches_f, "KPI‑семьи с синергиями", ["synergy", "duplicate"])
        with c2:
            kpi_side(matches_f, "KPI‑семьи с конфликтами", ["conflict"])

    # Сегменты и регионы по конфликтам
    cf = matches_f[matches_f["type"] == "conflict"].copy()
    if not cf.empty:
        idx = data["tasks_index"]
        segs, regs = [], []
        for _, r in cf.iterrows():
            a = find_task(idx, str(r.get("a_id", "")))
            b = find_task(idx, str(r.get("b_id", "")))
            for t in [a, b]:
                if t is not None:
                    if pd.notna(t.get("segment")):
                        segs.append(t.get("segment"))
                    if pd.notna(t.get("region")):
                        regs.append(t.get("region"))
        if segs:
            seg_df = pd.DataFrame({"segment": segs}).value_counts().reset_index(name="count")
            st.plotly_chart(px.bar(seg_df.head(10), x="segment", y="count", title="Сегменты по конфликтам"), use_container_width=True)
        if regs:
            reg_df = pd.DataFrame({"region": regs}).value_counts().reset_index(name="count")
            st.plotly_chart(px.bar(reg_df.head(10), x="region", y="count", title="Регионы по конфликтам"), use_container_width=True)

    # Кросс‑продуктовые связи
    if not matches_f.empty and "cross_product" in matches_f.columns:
        cross_cnt = int((matches_f["cross_product"] == True).sum())  # noqa: E712
        st.info(f"Кросс‑продуктовых связей: {cross_cnt}")


def main() -> None:
    if "data" not in st.session_state:
        st.session_state["data"] = load_data()
    data = st.session_state["data"]

    st.sidebar.title("SwarmAgent Demo")
    st.sidebar.caption("Интерфейс на демо‑данных (CSV).")
    page = st.sidebar.radio(
        "Навигация",
        ("Inbox", "Synergy", "Risks", "Cross", "Overview", "Match (Explain/Act)"),
    )

    st.sidebar.markdown(
        """
**Подсказки**
– Наборы по 10 карточек
– Строгий шаблон карточки
– Действия создают записи в CSV
        """
    )

    if page == "Inbox":
        page_inbox(data)
    elif page == "Synergy":
        page_synergy(data)
    elif page == "Risks":
        page_risks(data)
    elif page == "Cross":
        page_cross(data)
    elif page == "Overview":
        page_overview(data)
    else:
        page_explain(data)


if __name__ == "__main__":
    main()


