"""All bot command and callback handlers."""
import logging
import threading
from datetime import datetime, timedelta

import telebot

import database as db
import keyboards as kb
import messages as M
import outline_client as oc
import settings_store as ss
import ssh_client as sc

logger = logging.getLogger(__name__)

# user_id -> dict of pending conversation state
_pending: dict[int, dict] = {}


# ── Helpers ────────────────────────────────────────────────────────────────

def _get_admin_id() -> int:
    from config import ADMIN_USER_ID
    return ADMIN_USER_ID


def _is_admin(uid: int) -> bool:
    return uid == _get_admin_id()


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
        return datetime.fromisoformat(iso_date).strftime("%Y-%m-%d")
    except Exception:
        return iso_date


def _fmt_limit(gb) -> str:
    return M.NO_LIMIT_TEXT if gb is None else f"{gb} GB"


def _server_display_host(server) -> str:
    """Best short display string for a server's address."""
    if server["connection_type"] == "vps" and server["ssh_host"]:
        return server["ssh_host"]
    url = server["api_url"] or ""
    return url.split("/")[2] if "//" in url else url[:40]


def _step_guard(message: telebot.types.Message, bot: telebot.TeleBot, fallback_menu=None):
    """
    Common guard: reject non-admin, non-text, or lost-state messages.
    Returns (uid, pending_dict) on success, or (None, None) to abort.
    """
    uid = message.from_user.id
    if not _is_admin(uid):
        return None, None
    if not message.text:
        return uid, _pending.get(uid)          # still valid, let caller re-prompt
    if message.text.startswith("/"):
        _pending.pop(uid, None)
        srv_id = (_pending.get(uid) or {}).get("server_id")
        if fallback_menu:
            _send(bot, message.chat.id, M.CANCELLED, fallback_menu())
        else:
            _send(bot, message.chat.id, M.CANCELLED, kb.main_menu())
        return None, None
    p = _pending.get(uid)
    if p is None:
        _send(bot, message.chat.id, M.MAIN_MENU_TEXT, kb.main_menu())
        return None, None
    return uid, p


# ── /start ─────────────────────────────────────────────────────────────────

def handle_start(bot: telebot.TeleBot, message: telebot.types.Message):
    if not _is_admin(message.from_user.id):
        bot.send_message(message.chat.id, M.ADMIN_ONLY)
        return
    _pending.pop(message.from_user.id, None)
    bot.send_message(
        message.chat.id, M.WELCOME, parse_mode="HTML", reply_markup=kb.main_menu()
    )


# ── Callback router ────────────────────────────────────────────────────────

