import json
import os
from contextlib import asynccontextmanager
from typing import Any, AsyncIterator
import aiosqlite


DEFAULT_ROLES: list[tuple[str, list[dict[str, Any]]]] = [
    (
        "🎤 Комик",
        [
            {
                "text": "Какой формат съёмки планируется?",
                "options": ["Сольный концерт", "Разгоны / подкаст", "Скетч / ролик", "Рилсы / шортсы"],
                "allow_skip": 0,
            },
            {
                "text": "Какие примерные даты или месяц рассматриваете?",
                "options": ["В ближайшие 2 недели", "В следующем месяце", "Пока без точной даты"],
                "allow_skip": 0,
            },
            {
                "text": "Что с площадкой для съёмки?",
                "options": ["Площадка уже есть", "Нужно подобрать", "Пока не определился"],
                "allow_skip": 0,
            },
            {
                "text": "Есть ли ориентир по бюджету?",
                "options": ["До 50 000 ₽", "50 000 – 150 000 ₽", "От 150 000 ₽"],
                "allow_skip": 1,
            },
            {
                "text": "Пришлите ссылки на референсы или короткий комментарий по задаче (текстом):",
                "options": [],
                "allow_skip": 1,
            },
        ],
    ),
    (
        "🎵 Артист",
        [
            {
                "text": "Что планируем снимать?",
                "options": ["Музыкальный клип", "Лайв-выступление", "Сниппет / рилсы", "Бэкстейдж"],
                "allow_skip": 0,
            },
            {
                "text": "Когда планируете съёмку или релиз?",
                "options": ["Срочно (до 2 недель)", "В течение месяца", "Гибкие сроки"],
                "allow_skip": 0,
            },
            {
                "text": "Есть ли ориентир по бюджету?",
                "options": ["До 100 000 ₽", "100 000 – 300 000 ₽", "От 300 000 ₽"],
                "allow_skip": 1,
            },
            {
                "text": "Ссылки на трек, референсы или пожелания:",
                "options": [],
                "allow_skip": 1,
            },
        ],
    ),
    (
        "📱 Блогер",
        [
            {
                "text": "Какой формат контента нужен?",
                "options": ["YouTube-выпуск", "Шоу / интервью", "Пакет Reels / Shorts", "Рекламная интеграция"],
                "allow_skip": 0,
            },
            {
                "text": "Примерные даты съёмки?",
                "options": ["На этой неделе", "В этом месяце", "Пока прицениваюсь"],
                "allow_skip": 0,
            },
            {
                "text": "Опишите идею или скиньте ссылки на референсы:",
                "options": [],
                "allow_skip": 1,
            },
        ],
    ),
    (
        "🎬 Продюсер",
        [
            {
                "text": "Какой тип проекта?",
                "options": ["Коммерция / реклама", "Шоу / YouTube", "Концерт / ивент", "Клип"],
                "allow_skip": 0,
            },
            {
                "text": "Даты и город проведения съёмки?",
                "options": [],
                "allow_skip": 0,
            },
            {
                "text": "Какие задачи нужно закрыть нашей командой?",
                "options": ["Продакшн под ключ", "Только съёмка", "Съёмка + монтаж"],
                "allow_skip": 0,
            },
            {
                "text": "Ориентир по бюджету или ссылка на бриф/ТЗ:",
                "options": [],
                "allow_skip": 1,
            },
        ],
    ),
    (
        "✨ Другое",
        [
            {
                "text": "Расскажите в двух словах, что хотите снять?",
                "options": [],
                "allow_skip": 0,
            },
            {
                "text": "Какие примерные сроки и город?",
                "options": [],
                "allow_skip": 0,
            },
            {
                "text": "Есть ли ориентир по бюджету или ссылки на примеры?",
                "options": [],
                "allow_skip": 1,
            },
        ],
    ),
]

DEFAULT_FAQ: list[tuple[str, str]] = [
    (
        "Сколько стоит съёмка?",
        "Итоговая смета зависит от формата, количества камер, света и монтажа. Заполните короткий бриф — после него мы назовём точную вилку под вашу задачу.",
    ),
    (
        "За сколько времени лучше обращаться?",
        "Оптимально — за 2–3 недели до съёмки, чтобы спокойно подобрать площадку и команду. Но срочные проекты тоже обсуждаемы.",
    ),
]


