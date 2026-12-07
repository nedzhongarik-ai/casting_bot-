import html
import math
from aiogram import Bot, F, Router
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from client_handlers import show_client_start
from config import ADMIN_IDS
from database import Database
from keyboards import (
    BTN_ADMIN_ARCHIVE,
    BTN_ADMIN_AS_CLIENT,
    BTN_ADMIN_MENU,
    BTN_ADMIN_ROLES,
    admin_allow_skip_choice_kb,
    admin_archive_kb,
    admin_brief_back_kb,
    admin_cancel_kb,
    admin_faq_kb,
    admin_main_kb,
    admin_options_skip_kb,
    admin_question_detail_kb,
    admin_reply_kb,
    admin_role_del_confirm_kb,
    admin_role_detail_kb,
    admin_roles_kb,
)
from states import AdminStates
from utils import format_brief_card

admin_router = Router(name="admin")
admin_router.message.filter(F.from_user.id.in_(ADMIN_IDS))
admin_router.callback_query.filter(F.from_user.id.in_(ADMIN_IDS))

ARCHIVE_PER_PAGE = 8


async def render_admin_menu(
    bot: Bot, chat_id: int, state: FSMContext, db: Database, note: str | None = None
) -> None:
    await state.clear()
    stats = await db.get_stats()
    me = await bot.get_me()
    bot_link = f"https://t.me/{me.username}?start=brief"

    lines = []
    if note:
        lines.append(note)
        lines.append("")
    lines.append("<b>📋 Панель продюсера</b>")
    lines.append(f"Ссылка для клиентов: {bot_link}")
    lines.append(
        f"\nБрифов в архиве: <b>{stats['briefs']}</b> | "
        f"Ролей: <b>{stats['roles']}</b> | FAQ: <b>{stats['faq']}</b>"
    )

    await bot.send_message(
        chat_id=chat_id,
        text="\n".join(lines),
        reply_markup=admin_main_kb(stats["briefs"], stats["roles"], stats["faq"]),
    )


async def render_role_detail(
    bot: Bot, chat_id: int, db: Database, role_id: int, note: str | None = None
) -> None:
    role = await db.get_role(role_id)
    if not role:
        await bot.send_message(chat_id, "Роль не найдена.")
        return

    questions = await db.get_questions(role_id)
    lines = []
    if note:
        lines.append(note)
        lines.append("")
    lines.append(f"<b>Роль: {html.escape(role['name'])}</b>")
    lines.append(f"Вопросов: {len(questions)}")
    if questions:
        lines.append("\nНажмите на вопрос, чтобы изменить его или поменять порядок:")
    else:
        lines.append("\nВопросов пока нет — добавьте первый кнопкой ниже.")

    await bot.send_message(
        chat_id=chat_id,
        text="\n".join(lines),
        reply_markup=admin_role_detail_kb(role_id, questions),
    )


async def render_question_detail(
    bot: Bot, chat_id: int, db: Database, q_id: int, note: str | None = None
) -> None:
    q = await db.get_question(q_id)
    if not q:
        await bot.send_message(chat_id, "Вопрос не найден.")
        return

    opts_text = ", ".join(q["options"]) if q["options"] else "Только свободный ввод текста"
    skip_text = "Разрешён («Пропустить / обсудим лично»)" if q["allow_skip"] else "Обязательный"

    lines = []
    if note:
        lines.append(note)
        lines.append("")
    lines.append(f"<b>Вопрос:</b>\n{html.escape(q['text'])}")
    lines.append(f"\n<b>Кнопки вариантов:</b> {html.escape(opts_text)}")
    lines.append(f"<b>Пропуск:</b> {skip_text}")

    await bot.send_message(
        chat_id=chat_id,
        text="\n".join(lines),
        reply_markup=admin_question_detail_kb(q_id, q["role_id"], bool(q["allow_skip"])),
    )


async def render_archive(bot: Bot, chat_id: int, db: Database, page: int) -> None:
    items, total = await db.get_briefs_page(page, ARCHIVE_PER_PAGE)
    if total == 0:
        await bot.send_message(
            chat_id,
            "📁 Архив брифов пока пуст.",
            reply_markup=admin_cancel_kb("adm:menu"),
        )
        return

    total_pages = math.ceil(total / ARCHIVE_PER_PAGE)
    if page >= total_pages:
        page = total_pages - 1
        items, total = await db.get_briefs_page(page, ARCHIVE_PER_PAGE)

    await bot.send_message(
        chat_id=chat_id,
        text=f"<b>📁 Последние брифы (всего {total}):</b>\nВыберите заявку, чтобы открыть карточку:",
        reply_markup=admin_archive_kb(items, page, total_pages),
    )


