from typing import Any
from aiogram.types import (
    InlineKeyboardButton,
    InlineKeyboardMarkup,
    KeyboardButton,
    ReplyKeyboardMarkup,
)
from aiogram.utils.keyboard import InlineKeyboardBuilder

# --- Нижние панели (ReplyKeyboard) ---

BTN_CLIENT_BRIEF = "📝 Заполнить бриф"
BTN_CLIENT_FAQ = "❓ Частые вопросы"

BTN_ADMIN_MENU = "📋 Админ-панель"
BTN_ADMIN_ARCHIVE = "📁 Архив брифов"
BTN_ADMIN_ROLES = "⚙️ Роли и вопросы"
BTN_ADMIN_AS_CLIENT = "👁 Вид клиента"


def client_reply_kb(has_faq: bool = True) -> ReplyKeyboardMarkup:
    row = [KeyboardButton(text=BTN_CLIENT_BRIEF)]
    if has_faq:
        row.append(KeyboardButton(text=BTN_CLIENT_FAQ))
    return ReplyKeyboardMarkup(
        keyboard=[row],
        resize_keyboard=True,
        is_persistent=True,
    )


def admin_reply_kb() -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[
            [KeyboardButton(text=BTN_ADMIN_ARCHIVE), KeyboardButton(text=BTN_ADMIN_ROLES)],
            [KeyboardButton(text=BTN_ADMIN_MENU), KeyboardButton(text=BTN_ADMIN_AS_CLIENT)],
        ],
        resize_keyboard=True,
        is_persistent=True,
    )


# --- Inline-клавиатуры клиента ---

def client_roles_kb(roles: list[dict[str, Any]], has_faq: bool) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for role in roles:
        kb.button(text=role["name"], callback_data=f"cl:role:{role['id']}")
    kb.adjust(2)
    if has_faq:
        kb.row(InlineKeyboardButton(text="❓ Частые вопросы", callback_data="cl:faq"))
    return kb.as_markup()


def client_question_kb(
    options: list[str], allow_skip: bool, step_index: int
) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for idx, opt in enumerate(options):
        kb.row(InlineKeyboardButton(text=opt, callback_data=f"cl:opt:{step_index}:{idx}"))
    if allow_skip:
        kb.row(
            InlineKeyboardButton(
                text="⏭ Пропустить / обсудим лично",
                callback_data=f"cl:skip:{step_index}",
            )
        )
    kb.row(InlineKeyboardButton(text="🔄 Начать заново", callback_data="cl:restart"))
    return kb.as_markup()


def client_preview_kb() -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.row(InlineKeyboardButton(text="✅ Отправить бриф", callback_data="cl:submit"))
    kb.row(InlineKeyboardButton(text="🔄 Заполнить заново", callback_data="cl:restart"))
    return kb.as_markup()


def client_faq_back_kb() -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.row(InlineKeyboardButton(text="📝 Перейти к брифу", callback_data="cl:restart"))
    return kb.as_markup()


# --- Inline-клавиатуры админа ---

def admin_main_kb(briefs_count: int, roles_count: int, faq_count: int) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.row(
        InlineKeyboardButton(
            text=f"📁 Архив брифов ({briefs_count})", callback_data="adm:archive:0"
        )
    )
    kb.row(
        InlineKeyboardButton(
            text=f"⚙️ Роли и вопросы ({roles_count})", callback_data="adm:roles"
        )
    )
    kb.row(
        InlineKeyboardButton(
            text=f"❓ Частые вопросы ({faq_count})", callback_data="adm:faq"
        )
    )
    return kb.as_markup()


def admin_roles_kb(roles: list[dict[str, Any]]) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for role in roles:
        kb.row(
            InlineKeyboardButton(
                text=role["name"], callback_data=f"adm:role:{role['id']}"
            )
        )
    kb.row(InlineKeyboardButton(text="➕ Добавить роль", callback_data="adm:role_add"))
    kb.row(InlineKeyboardButton(text="◀️ В меню", callback_data="adm:menu"))
    return kb.as_markup()


def admin_role_detail_kb(
    role_id: int, questions: list[dict[str, Any]]
) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for idx, q in enumerate(questions, start=1):
        short_q = q["text"][:38] + ("…" if len(q["text"]) > 38 else "")
        kb.row(
            InlineKeyboardButton(
                text=f"{idx}. {short_q}", callback_data=f"adm:q:{q['id']}"
            )
        )
    kb.row(
        InlineKeyboardButton(
            text="➕ Добавить вопрос", callback_data=f"adm:q_add:{role_id}"
        )
    )
    kb.row(
        InlineKeyboardButton(
            text="✏️ Переименовать роль", callback_data=f"adm:role_rename:{role_id}"
        ),
        InlineKeyboardButton(
            text="🗑 Удалить роль", callback_data=f"adm:role_del_ask:{role_id}"
        ),
    )
    kb.row(InlineKeyboardButton(text="⬅️ К списку ролей", callback_data="adm:roles"))
    return kb.as_markup()


