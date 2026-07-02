"""
Bilingual message strings (Myanmar / English).

Usage anywhere in the codebase:
    import messages as M
    M.WELCOME          # returns string in current language
    M.t("WELCOME")     # explicit lookup
    M.set_lang("en")   # switch language
    M.get_lang()       # current language code
"""

# ── Current language (module-level state) ──────────────────────────────────
_lang: str = "my"


def set_lang(lang: str):
    global _lang
    _lang = lang if lang in ("my", "en") else "my"


def get_lang() -> str:
    return _lang


def t(key: str, lang: str | None = None) -> str:
    l = lang if lang is not None else _lang
    d = MY if l == "my" else EN
    return d.get(key, MY.get(key, key))


def __getattr__(name: str) -> str:  # makes M.WELCOME work transparently
    return t(name)


# ══════════════════════════════════════════════════════════════════════════
#  MYANMAR (Burmese)
# ══════════════════════════════════════════════════════════════════════════
MY: dict[str, str] = {
    # General
    "WELCOME": (
        "🤖 <b>Outline VPN Bot မှ ကြိုဆိုပါသည်</b>\n\n"
        "📋 ကျေးဇူးပြု၍ အောက်မှ မီနူးကို ရွေးချယ်ပါ။"
    ),
    "ADMIN_ONLY": "⛔ ဤ Bot ကို Admin မဟုတ်သောသူများ အသုံးပြုခွင့် မရှိပါ။",
    "CANCELLED": "❌ လုပ်ဆောင်ချက် ပယ်ဖျက်လိုက်သည်။",
    "ERROR": "⚠️ အမှားတစ်ခု ဖြစ်ပေါ်ခဲ့သည်။",
    "BACK": "🔙 နောက်သို့",
    "CANCEL": "❌ ပယ်ဖျက်",
    "CONFIRM": "✅ အတည်ပြုရန်",
    "NO_RECORDS": "📭 မှတ်တမ်းများ မရှိပါ။",
    # Main Menu
    "MAIN_MENU_TEXT": "🏠 <b>ပင်မ မီနူး</b>\n\nကျေးဇူးပြု၍ ရွေးချယ်ပါ:",
    "BTN_SERVER_MGMT": "🖥️ ဆာဗာ စီမံခန့်ခွဲမှု",
    "BTN_KEY_MGMT": "🔑 သော့ စီမံခန့်ခွဲမှု",
    "BTN_LANGUAGE": "🌐 ဘာသာစကား",
    # Language menu
    "LANG_MENU_TEXT": "🌐 <b>ဘာသာစကား ရွေးချယ်ပါ</b>",
    "BTN_LANG_MY": "🇲🇲 မြန်မာဘာသာ",
    "BTN_LANG_EN": "🇬🇧 English",
    "LANG_SET": "✅ ဘာသာစကား မြန်မာသို့ ပြောင်းလဲပြီးပြီ။",
    # Server Management
    "SERVER_MENU_TEXT": "🖥️ <b>ဆာဗာ စီမံခန့်ခွဲမှု</b>\n\nကျေးဇူးပြု၍ ရွေးချယ်ပါ:",
    "BTN_ADD_SERVER": "➕ ဆာဗာ ထည့်သွင်းရန်",
    "BTN_LIST_SERVERS": "📋 ဆာဗာ စာရင်း",
    "BTN_DELETE_SERVER": "🗑️ ဆာဗာ ဖျက်ရန်",
    # Server add — type choice
    "ADD_SERVER_TYPE_TEXT": (
        "➕ <b>ဆာဗာ ထည့်သွင်းနည်း ရွေးချယ်ပါ</b>\n\n"
        "🖥️ <b>VPS (SSH)</b> — VPS IP/Password သာ သိရလျှင် အသုံးပြုပါ။ "
        "Bot က Outline API ကို အလိုအလျောက် ရှာဖွေပေးမည်။\n\n"
        "🔗 <b>API URL</b> — Outline Manager မှ URL ကို တိုက်ရိုက် ထည့်သွင်းလိုလျှင် အသုံးပြုပါ။"
    ),
    "BTN_ADD_VPS": "🖥️ VPS (SSH) — အလိုအလျောက် ရှာဖွေမည်",
    "BTN_ADD_API": "🔗 API URL — ကိုယ်တိုင် ထည့်သွင်းမည်",
    # VPS SSH flow
    "ASK_SERVER_NAME": "📝 ဆာဗာ အမည် ထည့်ပါ:\n\n(ဥပမာ: MyVPN-1, SG-Server)",
    "ASK_VPS_IP": (
        "🌐 VPS IP လိပ်စာ သို့မဟုတ် Hostname ထည့်ပါ:\n\n"
        "(ဥပမာ: <code>123.45.67.89</code> သို့မဟုတ် <code>myserver.com</code>)"
    ),
    "ASK_VPS_PORT": (
        "🔌 SSH Port ထည့်ပါ:\n\n"
        "(ပုံမှန်အားဖြင့် <code>22</code> — 22 ကို ပေးပို့ပါ)"
    ),
    "ASK_VPS_USER": (
        "👤 SSH Username ထည့်ပါ:\n\n"
        "(ဥပမာ: <code>root</code> — root ကို ပေးပို့ပါ)"
    ),
    "VPS_AUTH_TEXT": "🔐 <b>Authentication နည်းလမ်း</b> ရွေးချယ်ပါ:",
    "BTN_AUTH_PASSWORD": "🔑 Password",
    "BTN_AUTH_KEY": "📄 SSH Private Key",
    "ASK_VPS_PASSWORD": "🔐 SSH Password ထည့်ပါ:",
    "ASK_VPS_KEY": (
        "📄 SSH Private Key ကို ကူးထည့်ပါ:\n\n"
        "<code>-----BEGIN ... PRIVATE KEY-----</code> မှ\n"
        "<code>-----END ... PRIVATE KEY-----</code> အထိ အားလုံး ကူးပါ"
    ),
    "VPS_CONNECTING": "⏳ VPS သို့ ချိတ်ဆက်နေသည်… ခဏစောင့်ပါ",
    "VPS_DISCOVERING": "🔍 Outline VPN ကို VPS ပေါ်တွင် ရှာဖွေနေသည်…",
    "VPS_SSH_FAIL": "❌ SSH ချိတ်ဆက်မှု မအောင်မြင်ပါ:\n<code>{error}</code>",
    "VPS_OUTLINE_FAIL": "❌ Outline VPN ရှာမတွေ့ပါ:\n<code>{error}</code>",
    "VPS_INVALID_PORT": "⚠️ Port နံပါတ် မှားနေသည်။ 1–65535 ကြားရှိ နံပါတ် ထည့်ပါ။",
    # API URL flow (existing)
    "ASK_SERVER_URL": (
        "🔗 Outline API URL ထည့်ပါ:\n\n"
        "ဥပမာ: <code>https://1.2.3.4:12345/xxxxxx</code>\n\n"
        "(Outline Manager မှ 'Share access' ကို နှိပ်၍ ရပါသည်)"
    ),
    "ASK_SERVER_CERT": (
        "🔐 Cert SHA-256 Fingerprint ထည့်ပါ:\n\n"
        "ဥပမာ: <code>AABBCC...</code>\n\n"
        "(JSON ထဲမှ certSha256 တန်ဖိုး)"
    ),
    "SERVER_ADDED": "✅ ဆာဗာ <b>{name}</b> အောင်မြင်စွာ ထည့်သွင်းပြီးပါပြီ။",
    "SERVER_CONN_FAILED": "❌ Outline API သို့ ချိတ်ဆက်မှု မအောင်မြင်ပါ:\n<code>{error}</code>",
    "SERVER_LIST_HEADER": "🖥️ <b>ဆာဗာ စာရင်း</b> ({count} ခု):\n\n",
    "SERVER_ITEM": "  🖥️ <b>{name}</b>  [{ctype}]\n  🌐 <code>{host}</code>\n\n",
    "CTYPE_VPS": "VPS/SSH",
    "CTYPE_API": "API URL",
    "NO_SERVERS": "📭 ဆာဗာများ မရှိသေးပါ။ ဆာဗာ ထည့်သွင်းပါ။",
    "SELECT_SERVER_DELETE": "🗑️ ဖျက်မည့် ဆာဗာကို ရွေးချယ်ပါ:",
    "CONFIRM_DELETE_SERVER": (
        "⚠️ <b>သတိပေးချက်</b>\n\n"
        "<b>{name}</b> ကို ဖျက်မည်ဆိုပါက ၎င်းဆာဗာ၏ သော့မှတ်တမ်းများ အားလုံးလည်း ပျောက်သွားမည်။\n\n"
        "အတည်ပြုပါသလား?"
    ),
    "SERVER_DELETED": "✅ ဆာဗာ <b>{name}</b> ဖျက်လိုက်ပြီ။",
    # Key Management
    "SELECT_SERVER_KEY": "🖥️ ဆာဗာတစ်ခုကို ရွေးချယ်ပါ:",
    "KEY_MENU_TEXT": "🔑 <b>သော့ စီမံခန့်ခွဲမှု</b> — {server}\n\nကျေးဇူးပြု၍ ရွေးချယ်ပါ:",
    "BTN_CREATE_KEY": "➕ သော့ အသစ် ဖန်တီးရန်",
    "BTN_LIST_KEYS": "📋 သော့ စာရင်း",
    "BTN_DELETE_KEY": "🗑️ သော့ ဖျက်ရန်",
    "BTN_KEY_USAGE": "📊 သော့ အသုံးပြုမှု",
    "ASK_KEY_NAME": "📝 သော့ အမည် ထည့်ပါ:\n\n(ဥပမာ: User1, MyPhone)",
    "ASK_DATA_LIMIT": "💾 <b>ဒေတာ ကန့်သတ်</b> သတ်မှတ်မည်လား?",
    "BTN_YES_LIMIT": "✅ ကန့်သတ် သတ်မှတ်မည်",
    "BTN_NO_LIMIT": "❌ ကန့်သတ် မသတ်မှတ်",
    "ASK_DATA_LIMIT_VALUE": "💾 ဒေတာ ကန့်သတ် ပမာဏ (GB) ထည့်ပါ:\n\n(ဥပမာ: 10 / 50 / 100)",
    "ASK_EXPIRY": "📅 <b>သက်တမ်း</b> သတ်မှတ်မည်လား?",
    "BTN_1M": "1 လ",
    "BTN_3M": "3 လ",
    "BTN_6M": "6 လ",
    "BTN_1Y": "1 နှစ်",
    "BTN_NO_EXPIRY": "❌ သက်တမ်း မသတ်မှတ်",
    "INVALID_NUMBER": "⚠️ ကျေးဇူးပြု၍ မှန်ကန်သော ဂဏန်း ထည့်ပါ။",
    "KEY_CREATED": (
        "✅ <b>သော့ အောင်မြင်စွာ ဖန်တီးပြီးပါပြီ!</b>\n\n"
        "📛 အမည်: <b>{name}</b>\n"
        "💾 ဒေတာ ကန့်သတ်: <b>{limit}</b>\n"
        "📅 သက်တမ်း: <b>{expiry}</b>\n\n"
        "🔗 <b>Access URL:</b>\n<code>{access_url}</code>"
    ),
    "NO_LIMIT_TEXT": "ကန့်သတ် မရှိ",
    "NO_EXPIRY_TEXT": "သက်တမ်း ကန့်သတ် မရှိ",
    "KEY_CREATE_FAIL": "❌ သော့ ဖန်တီးမှု မအောင်မြင်ပါ:\n<code>{error}</code>",
    "KEY_LIST_HEADER": "🔑 <b>သော့ စာရင်း</b> — {server} ({count} ခု):\n\n",
    "KEY_ITEM": (
        "━━━━━━━━━━━━━━━━━━━\n"
        "🔑 <b>{name}</b> (ID: {key_id})\n"
        "💾 ဒေတာ ကန့်သတ်: {limit}\n"
        "📅 သက်တမ်း: {expiry}\n"
        "⚠️ အခြေအနေ: {status}\n"
    ),
    "STATUS_ACTIVE": "✅ အသုံးပြုနိုင်",
    "STATUS_DISABLED": "🚫 ပိတ်ဆို့ထား",
    "SELECT_KEY_DELETE": "🗑️ ဖျက်မည့် သော့ကို ရွေးချယ်ပါ:",
    "CONFIRM_DELETE_KEY": (
        "⚠️ <b>သတိပေးချက်</b>\n\n"
        "သော့ <b>{name}</b> ကို ဖျက်မည်ဆိုပါ ၎င်းသော့ဖြင့် ချိတ်ဆက်ထားသူများ "
        "ဆက်လက် အသုံးပြုနိုင်တော့မည် မဟုတ်ပါ။\n\nအတည်ပြုပါသလား?"
    ),
    "KEY_DELETED": "✅ သော့ <b>{name}</b> ဖျက်လိုက်ပြီ။",
    "KEY_DELETE_FAIL": "❌ သော့ ဖျက်မှု မအောင်မြင်ပါ။",
    "SELECT_KEY_USAGE": "📊 အသုံးပြုမှု ကြည့်မည့် သော့ကို ရွေးချယ်ပါ:",
    "KEY_USAGE_INFO": (
        "📊 <b>အသုံးပြုမှု အချက်အလက်</b>\n\n"
        "🔑 သော့: <b>{name}</b> (ID: {key_id})\n"
        "📤 အသုံးပြုထားသော ဒေတာ: <b>{used}</b>\n"
        "💾 ဒေတာ ကန့်သတ်: <b>{limit}</b>\n"
        "📅 သက်တမ်း: <b>{expiry}</b>\n"
        "⚠️ အခြေအနေ: <b>{status}</b>"
    ),
    "USAGE_FETCH_FAIL": "⚠️ ဆာဗာမှ အသုံးပြုမှု ဒေတာ မရနိုင်ပါ။",
    # Scheduler notifications
    "KEY_EXPIRED_NOTIF": (
        "🔔 <b>သက်တမ်း ကုန်ဆုံးခြင်း</b>\n\n"
        "ဆာဗာ: <b>{server}</b>\n"
        "သော့ <b>{name}</b> (ID: {key_id}) ၏ သက်တမ်း ကုန်ဆုံးသောကြောင့် ဖျက်လိုက်ပြီ။"
    ),
    "KEY_LIMIT_NOTIF": (
        "🔔 <b>ဒေတာ ကန့်သတ် ကျော်လွန်ခြင်း</b>\n\n"
        "ဆာဗာ: <b>{server}</b>\n"
        "သော့ <b>{name}</b> (ID: {key_id}) သည် {limit} GB ကျော်လွန်သောကြောင့် ဖျက်လိုက်ပြီ။"
    ),
    # Buttons shared
    "BTN_YES_DELETE": "✅ ဟုတ်ကဲ့ ဖျက်မည်",
    "BTN_NO_DELETE": "❌ မဖျက်ဘူး",
}

