import asyncio
import os
import re
from datetime import datetime, timezone

import aiosqlite
from aiogram import Bot, Dispatcher, F, Router
from aiogram.client.default import DefaultBotProperties
from aiogram.enums import ParseMode
from aiogram.filters import CommandStart, Command, StateFilter
from aiogram.fsm.context import FSMContext
from aiogram.fsm.state import State, StatesGroup
from aiogram.fsm.storage.memory import MemoryStorage
from aiogram.types import (
    Message,
    User,
    ReplyKeyboardMarkup,
    KeyboardButton,
    InlineKeyboardButton,
    InlineKeyboardMarkup,
)
from dotenv import load_dotenv

# =========================
# ENV
# =========================
load_dotenv()
BOT_TOKEN = os.getenv("BOT_TOKEN", "").strip()
OWNER_ID = int(os.getenv("OWNER_ID", "0"))

if not BOT_TOKEN or OWNER_ID == 0:
    raise RuntimeError("Заполни BOT_TOKEN и OWNER_ID в .env")

# =========================
# ROLES
# =========================
ROLE_OWNER = "owner"
ROLE_ADMIN = "admin"
ROLE_USER = "user"

ROLE_LABELS = {
    ROLE_OWNER: "Владелец",
    ROLE_ADMIN: "Администратор",
    ROLE_USER: "Пользователь",
}

SUPPORT_ROLES = {ROLE_OWNER, ROLE_ADMIN}          # поддержка: владелец + админы
APP_REVIEW_ROLES = {ROLE_OWNER}                   # заявки проверяет только владелец
COMPLAINT_REVIEW_ROLES = {ROLE_OWNER, ROLE_ADMIN} # жалобы смотрят владелец+админы

TICKET_STATUS_LABEL = {
    "open": "ОТКРЫТ",
    "closed": "ЗАКРЫТ",
}

COMPLAINT_STATUS_LABEL = {
    "pending": "ОЖИДАЕТ",
    "resolved": "РЕШЕНО",
    "rejected": "ОТКЛОНЕНО",
}

APP_TYPE_LABEL = {
    "admin": "Администратор",
    "moderator": "Модератор",
}

COMPLAINT_TYPE_LABEL = {
    "player": "на игрока",
    "admin": "на администратора",
}

# =========================
# TEXTS
# =========================
FAQ_TEXT = (
    "📌 FAQ\n\n"
    "— Поддержка: нажми «🆘 Поддержка», пиши сообщения — они сохраняются.\n"
    "  Саппорт увидит историю после взятия тикета.\n"
    "— Сменить ник: «🎮 Сменить ник».\n"
    "— Заявки: заполни анкету одним сообщением и жди решения владельца.\n"
    "— Жалоба: «🚨 Подать жалобу» → выбери тип и отправь текст/фото/видео/файл.\n"
)

ADMIN_FORM = (
    "👑 Заявка на Администратора\n\n"
    "Пожалуйста, ответьте на следующие вопросы:\n\n"
    "1. Ваш возраст\n"
    "2. Ваш Никнейм Minecraft\n"
    "3. Ваше имя\n"
    "4. Время которое вы отыграли на сервере\n"
    "5. Время которое вы готовы уделять на должности Администратора\n"
    "6. Имеется ли у вас опыт работы - Администратором на серверах?\n"
    "7. В чём заключается работа Администратора по вашему мнению?\n\n"
    "✅ Отправьте все ответы ОДНИМ сообщением, разделяя их номерами."
)

MOD_FORM = (
    "🛡 Заявка на Модератора\n\n"
    "Пожалуйста, ответьте на следующие вопросы:\n\n"
    "1. Ваш возраст\n"
    "2. Ваш никнейм Minecraft\n"
    "3. Ваше имя\n"
    "4. Время которое вы отыграли на сервере\n"
    "5. Время которое вы готовы уделять на должности Модератора\n"
    "6. Имеется ли у вас опыт работы на должности Модератора?\n"
    "7. В чём заключается работа модератора по вашему мнению?\n\n"
    "✅ Отправьте все ответы ОДНИМ сообщением, разделяя их номерами."
)

DONATE_TEXT = (
    "Если вам нравится проект SUNTIX и вы хотите внести вклад в его развитие, вы можете поддержать сервер.\n"
    "Ваша поддержка помогает обеспечивать стабильную работу и постепенное развитие проекта."
)
DONATE_URL = "https://dalink.to/suntix"

# =========================
# BUTTONS (ReplyKeyboard)
# =========================
BTN_FAQ = "📖 FAQ"
BTN_SUPPORT = "🆘 Поддержка"
BTN_USER_CLOSE_TICKET = "✅ Закрыть мой тикет"
BTN_CHANGE_NICK = "🎮 Сменить ник"
BTN_DONATE = "💖 Донат"

BTN_APP_ADMIN = "📝 Заявка в админы"
BTN_APP_MOD = "📝 Заявка в модерацию"

BTN_COMPLAINT = "🚨 Подать жалобу"
BTN_COMPL_PLAYER = "👤 На игрока"
BTN_COMPL_ADMIN = "🛡 На администратора"

BTN_TICKETS = "🎫 Тикеты"
BTN_APPS = "📥 Заявки"
BTN_OWNER = "👑 Управление"
BTN_COMPLAINTS_LIST = "🚨 Жалобы"

BTN_COMPLAINTS_HISTORY = "📜 История жалоб"
BTN_TICKETS_HISTORY = "📜 История тикетов"

BTN_BROADCAST = "📣 Рассылка всем"

BTN_BACK = "⬅️ Назад"
BTN_REFRESH = "🔄 Обновить"
BTN_PREV = "◀️"
BTN_NEXT = "▶️"

BTN_TAKE = "📥 Взять тикет"
BTN_TRANSFER = "🔁 Передать тикет"
BTN_CLOSE = "✅ Закрыть тикет"
BTN_STEAL = "👑 Забрать тикет"
BTN_CLEAR_ACTIVE = "✖️ Сбросить активный"

BTN_APP_APPROVE = "✅ Принять заявку"
BTN_APP_REJECT = "❌ Отклонить заявку"

BTN_ADD_ADMIN = "👮 Добавить админа"
BTN_REMOVE_ADMIN = "👮 Снять админа"
BTN_BLOCK = "⛔ Блок"
BTN_UNBLOCK = "✅ Анблок"
BTN_BLOCKED_LIST = "📋 Заблокированные"

BTN_COMPL_RESOLVED = "✅ Решено"
BTN_COMPL_REJECTED = "❌ Отклонено"

# фильтры (истории)
BTN_FILTER_TICKETS_ALL = "🔎 Тикеты: все"
BTN_FILTER_TICKETS_CLOSED = "🔎 Тикеты: только закрытые"
BTN_FILTER_COMPLAINTS_ALL = "🔎 Жалобы: все"
BTN_FILTER_COMPLAINTS_REJECTED = "🔎 Жалобы: только отклонённые"

# =========================
# UI FILTER (чтобы кнопки не улетали в тикеты/жалобы)
# =========================
STATIC_UI_TEXTS = {
    BTN_FAQ, BTN_SUPPORT, BTN_USER_CLOSE_TICKET, BTN_CHANGE_NICK, BTN_DONATE,
    BTN_APP_ADMIN, BTN_APP_MOD,
    BTN_COMPLAINT, BTN_COMPL_PLAYER, BTN_COMPL_ADMIN,
    BTN_TICKETS, BTN_APPS, BTN_OWNER, BTN_COMPLAINTS_LIST,
    BTN_COMPLAINTS_HISTORY, BTN_TICKETS_HISTORY,
    BTN_BROADCAST,
    BTN_BACK, BTN_REFRESH, BTN_PREV, BTN_NEXT,
    BTN_TAKE, BTN_TRANSFER, BTN_CLOSE, BTN_STEAL, BTN_CLEAR_ACTIVE,
    BTN_APP_APPROVE, BTN_APP_REJECT,
    BTN_ADD_ADMIN, BTN_REMOVE_ADMIN, BTN_BLOCK, BTN_UNBLOCK, BTN_BLOCKED_LIST,
    BTN_COMPL_RESOLVED, BTN_COMPL_REJECTED,
    BTN_FILTER_TICKETS_ALL, BTN_FILTER_TICKETS_CLOSED,
    BTN_FILTER_COMPLAINTS_ALL, BTN_FILTER_COMPLAINTS_REJECTED,
}


def is_ui_text(text: str) -> bool:
    t = (text or "").strip()
    if not t:
        return True
    if t in STATIC_UI_TEXTS:
        return True
    if t.startswith("🎫 #") or t.startswith("📝 #") or t.startswith("🚨 #"):
        return True
    if t.startswith("👑 ") or t.startswith("🛡 "):
        return True
    return False


# =========================
# UTILS
# =========================
def now_utc_iso() -> str:
    return datetime.now(timezone.utc).isoformat()


def chunk_text(text: str, limit: int = 3800) -> list[str]:
    parts, cur = [], ""
    for line in text.splitlines(True):
        if len(cur) + len(line) > limit:
            parts.append(cur)
            cur = ""
        cur += line
    if cur:
        parts.append(cur)
    return parts


def kb(rows: list[list[str]], resize: bool = True) -> ReplyKeyboardMarkup:
    return ReplyKeyboardMarkup(
        keyboard=[[KeyboardButton(text=x) for x in row] for row in rows],
        resize_keyboard=resize,
    )


def kb_main(role: str, user_has_open_ticket: bool = False) -> ReplyKeyboardMarkup:
    if role == ROLE_USER:
        if user_has_open_ticket:
            return kb([[BTN_USER_CLOSE_TICKET]])
        return kb([
            [BTN_FAQ, BTN_SUPPORT],
            [BTN_CHANGE_NICK, BTN_DONATE],
            [BTN_APP_ADMIN, BTN_APP_MOD],
            [BTN_COMPLAINT],
        ])

    if role == ROLE_ADMIN:
        return kb([
            [BTN_TICKETS, BTN_COMPLAINTS_LIST],
            [BTN_CHANGE_NICK, BTN_DONATE],
        ])

    if role == ROLE_OWNER:
        return kb([
            [BTN_TICKETS, BTN_APPS],
            [BTN_COMPLAINTS_LIST],
            [BTN_COMPLAINTS_HISTORY, BTN_TICKETS_HISTORY],
            [BTN_OWNER],
            [BTN_CHANGE_NICK, BTN_DONATE],
        ])

    return kb([[BTN_BACK]])


def kb_ticket_actions(role: str, viewer_id: int, assigned_to: int | None) -> ReplyKeyboardMarkup:
    rows: list[list[str]] = []
    if assigned_to is None:
        rows.append([BTN_TAKE])
    if assigned_to == viewer_id:
        rows.append([BTN_TRANSFER, BTN_CLOSE])
        rows.append([BTN_CLEAR_ACTIVE])
    if role == ROLE_OWNER and assigned_to is not None and assigned_to != viewer_id:
        rows.append([BTN_STEAL])
    rows.append([BTN_BACK])
    return kb(rows)


def kb_app_actions() -> ReplyKeyboardMarkup:
    return kb([[BTN_APP_APPROVE, BTN_APP_REJECT], [BTN_BACK]])


def kb_complaint_menu() -> ReplyKeyboardMarkup:
    return kb([[BTN_COMPL_PLAYER, BTN_COMPL_ADMIN], [BTN_BACK]])


def kb_complaint_actions() -> ReplyKeyboardMarkup:
    return kb([[BTN_COMPL_RESOLVED, BTN_COMPL_REJECTED], [BTN_BACK]])


def parse_ticket_button(text: str) -> int | None:
    m = re.search(r"🎫\s*#(\d+)", text or "")
    return int(m.group(1)) if m else None


def parse_app_button(text: str) -> int | None:
    m = re.search(r"📝\s*#(\d+)", text or "")
    return int(m.group(1)) if m else None


def parse_complaint_button(text: str) -> int | None:
    m = re.search(r"🚨\s*#(\d+)", text or "")
    return int(m.group(1)) if m else None


def parse_id_or_username(s: str) -> tuple[int | None, str | None]:
    t = (s or "").strip()
    if not t:
        return None, None
    if t.startswith("@"):
        return None, t
    if t.isdigit():
        return int(t), None
    return None, None


def mc_valid(nick: str) -> bool:
    return bool(re.fullmatch(r"[A-Za-z0-9_]{3,16}", nick or ""))


def staff_user_tag(username: str | None, mc_nick: str | None, user_id: int) -> str:
    u = f"@{username}" if username else f"{user_id}"
    mc = f"mc:{mc_nick}" if mc_nick else "mc:?"
    return f"{u} | {mc} ({user_id})"


def fmt_user_line(user_id: int, username: str | None, mc_nick: str | None, first: str | None, last: str | None) -> str:
    uname = f"@{username}" if username else "(нет username)"
    mc = f"mc:{mc_nick}" if mc_nick else "mc:(не указан)"
    name = " ".join([x for x in [first, last] if x]).strip()
    return f"{user_id} — {uname} — {mc}" + (f" — {name}" if name else "")


def extract_media(message: Message):
    """Возвращает (file_type, file_id, file_unique_id, caption_text) для photo/video/document."""
    if message.photo:
        ph = message.photo[-1]
        return "photo", ph.file_id, ph.file_unique_id, (message.caption or "").strip()
    if message.video:
        v = message.video
        return "video", v.file_id, v.file_unique_id, (message.caption or "").strip()
    if message.document:
        d = message.document
        return "document", d.file_id, d.file_unique_id, (message.caption or "").strip()
    return None, None, None, ""


