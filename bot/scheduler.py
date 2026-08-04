"""Background scheduler: key expiry, auto-renew, warnings, digest report."""
import logging
import threading
from collections import defaultdict
from datetime import datetime, timedelta

from apscheduler.schedulers.background import BackgroundScheduler

import database as db
import outline_client as oc
import messages as M

logger = logging.getLogger(__name__)

_bot = None
_admin_id = None

# ── Digest action log (thread-safe) ──────────────────────────────────────────
# Actions taken between digests are buffered here instead of sent immediately.
_digest_lock = threading.Lock()
_digest_log: dict[str, list[str]] = defaultdict(list)
# Keys: "expired_deleted", "renewed", "limit_deleted"


def _log_action(category: str, item: str):
    with _digest_lock:
        _digest_log[category].append(item)


def _flush_log() -> dict[str, list[str]]:
    with _digest_lock:
        snapshot = {k: list(v) for k, v in _digest_log.items()}
        _digest_log.clear()
    return snapshot


# ── Helpers ───────────────────────────────────────────────────────────────────

def _notify(text: str):
    if _bot and _admin_id:
        try:
            _bot.send_message(_admin_id, text, parse_mode="HTML")
        except Exception as e:
            logger.error(f"Notify failed: {e}")


def _notify_customer(tg_user_id: int, text: str):
    if _bot and tg_user_id:
        try:
            _bot.send_message(tg_user_id, text, parse_mode="HTML")
        except Exception as e:
            logger.warning(f"Customer notify {tg_user_id} failed: {e}")


# ── Key check (runs every CHECK_INTERVAL_MINUTES) ────────────────────────────
# Actions (delete, auto-renew) happen immediately.
# Admin notifications are buffered into the digest log — NOT sent one-by-one.
# Customer notifications are still sent immediately so they know their key status.

def _check_keys():
    logger.info("Scheduler: checking keys for expiry/limit/warnings…")
    tracked = db.get_all_tracked_keys()
    now = datetime.utcnow()

    for row in tracked:
        server_id   = row["server_id"]
        key_id      = row["key_id"]
        name        = row["name"] or key_id
        api_url     = row["api_url"]
        cert_sha256 = row["cert_sha256"]
        server_name = row["server_name"] or api_url
        cust_id     = row["customer_tg_id"]

        # ── Expiry check ──────────────────────────────────────────────────────
        if row["expiry_date"]:
            try:
                expiry_dt = datetime.fromisoformat(row["expiry_date"])
            except Exception:
                expiry_dt = None

            if expiry_dt:
                days_left = (expiry_dt - now).days

                # Warning: 3 days before expiry (send only once, buffered in digest)
                if 0 < days_left <= 3 and not row.get("warning_sent"):
                    # Customer gets immediate notice; admin sees it in next digest
                    if cust_id:
                        _notify_customer(
                            cust_id,
                            M.CUSTOMER_KEY_WARNING.format(name=name, days=days_left),
                        )
                    db.set_key_warning_sent(server_id, key_id, True)
                    # Logged for digest — not sent immediately to admin
                    _log_action(
                        "warning",
                        M.DIGEST_ITEM.format(
                            name=name,
                            server=server_name,
                            extra=f" — {days_left} ရက်ကျန်တယ် ({expiry_dt.strftime('%Y-%m-%d')})",
                        ),
                    )

                # Expired
                if now >= expiry_dt:
                    auto_renew_days = row["auto_renew_days"] or 0
                    if auto_renew_days > 0:
                        new_expiry = (expiry_dt + timedelta(days=auto_renew_days)).isoformat()
                        db.set_key_expiry(server_id, key_id, new_expiry)
                        _log_action(
                            "renewed",
                            M.DIGEST_ITEM.format(
                                name=name,
                                server=server_name,
                                extra=f" → +{auto_renew_days} ရက် ({new_expiry[:10]})",
                            ),
                        )
                        logger.info(f"Auto-renewed key {key_id} on server {server_id} by {auto_renew_days}d")
                    else:
                        ok = oc.delete_key(api_url, cert_sha256, key_id)
                        if ok:
                            db.delete_key_record_by_vpn_id(server_id, key_id)
                            _log_action(
                                "expired_deleted",
                                M.DIGEST_ITEM.format(
                                    name=name,
                                    server=server_name,
                                    extra=f" (expired {expiry_dt.strftime('%Y-%m-%d')})",
                                ),
                            )
                            if cust_id:
                                _notify_customer(
                                    cust_id,
                                    M.CUSTOMER_KEY_EXPIRED.format(name=name),
                                )
                            logger.info(f"Deleted expired key {key_id} on server {server_id}")
                    continue  # skip data limit check for this key

        # ── Data limit check ──────────────────────────────────────────────────
        if row["data_limit_gb"]:
            ok_usage, usage, usage_err = oc.get_usage(api_url, cert_sha256)
            if not ok_usage:
                logger.warning(f"Could not fetch usage for server {server_id}: {usage_err}")
                continue
            used_bytes = usage.get(str(key_id), 0) or usage.get(key_id, 0)
            limit_bytes = row["data_limit_gb"] * 1024 ** 3
            if used_bytes >= limit_bytes:
                ok = oc.delete_key(api_url, cert_sha256, key_id)
                if ok:
                    db.delete_key_record_by_vpn_id(server_id, key_id)
                    _log_action(
                        "limit_deleted",
                        M.DIGEST_ITEM.format(
                            name=name,
                            server=server_name,
                            extra=f" ({oc.format_bytes(used_bytes)} / {row['data_limit_gb']} GB)",
                        ),
                    )
                    if cust_id:
                        _notify_customer(
                            cust_id,
                            M.CUSTOMER_KEY_EXPIRED.format(name=name),
                        )
                    logger.info(f"Deleted over-limit key {key_id} on server {server_id}")


