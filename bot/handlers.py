"""All bot command and callback handlers."""
import logging
from datetime import datetime, timedelta

import telebot

import database as db
import keyboards as kb
import messages as M
import outline_client as oc

logger = logging.getLogger(__name__)

# user_id -> dict of pending state
_pending: dict[int, dict] = {}


# ── Helpers ────────────────────────────────────────────────────────────────

def _admin_only(func):
    """Decorator: silently ignore non-admin messages."""
    from functools import wraps

    @wraps(func)
    def wrapper(bot, msg_or_call, *args, **kwargs):
        uid = (
            msg_or_call.from_user.id
            if hasattr(msg_or_call, "from_user")
            else msg_or_call.message.from_user.id
        )
        from config import ADMIN_USER_ID
        if uid != ADMIN_USER_ID:
            return
        return func(bot, msg_or_call, *args, **kwargs)

    return wrapper


def _edit_or_send(bot: telebot.TeleBot, call, text: str, reply_markup=None):
    try:
        bot.edit_message_text(
            text,
            chat_id=call.message.chat.id,
            message_id=call.message.message_id,
            parse_mode="HTML",
            reply_markup=reply_markup,
        )
    except Exception:
        bot.send_message(
            call.message.chat.id, text, parse_mode="HTML", reply_markup=reply_markup
        )


def _send(bot: telebot.TeleBot, chat_id: int, text: str, reply_markup=None):
    bot.send_message(chat_id, text, parse_mode="HTML", reply_markup=reply_markup)


def _fmt_expiry(iso_date: str | None) -> str:
    if not iso_date:
        return M.NO_EXPIRY_TEXT
    try:
        dt = datetime.fromisoformat(iso_date)
        return dt.strftime("%Y-%m-%d")
    except Exception:
        return iso_date


def _fmt_limit(gb) -> str:
    if gb is None:
        return M.NO_LIMIT_TEXT
    return f"{gb} GB"


# ── /start ─────────────────────────────────────────────────────────────────

def handle_start(bot: telebot.TeleBot, message: telebot.types.Message):
    from config import ADMIN_USER_ID
    if message.from_user.id != ADMIN_USER_ID:
        bot.send_message(message.chat.id, M.ADMIN_ONLY)
        return
    _pending.pop(message.from_user.id, None)
    bot.send_message(
        message.chat.id,
        M.WELCOME,
        parse_mode="HTML",
        reply_markup=kb.main_menu(),
    )


# ── Callback router ────────────────────────────────────────────────────────

