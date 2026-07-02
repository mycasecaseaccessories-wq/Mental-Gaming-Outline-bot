"""Background scheduler that checks key expiry and data limits."""
import logging
from datetime import datetime

from apscheduler.schedulers.background import BackgroundScheduler

import database as db
import outline_client as oc
import messages as M

logger = logging.getLogger(__name__)

_bot = None
_admin_id = None


def _notify(text: str):
    if _bot and _admin_id:
        try:
            _bot.send_message(_admin_id, text, parse_mode="HTML")
        except Exception as e:
            logger.error(f"Notify failed: {e}")


def _check_keys():
    logger.info("Scheduler: checking keys for expiry/limit violations...")
    tracked = db.get_all_tracked_keys()
    for row in tracked:
        server_id = row["server_id"]
        key_id = row["key_id"]
        name = row["name"] or key_id
        api_url = row["api_url"]
        cert_sha256 = row["cert_sha256"]

        expired = False
        limit_exceeded = False

        # ── Check expiry ───────────────────────────────────────────────────
        if row["expiry_date"]:
            try:
                expiry_dt = datetime.fromisoformat(row["expiry_date"])
                if datetime.utcnow() >= expiry_dt:
                    expired = True
            except Exception:
                pass

        # ── Check data limit ──────────────────────────────────────────────
        if not expired and row["data_limit_gb"]:
            ok_usage, usage, usage_err = oc.get_usage(api_url, cert_sha256)
            if not ok_usage:
                logger.warning(f"Could not fetch usage for server {server_id}: {usage_err}")
            else:
                used_bytes = usage.get(str(key_id), 0) or usage.get(key_id, 0)
                limit_bytes = row["data_limit_gb"] * 1024 ** 3
                if used_bytes >= limit_bytes:
                    limit_exceeded = True

        if expired:
            ok = oc.delete_key(api_url, cert_sha256, key_id)
            if ok:
                db.delete_key_record_by_vpn_id(server_id, key_id)
                _notify(
                    M.KEY_EXPIRED_NOTIF.format(
                        server=api_url, name=name, key_id=key_id
                    )
                )
                logger.info(f"Deleted expired key {key_id} on server {server_id}")

        elif limit_exceeded:
            ok = oc.delete_key(api_url, cert_sha256, key_id)
            if ok:
                # Delete both from Outline and local DB to keep state consistent
                db.delete_key_record_by_vpn_id(server_id, key_id)
                _notify(
                    M.KEY_LIMIT_NOTIF.format(
                        server=api_url,
                        name=name,
                        key_id=key_id,
                        limit=row["data_limit_gb"],
                    )
                )
                logger.info(f"Deleted over-limit key {key_id} on server {server_id}")


def start_scheduler(bot, admin_id: int, interval_minutes: int = 60):
    global _bot, _admin_id
    _bot = bot
    _admin_id = admin_id

    scheduler = BackgroundScheduler(daemon=True)
    scheduler.add_job(
        _check_keys,
        trigger="interval",
        minutes=interval_minutes,
        id="check_keys",
        replace_existing=True,
    )
    scheduler.start()
    logger.info(f"Scheduler started — checks every {interval_minutes} min")
    return scheduler