def handle_callback(bot: telebot.TeleBot, call: telebot.types.CallbackQuery):
    uid = call.from_user.id
    if not _is_admin(uid):
        bot.answer_callback_query(call.id)
        return

    bot.answer_callback_query(call.id)
    data = call.data

    # ── Language ───────────────────────────────────────────────────────────
    if data == "menu:lang":
        _pending.pop(uid, None)
        _edit_or_send(bot, call, M.LANG_MENU_TEXT, kb.lang_menu())

    elif data.startswith("lang:set:"):
        lang = data.split(":")[2]
        ss.set_lang(lang)
        M.set_lang(lang)
        _edit_or_send(bot, call, M.LANG_SET, kb.main_menu())

    # ── Main menus ─────────────────────────────────────────────────────────
    elif data == "menu:main":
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

    # ── Server: add (type selector) ────────────────────────────────────────
    elif data == "srv:add":
        _pending.pop(uid, None)
        _edit_or_send(bot, call, M.ADD_SERVER_TYPE_TEXT, kb.add_server_type())

    elif data == "srv:add_vps":
        _pending[uid] = {"flow": "vps", "step": "srv_name"}
        msg = bot.send_message(call.message.chat.id, M.ASK_SERVER_NAME, parse_mode="HTML")
        bot.register_next_step_handler(msg, _step_srv_name, bot)

    elif data == "srv:add_api":
        _pending[uid] = {"flow": "api", "step": "srv_name"}
        msg = bot.send_message(call.message.chat.id, M.ASK_SERVER_NAME, parse_mode="HTML")
        bot.register_next_step_handler(msg, _step_srv_name, bot)

    # ── Server: list ───────────────────────────────────────────────────────
    elif data == "srv:list":
        servers = db.get_servers()
        if not servers:
            _edit_or_send(bot, call, M.NO_SERVERS, kb.server_menu())
            return
        text = M.SERVER_LIST_HEADER.format(count=len(servers))
        for s in servers:
            ctype = M.CTYPE_VPS if s["connection_type"] == "vps" else M.CTYPE_API
            text += M.SERVER_ITEM.format(
                name=s["name"],
                ctype=ctype,
                host=_server_display_host(s),
            )
        _edit_or_send(bot, call, text, kb.server_menu())

    # ── Server: delete ─────────────────────────────────────────────────────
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

    # ── VPS auth type (during SSH flow) ────────────────────────────────────
    elif data == "vps:auth:password":
        p = _pending.get(uid)
        if not p or p.get("flow") != "vps" or p.get("step") != "vps_auth":
            _edit_or_send(bot, call, M.ERROR, kb.server_menu())
            return
        p["auth"] = "password"
        msg = bot.send_message(call.message.chat.id, M.ASK_VPS_PASSWORD, parse_mode="HTML")
        bot.register_next_step_handler(msg, _step_vps_password, bot)

    elif data == "vps:auth:key":
        p = _pending.get(uid)
        if not p or p.get("flow") != "vps" or p.get("step") != "vps_auth":
            _edit_or_send(bot, call, M.ERROR, kb.server_menu())
            return
        p["auth"] = "key"
        msg = bot.send_message(call.message.chat.id, M.ASK_VPS_KEY, parse_mode="HTML")
        bot.register_next_step_handler(msg, _step_vps_key, bot)

    # ── Key management: server selector ────────────────────────────────────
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

    # ── Key: create ────────────────────────────────────────────────────────
    elif data.startswith("key:create:"):
        server_id = int(data.split(":")[2])
        _pending[uid] = {"step": "key_name", "server_id": server_id}
        msg = bot.send_message(call.message.chat.id, M.ASK_KEY_NAME, parse_mode="HTML")
        bot.register_next_step_handler(msg, _step_key_name, bot)

    # ── Key: list ──────────────────────────────────────────────────────────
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

    # ── Key: delete ────────────────────────────────────────────────────────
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

    # ── Key: usage ─────────────────────────────────────────────────────────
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
        _edit_or_send(
            bot, call,
            M.KEY_USAGE_INFO.format(
                name=(key_rec["name"] if key_rec else key_id),
                key_id=key_id,
                used=oc.format_bytes(used_bytes),
                limit=_fmt_limit(key_rec["data_limit_gb"] if key_rec else None),
                expiry=_fmt_expiry(key_rec["expiry_date"] if key_rec else None),
                status=M.STATUS_DISABLED if (key_rec and key_rec["is_disabled"]) else M.STATUS_ACTIVE,
            ),
            kb.back_to_key_menu(server_id),
        )

    # ── Data limit / expiry choice (key creation) ──────────────────────────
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
            call.message.chat.id, M.ASK_EXPIRY,
            parse_mode="HTML", reply_markup=kb.expiry_choice(server_id),
        )

    elif data.startswith("expiry:"):
        parts = data.split(":")
        days, server_id = int(parts[1]), int(parts[2])
        p = _pending.get(uid, {})
        p["server_id"] = server_id
        p["expiry_date"] = (
            (datetime.utcnow() + timedelta(days=days)).isoformat() if days > 0 else None
        )
        _pending[uid] = p
        _finish_key_creation(bot, call, uid)


# ══════════════════════════════════════════════════════════════════════════
#  Step handlers — server name (shared by VPS and API flows)
# ══════════════════════════════════════════════════════════════════════════

def _step_srv_name(message: telebot.types.Message, bot: telebot.TeleBot):
    uid = message.from_user.id
    if not _is_admin(uid):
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
    if not p:
        _send(bot, message.chat.id, M.MAIN_MENU_TEXT, kb.main_menu())
        return
    p["name"] = message.text.strip()

    if p.get("flow") == "vps":
        p["step"] = "vps_ip"
        msg = bot.send_message(message.chat.id, M.ASK_VPS_IP, parse_mode="HTML")
        bot.register_next_step_handler(msg, _step_vps_ip, bot)
    else:
        p["step"] = "srv_url"
        msg = bot.send_message(message.chat.id, M.ASK_SERVER_URL, parse_mode="HTML")
        bot.register_next_step_handler(msg, _step_srv_url, bot)