def admin_role_del_confirm_kb(role_id: int) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.row(
        InlineKeyboardButton(
            text="✅ Да, удалить роль и её вопросы",
            callback_data=f"adm:role_del_ok:{role_id}",
        )
    )
    kb.row(InlineKeyboardButton(text="❌ Отмена", callback_data=f"adm:role:{role_id}"))
    return kb.as_markup()


def admin_question_detail_kb(q_id: int, role_id: int, allow_skip: bool) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.row(
        InlineKeyboardButton(text="⬆️ Выше", callback_data=f"adm:q_up:{q_id}"),
        InlineKeyboardButton(text="⬇️ Ниже", callback_data=f"adm:q_down:{q_id}"),
    )
    kb.row(
        InlineKeyboardButton(text="✏️ Изменить текст", callback_data=f"adm:q_edit_text:{q_id}"),
        InlineKeyboardButton(text="🔘 Изменить кнопки", callback_data=f"adm:q_edit_opts:{q_id}"),
    )
    skip_label = "⏭ Пропуск: ВКЛ" if allow_skip else "⏭ Пропуск: ВЫКЛ"
    kb.row(
        InlineKeyboardButton(text=skip_label, callback_data=f"adm:q_toggle_skip:{q_id}"),
        InlineKeyboardButton(text="🗑 Удалить", callback_data=f"adm:q_del:{q_id}"),
    )
    kb.row(InlineKeyboardButton(text="⬅️ Назад к роли", callback_data=f"adm:role:{role_id}"))
    return kb.as_markup()


def admin_options_skip_kb(cancel_cb: str) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.row(
        InlineKeyboardButton(
            text="📝 Без кнопок (свободный ввод текста)",
            callback_data="adm:q_no_options",
        )
    )
    kb.row(InlineKeyboardButton(text="❌ Отмена", callback_data=cancel_cb))
    return kb.as_markup()


def admin_allow_skip_choice_kb(role_id: int) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.row(
        InlineKeyboardButton(text="✅ Да, разрешить пропуск", callback_data="adm:q_skip_yes"),
        InlineKeyboardButton(text="❌ Нет, обязательный", callback_data="adm:q_skip_no"),
    )
    kb.row(InlineKeyboardButton(text="Отмена", callback_data=f"adm:role:{role_id}"))
    return kb.as_markup()


def admin_archive_kb(
    items: list[dict[str, Any]], page: int, total_pages: int
) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for item in items:
        date_short = str(item["created_at"])[:16]
        label = f"#{item['id']} | {item['role_name']} | {item['full_name']} ({date_short})"
        kb.row(
            InlineKeyboardButton(
                text=label[:60], callback_data=f"adm:brief:{item['id']}:{page}"
            )
        )

    if total_pages > 1:
        nav = []
        if page > 0:
            nav.append(InlineKeyboardButton(text="⬅️", callback_data=f"adm:archive:{page - 1}"))
        nav.append(InlineKeyboardButton(text=f"{page + 1}/{total_pages}", callback_data="adm:noop"))
        if page < total_pages - 1:
            nav.append(InlineKeyboardButton(text="➡️", callback_data=f"adm:archive:{page + 1}"))
        kb.row(*nav)

    kb.row(InlineKeyboardButton(text="◀️ В меню", callback_data="adm:menu"))
    return kb.as_markup()


def admin_brief_back_kb(page: int) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.row(InlineKeyboardButton(text="⬅️ К списку брифов", callback_data=f"adm:archive:{page}"))
    kb.row(InlineKeyboardButton(text="◀️ В меню", callback_data="adm:menu"))
    return kb.as_markup()


def admin_faq_kb(items: list[dict[str, Any]]) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    for idx, item in enumerate(items, start=1):
        short_q = item["question"][:36] + ("…" if len(item["question"]) > 36 else "")
        kb.row(
            InlineKeyboardButton(
                text=f"🗑 {idx}. {short_q}", callback_data=f"adm:faq_del:{item['id']}"
            )
        )
    kb.row(InlineKeyboardButton(text="➕ Добавить в FAQ", callback_data="adm:faq_add"))
    kb.row(InlineKeyboardButton(text="◀️ В меню", callback_data="adm:menu"))
    return kb.as_markup()


def admin_cancel_kb(back_cb: str) -> InlineKeyboardMarkup:
    kb = InlineKeyboardBuilder()
    kb.row(InlineKeyboardButton(text="❌ Отмена", callback_data=back_cb))
    return kb.as_markup()