def handle_callback(bot: telebot.TeleBot, call: telebot.types.CallbackQuery):
    from config import ADMIN_USER_ID
    uid = call.from_user.id
    if uid != ADMIN_USER_ID:
        bot.answer_callback_query(call.id)
        return

    bot.answer_callback_query(call.id)
    data = call.data

    # ── Main menus ─────────────────────────────────────────────────────────
    if data == "menu:main":
        _pending.pop(uid, None)
        _edit_or_send(bot, call, M.MAIN_MENU_TEXT, kb.main_menu())

    elif data == "menu:servers":
        _pending.pop(uid, None)
        _edit_or_send(bot, call, M.SERVER_MENU_TEXT, kb.server_menu())

    elif data == "menu:keys":
        _pending.pop(uid, None)
        servers = db.get_servers()
        if not servers:
            _edit_or_send(bot, call, M.NO_SERVERS, kb.back_to_main())
            return
        _edit_or_send(bot, call, M.SELECT_SERVER_KEY, kb.server_list_keyboard(servers, "key_mgmt"))

    # ── Server management ──────────────────────────────────────────────────
    elif data == "srv:add":
        _pending[uid] = {"step": "srv_name"}
        msg = bot.send_message(call.message.chat.id, M.ASK_SERVER_NAME, parse_mode="HTML")
        bot.register_next_step_handler(msg, _step_srv_name, bot)

    elif data == "srv:list":
        servers = db.get_servers()
        if not servers:
            _edit_or_send(bot, call, M.NO_SERVERS, kb.server_menu())
            return
        text = M.SERVER_LIST_HEADER.format(count=len(servers))
        for s in servers:
            text += M.SERVER_ITEM.format(name=s["name"], url=s["api_url"])
        _edit_or_send(bot, call, text, kb.server_menu())

    elif data == "srv:del_select":
        servers = db.get_servers()
        if not servers:
            _edit_or_send(bot, call, M.NO_SERVERS, kb.server_menu())
            return
        _edit_or_send(bot, call, M.SELECT_SERVER_DELETE, kb.server_list_keyboard(servers, "del"))

    elif data.startswith("srv:del:"):
        server_id = int(data.split(":")[2])
        server = db.get_server(server_id)
        if not server:
            _edit_or_send(bot, call, M.ERROR, kb.server_menu())
            return
        _edit_or_send(
            bot, call,
            M.CONFIRM_DELETE_SERVER.format(name=server["name"]),
            kb.confirm_delete_server(server_id),
        )

    elif data.startswith("srv:del_confirm:"):
        server_id = int(data.split(":")[2])
        server = db.get_server(server_id)
        name = server["name"] if server else str(server_id)
        db.delete_server(server_id)
        _edit_or_send(bot, call, M.SERVER_DELETED.format(name=name), kb.server_menu())

    # ── Key management ─────────────────────────────────────────────────────
    elif data.startswith("srv:key_mgmt:"):
        server_id = int(data.split(":")[2])
        server = db.get_server(server_id)
        if not server:
            _edit_or_send(bot, call, M.ERROR, kb.back_to_main())
            return
        _edit_or_send(
            bot, call,
            M.KEY_MENU_TEXT.format(server=server["name"]),
            kb.key_menu(server_id),
        )

    elif data.startswith("key:menu:"):
        server_id = int(data.split(":")[2])
        server = db.get_server(server_id)
        if not server:
            _edit_or_send(bot, call, M.ERROR, kb.back_to_main())
            return
        _pending.pop(uid, None)
        _edit_or_send(
            bot, call,
            M.KEY_MENU_TEXT.format(server=server["name"]),
            kb.key_menu(server_id),
        )

    elif data.startswith("key:create:"):
        server_id = int(data.split(":")[2])
        _pending[uid] = {"step": "key_name", "server_id": server_id}
        msg = bot.send_message(call.message.chat.id, M.ASK_KEY_NAME, parse_mode="HTML")
        bot.register_next_step_handler(msg, _step_key_name, bot)

    elif data.startswith("key:list:"):
        server_id = int(data.split(":")[2])
        server = db.get_server(server_id)
        keys = db.get_keys_by_server(server_id)
        if not keys:
            _edit_or_send(bot, call, M.NO_RECORDS, kb.key_menu(server_id))
            return
        text = M.KEY_LIST_HEADER.format(server=server["name"], count=len(keys))
        for k in keys:
            text += M.KEY_ITEM.format(
                name=k["name"] or k["key_id"],
                key_id=k["key_id"],
                limit=_fmt_limit(k["data_limit_gb"]),
                expiry=_fmt_expiry(k["expiry_date"]),
                status=M.STATUS_DISABLED if k["is_disabled"] else M.STATUS_ACTIVE,
            )
        _edit_or_send(bot, call, text, kb.key_menu(server_id))

    elif data.startswith("key:del_select:"):
        server_id = int(data.split(":")[2])
        keys = db.get_keys_by_server(server_id)
        if not keys:
            _edit_or_send(bot, call, M.NO_RECORDS, kb.key_menu(server_id))
            return
        _edit_or_send(bot, call, M.SELECT_KEY_DELETE, kb.key_list_keyboard(keys, "del", server_id))

    elif data.startswith("key:del:"):
        parts = data.split(":", 3)
        server_id, key_id = int(parts[2]), parts[3]
        key_rec = db.get_key_record_by_vpn_id(server_id, key_id)
        name = key_rec["name"] if key_rec else key_id
        _edit_or_send(
            bot, call,
            M.CONFIRM_DELETE_KEY.format(name=name),
            kb.confirm_delete_key(server_id, key_id),
        )

    elif data.startswith("key:del_confirm:"):
        parts = data.split(":", 3)
        server_id, key_id = int(parts[2]), parts[3]
        server = db.get_server(server_id)
        if not server:
            _edit_or_send(bot, call, M.ERROR, kb.back_to_main())
            return
        key_rec = db.get_key_record_by_vpn_id(server_id, key_id)
        name = key_rec["name"] if key_rec else key_id
        ok = oc.delete_key(server["api_url"], server["cert_sha256"], key_id)
        if ok:
            db.delete_key_record_by_vpn_id(server_id, key_id)
            _edit_or_send(bot, call, M.KEY_DELETED.format(name=name), kb.key_menu(server_id))
        else:
            _edit_or_send(bot, call, M.KEY_DELETE_FAIL, kb.key_menu(server_id))

    elif data.startswith("key:usage_select:"):
        server_id = int(data.split(":")[2])
        keys = db.get_keys_by_server(server_id)
        if not keys:
            _edit_or_send(bot, call, M.NO_RECORDS, kb.key_menu(server_id))
            return
        _edit_or_send(bot, call, M.SELECT_KEY_USAGE, kb.key_list_keyboard(keys, "usage", server_id))

    elif data.startswith("key:usage:"):
        parts = data.split(":", 3)
        server_id, key_id = int(parts[2]), parts[3]
        server = db.get_server(server_id)
        if not server:
            _edit_or_send(bot, call, M.ERROR, kb.back_to_main())
            return
        key_rec = db.get_key_record_by_vpn_id(server_id, key_id)

        ok_usage, usage, _ = oc.get_usage(server["api_url"], server["cert_sha256"])
        if not ok_usage:
            _edit_or_send(bot, call, M.USAGE_FETCH_FAIL, kb.back_to_key_menu(server_id))
            return
        used_bytes = usage.get(str(key_id), 0) or usage.get(key_id, 0)
        used_str = oc.format_bytes(used_bytes)

        name = key_rec["name"] if key_rec else key_id
        limit_str = _fmt_limit(key_rec["data_limit_gb"] if key_rec else None)
        expiry_str = _fmt_expiry(key_rec["expiry_date"] if key_rec else None)
        status = M.STATUS_DISABLED if (key_rec and key_rec["is_disabled"]) else M.STATUS_ACTIVE

        _edit_or_send(
            bot, call,
            M.KEY_USAGE_INFO.format(
                name=name,
                key_id=key_id,
                used=used_str,
                limit=limit_str,
                expiry=expiry_str,
                status=status,
            ),
            kb.back_to_key_menu(server_id),
        )

    # ── Data limit choice (during key creation) ────────────────────────────
    elif data.startswith("limit:yes:"):
        server_id = int(data.split(":")[2])
        p = _pending.get(uid, {})
        p["server_id"] = server_id
        p["step"] = "key_data_limit"
        _pending[uid] = p
        msg = bot.send_message(call.message.chat.id, M.ASK_DATA_LIMIT_VALUE, parse_mode="HTML")
        bot.register_next_step_handler(msg, _step_key_data_limit, bot)

    elif data.startswith("limit:no:"):
        server_id = int(data.split(":")[2])
        p = _pending.get(uid, {})
        p["server_id"] = server_id
        p["data_limit_gb"] = None
        p["step"] = "key_expiry"
        _pending[uid] = p
        bot.send_message(
            call.message.chat.id,
            M.ASK_EXPIRY,
            parse_mode="HTML",
            reply_markup=kb.expiry_choice(server_id),
        )

    # ── Expiry choice (during key creation) ────────────────────────────────
    elif data.startswith("expiry:"):
        parts = data.split(":")
        days, server_id = int(parts[1]), int(parts[2])
        p = _pending.get(uid, {})
        p["server_id"] = server_id
        if days > 0:
            expiry_dt = datetime.utcnow() + timedelta(days=days)
            p["expiry_date"] = expiry_dt.isoformat()
        else:
            p["expiry_date"] = None
        _pending[uid] = p
        _finish_key_creation(bot, call, uid)


