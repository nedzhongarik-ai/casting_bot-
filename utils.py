import html
from typing import Any


def format_user_link(user_id: int, full_name: str, username: str | None) -> str:
    safe_name = html.escape(full_name or "Клиент")
    link = f'<a href="tg://user?id={user_id}">{safe_name}</a>'
    if username:
        return f"{link} (@{html.escape(username)})"
    return link


def format_brief_card(brief: dict[str, Any], is_new: bool = False) -> str:
    header = "🆕 <b>Новый бриф на съёмку!</b>" if is_new else f"📁 <b>Бриф #{brief['id']}</b>"
    date_str = html.escape(str(brief["created_at"])[:16])
    client_link = format_user_link(brief["user_id"], brief["full_name"], brief["username"])
    role_name = html.escape(brief["role_name"])

    lines = [
        header,
        "",
        f"<b>Дата:</b> {date_str}",
        f"<b>Клиент:</b> {client_link}",
        f"<b>Роль:</b> {role_name}",
        "",
        "<b>Ответы:</b>",
    ]
    for idx, item in enumerate(brief["answers"], start=1):
        q = html.escape(item["question"])
        a = html.escape(item["answer"])
        lines.append(f"{idx}. <b>{q}</b>\n— {a}")

    return "\n".join(lines)