# =========================
# FSM
# =========================
class Profile(StatesGroup):
    waiting_mc_nick = State()


class AppForm(StatesGroup):
    waiting_admin_form = State()
    waiting_mod_form = State()


class ComplaintFlow(StatesGroup):
    choose_type = State()
    waiting_player = State()
    waiting_admin = State()


class ComplaintReview(StatesGroup):
    list_ = State()
    view = State()


class ComplaintHistory(StatesGroup):
    list_ = State()
    view = State()


class TicketHistory(StatesGroup):
    list_ = State()
    view = State()


class StaffFlow(StatesGroup):
    tickets_list = State()
    ticket_view = State()
    ticket_transfer = State()
    apps_list = State()
    app_view = State()


class OwnerManage(StatesGroup):
    add_admin = State()
    remove_admin = State()
    block_user = State()
    unblock_user = State()
    broadcast = State()


# =========================
# DB
# =========================
class DB:
    def __init__(self, path: str = "bot.sqlite3"):
        self.path = path
        self._conn: aiosqlite.Connection | None = None
        self.duplicates_to_notify: list[tuple[int, str]] = []

    async def connect(self):
        self._conn = await aiosqlite.connect(self.path)
        self._conn.row_factory = aiosqlite.Row

    @property
    def conn(self) -> aiosqlite.Connection:
        if not self._conn:
            raise RuntimeError("DB not connected")
        return self._conn

    async def init(self):
        await self.connect()
        await self.conn.executescript(
            """
            PRAGMA foreign_keys = ON;

            CREATE TABLE IF NOT EXISTS users (
                user_id     INTEGER PRIMARY KEY,
                role        TEXT NOT NULL DEFAULT 'user',
                is_blocked  INTEGER NOT NULL DEFAULT 0,
                created_at  TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS applications (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id     INTEGER NOT NULL,
                type        TEXT NOT NULL,
                status      TEXT NOT NULL,
                form_text   TEXT,
                created_at  TEXT NOT NULL,
                decided_by  INTEGER,
                decided_at  TEXT,
                comment     TEXT,
                FOREIGN KEY(user_id) REFERENCES users(user_id) ON DELETE CASCADE
            );
            CREATE INDEX IF NOT EXISTS idx_app_status ON applications(status);

            CREATE TABLE IF NOT EXISTS tickets (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id     INTEGER NOT NULL,
                status      TEXT NOT NULL,
                assigned_to INTEGER,
                taken_at    TEXT,
                closed_at   TEXT,
                created_at  TEXT NOT NULL,
                updated_at  TEXT NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(user_id) ON DELETE CASCADE
            );
            CREATE INDEX IF NOT EXISTS idx_ticket_status ON tickets(status);
            CREATE INDEX IF NOT EXISTS idx_ticket_assignee ON tickets(assigned_to);

            CREATE TABLE IF NOT EXISTS ticket_messages (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                ticket_id   INTEGER NOT NULL,
                sender_role TEXT NOT NULL,
                sender_id   INTEGER NOT NULL,
                text        TEXT NOT NULL,
                created_at  TEXT NOT NULL,
                FOREIGN KEY(ticket_id) REFERENCES tickets(id) ON DELETE CASCADE
            );
            CREATE INDEX IF NOT EXISTS idx_ticket_msg_ticket ON ticket_messages(ticket_id);

            CREATE TABLE IF NOT EXISTS staff_active (
                staff_id    INTEGER PRIMARY KEY,
                ticket_id   INTEGER,
                updated_at  TEXT
            );

            CREATE TABLE IF NOT EXISTS complaints (
                id          INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id     INTEGER NOT NULL,
                type        TEXT NOT NULL,
                text        TEXT NOT NULL,
                created_at  TEXT NOT NULL,
                FOREIGN KEY(user_id) REFERENCES users(user_id) ON DELETE CASCADE
            );
            CREATE INDEX IF NOT EXISTS idx_complaints_type ON complaints(type);
            """
        )

        # миграции users
        for sql in [
            "ALTER TABLE users ADD COLUMN username TEXT",
            "ALTER TABLE users ADD COLUMN first_name TEXT",
            "ALTER TABLE users ADD COLUMN last_name TEXT",
            "ALTER TABLE users ADD COLUMN updated_at TEXT",
            "ALTER TABLE users ADD COLUMN mc_nick TEXT",
        ]:
            try:
                await self.conn.execute(sql)
            except aiosqlite.OperationalError:
                pass

        # миграции ticket_messages (вложения)
        for sql in [
            "ALTER TABLE ticket_messages ADD COLUMN file_type TEXT",
            "ALTER TABLE ticket_messages ADD COLUMN file_id TEXT",
            "ALTER TABLE ticket_messages ADD COLUMN file_unique_id TEXT",
            "ALTER TABLE ticket_messages ADD COLUMN caption TEXT",
        ]:
            try:
                await self.conn.execute(sql)
            except aiosqlite.OperationalError:
                pass

        # жалобы: статус и решение (миграции)
        for sql in [
            "ALTER TABLE complaints ADD COLUMN status TEXT",
            "ALTER TABLE complaints ADD COLUMN decided_by INTEGER",
            "ALTER TABLE complaints ADD COLUMN decided_at TEXT",
            "ALTER TABLE complaints ADD COLUMN decision TEXT",
        ]:
            try:
                await self.conn.execute(sql)
            except aiosqlite.OperationalError:
                pass

        try:
            await self.conn.execute("UPDATE complaints SET status='pending' WHERE status IS NULL OR status=''")
        except Exception:
            pass

        # таблица для вложений жалоб
        await self.conn.execute(
            """
            CREATE TABLE IF NOT EXISTS complaint_attachments (
                id              INTEGER PRIMARY KEY AUTOINCREMENT,
                complaint_id    INTEGER NOT NULL,
                file_type       TEXT NOT NULL,
                file_id         TEXT NOT NULL,
                file_unique_id  TEXT,
                caption         TEXT,
                created_at      TEXT NOT NULL,
                FOREIGN KEY(complaint_id) REFERENCES complaints(id) ON DELETE CASCADE
            );
            """
        )
        await self.conn.execute("CREATE INDEX IF NOT EXISTS idx_compl_att_comp ON complaint_attachments(complaint_id)")
        await self.conn.execute("CREATE INDEX IF NOT EXISTS idx_compl_status ON complaints(status)")
        await self.conn.commit()

        await self.conn.execute("UPDATE users SET role='user' WHERE role NOT IN ('owner','admin','user')")
        await self.conn.commit()

        # дубликаты ников
        self.duplicates_to_notify = await self.resolve_duplicate_mc_nicks()

        # уникальный индекс (на будущее)
        try:
            await self.conn.execute(
                "CREATE UNIQUE INDEX IF NOT EXISTS ux_users_mc_nick ON users(mc_nick COLLATE NOCASE) WHERE mc_nick IS NOT NULL"
            )
            await self.conn.commit()
        except Exception:
            pass

    async def ensure_user(self, user_id: int):
        cur = await self.conn.execute("SELECT user_id FROM users WHERE user_id=?", (user_id,))
        if await cur.fetchone():
            return
        role = ROLE_OWNER if user_id == OWNER_ID else ROLE_USER
        await self.conn.execute(
            "INSERT INTO users(user_id, role, is_blocked, created_at, updated_at) VALUES(?,?,?,?,?)",
            (user_id, role, 0, now_utc_iso(), now_utc_iso()),
        )
        await self.conn.commit()

    async def touch_user(self, tg_user: User):
        await self.ensure_user(tg_user.id)
        await self.conn.execute(
            "UPDATE users SET username=?, first_name=?, last_name=?, updated_at=? WHERE user_id=?",
            (tg_user.username, tg_user.first_name, tg_user.last_name, now_utc_iso(), tg_user.id),
        )
        await self.conn.commit()

    async def get_user(self, user_id: int):
        await self.ensure_user(user_id)
        cur = await self.conn.execute(
            "SELECT user_id, role, is_blocked, username, first_name, last_name, mc_nick FROM users WHERE user_id=?",
            (user_id,),
        )
        return await cur.fetchone()

    async def get_role(self, user_id: int) -> str:
        row = await self.get_user(user_id)
        return row["role"]

    async def set_role(self, user_id: int, role: str):
        await self.ensure_user(user_id)
        await self.conn.execute("UPDATE users SET role=? WHERE user_id=?", (role, user_id))
        await self.conn.commit()

    async def is_blocked(self, user_id: int) -> bool:
        row = await self.get_user(user_id)
        return bool(row["is_blocked"])

    async def set_block(self, user_id: int, blocked: bool):
        await self.ensure_user(user_id)
        await self.conn.execute("UPDATE users SET is_blocked=? WHERE user_id=?", (1 if blocked else 0, user_id))
        await self.conn.commit()

    async def get_mc_nick(self, user_id: int) -> str | None:
        row = await self.get_user(user_id)
        return row["mc_nick"]

    async def is_mc_nick_taken(self, mc_nick: str, except_user_id: int) -> bool:
        cur = await self.conn.execute(
            "SELECT user_id FROM users WHERE mc_nick = ? COLLATE NOCASE AND user_id <> ? LIMIT 1",
            (mc_nick, except_user_id),
        )
        return (await cur.fetchone()) is not None

    async def set_mc_nick(self, user_id: int, mc_nick: str):
        await self.ensure_user(user_id)
        if await self.is_mc_nick_taken(mc_nick, except_user_id=user_id):
            raise ValueError("taken")
        await self.conn.execute(
            "UPDATE users SET mc_nick=?, updated_at=? WHERE user_id=?",
            (mc_nick, now_utc_iso(), user_id),
        )
        await self.conn.commit()

    async def resolve_duplicate_mc_nicks(self) -> list[tuple[int, str]]:
        to_notify: list[tuple[int, str]] = []
        cur = await self.conn.execute(
            """
            SELECT mc_nick
            FROM users
            WHERE mc_nick IS NOT NULL
            GROUP BY mc_nick COLLATE NOCASE
            HAVING COUNT(*) > 1
            """
        )
        dups = await cur.fetchall()
        if not dups:
            return to_notify

        for row in dups:
            nick = row["mc_nick"]
            cur2 = await self.conn.execute(
                """
                SELECT user_id
                FROM users
                WHERE mc_nick = ? COLLATE NOCASE
                ORDER BY COALESCE(updated_at, created_at) ASC, user_id ASC
                """,
                (nick,),
            )
            users = await cur2.fetchall()
            if len(users) <= 1:
                continue
            for u in users[1:]:
                uid = int(u["user_id"])
                await self.conn.execute(
                    "UPDATE users SET mc_nick=NULL, updated_at=? WHERE user_id=?",
                    (now_utc_iso(), uid),
                )
                to_notify.append((uid, nick))

        await self.conn.commit()
        return to_notify

    async def find_user_id_by_username(self, username: str) -> int | None:
        uname = username.lstrip("@")
        cur = await self.conn.execute(
            "SELECT user_id FROM users WHERE lower(username)=lower(?) LIMIT 1",
            (uname,),
        )
        row = await cur.fetchone()
        return int(row["user_id"]) if row else None

    async def list_support_staff_ids(self) -> list[int]:
        cur = await self.conn.execute("SELECT user_id FROM users WHERE role IN ('owner','admin')")
        rows = await cur.fetchall()
        return [int(r["user_id"]) for r in rows]

    async def list_all_user_ids(self) -> list[int]:
        cur = await self.conn.execute("SELECT user_id FROM users")
        rows = await cur.fetchall()
        return [int(r["user_id"]) for r in rows]

    async def list_blocked(self, limit: int = 50, offset: int = 0):
        cur = await self.conn.execute(
            "SELECT user_id, username, first_name, last_name, mc_nick FROM users WHERE is_blocked=1 ORDER BY updated_at DESC LIMIT ? OFFSET ?",
            (limit, offset),
        )
        return await cur.fetchall()

    # applications
    async def has_pending_application(self, user_id: int, app_type: str) -> bool:
        cur = await self.conn.execute(
            "SELECT 1 FROM applications WHERE user_id=? AND type=? AND status='pending' LIMIT 1",
            (user_id, app_type),
        )
        return (await cur.fetchone()) is not None

    async def create_application(self, user_id: int, app_type: str, form_text: str) -> int:
        await self.ensure_user(user_id)
        await self.conn.execute(
            "INSERT INTO applications(user_id, type, status, form_text, created_at) VALUES(?, ?, 'pending', ?, ?)",
            (user_id, app_type, form_text, now_utc_iso()),
        )
        await self.conn.commit()
        cur = await self.conn.execute("SELECT last_insert_rowid() AS id")
        row = await cur.fetchone()
        return int(row["id"])

    async def list_pending_applications_joined(self):
        cur = await self.conn.execute(
            """
            SELECT a.*, u.username, u.mc_nick
            FROM applications a
            JOIN users u ON u.user_id=a.user_id
            WHERE a.status='pending'
            ORDER BY a.id ASC
            """
        )
        return await cur.fetchall()

    async def get_application(self, app_id: int):
        cur = await self.conn.execute("SELECT * FROM applications WHERE id=?", (app_id,))
        return await cur.fetchone()

    async def decide_application(self, app_id: int, status: str, decided_by: int, comment: str | None):
        await self.conn.execute(
            "UPDATE applications SET status=?, decided_by=?, decided_at=?, comment=? WHERE id=?",
            (status, decided_by, now_utc_iso(), comment, app_id),
        )
        await self.conn.commit()

    # tickets
    async def get_open_ticket_by_user(self, user_id: int):
        cur = await self.conn.execute(
            "SELECT * FROM tickets WHERE user_id=? AND status='open' ORDER BY id DESC LIMIT 1",
            (user_id,),
        )
        return await cur.fetchone()

    async def create_ticket(self, user_id: int) -> int:
        await self.ensure_user(user_id)
        await self.conn.execute(
            "INSERT INTO tickets(user_id, status, assigned_to, created_at, updated_at) VALUES(?, 'open', NULL, ?, ?)",
            (user_id, now_utc_iso(), now_utc_iso()),
        )
        await self.conn.commit()
        cur = await self.conn.execute("SELECT last_insert_rowid() AS id")
        row = await cur.fetchone()
        return int(row["id"])

    async def add_ticket_message_text(self, ticket_id: int, sender_role: str, sender_id: int, text: str):
        await self.conn.execute(
            """
            INSERT INTO ticket_messages(ticket_id, sender_role, sender_id, text, created_at)
            VALUES(?,?,?,?,?)
            """,
            (ticket_id, sender_role, sender_id, text, now_utc_iso()),
        )
        await self.conn.execute("UPDATE tickets SET updated_at=? WHERE id=?", (now_utc_iso(), ticket_id))
        await self.conn.commit()

    async def add_ticket_message_media(
        self,
        ticket_id: int,
        sender_role: str,
        sender_id: int,
        file_type: str,
        file_id: str,
        file_unique_id: str | None,
        caption: str,
    ):
        text = caption or ""
        await self.conn.execute(
            """
            INSERT INTO ticket_messages(ticket_id, sender_role, sender_id, text, created_at, file_type, file_id, file_unique_id, caption)
            VALUES(?,?,?,?,?,?,?,?,?)
            """,
            (ticket_id, sender_role, sender_id, text, now_utc_iso(), file_type, file_id, file_unique_id, caption),
        )
        await self.conn.execute("UPDATE tickets SET updated_at=? WHERE id=?", (now_utc_iso(), ticket_id))
        await self.conn.commit()

    async def get_ticket(self, ticket_id: int):
        cur = await self.conn.execute("SELECT * FROM tickets WHERE id=?", (ticket_id,))
        return await cur.fetchone()

    async def list_unassigned_tickets_joined(self):
        cur = await self.conn.execute(
            """
            SELECT t.*, u.username, u.mc_nick
            FROM tickets t
            JOIN users u ON u.user_id=t.user_id
            WHERE t.status='open' AND t.assigned_to IS NULL
            ORDER BY t.updated_at ASC
            """
        )
        return await cur.fetchall()

    async def list_assigned_tickets_joined(self, staff_id: int):
        cur = await self.conn.execute(
            """
            SELECT t.*, u.username, u.mc_nick
            FROM tickets t
            JOIN users u ON u.user_id=t.user_id
            WHERE t.status='open' AND t.assigned_to=?
            ORDER BY t.updated_at DESC
            """,
            (staff_id,),
        )
        return await cur.fetchall()

    async def list_all_tickets_joined(self, limit: int = 300):
        cur = await self.conn.execute(
            """
            SELECT t.*,
                   u.username AS u_username, u.mc_nick AS u_mc,
                   a.username AS a_username, a.mc_nick AS a_mc
            FROM tickets t
            JOIN users u ON u.user_id=t.user_id
            LEFT JOIN users a ON a.user_id=t.assigned_to
            ORDER BY t.id DESC
            LIMIT ?
            """,
            (limit,),
        )
        return await cur.fetchall()

    async def assign_ticket(self, ticket_id: int, staff_id: int):
        await self.conn.execute(
            "UPDATE tickets SET assigned_to=?, taken_at=COALESCE(taken_at, ?), updated_at=? WHERE id=? AND status='open'",
            (staff_id, now_utc_iso(), now_utc_iso(), ticket_id),
        )
        await self.conn.commit()

    async def clear_active_by_ticket(self, ticket_id: int):
        await self.conn.execute(
            "UPDATE staff_active SET ticket_id=NULL, updated_at=? WHERE ticket_id=?",
            (now_utc_iso(), ticket_id),
        )
        await self.conn.commit()

    async def close_ticket(self, ticket_id: int):
        await self.conn.execute(
            "UPDATE tickets SET status='closed', closed_at=?, updated_at=? WHERE id=? AND status='open'",
            (now_utc_iso(), now_utc_iso(), ticket_id),
        )
        await self.conn.commit()
        await self.clear_active_by_ticket(ticket_id)

    async def get_ticket_history(self, ticket_id: int, limit: int = 300):
        cur = await self.conn.execute(
            """
            SELECT id, ticket_id, sender_role, sender_id, text, created_at, file_type, file_id, file_unique_id, caption
            FROM ticket_messages
            WHERE ticket_id=?
            ORDER BY id ASC
            LIMIT ?
            """,
            (ticket_id, limit),
        )
        return await cur.fetchall()

    # staff active
    async def set_active_ticket(self, staff_id: int, ticket_id: int | None):
        await self.conn.execute(
            """
            INSERT INTO staff_active(staff_id, ticket_id, updated_at)
            VALUES(?,?,?)
            ON CONFLICT(staff_id) DO UPDATE SET ticket_id=excluded.ticket_id, updated_at=excluded.updated_at
            """,
            (staff_id, ticket_id, now_utc_iso()),
        )
        await self.conn.commit()

    async def get_active_ticket(self, staff_id: int) -> int | None:
        cur = await self.conn.execute("SELECT ticket_id FROM staff_active WHERE staff_id=? LIMIT 1", (staff_id,))
        row = await cur.fetchone()
        if not row:
            return None
        return int(row["ticket_id"]) if row["ticket_id"] is not None else None

    # complaints
    async def create_complaint(self, user_id: int, ctype: str, text: str) -> int:
        await self.ensure_user(user_id)
        await self.conn.execute(
            "INSERT INTO complaints(user_id, type, text, created_at, status) VALUES(?,?,?,?, 'pending')",
            (user_id, ctype, text, now_utc_iso()),
        )
        await self.conn.commit()
        cur = await self.conn.execute("SELECT last_insert_rowid() AS id")
        row = await cur.fetchone()
        return int(row["id"])

    async def add_complaint_attachment(
        self,
        complaint_id: int,
        file_type: str,
        file_id: str,
        file_unique_id: str | None,
        caption: str,
    ):
        await self.conn.execute(
            """
            INSERT INTO complaint_attachments(complaint_id, file_type, file_id, file_unique_id, caption, created_at)
            VALUES(?,?,?,?,?,?)
            """,
            (complaint_id, file_type, file_id, file_unique_id, caption, now_utc_iso()),
        )
        await self.conn.commit()

    async def list_pending_complaints_joined(self, limit: int = 200, offset: int = 0):
        cur = await self.conn.execute(
            """
            SELECT c.*, u.username, u.mc_nick
            FROM complaints c
            JOIN users u ON u.user_id=c.user_id
            WHERE c.status='pending'
            ORDER BY c.id DESC
            LIMIT ? OFFSET ?
            """,
            (limit, offset),
        )
        return await cur.fetchall()

    async def list_all_complaints_joined(self, limit: int = 300, offset: int = 0):
        cur = await self.conn.execute(
            """
            SELECT c.*,
                   u.username AS u_username, u.mc_nick AS u_mc,
                   d.username AS d_username, d.mc_nick AS d_mc
            FROM complaints c
            JOIN users u ON u.user_id=c.user_id
            LEFT JOIN users d ON d.user_id=c.decided_by
            ORDER BY c.id DESC
            LIMIT ? OFFSET ?
            """,
            (limit, offset),
        )
        return await cur.fetchall()

    async def get_complaint_joined(self, complaint_id: int):
        cur = await self.conn.execute(
            """
            SELECT c.*,
                   u.username AS u_username, u.mc_nick AS u_mc,
                   d.username AS d_username, d.mc_nick AS d_mc
            FROM complaints c
            JOIN users u ON u.user_id=c.user_id
            LEFT JOIN users d ON d.user_id=c.decided_by
            WHERE c.id=?
            LIMIT 1
            """,
            (complaint_id,),
        )
        return await cur.fetchone()

    async def decide_complaint(self, complaint_id: int, decided_by: int, status: str, decision: str):
        await self.conn.execute(
            """
            UPDATE complaints
            SET status=?, decided_by=?, decided_at=?, decision=?
            WHERE id=? AND status='pending'
            """,
            (status, decided_by, now_utc_iso(), decision, complaint_id),
        )
        await self.conn.commit()

    async def list_complaint_attachments(self, complaint_id: int):
        cur = await self.conn.execute(
            """
            SELECT * FROM complaint_attachments
            WHERE complaint_id=?
            ORDER BY id ASC
            """,
            (complaint_id,),
        )
        return await cur.fetchall()