# ── Step handlers ─────────────────────────────────────────────────────────

def _step_srv_name(message: telebot.types.Message, bot: telebot.TeleBot):
    from config import ADMIN_USER_ID
    uid = message.from_user.id
    if uid != ADMIN_USER_ID:
        return
    if not message.text:
        msg = bot.send_message(message.chat.id, M.ASK_SERVER_NAME, parse_mode="HTML")
        bot.register_next_step_handler(msg, _step_srv_name, bot)
        return
    if message.text.startswith("/"):
        _pending.pop(uid, None)
        _send(bot, message.chat.id, M.CANCELLED, kb.server_menu())
        return
    p = _pending.get(uid)
    if p is None:
        _send(bot, message.chat.id, M.MAIN_MENU_TEXT, kb.main_menu())
        return
    p["name"] = message.text.strip()
    p["step"] = "srv_url"
    msg = bot.send_message(message.chat.id, M.ASK_SERVER_URL, parse_mode="HTML")
    bot.register_next_step_handler(msg, _step_srv_url, bot)


def _step_srv_url(message: telebot.types.Message, bot: telebot.TeleBot):
    from config import ADMIN_USER_ID
    uid = message.from_user.id
    if uid != ADMIN_USER_ID:
        return
    if not message.text:
        msg = bot.send_message(message.chat.id, M.ASK_SERVER_URL, parse_mode="HTML")
        bot.register_next_step_handler(msg, _step_srv_url, bot)
        return
    if message.text.startswith("/"):
        _pending.pop(uid, None)
        _send(bot, message.chat.id, M.CANCELLED, kb.server_menu())
        return
    p = _pending.get(uid)
    if p is None:
        _send(bot, message.chat.id, M.MAIN_MENU_TEXT, kb.main_menu())
        return
    p["api_url"] = message.text.strip()
    p["step"] = "srv_cert"
    msg = bot.send_message(message.chat.id, M.ASK_SERVER_CERT, parse_mode="HTML")
    bot.register_next_step_handler(msg, _step_srv_cert, bot)