# ══════════════════════════════════════════════════════════════════════════
#  VPS / SSH flow steps
# ══════════════════════════════════════════════════════════════════════════

def _step_vps_ip(message: telebot.types.Message, bot: telebot.TeleBot):
    uid = message.from_user.id
    if not _is_admin(uid):
        return
    if not message.text:
        msg = bot.send_message(message.chat.id, M.ASK_VPS_IP, parse_mode="HTML")
        bot.register_next_step_handler(msg, _step_vps_ip, bot)
        return
    if message.text.startswith("/"):
        _pending.pop(uid, None)
        _send(bot, message.chat.id, M.CANCELLED, kb.server_menu())
        return
    p = _pending.get(uid)
    if not p:
        _send(bot, message.chat.id, M.MAIN_MENU_TEXT, kb.main_menu())
        return
    p["vps_ip"] = message.text.strip()
    p["step"] = "vps_port"
    msg = bot.send_message(message.chat.id, M.ASK_VPS_PORT, parse_mode="HTML")
    bot.register_next_step_handler(msg, _step_vps_port, bot)


def _step_vps_port(message: telebot.types.Message, bot: telebot.TeleBot):
    uid = message.from_user.id
    if not _is_admin(uid):
        return
    if not message.text:
        msg = bot.send_message(message.chat.id, M.ASK_VPS_PORT, parse_mode="HTML")
        bot.register_next_step_handler(msg, _step_vps_port, bot)
        return
    if message.text.startswith("/"):
        _pending.pop(uid, None)
        _send(bot, message.chat.id, M.CANCELLED, kb.server_menu())
        return
    p = _pending.get(uid)
    if not p:
        _send(bot, message.chat.id, M.MAIN_MENU_TEXT, kb.main_menu())
        return
    try:
        port = int(message.text.strip())
        if not (1 <= port <= 65535):
            raise ValueError()
    except ValueError:
        msg = bot.send_message(message.chat.id, M.VPS_INVALID_PORT, parse_mode="HTML")
        bot.register_next_step_handler(msg, _step_vps_port, bot)
        return
    p["vps_port"] = port
    p["step"] = "vps_user"
    msg = bot.send_message(message.chat.id, M.ASK_VPS_USER, parse_mode="HTML")
    bot.register_next_step_handler(msg, _step_vps_user, bot)


def _step_vps_user(message: telebot.types.Message, bot: telebot.TeleBot):
    uid = message.from_user.id
    if not _is_admin(uid):
        return
    if not message.text:
        msg = bot.send_message(message.chat.id, M.ASK_VPS_USER, parse_mode="HTML")
        bot.register_next_step_handler(msg, _step_vps_user, bot)
        return
    if message.text.startswith("/"):
        _pending.pop(uid, None)
        _send(bot, message.chat.id, M.CANCELLED, kb.server_menu())
        return
    p = _pending.get(uid)
    if not p:
        _send(bot, message.chat.id, M.MAIN_MENU_TEXT, kb.main_menu())
        return
    p["vps_user"] = message.text.strip()
    p["step"] = "vps_auth"   # gate for vps:auth:* callbacks
    bot.send_message(
        message.chat.id, M.VPS_AUTH_TEXT,
        parse_mode="HTML", reply_markup=kb.vps_auth_type(),
    )


def _step_vps_password(message: telebot.types.Message, bot: telebot.TeleBot):
    uid = message.from_user.id
    if not _is_admin(uid):
        return
    p = _pending.get(uid)
    if not p or p.get("flow") != "vps":
        _send(bot, message.chat.id, M.MAIN_MENU_TEXT, kb.main_menu())
        return
    if not message.text:
        msg = bot.send_message(message.chat.id, M.ASK_VPS_PASSWORD, parse_mode="HTML")
        bot.register_next_step_handler(msg, _step_vps_password, bot)
        return
    if message.text.startswith("/"):
        _pending.pop(uid, None)
        _send(bot, message.chat.id, M.CANCELLED, kb.server_menu())
        return
    p = _pending.pop(uid, None)
    p["vps_password"] = message.text
    _run_vps_discovery(bot, message.chat.id, uid, p)