db = DB()
router = Router()

# =========================
# HELPERS
# =========================
async def guard_blocked(message: Message) -> bool:
    await db.touch_user(message.from_user)
    if await db.is_blocked(message.from_user.id):
        await message.answer("⛔ Вы заблокированы.")
        return True
    return False


async def notify_support_staff(bot: Bot, text: str):
    ids = await db.list_support_staff_ids()
    for sid in ids:
        try:
            await bot.send_message(sid, text)
        except Exception:
            pass


async def notify_owner(bot: Bot, text: str):
    try:
        await bot.send_message(OWNER_ID, text)
    except Exception:
        pass


async def get_has_open_ticket(user_id: int, role: str) -> bool:
    if role != ROLE_USER:
        return False
    t = await db.get_open_ticket_by_user(user_id)
    return bool(t)


async def send_menu(message: Message, role: str):
    has_ticket = await get_has_open_ticket(message.from_user.id, role)
    await message.answer("Меню:", reply_markup=kb_main(role, user_has_open_ticket=has_ticket))


async def ensure_user_mc_nick(message: Message, state: FSMContext) -> bool:
    """Ник обязателен для ROLE_USER."""
    uid = message.from_user.id
    role = await db.get_role(uid)
    if role != ROLE_USER:
        return True
    mc = await db.get_mc_nick(uid)
    if mc:
        return True
    await state.set_state(Profile.waiting_mc_nick)
    await message.answer(
        "🎮 Чтобы продолжить, укажи свой ник Minecraft.\n"
        "Ник должен быть уникальным.\n"
        "Пример: Steve_123\n\n"
        "Отправь ник одним сообщением (латиница/цифры/underscore, 3-16 символов)."
    )
    return False


async def ensure_staff_mc_nick_for_tickets(message: Message, state: FSMContext) -> bool:
    """Проверка ТОЛЬКО для админа/владельца при открытии тикетов: нужен ник, чтобы подписывать ответы и выбирать в передаче."""
    uid = message.from_user.id
    role = await db.get_role(uid)
    if role not in SUPPORT_ROLES:
        return True
    mc = await db.get_mc_nick(uid)
    if mc:
        return True
    await state.set_state(Profile.waiting_mc_nick)
    await message.answer(
        "🎮 Чтобы работать с тикетами, укажи свой ник Minecraft.\n"
        "Ник должен быть уникальным.\n"
        "Пример: Admin_123\n\n"
        "Отправь ник одним сообщением."
    )
    return False


async def staff_mc_only(staff_id: int) -> str:
    """То, что показываем пользователю — только ник Minecraft сотрудника."""
    u = await db.get_user(staff_id)
    return (u["mc_nick"] or "Саппорт").strip()


async def send_media(bot: Bot, chat_id: int, file_type: str, file_id: str, caption: str | None):
    try:
        if file_type == "photo":
            await bot.send_photo(chat_id, file_id, caption=caption)
        elif file_type == "video":
            await bot.send_video(chat_id, file_id, caption=caption)
        elif file_type == "document":
            await bot.send_document(chat_id, file_id, caption=caption)
        else:
            await bot.send_message(chat_id, caption or "📎 Вложение")
    except Exception:
        pass


async def send_ticket_history_to_chat(bot: Bot, chat_id: int, ticket_id: int, limit: int = 300):
    rows = await db.get_ticket_history(ticket_id, limit=limit)
    if not rows:
        await bot.send_message(chat_id, "История пуста.")
        return

    for r in rows:
        if r["sender_role"] == "user":
            who = "👤 Пользователь"
        else:
            staff_nick = await staff_mc_only(int(r["sender_id"]))
            who = f"🛡 {staff_nick}"

        ft = r["file_type"]
        fid = r["file_id"]
        cap = r["caption"] or r["text"] or ""
        if ft and fid:
            caption = f"{who}: {cap}" if cap else f"{who}: (вложение)"
            await send_media(bot, chat_id, ft, fid, caption=caption[:1024])
        else:
            text = r["text"] or ""
            await bot.send_message(chat_id, f"{who}: {text}" if text else f"{who}: (пусто)")


def donate_inline_kb() -> InlineKeyboardMarkup:
    return InlineKeyboardMarkup(
        inline_keyboard=[[InlineKeyboardButton(text="Поддержать", url=DONATE_URL)]]
    )


# =========================
# START / MENU / NICK / DONATE
# =========================
@router.message(CommandStart())
async def start(message: Message, state: FSMContext):
    if await guard_blocked(message):
        return
    await state.clear()
    role = await db.get_role(message.from_user.id)

    if role == ROLE_USER and not await db.get_mc_nick(message.from_user.id):
        await ensure_user_mc_nick(message, state)
        return

    await message.answer(
        f"Меню. Ваша роль: {ROLE_LABELS.get(role, role)}",
        reply_markup=kb_main(role, user_has_open_ticket=await get_has_open_ticket(message.from_user.id, role)),
    )