def _step_srv_cert(message: telebot.types.Message, bot: telebot.TeleBot):
    from config import ADMIN_USER_ID
    uid = message.from_user.id
    if uid != ADMIN_USER_ID:
        return
    if not message.text:
        msg = bot.send_message(message.chat.id, M.ASK_SERVER_CERT, parse_mode="HTML")
        bot.register_next_step_handler(msg, _step_srv_cert, bot)
        return
    if message.text.startswith("/"):
        _pending.pop(uid, None)
        _send(bot, message.chat.id, M.CANCELLED, kb.server_menu())
        return
    p = _pending.pop(uid, None)
    if not p:
        _send(bot, message.chat.id, M.MAIN_MENU_TEXT, kb.main_menu())
        return
    name = p.get("name", "")
    api_url = p.get("api_url", "")
    cert = message.text.strip()
    ok, err = oc.test_connection(api_url, cert)
    if not ok:
        _send(bot, message.chat.id, M.SERVER_CONN_FAILED.format(error=err), kb.server_menu())
        return
    db.add_server(name, api_url, cert)
    _send(bot, message.chat.id, M.SERVER_ADDED.format(name=name), kb.server_menu())


def _step_key_name(message: telebot.types.Message, bot: telebot.TeleBot):
    from config import ADMIN_USER_ID
    uid = message.from_user.id
    if uid != ADMIN_USER_ID:
        return
    p = _pending.get(uid)
    server_id = p.get("server_id") if p else None
    if not message.text:
        msg = bot.send_message(message.chat.id, M.ASK_KEY_NAME, parse_mode="HTML")
        bot.register_next_step_handler(msg, _step_key_name, bot)
        return
    if message.text.startswith("/"):
        _pending.pop(uid, None)
        _send(bot, message.chat.id, M.CANCELLED, kb.key_menu(server_id) if server_id else kb.main_menu())
        return
    if p is None:
        _send(bot, message.chat.id, M.MAIN_MENU_TEXT, kb.main_menu())
        return
    p["key_name"] = message.text.strip()
    p["step"] = "key_limit_choice"
    bot.send_message(
        message.chat.id,
        M.ASK_DATA_LIMIT,
        parse_mode="HTML",
        reply_markup=kb.data_limit_choice(server_id),
    )


