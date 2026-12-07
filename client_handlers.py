import html
from aiogram import Bot, F, Router
from aiogram.exceptions import TelegramBadRequest, TelegramForbiddenError
from aiogram.filters import Command, CommandStart
from aiogram.fsm.context import FSMContext
from aiogram.types import CallbackQuery, Message

from config import ADMIN_IDS, TARGET_CHAT_ID
from database import Database
from keyboards import (
    BTN_CLIENT_BRIEF,
    BTN_CLIENT_FAQ,
    client_faq_back_kb,
    client_preview_kb,
    client_question_kb,
    client_reply_kb,
    client_roles_kb,
)
from states import BriefStates
from utils import format_brief_card

client_router = Router(name="client")


async def show_client_start(
    message: Message, db: Database, is_admin_preview: bool = False
) -> None:
    roles = await db.get_roles()
    faq = await db.get_faq()
    has_faq = len(faq) > 0

    if not roles:
        await message.answer("Бриф временно недоступен — роли ещё не настроены.")
        return

    welcome = (
        "Привет! Это короткий бриф перед съёмкой — он займёт 1–2 минуты "
        "и поможет продюсеру сразу подготовиться к созвону.\n\n"
        "Выберите, кто вы:"
    )
    if is_admin_preview:
        await message.answer(
            "👁 <b>Так стартовый экран видят клиенты:</b>\n\n" + welcome,
            reply_markup=client_roles_kb(roles, has_faq),
        )
    else:
        await message.answer(
            "Добро пожаловать! 👇",
            reply_markup=client_reply_kb(has_faq),
        )
        await message.answer(welcome, reply_markup=client_roles_kb(roles, has_faq))


async def send_current_question(bot: Bot, chat_id: int, state: FSMContext) -> None:
    data = await state.get_data()
    questions: list[dict] = data["questions"]
    step: int = data["step"]
    role_name: str = data["role_name"]

    if step >= len(questions):
        await show_preview(bot, chat_id, state)
        return

    q = questions[step]
    total = len(questions)
    hint = (
        "\n\n<i>Выберите вариант кнопкой ниже или напишите свой ответ текстом:</i>"
        if q["options"]
        else "\n\n<i>Напишите ответ текстом:</i>"
    )
    text = (
        f"<b>{html.escape(role_name)}</b> • Вопрос {step + 1} из {total}\n\n"
        f"{html.escape(q['text'])}{hint}"
    )

    await state.set_state(BriefStates.answering)
    await bot.send_message(
        chat_id=chat_id,
        text=text,
        reply_markup=client_question_kb(q["options"], bool(q["allow_skip"]), step),
    )


async def show_preview(bot: Bot, chat_id: int, state: FSMContext) -> None:
    data = await state.get_data()
    role_name: str = data["role_name"]
    answers: list[dict[str, str]] = data["answers"]

    lines = [
        "<b>Проверьте ваши ответы перед отправкой:</b>",
        "",
        f"<b>Роль:</b> {html.escape(role_name)}",
        "",
    ]
    for idx, item in enumerate(answers, start=1):
        lines.append(
            f"{idx}. <b>{html.escape(item['question'])}</b>\n— {html.escape(item['answer'])}"
        )

    await state.set_state(BriefStates.preview)
    await bot.send_message(
        chat_id=chat_id,
        text="\n".join(lines),
        reply_markup=client_preview_kb(),
    )


async def send_faq_screen(message: Message, db: Database) -> None:
    faq_items = await db.get_faq()
    if not faq_items:
        await message.answer("Раздел частых вопросов пока пуст.")
        return

    lines = ["<b>❓ Частые вопросы:</b>", ""]
    for item in faq_items:
        lines.append(f"<b>• {html.escape(item['question'])}</b>")
        lines.append(html.escape(item["answer"]))
        lines.append("")

    await message.answer("\n".join(lines).strip(), reply_markup=client_faq_back_kb())


# --- Старт и кнопки нижней панели ---

@client_router.message(CommandStart())
async def cmd_start(message: Message, state: FSMContext, db: Database) -> None:
    await state.clear()
    await show_client_start(message, db, is_admin_preview=False)


@client_router.message(F.text == BTN_CLIENT_BRIEF)
async def btn_brief(message: Message, state: FSMContext, db: Database) -> None:
    await state.clear()
    roles = await db.get_roles()
    has_faq = len(await db.get_faq()) > 0
    await message.answer(
        "Выберите вашу роль, чтобы начать бриф:",
        reply_markup=client_roles_kb(roles, has_faq),
    )


@client_router.message(F.text == BTN_CLIENT_FAQ)
async def btn_faq(message: Message, state: FSMContext, db: Database) -> None:
    await state.clear()
    await send_faq_screen(message, db)


@client_router.callback_query(F.data == "cl:faq")
async def cb_faq(callback: CallbackQuery, state: FSMContext, db: Database) -> None:
    await state.clear()
    await send_faq_screen(callback.message, db)
    await callback.answer()