@router.message(Command("menu"))
async def menu_cmd(message: Message, state: FSMContext):
    if await guard_blocked(message):
        return
    await state.clear()
    role = await db.get_role(message.from_user.id)

    if role == ROLE_USER and not await db.get_mc_nick(message.from_user.id):
        await ensure_user_mc_nick(message, state)
        return

    await send_menu(message, role)


@router.message(Command("nick"))
async def nick_cmd(message: Message, state: FSMContext):
    if await guard_blocked(message):
        return
    await state.set_state(Profile.waiting_mc_nick)
    await message.answer("🎮 Введите новый уникальный ник Minecraft.\nПример: Steve_123")


@router.message(F.text == BTN_CHANGE_NICK)
async def nick_btn(message: Message, state: FSMContext):
    if await guard_blocked(message):
        return
    await state.set_state(Profile.waiting_mc_nick)
    await message.answer("🎮 Введите новый уникальный ник Minecraft.\nПример: Steve_123")


@router.message(F.text == BTN_DONATE)
async def donate_btn(message: Message):
    if await guard_blocked(message):
        return
    await message.answer(DONATE_TEXT, reply_markup=donate_inline_kb())


# ✅ Важно: глобальная кнопка Назад только когда НЕТ состояния
@router.message(StateFilter(None), F.text == BTN_BACK)
async def back_btn(message: Message, state: FSMContext):
    if await guard_blocked(message):
        return
    await state.clear()
    role = await db.get_role(message.from_user.id)

    if role == ROLE_USER and not await db.get_mc_nick(message.from_user.id):
        await ensure_user_mc_nick(message, state)
        return

    await send_menu(message, role)


# =========================
# PROFILE: SET MC NICK (unique)
# =========================
@router.message(Profile.waiting_mc_nick)
async def set_mc_nickname(message: Message, state: FSMContext):
    if await guard_blocked(message):
        return

    nick = (message.text or "").strip()
    if not mc_valid(nick):
        await message.answer("❌ Ник неверный. Нужно 3-16 символов: латиница/цифры/_.\nПример: Steve_123")
        return

    try:
        await db.set_mc_nick(message.from_user.id, nick)
    except ValueError:
        await message.answer("❌ Этот ник уже занят другим пользователем. Введите другой уникальный ник.")
        return
    except Exception:
        await message.answer("❌ Не удалось сохранить ник. Попробуйте другой.")
        return

    await state.clear()
    role = await db.get_role(message.from_user.id)
    await message.answer(
        f"✅ Ник сохранён: {nick}",
        reply_markup=kb_main(role, user_has_open_ticket=await get_has_open_ticket(message.from_user.id, role)),
    )


# =========================
# USER: FAQ / SUPPORT / CLOSE TICKET / APPLICATIONS
# =========================
@router.message(F.text == BTN_FAQ)
async def faq_btn(message: Message, state: FSMContext):
    if await guard_blocked(message):
        return
    await state.clear()
    role = await db.get_role(message.from_user.id)
    if role != ROLE_USER:
        await message.answer("⛔ Нет доступа.", reply_markup=kb_main(role))
        return
    await message.answer(
        FAQ_TEXT,
        reply_markup=kb_main(role, user_has_open_ticket=await get_has_open_ticket(message.from_user.id, role))
    )


@router.message(F.text == BTN_SUPPORT)
async def support_btn(message: Message, state: FSMContext, bot: Bot):
    if await guard_blocked(message):
        return
    await state.clear()

    if not await ensure_user_mc_nick(message, state):
        return

    uid = message.from_user.id
    role = await db.get_role(uid)
    if role != ROLE_USER:
        await message.answer("⛔ Нет доступа.", reply_markup=kb_main(role))
        return

    t = await db.get_open_ticket_by_user(uid)
    u = await db.get_user(uid)
    user_mc = u["mc_nick"] or "без ника"

    if not t:
        tid = await db.create_ticket(uid)
        await message.answer(
            f"🎫 Тикет создан: #{tid}\n"
            "Пиши сообщения/фото/видео/файлы — всё сохраняется.\n"
            "Саппорт увидит историю после взятия тикета.\n"
            "Диалог будет идти, пока тикет не закроют.",
            reply_markup=kb_main(role, user_has_open_ticket=True),
        )
        await notify_support_staff(bot, f"🆘 Создан тикет #{tid} от mc:{user_mc} (ожидает взятия)")
    else:
        await message.answer(
            f"🎫 У вас уже есть открытый тикет: #{t['id']}\n"
            "Пиши сообщения/фото/видео/файлы — всё сохраняется и будет видно после взятия.",
            reply_markup=kb_main(role, user_has_open_ticket=True),
        )


@router.message(F.text == BTN_USER_CLOSE_TICKET)
async def user_close_ticket(message: Message, state: FSMContext, bot: Bot):
    if await guard_blocked(message):
        return
    await state.clear()

    uid = message.from_user.id
    role = await db.get_role(uid)
    if role != ROLE_USER:
        await message.answer("⛔ Нет доступа.", reply_markup=kb_main(role))
        return

    t = await db.get_open_ticket_by_user(uid)
    if not t:
        await message.answer("У вас нет открытого тикета.", reply_markup=kb_main(role, user_has_open_ticket=False))
        return

    tid = int(t["id"])
    assigned = t["assigned_to"]

    await db.close_ticket(tid)

    u = await db.get_user(uid)
    user_mc = u["mc_nick"] or "без ника"
    if assigned is not None:
        try:
            await bot.send_message(int(assigned), f"🚫 Пользователь mc:{user_mc} закрыл тикет #{tid}.")
        except Exception:
            pass
    else:
        await notify_support_staff(bot, f"🚫 Пользователь mc:{user_mc} закрыл тикет #{tid} до взятия.")

    await message.answer(f"✅ Ваш тикет #{tid} закрыт.", reply_markup=kb_main(role, user_has_open_ticket=False))


@router.message(F.text == BTN_APP_ADMIN)
async def apply_admin_btn(message: Message, state: FSMContext):
    if await guard_blocked(message):
        return
    await state.clear()

    if not await ensure_user_mc_nick(message, state):
        return

    uid = message.from_user.id
    role = await db.get_role(uid)
    if role != ROLE_USER:
        await message.answer("⛔ Нет доступа.", reply_markup=kb_main(role))
        return
    if await db.has_pending_application(uid, "admin"):
        await message.answer("У вас уже есть активная заявка в админы.", reply_markup=kb_main(role, user_has_open_ticket=await get_has_open_ticket(uid, role)))
        return

    await state.set_state(AppForm.waiting_admin_form)
    await message.answer(ADMIN_FORM, reply_markup=kb_main(role, user_has_open_ticket=await get_has_open_ticket(uid, role)))


@router.message(F.text == BTN_APP_MOD)
async def apply_mod_btn(message: Message, state: FSMContext):
    if await guard_blocked(message):
        return
    await state.clear()

    if not await ensure_user_mc_nick(message, state):
        return

    uid = message.from_user.id
    role = await db.get_role(uid)
    if role != ROLE_USER:
        await message.answer("⛔ Нет доступа.", reply_markup=kb_main(role))
        return
    if await db.has_pending_application(uid, "moderator"):
        await message.answer("У вас уже есть активная заявка в модерацию.", reply_markup=kb_main(role, user_has_open_ticket=await get_has_open_ticket(uid, role)))
        return

    await state.set_state(AppForm.waiting_mod_form)
    await message.answer(MOD_FORM, reply_markup=kb_main(role, user_has_open_ticket=await get_has_open_ticket(uid, role)))


@router.message(AppForm.waiting_admin_form)
async def submit_admin_form(message: Message, state: FSMContext, bot: Bot):
    if await guard_blocked(message):
        return
    text = (message.text or "").strip()
    if not text or is_ui_text(text):
        await message.answer("❌ Пришлите ответы одним сообщением (не кнопкой).")
        return

    uid = message.from_user.id
    app_id = await db.create_application(uid, "admin", text)
    await state.clear()

    await message.answer(
        f"✅ Заявка отправлена. Номер: #{app_id}",
        reply_markup=kb_main(ROLE_USER, user_has_open_ticket=await get_has_open_ticket(uid, ROLE_USER)),
    )

    u = await db.get_user(uid)
    await notify_owner(bot, f"📥 Новая заявка 📝 #{app_id} ({APP_TYPE_LABEL.get('admin','admin')}) от mc:{u['mc_nick'] or 'без ника'}")


@router.message(AppForm.waiting_mod_form)
async def submit_mod_form(message: Message, state: FSMContext, bot: Bot):
    if await guard_blocked(message):
        return
    text = (message.text or "").strip()
    if not text or is_ui_text(text):
        await message.answer("❌ Пришлите ответы одним сообщением (не кнопкой).")
        return

    uid = message.from_user.id
    app_id = await db.create_application(uid, "moderator", text)
    await state.clear()

    await message.answer(
        f"✅ Заявка отправлена. Номер: #{app_id}",
        reply_markup=kb_main(ROLE_USER, user_has_open_ticket=await get_has_open_ticket(uid, ROLE_USER)),
    )

    u = await db.get_user(uid)
    await notify_owner(bot, f"📥 Новая заявка 📝 #{app_id} ({APP_TYPE_LABEL.get('moderator','moderator')}) от mc:{u['mc_nick'] or 'без ника'}")


# =========================
# USER: COMPLAINTS (текст/фото/видео/файл)
# =========================
@router.message(F.text == BTN_COMPLAINT)
async def complaint_menu(message: Message, state: FSMContext):
    if await guard_blocked(message):
        return
    await state.clear()

    if not await ensure_user_mc_nick(message, state):
        return

    uid = message.from_user.id
    role = await db.get_role(uid)
    if role != ROLE_USER:
        await message.answer("⛔ Нет доступа.", reply_markup=kb_main(role))
        return

    await state.set_state(ComplaintFlow.choose_type)
    await message.answer("🚨 Подать жалобу\n\nВыберите тип жалобы:", reply_markup=kb_complaint_menu())


@router.message(ComplaintFlow.choose_type, F.text == BTN_COMPL_PLAYER)
async def complaint_player_start(message: Message, state: FSMContext):
    if await guard_blocked(message):
        return
    await state.set_state(ComplaintFlow.waiting_player)
    await message.answer(
        "👤 Жалоба на игрока.\n\n"
        "Отправьте одним сообщением:\n"
        "• текст (что произошло) ИЛИ\n"
        "• фото/видео/файл с подписью.\n\n"
        "Желательно указать ник/ID игрока и доказательства.",
        reply_markup=kb([[BTN_BACK]]),
    )


@router.message(ComplaintFlow.choose_type, F.text == BTN_COMPL_ADMIN)
async def complaint_admin_start(message: Message, state: FSMContext):
    if await guard_blocked(message):
        return
    await state.set_state(ComplaintFlow.waiting_admin)
    await message.answer(
        "🛡 Жалоба на администратора.\n\n"
        "Отправьте одним сообщением:\n"
        "• текст (что произошло) ИЛИ\n"
        "• фото/видео/файл с подписью.\n\n"
        "Желательно указать ник/ID администратора и доказательства.",
        reply_markup=kb([[BTN_BACK]]),
    )


@router.message(ComplaintFlow.choose_type, F.text == BTN_BACK)
async def complaint_back_from_choose(message: Message, state: FSMContext):
    if await guard_blocked(message):
        return
    await state.clear()
    role = await db.get_role(message.from_user.id)
    await send_menu(message, role)


async def _submit_complaint(message: Message, state: FSMContext, bot: Bot, ctype: str):
    if await guard_blocked(message):
        return

    if message.text == BTN_BACK:
        await state.set_state(ComplaintFlow.choose_type)
        await message.answer("🚨 Выберите тип жалобы:", reply_markup=kb_complaint_menu())
        return

    uid = message.from_user.id
    u = await db.get_user(uid)
    user_mc = u["mc_nick"] or "без ника"

    file_type, file_id, file_uid, cap = extract_media(message)

    if message.text and not is_ui_text(message.text):
        text = (message.text or "").strip()
    else:
        text = cap.strip() if cap else ""

    if not text and not file_id:
        await message.answer("❌ Отправьте текст или фото/видео/файл (можно с подписью).")
        return

    cid = await db.create_complaint(uid, ctype, text or "(без текста)")
    if file_id and file_type:
        await db.add_complaint_attachment(cid, file_type, file_id, file_uid, cap or "")

    header = (
        f"🚨 Жалоба #{cid}\n"
        f"Тип: {COMPLAINT_TYPE_LABEL.get(ctype, ctype)}\n"
        f"От: mc:{user_mc}\n\n"
        f"{text or '(без текста)'}"
    )

    # ✅ ВАЖНО:
    # жалобы "на администратора" идут ТОЛЬКО владельцу
    # жалобы "на игрока" идут владельцу + админам
    if ctype == "player":
        await notify_support_staff(bot, header)
        if file_id and file_type:
            for sid in await db.list_support_staff_ids():
                await send_media(bot, sid, file_type, file_id, caption=f"🚨 Жалоба #{cid} от mc:{user_mc}"[:1024])
    else:
        await notify_owner(bot, header)
        if file_id and file_type:
            await send_media(bot, OWNER_ID, file_type, file_id, caption=f"🚨 Жалоба #{cid} от mc:{user_mc}"[:1024])

    await state.clear()
    await message.answer(
        f"✅ Жалоба отправлена. Номер: #{cid}",
        reply_markup=kb_main(ROLE_USER, user_has_open_ticket=await get_has_open_ticket(uid, ROLE_USER)),
    )