def _step_key_data_limit(message: telebot.types.Message, bot: telebot.TeleBot):
    from config import ADMIN_USER_ID
    uid = message.from_user.id
    if uid != ADMIN_USER_ID:
        return
    p = _pending.get(uid)
    server_id = p.get("server_id") if p else None
    if not message.text:
        msg = bot.send_message(message.chat.id, M.ASK_DATA_LIMIT_VALUE, parse_mode="HTML")
        bot.register_next_step_handler(msg, _step_key_data_limit, bot)
        return
    if message.text.startswith("/"):
        _pending.pop(uid, None)
        _send(bot, message.chat.id, M.CANCELLED, kb.key_menu(server_id) if server_id else kb.main_menu())
        return
    if p is None:
        _send(bot, message.chat.id, M.MAIN_MENU_TEXT, kb.main_menu())
        return
    try:
        gb = float(message.text.strip().replace(",", "."))
        p["data_limit_gb"] = gb
    except ValueError:
        msg = bot.send_message(message.chat.id, M.INVALID_NUMBER, parse_mode="HTML")
        bot.register_next_step_handler(msg, _step_key_data_limit, bot)
        return
    p["step"] = "key_expiry"
    bot.send_message(
        message.chat.id,
        M.ASK_EXPIRY,
        parse_mode="HTML",
        reply_markup=kb.expiry_choice(server_id),
    )


def _finish_key_creation(
    bot: telebot.TeleBot, call: telebot.types.CallbackQuery, uid: int
):
    p = _pending.pop(uid, {})
    server_id = p.get("server_id")
    server = db.get_server(server_id)
    key_name = p.get("key_name", "key")
    data_limit_gb = p.get("data_limit_gb")
    expiry_date = p.get("expiry_date")

    if not server:
        _edit_or_send(bot, call, M.ERROR, kb.back_to_main())
        return

    try:
        limit_bytes = int(data_limit_gb * 1024 ** 3) if data_limit_gb else None
        vpn_key = oc.create_key(
            server["api_url"], server["cert_sha256"], key_name, limit_bytes
        )
        db.add_key_record(
            server_id=server_id,
            key_id=vpn_key.key_id,
            name=key_name,
            data_limit_gb=data_limit_gb,
            expiry_date=expiry_date,
        )
        _edit_or_send(
            bot, call,
            M.KEY_CREATED.format(
                name=key_name,
                limit=_fmt_limit(data_limit_gb),
                expiry=_fmt_expiry(expiry_date),
                access_url=vpn_key.access_url,
            ),
            kb.back_to_key_menu(server_id),
        )
    except Exception as e:
        logger.error(f"Key creation failed: {e}")
        _edit_or_send(bot, call, M.KEY_CREATE_FAIL.format(error=str(e)), kb.key_menu(server_id))


# ── Register all handlers ─────────────────────────────────────────────────

def register(bot: telebot.TeleBot):
    bot.message_handler(commands=["start"])(
        lambda msg: handle_start(bot, msg)
    )
    bot.callback_query_handler(func=lambda c: True)(
        lambda call: handle_callback(bot, call)
    )
