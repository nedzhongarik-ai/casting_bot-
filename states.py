from aiogram.fsm.state import State, StatesGroup


class BriefStates(StatesGroup):
    answering = State()
    preview = State()


class AdminStates(StatesGroup):
    adding_role_name = State()
    renaming_role = State()

    adding_q_text = State()
    adding_q_options = State()
    adding_q_skip = State()

    editing_q_text = State()
    editing_q_options = State()

    adding_faq_q = State()
    adding_faq_a = State()