@router.message(ComplaintFlow.waiting_player)
async def complaint_player_submit_any(message: Message, state: FSMContext, bot: Bot):
    await _submit_complaint(message, state, bot, "player")


@router.message(ComplaintFlow.waiting_admin)
async def complaint_admin_submit_any(message: Message, state: FSMContext, bot: Bot):
    await _submit_complaint(message, state, bot, "admin")


# =========================
# STAFF/OWNER: COMPLAINTS (PENDING) LIST + VIEW + DECISION
# =========================
def kb_complaints_list(items: list[dict], page: int, per_page: int = 8) -> ReplyKeyboardMarkup:
    start = page * per_page
    end = min(len(items), start + per_page)
    rows: list[list[str]] = []
    for it in items[start:end]:
        rows.append([f"🚨 #{it['id']} | {it['type_label']} | {it['who']}"])
    nav: list[str] = []
    if page > 0:
        nav.append(BTN_PREV)
    if end < len(items):
        nav.append(BTN_NEXT)
    if nav:
        rows.append(nav)
    rows.append([BTN_REFRESH, BTN_BACK])
    return kb(rows)


@router.message(F.text == BTN_COMPLAINTS_LIST)
async def complaints_list_open(message: Message, state: FSMContext):
    if await guard_blocked(message):
        return
    uid = message.from_user.id
    role = await db.get_role(uid)
    if role not in COMPLAINT_REVIEW_ROLES:
        await message.answer("⛔ Нет доступа.", reply_markup=kb_main(role))
        return

    await state.clear()

    rows = await db.list_pending_complaints_joined(limit=200, offset=0)

    # ✅ КЛЮЧЕВАЯ ПРАВКА:
    # Админы видят ТОЛЬКО жалобы "на игрока"
    if role == ROLE_ADMIN:
        rows = [r for r in rows if (r["type"] or "") == "player"]

    if not rows:
        await message.answer("🚨 Активных (ожидающих) жалоб нет.", reply_markup=kb_main(role))
        return

    items = []
    for r in rows:
        who = staff_user_tag(r["username"], r["mc_nick"], int(r["user_id"]))
        t = "player" if r["type"] == "player" else "admin"
        items.append({"id": int(r["id"]), "type_raw": t, "type_label": COMPLAINT_TYPE_LABEL.get(t, t), "who": who})

    await state.set_state(ComplaintReview.list_)
    await state.update_data(compl_items=items, compl_page=0, compl_id=0)
    await message.answer("🚨 Выберите жалобу:", reply_markup=kb_complaints_list(items, 0))


@router.message(ComplaintReview.list_, F.text == BTN_REFRESH)
async def complaints_refresh(message: Message, state: FSMContext):
    await complaints_list_open(message, state)