async def render_faq_admin(
    bot: Bot, chat_id: int, db: Database, note: str | None = None
) -> None:
    items = await db.get_faq()
    lines = []
    if note:
        lines.append(note)
        lines.append("")
    lines.append("<b>❓ Управление разделом FAQ</b>")
    if items:
        lines.append("Нажмите на пункт, чтобы удалить его, или добавьте новый:")
    else:
        lines.append("Список пуст — кнопка FAQ скроется у клиентов, пока вы не добавите вопросы.")

    await bot.send_message(
        chat_id=chat_id,
        text="\n".join(lines),
        reply_markup=admin_faq_kb(items),
    )


# --- Вход в админку и кнопки нижней панели ---

@admin_router.message(CommandStart())
@admin_router.message(Command("admin"))
async def cmd_admin_start(message: Message, state: FSMContext, db: Database) -> None:
    await message.answer("👋 Вы вошли как продюсер.", reply_markup=admin_reply_kb())
    await render_admin_menu(message.bot, message.chat.id, state, db)


@admin_router.message(F.text == BTN_ADMIN_MENU)
async def btn_admin_menu(message: Message, state: FSMContext, db: Database) -> None:
    await render_admin_menu(message.bot, message.chat.id, state, db)


@admin_router.message(F.text == BTN_ADMIN_ARCHIVE)
async def btn_admin_archive(message: Message, state: FSMContext, db: Database) -> None:
    await state.clear()
    await render_archive(message.bot, message.chat.id, db, page=0)


@admin_router.message(F.text == BTN_ADMIN_ROLES)
async def btn_admin_roles(message: Message, state: FSMContext, db: Database) -> None:
    await state.clear()
    roles = await db.get_roles()
    await message.answer(
        "<b>⚙️ Роли клиентов</b>\nВыберите роль для редактирования вопросов:",
        reply_markup=admin_roles_kb(roles),
    )


@admin_router.message(F.text == BTN_ADMIN_AS_CLIENT)
async def btn_admin_as_client(message: Message, state: FSMContext, db: Database) -> None:
    await state.clear()
    await show_client_start(message, db, is_admin_preview=True)


@admin_router.callback_query(F.data == "adm:menu")
async def cb_menu(callback: CallbackQuery, state: FSMContext, db: Database) -> None:
    await render_admin_menu(callback.bot, callback.message.chat.id, state, db)
    await callback.answer()


@admin_router.callback_query(F.data == "adm:noop")
async def cb_noop(callback: CallbackQuery) -> None:
    await callback.answer()


# --- Архив брифов ---

@admin_router.callback_query(F.data.startswith("adm:archive:"))
async def cb_archive(callback: CallbackQuery, state: FSMContext, db: Database) -> None:
    await state.clear()
    page = int(callback.data.split(":")[2])
    await render_archive(callback.bot, callback.message.chat.id, db, page)
    await callback.answer()


@admin_router.callback_query(F.data.startswith("adm:brief:"))
async def cb_brief_view(callback: CallbackQuery, db: Database) -> None:
    _, _, brief_id_str, page_str = callback.data.split(":")
    brief = await db.get_brief(int(brief_id_str))
    if not brief:
        await callback.answer("Бриф не найден.", show_alert=True)
        return
    await callback.message.answer(
        format_brief_card(brief, is_new=False),
        reply_markup=admin_brief_back_kb(int(page_str)),
    )
    await callback.answer()


# --- Управление ролями ---

@admin_router.callback_query(F.data == "adm:roles")
async def cb_roles(callback: CallbackQuery, state: FSMContext, db: Database) -> None:
    await state.clear()
    roles = await db.get_roles()
    await callback.message.answer(
        "<b>⚙️ Роли клиентов</b>\nВыберите роль для редактирования вопросов:",
        reply_markup=admin_roles_kb(roles),
    )
    await callback.answer()