def _step_vps_key(message: telebot.types.Message, bot: telebot.TeleBot):
    uid = message.from_user.id
    if not _is_admin(uid):
        return
    p = _pending.get(uid)
    if not p or p.get("flow") != "vps":
        _send(bot, message.chat.id, M.MAIN_MENU_TEXT, kb.main_menu())
        return
    if not message.text:
        msg = bot.send_message(message.chat.id, M.ASK_VPS_KEY, parse_mode="HTML")
        bot.register_next_step_handler(msg, _step_vps_key, bot)
        return
    if message.text.startswith("/"):
        _pending.pop(uid, None)
        _send(bot, message.chat.id, M.CANCELLED, kb.server_menu())
        return
    p = _pending.pop(uid, None)
    p["vps_key"] = message.text.strip()
    _run_vps_discovery(bot, message.chat.id, uid, p)


def _run_vps_discovery(bot: telebot.TeleBot, chat_id: int, uid: int, p: dict):
    """SSH into the VPS and discover Outline API. Runs in a thread to avoid blocking."""
    msg = bot.send_message(chat_id, M.VPS_CONNECTING, parse_mode="HTML")

    def _worker():
        host     = p.get("vps_ip", "")
        port     = p.get("vps_port", 22)
        username = p.get("vps_user", "root")
        password = p.get("vps_password")
        pkey_str = p.get("vps_key")
        name     = p.get("name", host)

        try:
            bot.edit_message_text(
                M.VPS_DISCOVERING, chat_id=chat_id, message_id=msg.message_id,
                parse_mode="HTML",
            )
            api_url, cert_sha256 = sc.discover_outline(
                host, port, username, password, pkey_str
            )
        except paramiko_error() as e:
            bot.edit_message_text(
                M.VPS_SSH_FAIL.format(error=str(e)),
                chat_id=chat_id, message_id=msg.message_id,
                parse_mode="HTML", reply_markup=kb.server_menu(),
            )
            return
        except RuntimeError as e:
            bot.edit_message_text(
                M.VPS_OUTLINE_FAIL.format(error=str(e)),
                chat_id=chat_id, message_id=msg.message_id,
                parse_mode="HTML", reply_markup=kb.server_menu(),
            )
            return
        except Exception as e:
            bot.edit_message_text(
                M.VPS_SSH_FAIL.format(error=str(e)),
                chat_id=chat_id, message_id=msg.message_id,
                parse_mode="HTML", reply_markup=kb.server_menu(),
            )
            return

        # Test Outline API
        ok, err = oc.test_connection(api_url, cert_sha256)
        if not ok:
            bot.edit_message_text(
                M.SERVER_CONN_FAILED.format(error=err),
                chat_id=chat_id, message_id=msg.message_id,
                parse_mode="HTML", reply_markup=kb.server_menu(),
            )
            return

        # Store only the discovered API credentials and display info.
        # SSH credentials (password/key) are NOT persisted — they were
        # only needed for the one-time auto-discovery step.
        db.add_server(
            name=name,
            api_url=api_url,
            cert_sha256=cert_sha256,
            connection_type="vps",
            ssh_host=host,
            ssh_port=port,
            ssh_user=username,
            ssh_password=None,   # never persisted
            ssh_key=None,        # never persisted
        )
        try:
            bot.edit_message_text(
                M.SERVER_ADDED.format(name=name),
                chat_id=chat_id, message_id=msg.message_id,
                parse_mode="HTML", reply_markup=kb.server_menu(),
            )
        except Exception:
            bot.send_message(
                chat_id, M.SERVER_ADDED.format(name=name),
                parse_mode="HTML", reply_markup=kb.server_menu(),
            )

    threading.Thread(target=_worker, daemon=True).start()


def paramiko_error():
    """Return paramiko's base exception class lazily."""
    import paramiko
    return paramiko.SSHException


# ══════════════════════════════════════════════════════════════════════════
#  API URL flow steps
# ══════════════════════════════════════════════════════════════════════════

def _step_srv_url(message: telebot.types.Message, bot: telebot.TeleBot):
    uid = message.from_user.id
    if not _is_admin(uid):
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
    if not p:
        _send(bot, message.chat.id, M.MAIN_MENU_TEXT, kb.main_menu())
        return
    p["api_url"] = message.text.strip()
    p["step"] = "srv_cert"
    msg = bot.send_message(message.chat.id, M.ASK_SERVER_CERT, parse_mode="HTML")
    bot.register_next_step_handler(msg, _step_srv_cert, bot)