# ══════════════════════════════════════════════════════════════════════════
#  ENGLISH
# ══════════════════════════════════════════════════════════════════════════
EN: dict[str, str] = {
    # General
    "WELCOME": (
        "🤖 <b>Welcome to Outline VPN Bot</b>\n\n"
        "📋 Please choose an option from the menu below."
    ),
    "ADMIN_ONLY": "⛔ This bot is for the admin only.",
    "CANCELLED": "❌ Action cancelled.",
    "ERROR": "⚠️ An error occurred.",
    "BACK": "🔙 Back",
    "CANCEL": "❌ Cancel",
    "CONFIRM": "✅ Confirm",
    "NO_RECORDS": "📭 No records found.",
    # Main Menu
    "MAIN_MENU_TEXT": "🏠 <b>Main Menu</b>\n\nPlease choose an option:",
    "BTN_SERVER_MGMT": "🖥️ Server Management",
    "BTN_KEY_MGMT": "🔑 Key Management",
    "BTN_LANGUAGE": "🌐 Language / ဘာသာစကား",
    # Language menu
    "LANG_MENU_TEXT": "🌐 <b>Select Language</b>",
    "BTN_LANG_MY": "🇲🇲 မြန်မာဘာသာ (Myanmar)",
    "BTN_LANG_EN": "🇬🇧 English",
    "LANG_SET": "✅ Language changed to English.",
    # Server Management
    "SERVER_MENU_TEXT": "🖥️ <b>Server Management</b>\n\nPlease choose an option:",
    "BTN_ADD_SERVER": "➕ Add Server",
    "BTN_LIST_SERVERS": "📋 Server List",
    "BTN_DELETE_SERVER": "🗑️ Delete Server",
    # Server add — type choice
    "ADD_SERVER_TYPE_TEXT": (
        "➕ <b>How would you like to add the server?</b>\n\n"
        "🖥️ <b>VPS (SSH)</b> — Only have your VPS IP & password? "
        "The bot will auto-discover your Outline API credentials.\n\n"
        "🔗 <b>API URL</b> — Paste the URL directly from Outline Manager."
    ),
    "BTN_ADD_VPS": "🖥️ VPS (SSH) — Auto-discover",
    "BTN_ADD_API": "🔗 API URL — Manual entry",
    # VPS SSH flow
    "ASK_SERVER_NAME": "📝 Enter a name for this server:\n\n(e.g. MyVPN-1, SG-Server)",
    "ASK_VPS_IP": (
        "🌐 Enter the VPS IP address or hostname:\n\n"
        "(e.g. <code>123.45.67.89</code> or <code>myserver.com</code>)"
    ),
    "ASK_VPS_PORT": (
        "🔌 Enter SSH port:\n\n"
        "(Default is <code>22</code> — just send <code>22</code>)"
    ),
    "ASK_VPS_USER": (
        "👤 Enter SSH username:\n\n"
        "(e.g. <code>root</code> — just send <code>root</code>)"
    ),
    "VPS_AUTH_TEXT": "🔐 <b>Choose authentication method:</b>",
    "BTN_AUTH_PASSWORD": "🔑 Password",
    "BTN_AUTH_KEY": "📄 SSH Private Key",
    "ASK_VPS_PASSWORD": "🔐 Enter your SSH password:",
    "ASK_VPS_KEY": (
        "📄 Paste your SSH private key:\n\n"
        "Copy everything from <code>-----BEGIN ... PRIVATE KEY-----</code>\n"
        "to <code>-----END ... PRIVATE KEY-----</code>"
    ),
    "VPS_CONNECTING": "⏳ Connecting to VPS… please wait",
    "VPS_DISCOVERING": "🔍 Looking for Outline VPN on the VPS…",
    "VPS_SSH_FAIL": "❌ SSH connection failed:\n<code>{error}</code>",
    "VPS_OUTLINE_FAIL": "❌ Could not find Outline VPN:\n<code>{error}</code>",
    "VPS_INVALID_PORT": "⚠️ Invalid port number. Enter a number between 1 and 65535.",
    # API URL flow
    "ASK_SERVER_URL": (
        "🔗 Enter the Outline API URL:\n\n"
        "e.g. <code>https://1.2.3.4:12345/xxxxxx</code>\n\n"
        "(From Outline Manager → Share access)"
    ),
    "ASK_SERVER_CERT": (
        "🔐 Enter the Cert SHA-256 fingerprint:\n\n"
        "e.g. <code>AABBCC...</code>\n\n"
        "(The certSha256 value from the JSON)"
    ),
    "SERVER_ADDED": "✅ Server <b>{name}</b> added successfully.",
    "SERVER_CONN_FAILED": "❌ Could not connect to Outline API:\n<code>{error}</code>",
    "SERVER_LIST_HEADER": "🖥️ <b>Server List</b> ({count} servers):\n\n",
    "SERVER_ITEM": "  🖥️ <b>{name}</b>  [{ctype}]\n  🌐 <code>{host}</code>\n\n",
    "CTYPE_VPS": "VPS/SSH",
    "CTYPE_API": "API URL",
    "NO_SERVERS": "📭 No servers added yet. Add a server first.",
    "SELECT_SERVER_DELETE": "🗑️ Select the server to delete:",
    "CONFIRM_DELETE_SERVER": (
        "⚠️ <b>Warning</b>\n\n"
        "Deleting <b>{name}</b> will also remove all key records for that server.\n\n"
        "Are you sure?"
    ),
    "SERVER_DELETED": "✅ Server <b>{name}</b> deleted.",
    # Key Management
    "SELECT_SERVER_KEY": "🖥️ Select a server:",
    "KEY_MENU_TEXT": "🔑 <b>Key Management</b> — {server}\n\nPlease choose an option:",
    "BTN_CREATE_KEY": "➕ Create New Key",
    "BTN_LIST_KEYS": "📋 Key List",
    "BTN_DELETE_KEY": "🗑️ Delete Key",
    "BTN_KEY_USAGE": "📊 Key Usage",
    "ASK_KEY_NAME": "📝 Enter a name for the key:\n\n(e.g. User1, MyPhone)",
    "ASK_DATA_LIMIT": "💾 <b>Set a data limit?</b>",
    "BTN_YES_LIMIT": "✅ Set Limit",
    "BTN_NO_LIMIT": "❌ No Limit",
    "ASK_DATA_LIMIT_VALUE": "💾 Enter data limit in GB:\n\n(e.g. 10 / 50 / 100)",
    "ASK_EXPIRY": "📅 <b>Set an expiry date?</b>",
    "BTN_1M": "1 Month",
    "BTN_3M": "3 Months",
    "BTN_6M": "6 Months",
    "BTN_1Y": "1 Year",
    "BTN_NO_EXPIRY": "❌ No Expiry",
    "INVALID_NUMBER": "⚠️ Please enter a valid number.",
    "KEY_CREATED": (
        "✅ <b>Key created successfully!</b>\n\n"
        "📛 Name: <b>{name}</b>\n"
        "💾 Data Limit: <b>{limit}</b>\n"
        "📅 Expiry: <b>{expiry}</b>\n\n"
        "🔗 <b>Access URL:</b>\n<code>{access_url}</code>"
    ),
    "NO_LIMIT_TEXT": "No limit",
    "NO_EXPIRY_TEXT": "No expiry",
    "KEY_CREATE_FAIL": "❌ Key creation failed:\n<code>{error}</code>",
    "KEY_LIST_HEADER": "🔑 <b>Key List</b> — {server} ({count} keys):\n\n",
    "KEY_ITEM": (
        "━━━━━━━━━━━━━━━━━━━\n"
        "🔑 <b>{name}</b> (ID: {key_id})\n"
        "💾 Data Limit: {limit}\n"
        "📅 Expiry: {expiry}\n"
        "⚠️ Status: {status}\n"
    ),
    "STATUS_ACTIVE": "✅ Active",
    "STATUS_DISABLED": "🚫 Disabled",
    "SELECT_KEY_DELETE": "🗑️ Select the key to delete:",
    "CONFIRM_DELETE_KEY": (
        "⚠️ <b>Warning</b>\n\n"
        "Deleting key <b>{name}</b> will immediately disconnect users on this key.\n\n"
        "Are you sure?"
    ),
    "KEY_DELETED": "✅ Key <b>{name}</b> deleted.",
    "KEY_DELETE_FAIL": "❌ Key deletion failed.",
    "SELECT_KEY_USAGE": "📊 Select the key to check usage:",
    "KEY_USAGE_INFO": (
        "📊 <b>Usage Information</b>\n\n"
        "🔑 Key: <b>{name}</b> (ID: {key_id})\n"
        "📤 Data Used: <b>{used}</b>\n"
        "💾 Data Limit: <b>{limit}</b>\n"
        "📅 Expiry: <b>{expiry}</b>\n"
        "⚠️ Status: <b>{status}</b>"
    ),
    "USAGE_FETCH_FAIL": "⚠️ Could not fetch usage data from server.",
    # Scheduler
    "KEY_EXPIRED_NOTIF": (
        "🔔 <b>Key Expired</b>\n\n"
        "Server: <b>{server}</b>\n"
        "Key <b>{name}</b> (ID: {key_id}) has expired and was deleted."
    ),
    "KEY_LIMIT_NOTIF": (
        "🔔 <b>Data Limit Exceeded</b>\n\n"
        "Server: <b>{server}</b>\n"
        "Key <b>{name}</b> (ID: {key_id}) exceeded {limit} GB and was deleted."
    ),
    # Buttons shared
    "BTN_YES_DELETE": "✅ Yes, Delete",
    "BTN_NO_DELETE": "❌ Cancel",
}