@admin_router.callback_query(F.data == "adm:role_add")
async def cb_role_add(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(AdminStates.adding_role_name)
    await callback.message.answer(
        "Введите название новой роли (можно с эмодзи, например: 🎙 Подкастер):",
        reply_markup=admin_cancel_kb("adm:roles"),
    )
    await callback.answer()


@admin_router.message(AdminStates.adding_role_name, ~CommandStart(), ~Command("admin"))
async def msg_role_add(message: Message, state: FSMContext, db: Database) -> None:
    if not message.text or not message.text.strip():
        await message.answer("Введите название роли текстом:")
        return
    role_id = await db.add_role(message.text.strip()[:40])
    await state.clear()
    await render_role_detail(
        message.bot, message.chat.id, db, role_id, note="✅ Новая роль создана!"
    )


@admin_router.callback_query(F.data.startswith("adm:role:"))
async def cb_role_detail(callback: CallbackQuery, state: FSMContext, db: Database) -> None:
    await state.clear()
    role_id = int(callback.data.split(":")[2])
    await render_role_detail(callback.bot, callback.message.chat.id, db, role_id)
    await callback.answer()


@admin_router.callback_query(F.data.startswith("adm:role_rename:"))
async def cb_role_rename(callback: CallbackQuery, state: FSMContext) -> None:
    role_id = int(callback.data.split(":")[2])
    await state.update_data(edit_role_id=role_id)
    await state.set_state(AdminStates.renaming_role)
    await callback.message.answer(
        "Введите новое название для роли:",
        reply_markup=admin_cancel_kb(f"adm:role:{role_id}"),
    )
    await callback.answer()


@admin_router.message(AdminStates.renaming_role, ~CommandStart(), ~Command("admin"))
async def msg_role_rename(message: Message, state: FSMContext, db: Database) -> None:
    if not message.text or not message.text.strip():
        await message.answer("Введите название текстом:")
        return
    data = await state.get_data()
    role_id = data["edit_role_id"]
    await db.rename_role(role_id, message.text.strip()[:40])
    await state.clear()
    await render_role_detail(
        message.bot, message.chat.id, db, role_id, note="✅ Название обновлено."
    )


@admin_router.callback_query(F.data.startswith("adm:role_del_ask:"))
async def cb_role_del_ask(callback: CallbackQuery) -> None:
    role_id = int(callback.data.split(":")[2])
    await callback.message.answer(
        "⚠️ Удалить эту роль и все её вопросы?",
        reply_markup=admin_role_del_confirm_kb(role_id),
    )
    await callback.answer()


@admin_router.callback_query(F.data.startswith("adm:role_del_ok:"))
async def cb_role_del_ok(callback: CallbackQuery, db: Database) -> None:
    role_id = int(callback.data.split(":")[2])
    await db.delete_role(role_id)
    roles = await db.get_roles()
    await callback.message.answer(
        "🗑 Роль удалена.\n\n<b>⚙️ Роли клиентов:</b>",
        reply_markup=admin_roles_kb(roles),
    )
    await callback.answer()


# --- Добавление вопроса ---

@admin_router.callback_query(F.data.startswith("adm:q_add:"))
async def cb_q_add(callback: CallbackQuery, state: FSMContext) -> None:
    role_id = int(callback.data.split(":")[2])
    await state.update_data(new_q_role_id=role_id)
    await state.set_state(AdminStates.adding_q_text)
    await callback.message.answer(
        "Шаг 1 из 3.\nВведите текст нового вопроса:",
        reply_markup=admin_cancel_kb(f"adm:role:{role_id}"),
    )
    await callback.answer()


@admin_router.message(AdminStates.adding_q_text, ~CommandStart(), ~Command("admin"))
async def msg_q_add_text(message: Message, state: FSMContext) -> None:
    if not message.text or not message.text.strip():
        await message.answer("Введите текст вопроса:")
        return
    data = await state.get_data()
    role_id = data["new_q_role_id"]
    await state.update_data(new_q_text=message.text.strip())
    await state.set_state(AdminStates.adding_q_options)
    await message.answer(
        "Шаг 2 из 3.\nОтправьте варианты кнопок, каждый с новой строки "
        "(или нажмите кнопку ниже, чтобы оставить свободный ввод текста):",
        reply_markup=admin_options_skip_kb(f"adm:role:{role_id}"),
    )


@admin_router.callback_query(AdminStates.adding_q_options, F.data == "adm:q_no_options")
async def cb_q_no_options(callback: CallbackQuery, state: FSMContext) -> None:
    data = await state.get_data()
    await state.update_data(new_q_options=[])
    await state.set_state(AdminStates.adding_q_skip)
    await callback.message.answer(
        "Шаг 3 из 3.\nРазрешить клиенту пропускать этот вопрос («Пропустить / обсудим лично»)?",
        reply_markup=admin_allow_skip_choice_kb(data["new_q_role_id"]),
    )
    await callback.answer()


@admin_router.message(AdminStates.adding_q_options, ~CommandStart(), ~Command("admin"))
async def msg_q_add_options(message: Message, state: FSMContext) -> None:
    if not message.text or not message.text.strip():
        await message.answer("Отправьте варианты кнопок с новой строки или нажмите «Без кнопок»:")
        return
    options = [line.strip()[:60] for line in message.text.splitlines() if line.strip()][:8]
    data = await state.get_data()
    await state.update_data(new_q_options=options)
    await state.set_state(AdminStates.adding_q_skip)
    await message.answer(
        "Шаг 3 из 3.\nРазрешить клиенту пропускать этот вопрос («Пропустить / обсудим лично»)?",
        reply_markup=admin_allow_skip_choice_kb(data["new_q_role_id"]),
    )


@admin_router.callback_query(AdminStates.adding_q_skip, F.data.in_({"adm:q_skip_yes", "adm:q_skip_no"}))
async def cb_q_finish_add(callback: CallbackQuery, state: FSMContext, db: Database) -> None:
    allow_skip = callback.data == "adm:q_skip_yes"
    data = await state.get_data()
    role_id = data["new_q_role_id"]

    await db.add_question(
        role_id=role_id,
        text=data["new_q_text"],
        options=data.get("new_q_options", []),
        allow_skip=allow_skip,
    )
    await state.clear()
    await callback.answer("Вопрос добавлен!")
    await render_role_detail(
        callback.bot, callback.message.chat.id, db, role_id, note="✅ Вопрос добавлен."
    )


# --- Редактирование и порядок вопроса ---

@admin_router.callback_query(F.data.startswith("adm:q:"))
async def cb_q_detail(callback: CallbackQuery, state: FSMContext, db: Database) -> None:
    await state.clear()
    q_id = int(callback.data.split(":")[2])
    await render_question_detail(callback.bot, callback.message.chat.id, db, q_id)
    await callback.answer()


@admin_router.callback_query(F.data.startswith("adm:q_up:"))
async def cb_q_up(callback: CallbackQuery, db: Database) -> None:
    q_id = int(callback.data.split(":")[2])
    q = await db.get_question(q_id)
    if not q:
        await callback.answer("Вопрос не найден.", show_alert=True)
        return
    moved = await db.move_question(q_id, "up")
    await callback.answer("Поднято выше" if moved else "Уже на самом верху")
    await render_role_detail(callback.bot, callback.message.chat.id, db, q["role_id"])


@admin_router.callback_query(F.data.startswith("adm:q_down:"))
async def cb_q_down(callback: CallbackQuery, db: Database) -> None:
    q_id = int(callback.data.split(":")[2])
    q = await db.get_question(q_id)
    if not q:
        await callback.answer("Вопрос не найден.", show_alert=True)
        return
    moved = await db.move_question(q_id, "down")
    await callback.answer("Опущено ниже" if moved else "Уже в самом низу")
    await render_role_detail(callback.bot, callback.message.chat.id, db, q["role_id"])


@admin_router.callback_query(F.data.startswith("adm:q_toggle_skip:"))
async def cb_q_toggle_skip(callback: CallbackQuery, db: Database) -> None:
    q_id = int(callback.data.split(":")[2])
    new_val = await db.toggle_question_skip(q_id)
    await callback.answer("Пропуск включён" if new_val else "Пропуск выключен")
    await render_question_detail(callback.bot, callback.message.chat.id, db, q_id)


@admin_router.callback_query(F.data.startswith("adm:q_del:"))
async def cb_q_del(callback: CallbackQuery, db: Database) -> None:
    q_id = int(callback.data.split(":")[2])
    q = await db.get_question(q_id)
    if not q:
        await callback.answer("Вопрос уже удалён.")
        return
    role_id = q["role_id"]
    await db.delete_question(q_id)
    await callback.answer("Вопрос удалён")
    await render_role_detail(
        callback.bot, callback.message.chat.id, db, role_id, note="🗑 Вопрос удалён."
    )


@admin_router.callback_query(F.data.startswith("adm:q_edit_text:"))
async def cb_q_edit_text(callback: CallbackQuery, state: FSMContext) -> None:
    q_id = int(callback.data.split(":")[2])
    await state.update_data(edit_q_id=q_id)
    await state.set_state(AdminStates.editing_q_text)
    await callback.message.answer(
        "Введите новый текст вопроса:",
        reply_markup=admin_cancel_kb(f"adm:q:{q_id}"),
    )
    await callback.answer()


@admin_router.message(AdminStates.editing_q_text, ~CommandStart(), ~Command("admin"))
async def msg_q_edit_text(message: Message, state: FSMContext, db: Database) -> None:
    if not message.text or not message.text.strip():
        await message.answer("Введите текст вопроса:")
        return
    data = await state.get_data()
    q_id = data["edit_q_id"]
    await db.update_question_text(q_id, message.text.strip())
    await state.clear()
    await render_question_detail(
        message.bot, message.chat.id, db, q_id, note="✅ Текст вопроса обновлён."
    )


@admin_router.callback_query(F.data.startswith("adm:q_edit_opts:"))
async def cb_q_edit_opts(callback: CallbackQuery, state: FSMContext) -> None:
    q_id = int(callback.data.split(":")[2])
    await state.update_data(edit_q_id=q_id)
    await state.set_state(AdminStates.editing_q_options)
    await callback.message.answer(
        "Отправьте новые варианты кнопок, каждый с новой строки "
        "(или нажмите «Без кнопок», чтобы оставить только текстовый ввод):",
        reply_markup=admin_options_skip_kb(f"adm:q:{q_id}"),
    )
    await callback.answer()


@admin_router.callback_query(AdminStates.editing_q_options, F.data == "adm:q_no_options")
async def cb_q_edit_no_opts(callback: CallbackQuery, state: FSMContext, db: Database) -> None:
    data = await state.get_data()
    q_id = data["edit_q_id"]
    await db.update_question_options(q_id, [])
    await state.clear()
    await callback.answer("Кнопки убраны")
    await render_question_detail(
        callback.bot, callback.message.chat.id, db, q_id, note="✅ Оставлен только текстовый ввод."
    )


@admin_router.message(AdminStates.editing_q_options, ~CommandStart(), ~Command("admin"))
async def msg_q_edit_opts(message: Message, state: FSMContext, db: Database) -> None:
    if not message.text or not message.text.strip():
        await message.answer("Отправьте варианты с новой строки или нажмите «Без кнопок»:")
        return
    options = [line.strip()[:60] for line in message.text.splitlines() if line.strip()][:8]
    data = await state.get_data()
    q_id = data["edit_q_id"]
    await db.update_question_options(q_id, options)
    await state.clear()
    await render_question_detail(
        message.bot, message.chat.id, db, q_id, note="✅ Варианты кнопок обновлены."
    )


# --- Управление FAQ ---

@admin_router.callback_query(F.data == "adm:faq")
async def cb_faq_admin(callback: CallbackQuery, state: FSMContext, db: Database) -> None:
    await state.clear()
    await render_faq_admin(callback.bot, callback.message.chat.id, db)
    await callback.answer()


@admin_router.callback_query(F.data == "adm:faq_add")
async def cb_faq_add(callback: CallbackQuery, state: FSMContext) -> None:
    await state.set_state(AdminStates.adding_faq_q)
    await callback.message.answer(
        "Шаг 1 из 2.\nВведите частый вопрос:",
        reply_markup=admin_cancel_kb("adm:faq"),
    )
    await callback.answer()


@admin_router.message(AdminStates.adding_faq_q, ~CommandStart(), ~Command("admin"))
async def msg_faq_q(message: Message, state: FSMContext) -> None:
    if not message.text or not message.text.strip():
        await message.answer("Введите вопрос текстом:")
        return
    await state.update_data(faq_q=message.text.strip())
    await state.set_state(AdminStates.adding_faq_a)
    await message.answer(
        "Шаг 2 из 2.\nВведите короткий ответ на этот вопрос:",
        reply_markup=admin_cancel_kb("adm:faq"),
    )


@admin_router.message(AdminStates.adding_faq_a, ~CommandStart(), ~Command("admin"))
async def msg_faq_a(message: Message, state: FSMContext, db: Database) -> None:
    if not message.text or not message.text.strip():
        await message.answer("Введите ответ текстом:")
        return
    data = await state.get_data()
    await db.add_faq(data["faq_q"], message.text.strip())
    await state.clear()
    await render_faq_admin(
        message.bot, message.chat.id, db, note="✅ Пункт добавлен в FAQ."
    )


@admin_router.callback_query(F.data.startswith("adm:faq_del:"))
async def cb_faq_del(callback: CallbackQuery, db: Database) -> None:
    faq_id = int(callback.data.split(":")[2])
    await db.delete_faq(faq_id)
    await callback.answer("Удалено")
    await render_faq_admin(
        callback.bot, callback.message.chat.id, db, note="🗑 Пункт удалён из FAQ."
    )