@client_router.callback_query(F.data == "cl:restart")
async def cb_restart(callback: CallbackQuery, state: FSMContext, db: Database) -> None:
    await state.clear()
    roles = await db.get_roles()
    has_faq = len(await db.get_faq()) > 0
    await callback.message.answer(
        "Выберите вашу роль, чтобы начать бриф:",
        reply_markup=client_roles_kb(roles, has_faq),
    )
    await callback.answer()


# --- Выбор роли ---

@client_router.callback_query(F.data.startswith("cl:role:"))
async def cb_select_role(callback: CallbackQuery, state: FSMContext, db: Database) -> None:
    role_id = int(callback.data.split(":")[2])
    role = await db.get_role(role_id)
    if not role:
        await callback.answer("Эта роль больше недоступна.", show_alert=True)
        return

    questions = await db.get_questions(role_id)
    if not questions:
        await callback.answer("Для этой роли пока не добавлены вопросы.", show_alert=True)
        return

    await state.clear()
    await state.update_data(
        role_id=role_id,
        role_name=role["name"],
        questions=questions,
        step=0,
        answers=[],
    )
    await callback.answer()
    await send_current_question(callback.bot, callback.message.chat.id, state)


# --- Ответы на вопросы (кнопка, пропуск или текст) ---

@client_router.callback_query(BriefStates.answering, F.data.startswith("cl:opt:"))
async def cb_answer_option(callback: CallbackQuery, state: FSMContext) -> None:
    _, _, step_str, opt_idx_str = callback.data.split(":")
    data = await state.get_data()
    if int(step_str) != data.get("step"):
        await callback.answer("Этот вопрос уже пройден.")
        return

    q = data["questions"][data["step"]]
    opt_idx = int(opt_idx_str)
    if not (0 <= opt_idx < len(q["options"])):
        await callback.answer("Вариант не найден.", show_alert=True)
        return

    answer_text = q["options"][opt_idx]
    answers = list(data["answers"])
    answers.append({"question": q["text"], "answer": answer_text})

    try:
        await callback.message.edit_reply_markup(reply_markup=None)
    except TelegramBadRequest:
        pass

    await state.update_data(answers=answers, step=data["step"] + 1)
    await callback.answer(f"Выбрано: {answer_text}")
    await send_current_question(callback.bot, callback.message.chat.id, state)


@client_router.callback_query(BriefStates.answering, F.data.startswith("cl:skip:"))
async def cb_answer_skip(callback: CallbackQuery, state: FSMContext) -> None:
    step_str = callback.data.split(":")[2]
    data = await state.get_data()
    if int(step_str) != data.get("step"):
        await callback.answer("Этот вопрос уже пройден.")
        return

    q = data["questions"][data["step"]]
    answers = list(data["answers"])
    answers.append({"question": q["text"], "answer": "Пропущено / обсудим лично"})

    try:
        await callback.message.edit_reply_markup(reply_markup=None)
    except TelegramBadRequest:
        pass

    await state.update_data(answers=answers, step=data["step"] + 1)
    await callback.answer("Пропущено")
    await send_current_question(callback.bot, callback.message.chat.id, state)


@client_router.message(BriefStates.answering, ~CommandStart(), ~Command("admin"))
async def msg_answer_text(message: Message, state: FSMContext) -> None:
    if not message.text or not message.text.strip():
        await message.answer("Пожалуйста, выберите вариант кнопкой или напишите ответ текстом.")
        return

    answer_text = message.text.strip()
    if len(answer_text) > 1000:
        await message.answer("Ответ слишком длинный (максимум 1000 символов). Сократите немного:")
        return

    data = await state.get_data()
    q = data["questions"][data["step"]]
    answers = list(data["answers"])
    answers.append({"question": q["text"], "answer": answer_text})

    await state.update_data(answers=answers, step=data["step"] + 1)
    await send_current_question(message.bot, message.chat.id, state)


# --- Отправка брифа продюсеру ---

@client_router.callback_query(BriefStates.preview, F.data == "cl:submit")
async def cb_submit_brief(callback: CallbackQuery, state: FSMContext, db: Database) -> None:
    data = await state.get_data()
    role_name: str = data["role_name"]
    answers: list[dict[str, str]] = data["answers"]

    user = callback.from_user
    full_name = user.full_name or user.username or "Клиент"

    brief = await db.save_brief(
        user_id=user.id,
        username=user.username,
        full_name=full_name,
        role_name=role_name,
        answers=answers,
    )

    try:
        await callback.message.edit_reply_markup(reply_markup=None)
    except TelegramBadRequest:
        pass

    await state.clear()
    await callback.message.answer(
        "✅ Спасибо! Ваш бриф отправлен продюсеру. Скоро свяжемся с вами."
    )
    await callback.answer("Бриф отправлен!")

    card_text = format_brief_card(brief, is_new=True)
    recipients: list[int] = [TARGET_CHAT_ID] if TARGET_CHAT_ID else list(ADMIN_IDS)

    for chat_id in recipients:
        try:
            await callback.bot.send_message(chat_id=chat_id, text=card_text)
        except (TelegramForbiddenError, TelegramBadRequest):
            pass