def _step_srv_cert(message: telebot.types.Message, bot: telebot.TeleBot):
    uid = message.from_user.id
    if not _is_admin(uid):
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
    name    = p.get("name", "")
    api_url = p.get("api_url", "")
    cert    = message.text.strip()
    ok, err = oc.test_connection(api_url, cert)
    if not ok:
        _send(bot, message.chat.id, M.SERVER_CONN_FAILED.format(error=err), kb.server_menu())
        return
    db.add_server(name=name, api_url=api_url, cert_sha256=cert, connection_type="api")
    _send(bot, message.chat.id, M.SERVER_ADDED.format(name=name), kb.server_menu())


# ══════════════════════════════════════════════════════════════════════════
#  Key creation steps
# ══════════════════════════════════════════════════════════════════════════

def _step_key_name(message: telebot.types.Message, bot: telebot.TeleBot):
    uid = message.from_user.id
    if not _is_admin(uid):
        return
    p = _pending.get(uid)
    server_id = p.get("server_id") if p else None
    if not message.text:
        msg = bot.send_message(message.chat.id, M.ASK_KEY_NAME, parse_mode="HTML")
        bot.register_next_step_handler(msg, _step_key_name, bot)
        return
    if message.text.startswith("/"):
        _pending.pop(uid, None)
        _send(bot, message.chat.id, M.CANCELLED,
              kb.key_menu(server_id) if server_id else kb.main_menu())
        return
    if not p:
        _send(bot, message.chat.id, M.MAIN_MENU_TEXT, kb.main_menu())
        return
    p["key_name"] = message.text.strip()
    bot.send_message(
        message.chat.id, M.ASK_DATA_LIMIT,
        parse_mode="HTML", reply_markup=kb.data_limit_choice(server_id),
    )


def _step_key_data_limit(message: telebot.types.Message, bot: telebot.TeleBot):
    uid = message.from_user.id
    if not _is_admin(uid):
        return
    p = _pending.get(uid)
    server_id = p.get("server_id") if p else None
    if not message.text:
        msg = bot.send_message(message.chat.id, M.ASK_DATA_LIMIT_VALUE, parse_mode="HTML")
        bot.register_next_step_handler(msg, _step_key_data_limit, bot)
        return
    if message.text.startswith("/"):
        _pending.pop(uid, None)
        _send(bot, message.chat.id, M.CANCELLED,
              kb.key_menu(server_id) if server_id else kb.main_menu())
        return
    if not p:
        _send(bot, message.chat.id, M.MAIN_MENU_TEXT, kb.main_menu())
        return
    try:
        gb = float(message.text.strip().replace(",", "."))
        p["data_limit_gb"] = gb
    except ValueError:
        msg = bot.send_message(message.chat.id, M.INVALID_NUMBER, parse_mode="HTML")
        bot.register_next_step_handler(msg, _step_key_data_limit, bot)
        return
    bot.send_message(
        message.chat.id, M.ASK_EXPIRY,
        parse_mode="HTML", reply_markup=kb.expiry_choice(server_id),
    )


def _finish_key_creation(bot: telebot.TeleBot, call: telebot.types.CallbackQuery, uid: int):
    p = _pending.pop(uid, {})
    server_id     = p.get("server_id")
    server        = db.get_server(server_id)
    key_name      = p.get("key_name", "key")
    data_limit_gb = p.get("data_limit_gb")
    expiry_date   = p.get("expiry_date")

    if not server:
        _edit_or_send(bot, call, M.ERROR, kb.back_to_main())
        return
    try:
        limit_bytes = int(data_limit_gb * 1024 ** 3) if data_limit_gb else None
        vpn_key = oc.create_key(server["api_url"], server["cert_sha256"], key_name, limit_bytes)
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


# ── Register all handlers ──────────────────────────────────────────────────

def register(bot: telebot.TeleBot):
    bot.message_handler(commands=["start"])(
        lambda msg: handle_start(bot, msg)
    )
    bot.callback_query_handler(func=lambda c: True)(
        lambda call: handle_callback(bot, call)
    )