# ── Expiry digest (runs every DIGEST_INTERVAL_HOURS) ─────────────────────────
# Sends ONE summary message to admin covering:
#   • Actions taken since last digest (deleted, renewed, over-limit)
#   • Keys expiring within 7 days (upcoming warnings)

def _expiry_digest(interval_hours: int = 6):
    logger.info("Scheduler: sending expiry digest…")
    log = _flush_log()
    now = datetime.utcnow()
    time_str = now.strftime("%Y-%m-%d %H:%M")

    # Build upcoming-warnings section fresh from DB
    upcoming_items = ""
    try:
        tracked = db.get_all_tracked_keys()
        for row in tracked:
            if not row["expiry_date"]:
                continue
            try:
                expiry_dt = datetime.fromisoformat(row["expiry_date"])
            except Exception:
                continue
            days_left = (expiry_dt - now).days
            if 0 < days_left <= 7:
                name        = row["name"] or row["key_id"]
                server_name = row["server_name"] or row["api_url"]
                upcoming_items += M.DIGEST_ITEM.format(
                    name=name,
                    server=server_name,
                    extra=f" — {days_left} ရက်ကျန်တယ် ({expiry_dt.strftime('%Y-%m-%d')})",
                )
    except Exception as e:
        logger.warning(f"Digest upcoming-warnings fetch failed: {e}")

    # Assemble sections
    content = ""
    if log.get("expired_deleted"):
        content += M.DIGEST_SECTION_EXPIRED_DELETED.format(
            items="".join(log["expired_deleted"])
        )
    if log.get("renewed"):
        content += M.DIGEST_SECTION_RENEWED.format(
            items="".join(log["renewed"])
        )
    if log.get("limit_deleted"):
        content += M.DIGEST_SECTION_LIMIT_DELETED.format(
            items="".join(log["limit_deleted"])
        )
    if upcoming_items:
        content += M.DIGEST_SECTION_WARNING.format(items=upcoming_items)

    if content:
        _notify(
            M.EXPIRY_DIGEST.format(
                interval=interval_hours,
                time=time_str,
                content=content.strip(),
            )
        )
    else:
        _notify(M.EXPIRY_DIGEST_EMPTY.format(time=time_str))


# ── Daily traffic report ──────────────────────────────────────────────────────

def _daily_traffic_report():
    """Send a daily traffic summary for all servers to the admin."""
    servers = db.get_servers()
    if not servers or not _bot or not _admin_id:
        return

    content = ""
    for server in servers:
        ok, usage, _ = oc.get_usage(server["api_url"], server["cert_sha256"])
        if not ok:
            continue
        keys = db.get_keys_by_server(server["id"])
        if not keys:
            continue
        total = 0
        content += f"🖥️ <b>{server['name']}</b>\n"
        for k in keys:
            used = usage.get(str(k["key_id"]), 0) or usage.get(k["key_id"], 0)
            total += used
            content += M.TRAFFIC_REPORT_ITEM.format(
                name=k["name"] or k["key_id"],
                used=oc.format_bytes(used),
                limit=f"{k['data_limit_gb']} GB" if k["data_limit_gb"] else "—",
            )
        content += M.TRAFFIC_REPORT_TOTAL.format(total=oc.format_bytes(total)) + "\n\n"

    if content:
        _notify(M.DAILY_TRAFFIC_REPORT.format(content=content.strip()))


# ── Scheduler bootstrap ───────────────────────────────────────────────────────

def start_scheduler(bot, admin_id: int, interval_minutes: int = 60, digest_hours: int = 6):
    global _bot, _admin_id
    _bot = bot
    _admin_id = admin_id

    scheduler = BackgroundScheduler(daemon=True)

    # Key action checks — runs every interval_minutes (default 60 min)
    scheduler.add_job(
        _check_keys,
        trigger="interval",
        minutes=interval_minutes,
        id="check_keys",
        replace_existing=True,
    )

    # Expiry digest — runs every digest_hours (default 6 h)
    scheduler.add_job(
        lambda: _expiry_digest(digest_hours),
        trigger="interval",
        hours=digest_hours,
        id="expiry_digest",
        replace_existing=True,
    )

    # Daily traffic report — fixed at 08:00 UTC
    scheduler.add_job(
        _daily_traffic_report,
        trigger="cron",
        hour=8,
        minute=0,
        id="daily_report",
        replace_existing=True,
    )

    scheduler.start()
    logger.info(
        f"Scheduler started — key checks every {interval_minutes} min | "
        f"expiry digest every {digest_hours}h | daily report at 08:00 UTC"
    )
    return scheduler