class Database:
    def __init__(self, db_path: str) -> None:
        self.db_path = db_path

    @asynccontextmanager
    async def _connect(self) -> AsyncIterator[aiosqlite.Connection]:
        async with aiosqlite.connect(self.db_path, timeout=30.0) as db:
            await db.execute("PRAGMA foreign_keys = ON")
            await db.execute("PRAGMA busy_timeout = 30000")
            await db.execute("PRAGMA synchronous = NORMAL")
            yield db

    async def init(self) -> None:
        parent_dir = os.path.dirname(self.db_path)
        if parent_dir:
            os.makedirs(parent_dir, exist_ok=True)

        async with self._connect() as db:
            await db.execute("PRAGMA journal_mode = WAL")
            await db.execute(
                """
                CREATE TABLE IF NOT EXISTS roles (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    name TEXT NOT NULL,
                    sort_order INTEGER NOT NULL DEFAULT 0
                )
                """
            )
            await db.execute(
                """
                CREATE TABLE IF NOT EXISTS questions (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    role_id INTEGER NOT NULL,
                    text TEXT NOT NULL,
                    options_json TEXT NOT NULL DEFAULT '[]',
                    allow_skip INTEGER NOT NULL DEFAULT 0,
                    sort_order INTEGER NOT NULL DEFAULT 0,
                    FOREIGN KEY (role_id) REFERENCES roles(id) ON DELETE CASCADE
                )
                """
            )
            await db.execute(
                """
                CREATE TABLE IF NOT EXISTS briefs (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    user_id INTEGER NOT NULL,
                    username TEXT,
                    full_name TEXT NOT NULL,
                    role_name TEXT NOT NULL,
                    answers_json TEXT NOT NULL,
                    created_at TIMESTAMP DEFAULT CURRENT_TIMESTAMP
                )
                """
            )
            await db.execute(
                """
                CREATE TABLE IF NOT EXISTS faq (
                    id INTEGER PRIMARY KEY AUTOINCREMENT,
                    question TEXT NOT NULL,
                    answer TEXT NOT NULL,
                    sort_order INTEGER NOT NULL DEFAULT 0
                )
                """
            )

            cur = await db.execute("SELECT COUNT(*) FROM roles")
            if (await cur.fetchone())[0] == 0:
                for r_idx, (role_name, q_list) in enumerate(DEFAULT_ROLES, start=1):
                    r_cur = await db.execute(
                        "INSERT INTO roles (name, sort_order) VALUES (?, ?)",
                        (role_name, r_idx),
                    )
                    role_id = r_cur.lastrowid
                    for q_idx, q in enumerate(q_list, start=1):
                        await db.execute(
                            """
                            INSERT INTO questions (role_id, text, options_json, allow_skip, sort_order)
                            VALUES (?, ?, ?, ?, ?)
                            """,
                            (
                                role_id,
                                q["text"],
                                json.dumps(q["options"], ensure_ascii=False),
                                q["allow_skip"],
                                q_idx,
                            ),
                        )

            faq_cur = await db.execute("SELECT COUNT(*) FROM faq")
            if (await faq_cur.fetchone())[0] == 0:
                for f_idx, (q_text, a_text) in enumerate(DEFAULT_FAQ, start=1):
                    await db.execute(
                        "INSERT INTO faq (question, answer, sort_order) VALUES (?, ?, ?)",
                        (q_text, a_text, f_idx),
                    )

            await db.commit()

    # --- Роли ---

    async def get_roles(self) -> list[dict[str, Any]]:
        async with self._connect() as db:
            db.row_factory = aiosqlite.Row
            cur = await db.execute("SELECT * FROM roles ORDER BY sort_order ASC, id ASC")
            return [dict(row) for row in await cur.fetchall()]

    async def get_role(self, role_id: int) -> dict[str, Any] | None:
        async with self._connect() as db:
            db.row_factory = aiosqlite.Row
            cur = await db.execute("SELECT * FROM roles WHERE id = ?", (role_id,))
            row = await cur.fetchone()
            return dict(row) if row else None

    async def add_role(self, name: str) -> int:
        async with self._connect() as db:
            cur = await db.execute("SELECT COALESCE(MAX(sort_order), 0) + 1 FROM roles")
            next_order = (await cur.fetchone())[0]
            ins = await db.execute(
                "INSERT INTO roles (name, sort_order) VALUES (?, ?)",
                (name, next_order),
            )
            await db.commit()
            return ins.lastrowid

    async def rename_role(self, role_id: int, new_name: str) -> None:
        async with self._connect() as db:
            await db.execute(
                "UPDATE roles SET name = ? WHERE id = ?",
                (new_name, role_id),
            )
            await db.commit()

    async def delete_role(self, role_id: int) -> None:
        async with self._connect() as db:
            await db.execute("DELETE FROM roles WHERE id = ?", (role_id,))
            await db.commit()

    # --- Вопросы ---

    async def get_questions(self, role_id: int) -> list[dict[str, Any]]:
        async with self._connect() as db:
            db.row_factory = aiosqlite.Row
            cur = await db.execute(
                "SELECT * FROM questions WHERE role_id = ? ORDER BY sort_order ASC, id ASC",
                (role_id,),
            )
            rows = []
            for row in await cur.fetchall():
                d = dict(row)
                d["options"] = json.loads(d["options_json"])
                rows.append(d)
            return rows

    async def get_question(self, q_id: int) -> dict[str, Any] | None:
        async with self._connect() as db:
            db.row_factory = aiosqlite.Row
            cur = await db.execute("SELECT * FROM questions WHERE id = ?", (q_id,))
            row = await cur.fetchone()
            if not row:
                return None
            d = dict(row)
            d["options"] = json.loads(d["options_json"])
            return d

    async def add_question(
        self, role_id: int, text: str, options: list[str], allow_skip: bool
    ) -> int:
        async with self._connect() as db:
            cur = await db.execute(
                "SELECT COALESCE(MAX(sort_order), 0) + 1 FROM questions WHERE role_id = ?",
                (role_id,),
            )
            next_order = (await cur.fetchone())[0]
            ins = await db.execute(
                """
                INSERT INTO questions (role_id, text, options_json, allow_skip, sort_order)
                VALUES (?, ?, ?, ?, ?)
                """,
                (
                    role_id,
                    text,
                    json.dumps(options, ensure_ascii=False),
                    1 if allow_skip else 0,
                    next_order,
                ),
            )
            await db.commit()
            return ins.lastrowid

    async def update_question_text(self, q_id: int, new_text: str) -> None:
        async with self._connect() as db:
            await db.execute(
                "UPDATE questions SET text = ? WHERE id = ?",
                (new_text, q_id),
            )
            await db.commit()

    async def update_question_options(self, q_id: int, options: list[str]) -> None:
        async with self._connect() as db:
            await db.execute(
                "UPDATE questions SET options_json = ? WHERE id = ?",
                (json.dumps(options, ensure_ascii=False), q_id),
            )
            await db.commit()

    async def toggle_question_skip(self, q_id: int) -> int:
        async with self._connect() as db:
            cur = await db.execute("SELECT allow_skip FROM questions WHERE id = ?", (q_id,))
            row = await cur.fetchone()
            if not row:
                return 0
            new_val = 0 if row[0] else 1
            await db.execute(
                "UPDATE questions SET allow_skip = ? WHERE id = ?",
                (new_val, q_id),
            )
            await db.commit()
            return new_val

    async def delete_question(self, q_id: int) -> None:
        async with self._connect() as db:
            await db.execute("DELETE FROM questions WHERE id = ?", (q_id,))
            await db.commit()

    async def move_question(self, q_id: int, direction: str) -> bool:
        """direction: 'up' or 'down'"""
        async with self._connect() as db:
            db.row_factory = aiosqlite.Row
            cur = await db.execute("SELECT * FROM questions WHERE id = ?", (q_id,))
            target = await cur.fetchone()
            if not target:
                return False

            role_id = target["role_id"]
            all_cur = await db.execute(
                "SELECT id, sort_order FROM questions WHERE role_id = ? ORDER BY sort_order ASC, id ASC",
                (role_id,),
            )
            items = [dict(r) for r in await all_cur.fetchall()]

            idx = next((i for i, it in enumerate(items) if it["id"] == q_id), -1)
            if idx == -1:
                return False

            swap_idx = idx - 1 if direction == "up" else idx + 1
            if not (0 <= swap_idx < len(items)):
                return False

            items[idx], items[swap_idx] = items[swap_idx], items[idx]
            for pos, it in enumerate(items, start=1):
                await db.execute(
                    "UPDATE questions SET sort_order = ? WHERE id = ?",
                    (pos, it["id"]),
                )
            await db.commit()
            return True

    # --- Брифы (архив) ---

    async def save_brief(
        self,
        user_id: int,
        username: str | None,
        full_name: str,
        role_name: str,
        answers: list[dict[str, str]],
    ) -> dict[str, Any]:
        answers_json = json.dumps(answers, ensure_ascii=False)
        async with self._connect() as db:
            db.row_factory = aiosqlite.Row
            cur = await db.execute(
                """
                INSERT INTO briefs (user_id, username, full_name, role_name, answers_json)
                VALUES (?, ?, ?, ?, ?)
                """,
                (user_id, username, full_name, role_name, answers_json),
            )
            brief_id = cur.lastrowid
            await db.commit()

            sel = await db.execute("SELECT * FROM briefs WHERE id = ?", (brief_id,))
            row = dict(await sel.fetchone())
            row["answers"] = json.loads(row["answers_json"])
            return row

    async def get_briefs_page(
        self, page: int, per_page: int = 8
    ) -> tuple[list[dict[str, Any]], int]:
        offset = page * per_page
        async with self._connect() as db:
            db.row_factory = aiosqlite.Row
            total = (await (await db.execute("SELECT COUNT(*) FROM briefs")).fetchone())[0]
            cur = await db.execute(
                "SELECT * FROM briefs ORDER BY id DESC LIMIT ? OFFSET ?",
                (per_page, offset),
            )
            rows = [dict(r) for r in await cur.fetchall()]
            return rows, total

    async def get_brief(self, brief_id: int) -> dict[str, Any] | None:
        async with self._connect() as db:
            db.row_factory = aiosqlite.Row
            cur = await db.execute("SELECT * FROM briefs WHERE id = ?", (brief_id,))
            row = await cur.fetchone()
            if not row:
                return None
            d = dict(row)
            d["answers"] = json.loads(d["answers_json"])
            return d

    async def get_stats(self) -> dict[str, int]:
        async with self._connect() as db:
            roles_c = (await (await db.execute("SELECT COUNT(*) FROM roles")).fetchone())[0]
            briefs_c = (await (await db.execute("SELECT COUNT(*) FROM briefs")).fetchone())[0]
            faq_c = (await (await db.execute("SELECT COUNT(*) FROM faq")).fetchone())[0]
            return {"roles": roles_c, "briefs": briefs_c, "faq": faq_c}

    # --- FAQ ---

    async def get_faq(self) -> list[dict[str, Any]]:
        async with self._connect() as db:
            db.row_factory = aiosqlite.Row
            cur = await db.execute("SELECT * FROM faq ORDER BY sort_order ASC, id ASC")
            return [dict(r) for r in await cur.fetchall()]

    async def add_faq(self, question: str, answer: str) -> int:
        async with self._connect() as db:
            cur = await db.execute("SELECT COALESCE(MAX(sort_order), 0) + 1 FROM faq")
            next_order = (await cur.fetchone())[0]
            ins = await db.execute(
                "INSERT INTO faq (question, answer, sort_order) VALUES (?, ?, ?)",
                (question, answer, next_order),
            )
            await db.commit()
            return ins.lastrowid

    async def delete_faq(self, faq_id: int) -> None:
        async with self._connect() as db:
            await db.execute("DELETE FROM faq WHERE id = ?", (faq_id,))
            await db.commit()