@router.message(ComplaintReview.list_, F.text.in_({BTN_PREV, BTN_NEXT}))
async def complaints_nav(message: Message, state: FSMContext):
    if await guard_blocked(message):
        return
    data = await state.get_data()
    items = data.get("compl_items", [])
    page = int(data.get("compl_page", 0))
    if not items:
        return

    page = max(0, page - 1) if message.text == BTN_PREV else page + 1
    max_page = max(0, (len(items) - 1) // 8)
    page = min(max_page, page)

    await state.update_data(compl_page=page)
    await message.answer("🚨 Выберите жалобу:", reply_markup=kb_complaints_list(items, page))


@router.message(ComplaintReview.list_, F.text)
async def complaints_select(message: Message, state: FSMContext, bot: Bot):
    if await guard_blocked(message):
        return
    uid = message.from_user.id
    role = await db.get_role(uid)
    if role not in COMPLAINT_REVIEW_ROLES:
        await state.clear()
        return

    if message.text == BTN_BACK:
        await state.clear()
        await send_menu(message, role)
        return

    cid = parse_complaint_button(message.text or "")
    if not cid:
        data = await state.get_data()
        await message.answer("Выберите жалобу кнопкой.", reply_markup=kb_complaints_list(data.get("compl_items", []), int(data.get("compl_page", 0))))
        return

    row = await db.get_complaint_joined(cid)
    if not row:
        await message.answer("Жалоба не найдена.")
        return

    # ✅ ДОП. ЗАЩИТА:
    # админ даже случайно НЕ может открыть жалобу "на администратора"
    if role == ROLE_ADMIN and (row["type"] or "") == "admin":
        await message.answer("⛔ Жалобы на администрацию доступны только владельцу.")
        return

    if (row["status"] or "pending") != "pending":
        await message.answer("Эта жалоба уже обработана.", reply_markup=kb_main(role))
        return

    who = staff_user_tag(row["u_username"], row["u_mc"], int(row["user_id"]))
    tname = COMPLAINT_TYPE_LABEL.get(row["type"], row["type"])

    await state.set_state(ComplaintReview.view)
    await state.update_data(compl_id=cid)

    text = (
        f"🚨 Жалоба #{cid}\n"
        f"Тип: {tname}\n"
        f"От: {who}\n\n"
        f"{row['text']}"
    )
    for part in chunk_text(text):
        await message.answer(part)

    atts = await db.list_complaint_attachments(cid)
    if atts:
        await message.answer("📎 Вложения:")
        for a in atts:
            cap = a["caption"] or f"Жалоба #{cid}"
            await send_media(bot, message.chat.id, a["file_type"], a["file_id"], caption=cap[:1024])
    else:
        await message.answer("Вложений нет.")

    await message.answer("Решение:", reply_markup=kb_complaint_actions())


@router.message(ComplaintReview.view, F.text == BTN_BACK)
async def complaint_view_back(message: Message, state: FSMContext):
    if await guard_blocked(message):
        return
    data = await state.get_data()
    items = data.get("compl_items", [])
    page = int(data.get("compl_page", 0))
    await state.set_state(ComplaintReview.list_)
    await message.answer("🚨 Выберите жалобу:", reply_markup=kb_complaints_list(items, page))


@router.message(ComplaintReview.view, F.text.in_({BTN_COMPL_RESOLVED, BTN_COMPL_REJECTED}))
async def complaint_decide(message: Message, state: FSMContext, bot: Bot):
    if await guard_blocked(message):
        return
    staff_id = message.from_user.id
    role = await db.get_role(staff_id)
    if role not in COMPLAINT_REVIEW_ROLES:
        await state.clear()
        return

    data = await state.get_data()
    cid = int(data.get("compl_id") or 0)
    if not cid:
        await state.clear()
        await message.answer("Ошибка: жалоба не выбрана.", reply_markup=kb_main(role))
        return

    row = await db.get_complaint_joined(cid)
    if not row or (row["status"] or "pending") != "pending":
        await state.clear()
        await message.answer("Жалоба не найдена или уже обработана.", reply_markup=kb_main(role))
        return

    # ✅ ДОП. ЗАЩИТА:
    if role == ROLE_ADMIN and (row["type"] or "") == "admin":
        await state.clear()
        await message.answer("⛔ Жалобы на администрацию может закрывать только владелец.", reply_markup=kb_main(role))
        return

    if message.text == BTN_COMPL_RESOLVED:
        await db.decide_complaint(cid, staff_id, status="resolved", decision="resolved")
        decision_text = "✅ Решено"
    else:
        await db.decide_complaint(cid, staff_id, status="rejected", decision="rejected")
        decision_text = "❌ Отклонено"

    author_id = int(row["user_id"])
    staff_mc = await staff_mc_only(staff_id)
    try:
        await bot.send_message(author_id, f"🚨 Ваша жалоба #{cid} рассмотрена: {decision_text}\nСотрудник: {staff_mc}")
    except Exception:
        pass

    await state.clear()
    await message.answer(f"{decision_text}. Жалоба #{cid} закрыта.", reply_markup=kb_main(role))


# =========================
# OWNER: HISTORY OF COMPLAINTS (ALL) + FILTER
# =========================
def _complaints_history_filtered(items: list[dict], mode: str) -> list[dict]:
    if mode == "rejected":
        return [x for x in items if x.get("status_raw") == "rejected"]
    return items


def kb_complaints_history_list(items: list[dict], page: int, filter_mode: str, per_page: int = 8) -> ReplyKeyboardMarkup:
    view_items = _complaints_history_filtered(items, filter_mode)
    start = page * per_page
    end = min(len(view_items), start + per_page)
    rows: list[list[str]] = []

    for it in view_items[start:end]:
        rows.append([f"🚨 #{it['id']} | {it['status_label']} | {it['type_label']} | {it['who']}"])

    if filter_mode == "all":
        rows.append([BTN_FILTER_COMPLAINTS_REJECTED])
    else:
        rows.append([BTN_FILTER_COMPLAINTS_ALL])

    nav: list[str] = []
    if page > 0:
        nav.append(BTN_PREV)
    if end < len(view_items):
        nav.append(BTN_NEXT)
    if nav:
        rows.append(nav)

    rows.append([BTN_REFRESH, BTN_BACK])
    return kb(rows)


@router.message(F.text == BTN_COMPLAINTS_HISTORY)
async def complaints_history_open(message: Message, state: FSMContext):
    if await guard_blocked(message):
        return
    uid = message.from_user.id
    role = await db.get_role(uid)
    if uid != OWNER_ID:
        await message.answer("⛔ История жалоб доступна только владельцу.", reply_markup=kb_main(role))
        return

    await state.clear()
    rows = await db.list_all_complaints_joined(limit=300, offset=0)
    if not rows:
        await message.answer("📜 История жалоб пуста.", reply_markup=kb_main(role))
        return

    items = []
    for r in rows:
        who = staff_user_tag(r["u_username"], r["u_mc"], int(r["user_id"]))
        t_raw = "player" if r["type"] == "player" else "admin"
        st_raw = (r["status"] or "pending")
        items.append({
            "id": int(r["id"]),
            "type_raw": t_raw,
            "type_label": COMPLAINT_TYPE_LABEL.get(t_raw, t_raw),
            "status_raw": st_raw,
            "status_label": COMPLAINT_STATUS_LABEL.get(st_raw, st_raw.upper()),
            "who": who
        })

    await state.set_state(ComplaintHistory.list_)
    await state.update_data(hc_items=items, hc_page=0, hc_id=0, hc_filter="all")
    await message.answer("📜 История жалоб — выберите:", reply_markup=kb_complaints_history_list(items, 0, "all"))


@router.message(ComplaintHistory.list_, F.text == BTN_REFRESH)
async def complaints_history_refresh(message: Message, state: FSMContext):
    await complaints_history_open(message, state)


@router.message(ComplaintHistory.list_, F.text.in_({BTN_FILTER_COMPLAINTS_ALL, BTN_FILTER_COMPLAINTS_REJECTED}))
async def complaints_history_filter_toggle(message: Message, state: FSMContext):
    if await guard_blocked(message):
        return
    data = await state.get_data()
    items = data.get("hc_items", [])
    if message.text == BTN_FILTER_COMPLAINTS_REJECTED:
        cur = "rejected"
    else:
        cur = "all"

    await state.update_data(hc_filter=cur, hc_page=0)
    await message.answer("📜 История жалоб — выберите:", reply_markup=kb_complaints_history_list(items, 0, cur))


@router.message(ComplaintHistory.list_, F.text.in_({BTN_PREV, BTN_NEXT}))
async def complaints_history_nav(message: Message, state: FSMContext):
    if await guard_blocked(message):
        return
    data = await state.get_data()
    items = data.get("hc_items", [])
    page = int(data.get("hc_page", 0))
    flt = data.get("hc_filter", "all")
    view_items = _complaints_history_filtered(items, flt)
    if not view_items:
        await message.answer("По фильтру ничего нет.", reply_markup=kb_complaints_history_list(items, 0, flt))
        return

    page = max(0, page - 1) if message.text == BTN_PREV else page + 1
    max_page = max(0, (len(view_items) - 1) // 8)
    page = min(max_page, page)

    await state.update_data(hc_page=page)
    await message.answer("📜 История жалоб — выберите:", reply_markup=kb_complaints_history_list(items, page, flt))


@router.message(ComplaintHistory.list_, F.text)
async def complaints_history_select(message: Message, state: FSMContext, bot: Bot):
    if await guard_blocked(message):
        return
    if message.from_user.id != OWNER_ID:
        await state.clear()
        return

    data = await state.get_data()
    items = data.get("hc_items", [])
    page = int(data.get("hc_page", 0))
    flt = data.get("hc_filter", "all")

    if message.text == BTN_BACK:
        await state.clear()
        await send_menu(message, ROLE_OWNER)
        return

    cid = parse_complaint_button(message.text or "")
    if not cid:
        await message.answer("Выберите жалобу кнопкой.", reply_markup=kb_complaints_history_list(items, page, flt))
        return

    row = await db.get_complaint_joined(cid)
    if not row:
        await message.answer("Жалоба не найдена.")
        return

    who = staff_user_tag(row["u_username"], row["u_mc"], int(row["user_id"]))
    tname = COMPLAINT_TYPE_LABEL.get(row["type"], row["type"])
    st_raw = (row["status"] or "pending")
    st = COMPLAINT_STATUS_LABEL.get(st_raw, st_raw.upper())

    decided = ""
    if row["decided_by"] is not None:
        by = staff_user_tag(row["d_username"], row["d_mc"], int(row["decided_by"]))
        decided = f"\nРешение: {st}\nКем: {by}\nКогда: {row['decided_at'] or '-'}\n"

    await state.set_state(ComplaintHistory.view)
    await state.update_data(hc_id=cid)

    text = (
        f"🚨 Жалоба #{cid}\n"
        f"Тип: {tname}\n"
        f"Статус: {st}\n"
        f"От: {who}\n"
        f"Создана: {row['created_at']}\n"
        f"{decided}\n"
        f"Текст:\n{row['text']}"
    )
    for part in chunk_text(text):
        await message.answer(part)

    atts = await db.list_complaint_attachments(cid)
    if atts:
        await message.answer("📎 Вложения:")
        for a in atts:
            cap = a["caption"] or f"Жалоба #{cid}"
            await send_media(bot, message.chat.id, a["file_type"], a["file_id"], caption=cap[:1024])
    else:
        await message.answer("Вложений нет.")

    await message.answer("Назад:", reply_markup=kb([[BTN_BACK]]))


@router.message(ComplaintHistory.view, F.text == BTN_BACK)
async def complaints_history_back(message: Message, state: FSMContext):
    if await guard_blocked(message):
        return
    data = await state.get_data()
    items = data.get("hc_items", [])
    page = int(data.get("hc_page", 0))
    flt = data.get("hc_filter", "all")
    await state.set_state(ComplaintHistory.list_)
    await message.answer("📜 История жалоб — выберите:", reply_markup=kb_complaints_history_list(items, page, flt))


# =========================
# OWNER: HISTORY OF TICKETS (ALL) + FILTER
# =========================
def _tickets_history_filtered(items: list[dict], mode: str) -> list[dict]:
    if mode == "closed":
        return [x for x in items if x.get("status_raw") == "closed"]
    return items


def kb_tickets_history_list(items: list[dict], page: int, filter_mode: str, per_page: int = 8) -> ReplyKeyboardMarkup:
    view_items = _tickets_history_filtered(items, filter_mode)
    start = page * per_page
    end = min(len(view_items), start + per_page)
    rows: list[list[str]] = []
    for it in view_items[start:end]:
        rows.append([f"🎫 #{it['id']} | {it['status_label']} | {it['who']} | {it['assignee']}"])

    if filter_mode == "all":
        rows.append([BTN_FILTER_TICKETS_CLOSED])
    else:
        rows.append([BTN_FILTER_TICKETS_ALL])

    nav: list[str] = []
    if page > 0:
        nav.append(BTN_PREV)
    if end < len(view_items):
        nav.append(BTN_NEXT)
    if nav:
        rows.append(nav)
    rows.append([BTN_REFRESH, BTN_BACK])
    return kb(rows)


@router.message(F.text == BTN_TICKETS_HISTORY)
async def tickets_history_open(message: Message, state: FSMContext):
    if await guard_blocked(message):
        return
    uid = message.from_user.id
    role = await db.get_role(uid)
    if uid != OWNER_ID:
        await message.answer("⛔ История тикетов доступна только владельцу.", reply_markup=kb_main(role))
        return

    await state.clear()
    rows = await db.list_all_tickets_joined(limit=300)
    if not rows:
        await message.answer("📜 История тикетов пуста.", reply_markup=kb_main(role))
        return

    items = []
    for r in rows:
        who = staff_user_tag(r["u_username"], r["u_mc"], int(r["user_id"]))
        if r["assigned_to"] is None:
            ass = "—"
        else:
            ass = staff_user_tag(r["a_username"], r["a_mc"], int(r["assigned_to"]))
        st_raw = (r["status"] or "open")
        items.append({
            "id": int(r["id"]),
            "who": who,
            "assignee": ass,
            "status_raw": st_raw,
            "status_label": TICKET_STATUS_LABEL.get(st_raw, st_raw.upper()),
        })

    await state.set_state(TicketHistory.list_)
    await state.update_data(ht_items=items, ht_page=0, ht_id=0, ht_filter="all")
    await message.answer("📜 История тикетов — выберите:", reply_markup=kb_tickets_history_list(items, 0, "all"))


@router.message(TicketHistory.list_, F.text == BTN_REFRESH)
async def tickets_history_refresh(message: Message, state: FSMContext):
    await tickets_history_open(message, state)


@router.message(TicketHistory.list_, F.text.in_({BTN_FILTER_TICKETS_ALL, BTN_FILTER_TICKETS_CLOSED}))
async def tickets_history_filter_toggle(message: Message, state: FSMContext):
    if await guard_blocked(message):
        return
    data = await state.get_data()
    items = data.get("ht_items", [])
    if message.text == BTN_FILTER_TICKETS_CLOSED:
        cur = "closed"
    else:
        cur = "all"

    await state.update_data(ht_filter=cur, ht_page=0)
    await message.answer("📜 История тикетов — выберите:", reply_markup=kb_tickets_history_list(items, 0, cur))


@router.message(TicketHistory.list_, F.text.in_({BTN_PREV, BTN_NEXT}))
async def tickets_history_nav(message: Message, state: FSMContext):
    if await guard_blocked(message):
        return
    data = await state.get_data()
    items = data.get("ht_items", [])
    page = int(data.get("ht_page", 0))
    flt = data.get("ht_filter", "all")
    view_items = _tickets_history_filtered(items, flt)
    if not view_items:
        await message.answer("По фильтру ничего нет.", reply_markup=kb_tickets_history_list(items, 0, flt))
        return

    page = max(0, page - 1) if message.text == BTN_PREV else page + 1
    max_page = max(0, (len(view_items) - 1) // 8)
    page = min(max_page, page)

    await state.update_data(ht_page=page)
    await message.answer("📜 История тикетов — выберите:", reply_markup=kb_tickets_history_list(items, page, flt))


@router.message(TicketHistory.list_, F.text)
async def tickets_history_select(message: Message, state: FSMContext, bot: Bot):
    if await guard_blocked(message):
        return
    if message.from_user.id != OWNER_ID:
        await state.clear()
        return

    data = await state.get_data()
    items = data.get("ht_items", [])
    page = int(data.get("ht_page", 0))
    flt = data.get("ht_filter", "all")

    if message.text == BTN_BACK:
        await state.clear()
        await send_menu(message, ROLE_OWNER)
        return

    tid = parse_ticket_button(message.text or "")
    if not tid:
        await message.answer("Выберите тикет кнопкой.", reply_markup=kb_tickets_history_list(items, page, flt))
        return

    ticket = await db.get_ticket(tid)
    if not ticket:
        await message.answer("Тикет не найден.")
        return

    user_id = int(ticket["user_id"])
    u = await db.get_user(user_id)
    who = staff_user_tag(u["username"], u["mc_nick"], user_id)

    if ticket["assigned_to"] is None:
        assignee = "—"
    else:
        a = await db.get_user(int(ticket["assigned_to"]))
        assignee = staff_user_tag(a["username"], a["mc_nick"], int(ticket["assigned_to"]))

    st_raw = (ticket["status"] or "open")
    st = TICKET_STATUS_LABEL.get(st_raw, st_raw.upper())

    await state.set_state(TicketHistory.view)
    await state.update_data(ht_id=tid)

    header = (
        f"🎫 Тикет #{tid}\n"
        f"Статус: {st}\n"
        f"Пользователь: {who}\n"
        f"Кто взял: {assignee}\n"
        f"Создан: {ticket['created_at']}\n"
        f"Взят: {ticket['taken_at'] or '-'}\n"
        f"Закрыт: {ticket['closed_at'] or '-'}\n\n"
        "История сообщений:"
    )
    for part in chunk_text(header):
        await message.answer(part)

    await send_ticket_history_to_chat(bot, message.chat.id, tid)
    await message.answer("Назад:", reply_markup=kb([[BTN_BACK]]))


@router.message(TicketHistory.view, F.text == BTN_BACK)
async def tickets_history_back(message: Message, state: FSMContext):
    if await guard_blocked(message):
        return
    data = await state.get_data()
    items = data.get("ht_items", [])
    page = int(data.get("ht_page", 0))
    flt = data.get("ht_filter", "all")
    await state.set_state(TicketHistory.list_)
    await message.answer("📜 История тикетов — выберите:", reply_markup=kb_tickets_history_list(items, page, flt))


# =========================
# OWNER: PANEL / ADMINS / BLOCKS / LIST / BROADCAST
# =========================
@router.message(F.text == BTN_OWNER)
async def owner_panel(message: Message, state: FSMContext):
    if await guard_blocked(message):
        return
    if message.from_user.id != OWNER_ID:
        role = await db.get_role(message.from_user.id)
        await message.answer("⛔ Нет доступа.", reply_markup=kb_main(role))
        return

    await state.clear()
    await message.answer(
        "👑 Управление владельца:",
        reply_markup=kb([
            [BTN_ADD_ADMIN, BTN_REMOVE_ADMIN],
            [BTN_BLOCK, BTN_UNBLOCK],
            [BTN_BLOCKED_LIST],
            [BTN_BROADCAST],
            [BTN_BACK],
        ])
    )


@router.message(F.text == BTN_BLOCKED_LIST)
async def owner_blocked_list(message: Message):
    if await guard_blocked(message):
        return
    if message.from_user.id != OWNER_ID:
        return

    rows = await db.list_blocked(limit=50, offset=0)
    if not rows:
        await message.answer("📋 Заблокированных нет.")
        return

    lines = ["📋 Заблокированные:\n"]
    for r in rows:
        lines.append("• " + fmt_user_line(
            int(r["user_id"]), r["username"], r["mc_nick"], r["first_name"], r["last_name"]
        ))
    await message.answer("\n".join(lines))


@router.message(F.text == BTN_BROADCAST)
async def owner_broadcast_start(message: Message, state: FSMContext):
    if await guard_blocked(message):
        return
    if message.from_user.id != OWNER_ID:
        return

    await state.set_state(OwnerManage.broadcast)
    await message.answer(
        "📣 Отправьте текст рассылки ОДНИМ сообщением.\n"
        "Рассылка уйдёт всем пользователям бота (включая заблокированных).",
        reply_markup=kb([[BTN_BACK]]),
    )


@router.message(OwnerManage.broadcast, F.text)
async def owner_broadcast_send(message: Message, state: FSMContext, bot: Bot):
    if message.from_user.id != OWNER_ID:
        await state.clear()
        return

    if message.text == BTN_BACK:
        await state.clear()
        await send_menu(message, ROLE_OWNER)
        return

    text = (message.text or "").strip()
    if not text or is_ui_text(text):
        await message.answer("❌ Пришлите именно текст рассылки (не кнопкой).")
        return

    user_ids = await db.list_all_user_ids()
    ok = 0
    fail = 0
    await message.answer(f"⏳ Начинаю рассылку на {len(user_ids)} пользователей...")

    for uid in user_ids:
        try:
            await bot.send_message(uid, f"📣 Уведомление:\n\n{text}")
            ok += 1
        except Exception:
            fail += 1
        await asyncio.sleep(0.03)

    await state.clear()
    await message.answer(
        f"✅ Рассылка завершена.\nУспешно: {ok}\nНе доставлено: {fail}",
        reply_markup=kb_main(ROLE_OWNER),
    )


@router.message(F.text == BTN_ADD_ADMIN)
async def owner_add_admin_start(message: Message, state: FSMContext):
    if await guard_blocked(message):
        return
    if message.from_user.id != OWNER_ID:
        return
    await state.set_state(OwnerManage.add_admin)
    await message.answer("Введите user_id чтобы сделать админом:", reply_markup=kb([[BTN_BACK]]))


@router.message(OwnerManage.add_admin, F.text)
async def owner_add_admin_do(message: Message, state: FSMContext):
    if await guard_blocked(message):
        return
    if message.text == BTN_BACK:
        await state.clear()
        await send_menu(message, ROLE_OWNER)
        return
    if not (message.text or "").strip().isdigit():
        await message.answer("Введите числовой user_id.")
        return
    target = int(message.text.strip())
    await db.set_role(target, ROLE_ADMIN)
    await state.clear()
    await message.answer(f"✅ {target} теперь админ.", reply_markup=kb_main(ROLE_OWNER))


@router.message(F.text == BTN_REMOVE_ADMIN)
async def owner_remove_admin_start(message: Message, state: FSMContext):
    if await guard_blocked(message):
        return
    if message.from_user.id != OWNER_ID:
        return
    await state.set_state(OwnerManage.remove_admin)
    await message.answer("Введите user_id чтобы снять админа:", reply_markup=kb([[BTN_BACK]]))


@router.message(OwnerManage.remove_admin, F.text)
async def owner_remove_admin_do(message: Message, state: FSMContext):
    if await guard_blocked(message):
        return
    if message.text == BTN_BACK:
        await state.clear()
        await send_menu(message, ROLE_OWNER)
        return
    if not (message.text or "").strip().isdigit():
        await message.answer("Введите числовой user_id.")
        return
    target = int(message.text.strip())
    if target == OWNER_ID:
        await message.answer("Нельзя снять владельца.")
        return
    await db.set_role(target, ROLE_USER)
    await state.clear()
    await message.answer(f"✅ {target} теперь пользователь.", reply_markup=kb_main(ROLE_OWNER))


@router.message(F.text == BTN_BLOCK)
async def owner_block_start(message: Message, state: FSMContext):
    if await guard_blocked(message):
        return
    if message.from_user.id != OWNER_ID:
        return
    await state.set_state(OwnerManage.block_user)
    await message.answer("Введите user_id или @username для блокировки:", reply_markup=kb([[BTN_BACK]]))


@router.message(OwnerManage.block_user, F.text)
async def owner_block_do(message: Message, state: FSMContext):
    if await guard_blocked(message):
        return
    if message.text == BTN_BACK:
        await state.clear()
        await send_menu(message, ROLE_OWNER)
        return

    uid_num, uname = parse_id_or_username(message.text or "")
    if uid_num is None and uname is None:
        await message.answer("Введите user_id или @username.")
        return

    if uid_num is None and uname:
        found = await db.find_user_id_by_username(uname)
        if not found:
            await message.answer("Этот @username не найден в базе (пользователь должен хоть раз написать боту).")
            return
        uid_num = found

    if uid_num == OWNER_ID:
        await message.answer("Нельзя блокировать владельца.")
        return

    await db.set_block(uid_num, True)
    await state.clear()
    await message.answer(f"⛔ Заблокирован: {uid_num}", reply_markup=kb_main(ROLE_OWNER))


@router.message(F.text == BTN_UNBLOCK)
async def owner_unblock_start(message: Message, state: FSMContext):
    if await guard_blocked(message):
        return
    if message.from_user.id != OWNER_ID:
        return
    await state.set_state(OwnerManage.unblock_user)
    await message.answer("Введите user_id или @username для разблокировки:", reply_markup=kb([[BTN_BACK]]))


@router.message(OwnerManage.unblock_user, F.text)
async def owner_unblock_do(message: Message, state: FSMContext):
    if await guard_blocked(message):
        return
    if message.text == BTN_BACK:
        await state.clear()
        await send_menu(message, ROLE_OWNER)
        return

    uid_num, uname = parse_id_or_username(message.text or "")
    if uid_num is None and uname is None:
        await message.answer("Введите user_id или @username.")
        return

    if uid_num is None and uname:
        found = await db.find_user_id_by_username(uname)
        if not found:
            await message.answer("Этот @username не найден в базе.")
            return
        uid_num = found

    await db.set_block(uid_num, False)
    await state.clear()
    await message.answer(f"✅ Разблокирован: {uid_num}", reply_markup=kb_main(ROLE_OWNER))


# =========================
# STAFF: TICKETS LIST / VIEW / ACTIONS
# =========================
def kb_ticket_list(items: list[dict], page: int, per_page: int = 8) -> ReplyKeyboardMarkup:
    start = page * per_page
    end = min(len(items), start + per_page)
    rows: list[list[str]] = []
    for it in items[start:end]:
        rows.append([f"🎫 #{it['id']} | {it['tag']} | {it['who']} | {it['assignee']}"])
    nav: list[str] = []
    if page > 0:
        nav.append(BTN_PREV)
    if end < len(items):
        nav.append(BTN_NEXT)
    if nav:
        rows.append(nav)
    rows.append([BTN_REFRESH, BTN_BACK])
    return kb(rows)


@router.message(F.text == BTN_TICKETS)
async def staff_tickets_btn(message: Message, state: FSMContext):
    if await guard_blocked(message):
        return
    uid = message.from_user.id
    role = await db.get_role(uid)
    if role not in SUPPORT_ROLES:
        await message.answer("⛔ Нет доступа.", reply_markup=kb_main(role))
        return

    # ✅ проверка ника для админов/владельца только при открытии тикетов
    if not await ensure_staff_mc_nick_for_tickets(message, state):
        return

    await state.clear()

    unassigned = await db.list_unassigned_tickets_joined()
    mine = await db.list_assigned_tickets_joined(uid)

    items = []
    seen = set()

    for t in unassigned:
        tid = int(t["id"])
        if tid in seen:
            continue
        seen.add(tid)
        who = staff_user_tag(t["username"], t["mc_nick"], int(t["user_id"]))
        items.append({"id": tid, "tag": "НОВЫЙ", "who": who, "assignee": "—"})

    for t in mine:
        tid = int(t["id"])
        if tid in seen:
            continue
        seen.add(tid)
        who = staff_user_tag(t["username"], t["mc_nick"], int(t["user_id"]))
        items.append({"id": tid, "tag": "МОЙ", "who": who, "assignee": "ВЫ"})

    if not items:
        await message.answer("🎫 Тикетов нет.", reply_markup=kb_main(role))
        return

    await state.set_state(StaffFlow.tickets_list)
    await state.update_data(ticket_items=items, ticket_page=0, ticket_id=0)
    await message.answer("🎫 Выберите тикет:", reply_markup=kb_ticket_list(items, 0))


@router.message(StaffFlow.tickets_list, F.text == BTN_REFRESH)
async def tickets_refresh(message: Message, state: FSMContext):
    await staff_tickets_btn(message, state)


@router.message(StaffFlow.tickets_list, F.text.in_({BTN_PREV, BTN_NEXT}))
async def tickets_nav(message: Message, state: FSMContext):
    if await guard_blocked(message):
        return
    data = await state.get_data()
    items = data.get("ticket_items", [])
    page = int(data.get("ticket_page", 0))
    if not items:
        return

    page = max(0, page - 1) if message.text == BTN_PREV else page + 1
    max_page = max(0, (len(items) - 1) // 8)
    page = min(max_page, page)

    await state.update_data(ticket_page=page)
    await message.answer("🎫 Выберите тикет:", reply_markup=kb_ticket_list(items, page))


@router.message(StaffFlow.tickets_list, F.text)
async def ticket_select(message: Message, state: FSMContext, bot: Bot):
    if await guard_blocked(message):
        return
    uid = message.from_user.id
    role = await db.get_role(uid)
    if role not in SUPPORT_ROLES:
        await state.clear()
        return

    if message.text == BTN_BACK:
        await state.clear()
        await send_menu(message, role)
        return

    tid = parse_ticket_button(message.text or "")
    if not tid:
        data = await state.get_data()
        await message.answer(
            "Выберите тикет кнопкой из списка.",
            reply_markup=kb_ticket_list(data.get("ticket_items", []), int(data.get("ticket_page", 0))),
        )
        return

    ticket = await db.get_ticket(tid)
    if not ticket or ticket["status"] != "open":
        await message.answer("Тикет закрыт или не найден.")
        return

    assigned_to = ticket["assigned_to"]
    user_id = int(ticket["user_id"])
    u = await db.get_user(user_id)
    who = staff_user_tag(u["username"], u["mc_nick"], user_id)

    assignee_text = "— (не принят)"
    if assigned_to is not None:
        au = await db.get_user(int(assigned_to))
        assignee_text = staff_user_tag(au["username"], au["mc_nick"], int(assigned_to))

    await state.set_state(StaffFlow.ticket_view)
    await state.update_data(ticket_id=tid)

    header = (
        f"🎫 Тикет #{tid}\n"
        f"Пользователь: {who}\n"
        f"Кто взял: {assignee_text}\n\n"
        "Если тикет назначен на вас — просто пишите сообщения/фото/видео/файлы."
    )
    await message.answer(header)

    await send_ticket_history_to_chat(bot, message.chat.id, tid)

    if assigned_to == uid:
        await db.set_active_ticket(uid, tid)

    await message.answer("Действия:", reply_markup=kb_ticket_actions(role, uid, assigned_to))


@router.message(StaffFlow.ticket_view, F.text == BTN_BACK)
async def ticket_back_to_list(message: Message, state: FSMContext):
    if await guard_blocked(message):
        return
    data = await state.get_data()
    items = data.get("ticket_items", [])
    page = int(data.get("ticket_page", 0))
    await state.set_state(StaffFlow.tickets_list)
    await message.answer("🎫 Выберите тикет:", reply_markup=kb_ticket_list(items, page))


@router.message(StaffFlow.ticket_view, F.text == BTN_CLEAR_ACTIVE)
async def ticket_clear_active(message: Message):
    if await guard_blocked(message):
        return
    uid = message.from_user.id
    await db.set_active_ticket(uid, None)
    await message.answer("✅ Активный тикет сброшен.")


@router.message(StaffFlow.ticket_view, F.text == BTN_TAKE)
async def ticket_take(message: Message, state: FSMContext, bot: Bot):
    if await guard_blocked(message):
        return
    uid = message.from_user.id
    role = await db.get_role(uid)
    if role not in SUPPORT_ROLES:
        return

    data = await state.get_data()
    tid = int(data.get("ticket_id") or 0)
    ticket = await db.get_ticket(tid)
    if not ticket or ticket["status"] != "open":
        await message.answer("Тикет закрыт или не найден.")
        return
    if ticket["assigned_to"] is not None:
        await message.answer("Тикет уже принят.")
        return

    await db.assign_ticket(tid, uid)
    await db.set_active_ticket(uid, tid)

    user_id = int(ticket["user_id"])
    staff_mc = await staff_mc_only(uid)

    try:
        await bot.send_message(
            user_id,
            f"✅ Ваш тикет #{tid} принят сотрудником: {staff_mc}",
            reply_markup=kb_main(ROLE_USER, user_has_open_ticket=True)
        )
    except Exception:
        pass

    su = await db.get_user(uid)
    await notify_support_staff(bot, f"📥 Тикет #{tid} принят: mc:{su['mc_nick'] or 'без ника'}")

    await send_ticket_history_to_chat(bot, message.chat.id, tid)

    await message.answer(
        f"✅ Тикет принят. Активный тикет: #{tid}\nТеперь ваши сообщения/фото/видео/файлы будут уходить пользователю.",
        reply_markup=kb_ticket_actions(role, uid, uid),
    )


@router.message(StaffFlow.ticket_view, F.text == BTN_CLOSE)
async def ticket_close(message: Message, state: FSMContext, bot: Bot):
    if await guard_blocked(message):
        return
    uid = message.from_user.id
    role = await db.get_role(uid)
    if role not in SUPPORT_ROLES:
        return

    data = await state.get_data()
    tid = int(data.get("ticket_id") or 0)
    ticket = await db.get_ticket(tid)
    if not ticket or ticket["status"] != "open":
        await message.answer("Тикет закрыт или не найден.")
        return
    if ticket["assigned_to"] != uid:
        await message.answer("Вы не назначены на этот тикет.")
        return

    await db.close_ticket(tid)
    await db.set_active_ticket(uid, None)

    user_id = int(ticket["user_id"])
    staff_mc = await staff_mc_only(uid)
    try:
        await bot.send_message(
            user_id,
            f"✅ Тикет #{tid} закрыт сотрудником: {staff_mc}",
            reply_markup=kb_main(ROLE_USER, user_has_open_ticket=False)
        )
    except Exception:
        pass

    await state.clear()
    await message.answer("✅ Тикет закрыт.", reply_markup=kb_main(role))


@router.message(StaffFlow.ticket_view, F.text == BTN_TRANSFER)
async def ticket_transfer(message: Message, state: FSMContext):
    if await guard_blocked(message):
        return
    uid = message.from_user.id
    role = await db.get_role(uid)
    if role not in SUPPORT_ROLES:
        return

    data = await state.get_data()
    tid = int(data.get("ticket_id") or 0)
    ticket = await db.get_ticket(tid)
    if not ticket or ticket["status"] != "open":
        await message.answer("Тикет закрыт или не найден.")
        return
    if ticket["assigned_to"] != uid:
        await message.answer("Вы не назначены на этот тикет.")
        return

    staff_ids = await db.list_support_staff_ids()

    # ✅ исключаем самого себя
    staff_ids = [sid for sid in staff_ids if sid != uid]

    rows: list[list[str]] = []
    mapping: dict[str, int] = {}  # текст кнопки -> user_id

    for sid in staff_ids:
        u = await db.get_user(sid)
        mc = (u["mc_nick"] or "").strip()
        if not mc:
            continue

        label = f"👑 {mc}" if sid == OWNER_ID else f"🛡 {mc}"
        if label in mapping:
            continue

        mapping[label] = sid
        rows.append([label])

    if not rows:
        await message.answer(
            "⚠️ Некому передать тикет.\n"
            "Проверьте, что у сотрудников указан Minecraft-ник (кнопка «🎮 Сменить ник»).",
            reply_markup=kb([[BTN_BACK]])
        )
        return

    rows.append([BTN_BACK])

    await state.set_state(StaffFlow.ticket_transfer)
    await state.update_data(transfer_map=mapping)
    await message.answer("Кому передать тикет? Выберите:", reply_markup=kb(rows))


@router.message(StaffFlow.ticket_transfer, F.text)
async def ticket_transfer_pick(message: Message, state: FSMContext, bot: Bot):
    if await guard_blocked(message):
        return
    uid = message.from_user.id
    role = await db.get_role(uid)
    if role not in SUPPORT_ROLES:
        await state.clear()
        return

    if message.text == BTN_BACK:
        await state.set_state(StaffFlow.ticket_view)
        data = await state.get_data()
        tid = int(data.get("ticket_id") or 0)
        ticket = await db.get_ticket(tid)
        assigned_to = ticket["assigned_to"] if ticket else None
        await message.answer("Действия:", reply_markup=kb_ticket_actions(role, uid, assigned_to))
        return

    data = await state.get_data()
    mapping: dict[str, int] = data.get("transfer_map", {}) or {}
    target = mapping.get((message.text or "").strip())

    if not target:
        await message.answer("Выберите сотрудника кнопкой из списка.")
        return

    tid = int(data.get("ticket_id") or 0)
    ticket = await db.get_ticket(tid)
    if not ticket or ticket["status"] != "open":
        await state.clear()
        await message.answer("Тикет закрыт или не найден.", reply_markup=kb_main(role))
        return
    if ticket["assigned_to"] != uid:
        await state.clear()
        await message.answer("Вы больше не назначены на этот тикет.", reply_markup=kb_main(role))
        return

    await db.assign_ticket(tid, target)
    await db.set_active_ticket(uid, None)

    # уведомим нового сотрудника
    try:
        await bot.send_message(target, f"🔁 Вам передан тикет #{tid}. Откройте «🎫 Тикеты» и выберите его.")
    except Exception:
        pass

    # уведомим пользователя о передаче
    user_id = int(ticket["user_id"])
    new_staff_mc = await staff_mc_only(target)
    try:
        await bot.send_message(
            user_id,
            f"🔁 Ваш тикет #{tid} передан сотруднику: {new_staff_mc}",
            reply_markup=kb_main(ROLE_USER, user_has_open_ticket=True)
        )
    except Exception:
        pass

    await state.clear()
    await message.answer("✅ Тикет передан.", reply_markup=kb_main(role))


@router.message(StaffFlow.ticket_view, F.text == BTN_STEAL)
async def ticket_steal(message: Message, state: FSMContext, bot: Bot):
    if await guard_blocked(message):
        return
    uid = message.from_user.id
    role = await db.get_role(uid)
    if uid != OWNER_ID:
        await message.answer("⛔ Нет доступа.")
        return

    data = await state.get_data()
    tid = int(data.get("ticket_id") or 0)
    ticket = await db.get_ticket(tid)
    if not ticket or ticket["status"] != "open":
        await message.answer("Тикет закрыт или не найден.")
        return
    if ticket["assigned_to"] is None:
        await message.answer("Тикет ещё не принят. Используйте «📥 Взять тикет».")
        return
    if ticket["assigned_to"] == uid:
        await message.answer("Тикет уже у вас.")
        return

    prev = int(ticket["assigned_to"])
    await db.assign_ticket(tid, uid)
    await db.set_active_ticket(uid, tid)

    user_id = int(ticket["user_id"])
    owner_mc = await staff_mc_only(uid)

    try:
        await bot.send_message(prev, f"👑 Владелец забрал тикет #{tid}.")
    except Exception:
        pass

    try:
        await bot.send_message(
            user_id,
            f"👑 Ваш тикет #{tid} передан владельцу: {owner_mc}",
            reply_markup=kb_main(ROLE_USER, user_has_open_ticket=True)
        )
    except Exception:
        pass

    await send_ticket_history_to_chat(bot, message.chat.id, tid)

    await message.answer(
        "👑 Тикет забран и активирован. Теперь ваши сообщения будут уходить пользователю.",
        reply_markup=kb_ticket_actions(role, uid, uid),
    )


# =========================
# OWNER ONLY: APPLICATIONS (LIST / VIEW / DECIDE)
# =========================
def kb_app_list(items: list[dict], page: int, per_page: int = 8) -> ReplyKeyboardMarkup:
    start = page * per_page
    end = min(len(items), start + per_page)
    rows: list[list[str]] = []
    for it in items[start:end]:
        rows.append([f"📝 #{it['id']} | {it['type_label']} | {it['who']}"])
    nav: list[str] = []
    if page > 0:
        nav.append(BTN_PREV)
    if end < len(items):
        nav.append(BTN_NEXT)
    if nav:
        rows.append(nav)
    rows.append([BTN_REFRESH, BTN_BACK])
    return kb(rows)


@router.message(F.text == BTN_APPS)
async def apps_menu(message: Message, state: FSMContext):
    if await guard_blocked(message):
        return
    uid = message.from_user.id
    role = await db.get_role(uid)
    if role not in APP_REVIEW_ROLES:
        await message.answer("⛔ Доступ к заявкам есть только у владельца.", reply_markup=kb_main(role))
        return

    await state.clear()

    apps = await db.list_pending_applications_joined()
    if not apps:
        await message.answer("📥 Очередь заявок пуста.", reply_markup=kb_main(role))
        return

    items = []
    for a in apps:
        who = staff_user_tag(a["username"], a["mc_nick"], int(a["user_id"]))
        items.append({
            "id": int(a["id"]),
            "type_raw": a["type"],
            "type_label": APP_TYPE_LABEL.get(a["type"], a["type"]),
            "user_id": int(a["user_id"]),
            "who": who
        })

    await state.set_state(StaffFlow.apps_list)
    await state.update_data(app_items=items, app_page=0, app_id=0)
    await message.answer("📥 Выберите заявку:", reply_markup=kb_app_list(items, 0))


@router.message(StaffFlow.apps_list, F.text == BTN_REFRESH)
async def apps_refresh(message: Message, state: FSMContext):
    await apps_menu(message, state)


@router.message(StaffFlow.apps_list, F.text.in_({BTN_PREV, BTN_NEXT}))
async def apps_nav(message: Message, state: FSMContext):
    if await guard_blocked(message):
        return
    data = await state.get_data()
    items = data.get("app_items", [])
    page = int(data.get("app_page", 0))
    if not items:
        return

    page = max(0, page - 1) if message.text == BTN_PREV else page + 1
    max_page = max(0, (len(items) - 1) // 8)
    page = min(max_page, page)

    await state.update_data(app_page=page)
    await message.answer("📥 Выберите заявку:", reply_markup=kb_app_list(items, page))


@router.message(StaffFlow.apps_list, F.text)
async def apps_select(message: Message, state: FSMContext):
    if await guard_blocked(message):
        return
    uid = message.from_user.id
    role = await db.get_role(uid)
    if role not in APP_REVIEW_ROLES:
        await state.clear()
        return

    if message.text == BTN_BACK:
        await state.clear()
        await send_menu(message, role)
        return

    app_id = parse_app_button(message.text or "")
    if not app_id:
        data = await state.get_data()
        await message.answer(
            "Выберите заявку кнопкой из списка.",
            reply_markup=kb_app_list(data.get("app_items", []), int(data.get("app_page", 0))),
        )
        return

    app = await db.get_application(app_id)
    if not app or app["status"] != "pending":
        await message.answer("Заявка не найдена или уже обработана.")
        return

    u = await db.get_user(int(app["user_id"]))
    who = staff_user_tag(u["username"], u["mc_nick"], int(app["user_id"]))
    type_label = APP_TYPE_LABEL.get(app["type"], app["type"])

    await state.set_state(StaffFlow.app_view)
    await state.update_data(app_id=app_id)

    form = (app["form_text"] or "").strip() or "(пусто)"
    msg = (
        f"📝 Заявка #{app_id}\n"
        f"Тип: {type_label}\n"
        f"От: {who}\n\n"
        f"Анкета:\n{form}"
    )
    for part in chunk_text(msg):
        await message.answer(part)
    await message.answer("Действия:", reply_markup=kb_app_actions())


@router.message(StaffFlow.app_view, F.text.in_({BTN_APP_APPROVE, BTN_APP_REJECT, BTN_BACK}))
async def app_decide(message: Message, state: FSMContext, bot: Bot):
    if await guard_blocked(message):
        return
    uid = message.from_user.id
    role = await db.get_role(uid)
    if role not in APP_REVIEW_ROLES:
        await state.clear()
        return

    data = await state.get_data()
    app_id = int(data.get("app_id") or 0)
    if not app_id:
        await state.clear()
        await message.answer("Ошибка: не выбрана заявка.", reply_markup=kb_main(role))
        return

    if message.text == BTN_BACK:
        items = data.get("app_items", [])
        page = int(data.get("app_page", 0))
        await state.set_state(StaffFlow.apps_list)
        await message.answer("📥 Выберите заявку:", reply_markup=kb_app_list(items, page))
        return

    app = await db.get_application(app_id)
    if not app or app["status"] != "pending":
        await state.clear()
        await message.answer("Заявка не найдена или уже обработана.", reply_markup=kb_main(role))
        return

    target_user = int(app["user_id"])

    if message.text == BTN_APP_APPROVE:
        await db.decide_application(app_id, "approved", uid, comment="approved")
        await message.answer(f"✅ Заявка #{app_id} принята.", reply_markup=kb_main(role))
        try:
            await bot.send_message(target_user, f"✅ Ваша заявка #{app_id} принята.")
        except Exception:
            pass
    else:
        await db.decide_application(app_id, "rejected", uid, comment="rejected")
        await message.answer(f"❌ Заявка #{app_id} отклонена.", reply_markup=kb_main(role))
        try:
            await bot.send_message(target_user, f"❌ Ваша заявка #{app_id} отклонена.")
        except Exception:
            pass

    await state.clear()


# =========================
# SUPPORT DIALOG (USER -> ticket) text
# =========================
@router.message(
    StateFilter(None),
    lambda m: bool(m.text) and (not m.text.startswith("/")) and (not is_ui_text(m.text))
)
async def user_dialog_text(message: Message, bot: Bot):
    if await guard_blocked(message):
        return

    uid = message.from_user.id
    role = await db.get_role(uid)
    if role != ROLE_USER:
        return

    t = await db.get_open_ticket_by_user(uid)
    if not t:
        return

    tid = int(t["id"])
    text = message.text.strip()
    await db.add_ticket_message_text(tid, "user", uid, text)

    if t["assigned_to"] is not None:
        assignee = int(t["assigned_to"])
        u = await db.get_user(uid)
        user_mc = u["mc_nick"] or "без ника"
        try:
            await bot.send_message(assignee, f"👤 Тикет #{tid} | mc:{user_mc}:\n{text}")
        except Exception:
            pass

    await message.answer("✅ Сообщение добавлено в тикет.", reply_markup=kb_main(ROLE_USER, user_has_open_ticket=True))


# =========================
# SUPPORT DIALOG (USER -> ticket) media
# =========================
@router.message(StateFilter(None), F.photo | F.video | F.document)
async def user_dialog_media(message: Message, bot: Bot):
    if await guard_blocked(message):
        return

    uid = message.from_user.id
    role = await db.get_role(uid)
    if role != ROLE_USER:
        return

    t = await db.get_open_ticket_by_user(uid)
    if not t:
        return

    tid = int(t["id"])
    ft, fid, fuid, cap = extract_media(message)
    if not ft or not fid:
        return

    await db.add_ticket_message_media(tid, "user", uid, ft, fid, fuid, cap or "")

    if t["assigned_to"] is not None:
        assignee = int(t["assigned_to"])
        u = await db.get_user(uid)
        user_mc = u["mc_nick"] or "без ника"
        caption = f"👤 Тикет #{tid} | mc:{user_mc}\n{cap}".strip()
        await send_media(bot, assignee, ft, fid, caption=caption[:1024])

    await message.answer("✅ Файл добавлен в тикет.", reply_markup=kb_main(ROLE_USER, user_has_open_ticket=True))


# =========================
# SUPPORT DIALOG (STAFF -> active ticket) text
# =========================
@router.message(lambda m: bool(m.text) and (not m.text.startswith("/")) and (not is_ui_text(m.text)))
async def staff_dialog_text_any_state(message: Message, bot: Bot):
    if await guard_blocked(message):
        return

    uid = message.from_user.id
    role = await db.get_role(uid)
    if role not in SUPPORT_ROLES:
        return

    active_tid = await db.get_active_ticket(uid)
    if not active_tid:
        return

    t = await db.get_ticket(active_tid)
    if not t or t["status"] != "open" or t["assigned_to"] != uid:
        return

    user_id = int(t["user_id"])
    text = message.text.strip()

    staff_mc = await staff_mc_only(uid)
    await db.add_ticket_message_text(active_tid, "staff", uid, text)

    try:
        await bot.send_message(
            user_id,
            f"🛡 {staff_mc}: {text}",
            reply_markup=kb_main(ROLE_USER, user_has_open_ticket=True)
        )
    except Exception:
        await message.answer("⚠️ Не удалось доставить сообщение пользователю.")
        return

    await message.answer("✅ Отправлено.")


# =========================
# SUPPORT DIALOG (STAFF -> active ticket) media
# =========================
@router.message(F.photo | F.video | F.document)
async def staff_dialog_media_any_state(message: Message, bot: Bot):
    if await guard_blocked(message):
        return

    uid = message.from_user.id
    role = await db.get_role(uid)
    if role not in SUPPORT_ROLES:
        return

    active_tid = await db.get_active_ticket(uid)
    if not active_tid:
        return

    t = await db.get_ticket(active_tid)
    if not t or t["status"] != "open" or t["assigned_to"] != uid:
        return

    ft, fid, fuid, cap = extract_media(message)
    if not ft or not fid:
        return

    user_id = int(t["user_id"])
    await db.add_ticket_message_media(active_tid, "staff", uid, ft, fid, fuid, cap or "")

    staff_mc = await staff_mc_only(uid)
    caption = f"🛡 {staff_mc} (тикет #{active_tid})\n{cap}".strip()
    await send_media(bot, user_id, ft, fid, caption=caption[:1024])

    await message.answer("✅ Отправлено.")


# =========================
# STARTUP / MAIN
# =========================
async def on_startup(bot: Bot):
    await db.init()
    await db.ensure_user(OWNER_ID)
    await db.set_role(OWNER_ID, ROLE_OWNER)

    for uid, old_nick in db.duplicates_to_notify:
        try:
            await bot.send_message(
                uid,
                "⚠️ Обнаружен конфликт Minecraft-ника.\n\n"
                f"Ник <b>{old_nick}</b> уже занят другим пользователем, поэтому вам нужно указать новый уникальный ник.\n"
                "Нажмите «🎮 Сменить ник» или напишите /nick и отправьте новый ник.",
            )
        except Exception:
            pass

    try:
        await bot.send_message(OWNER_ID, "✅ Бот запущен. Вы — владелец.")
    except Exception:
        pass


async def main():
    bot = Bot(
        BOT_TOKEN,
        default=DefaultBotProperties(parse_mode=ParseMode.HTML),
    )
    dp = Dispatcher(storage=MemoryStorage())
    dp.include_router(router)
    dp.startup.register(on_startup)
    await dp.start_polling(bot)


if __name__ == "__main__":
    asyncio.run(main())
