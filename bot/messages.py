"""Myanmar (Burmese) language strings for the bot."""

# ── General ────────────────────────────────────────────────────────────────
WELCOME = (
    "🤖 <b>Outline VPN Bot မှ ကြိုဆိုပါသည်</b>\n\n"
    "📋 ကျေးဇူးပြု၍ အောက်မှ မီနူးကို ရွေးချယ်ပါ။"
)
ADMIN_ONLY = "⛔ ဤ bot ကို Admin မဟုတ်သောသူများ အသုံးပြုခွင့် မရှိပါ။"
CANCELLED = "❌ လုပ်ဆောင်ချက် ပယ်ဖျက်လိုက်သည်။"
ERROR = "⚠️ အမှားတစ်ခု ဖြစ်ပေါ်ခဲ့သည်"
BACK = "🔙 နောက်သို့"
CANCEL = "❌ ပယ်ဖျက်"
CONFIRM = "✅ အတည်ပြုရန်"
NO_RECORDS = "📭 မှတ်တမ်းများ မရှိပါ။"

# ── Main Menu ──────────────────────────────────────────────────────────────
MAIN_MENU_TEXT = "🏠 <b>ပင်မ မီနူး</b>\n\nကျေးဇူးပြု၍ ရွေးချယ်ပါ:"
BTN_SERVER_MGMT = "🖥️ ဆာဗာ စီမံခန့်ခွဲမှု"
BTN_KEY_MGMT = "🔑 သော့ စီမံခန့်ခွဲမှု"

# ── Server Management ──────────────────────────────────────────────────────
SERVER_MENU_TEXT = "🖥️ <b>ဆာဗာ စီမံခန့်ခွဲမှု</b>\n\nကျေးဇူးပြု၍ ရွေးချယ်ပါ:"
BTN_ADD_SERVER = "➕ ဆာဗာ ထည့်သွင်းရန်"
BTN_LIST_SERVERS = "📋 ဆာဗာ စာရင်း"
BTN_DELETE_SERVER = "🗑️ ဆာဗာ ဖျက်ရန်"

ASK_SERVER_NAME = "📝 ဆာဗာ အမည် ထည့်ပါ:\n\n(ဥပမာ: Server-1, MyVPN)"
ASK_SERVER_URL = (
    "🔗 Outline API URL ထည့်ပါ:\n\n"
    "ဥပမာ: <code>https://1.2.3.4:12345/xxxxxx</code>\n\n"
    "(Outline Manager မှ 'Share access' ကို နှိပ်၍ ရပါသည်)"
)
ASK_SERVER_CERT = (
    "🔐 Cert SHA-256 Fingerprint ထည့်ပါ:\n\n"
    "ဥပမာ: <code>AABBCC...</code>\n\n"
    "(API URL ၏ certSha256 တန်ဖိုး)"
)

SERVER_ADDED = "✅ ဆာဗာ <b>{name}</b> အောင်မြင်စွာ ထည့်သွင်းပြီးပါပြီ။"
SERVER_CONN_FAILED = "❌ ဆာဗာသို့ ချိတ်ဆက်မှု မအောင်မြင်ပါ:\n<code>{error}</code>"
SERVER_LIST_HEADER = "🖥️ <b>ဆာဗာ စာရင်း</b> ({count} ခု):\n\n"
SERVER_ITEM = "  <b>{name}</b>\n  🔗 <code>{url}</code>\n"
NO_SERVERS = "📭 ဆာဗာများ မရှိသေးပါ။ ဆာဗာ ထည့်သွင်းပါ။"
SELECT_SERVER_DELETE = "🗑️ ဖျက်မည့် ဆာဗာကို ရွေးချယ်ပါ:"
CONFIRM_DELETE_SERVER = (
    "⚠️ <b>သတိပေးချက်</b>\n\n"
    "<b>{name}</b> ဆာဗာကို ဖျက်မည်ဆိုပါက ထိုဆာဗာ၏ သော့မှတ်တမ်းများ အားလုံးလည်း ပျောက်သွားမည်။\n\n"
    "အတည်ပြုပါသလား?"
)
SERVER_DELETED = "✅ ဆာဗာ <b>{name}</b> ဖျက်လိုက်ပြီ။"

# ── Key Management ─────────────────────────────────────────────────────────
SELECT_SERVER_KEY = "🖥️ ဆာဗာတစ်ခုကို ရွေးချယ်ပါ:"
KEY_MENU_TEXT = "🔑 <b>သော့ စီမံခန့်ခွဲမှု</b> — {server}\n\nကျေးဇူးပြု၍ ရွေးချယ်ပါ:"
BTN_CREATE_KEY = "➕ သော့ အသစ် ဖန်တီးရန်"
BTN_LIST_KEYS = "📋 သော့ စာရင်း"
BTN_DELETE_KEY = "🗑️ သော့ ဖျက်ရန်"
BTN_KEY_USAGE = "📊 သော့ အသုံးပြုမှု"

ASK_KEY_NAME = "📝 သော့ အမည် ထည့်ပါ:\n\n(ဥပမာ: User1, Phone)"
ASK_DATA_LIMIT = "💾 <b>ဒေတာ ကန့်သတ်</b> သတ်မှတ်မည်လား?"
BTN_YES_LIMIT = "✅ ကန့်သတ် သတ်မှတ်မည်"
BTN_NO_LIMIT = "❌ ကန့်သတ် မသတ်မှတ်"
ASK_DATA_LIMIT_VALUE = "💾 ဒေတာ ကန့်သတ် ပမာဏ (GB) ထည့်ပါ:\n\n(ဥပမာ: 10, 50, 100)"
ASK_EXPIRY = "📅 <b>သက်တမ်း</b> သတ်မှတ်မည်လား?"
BTN_1M = "1 လ"
BTN_3M = "3 လ"
BTN_6M = "6 လ"
BTN_1Y = "1 နှစ်"
BTN_NO_EXPIRY = "❌ သက်တမ်း မသတ်မှတ်"
INVALID_NUMBER = "⚠️ ကျေးဇူးပြု၍ မှန်ကန်သော ဂဏန်း ထည့်ပါ။"

KEY_CREATED = (
    "✅ <b>သော့ အောင်မြင်စွာ ဖန်တီးပြီးပါပြီ!</b>\n\n"
    "📛 အမည်: <b>{name}</b>\n"
    "💾 ဒေတာ ကန့်သတ်: <b>{limit}</b>\n"
    "📅 သက်တမ်း: <b>{expiry}</b>\n\n"
    "🔗 <b>Access URL:</b>\n<code>{access_url}</code>"
)
NO_LIMIT_TEXT = "ကန့်သတ် မရှိ"
NO_EXPIRY_TEXT = "သက်တမ်း ကန့်သတ် မရှိ"
KEY_CREATE_FAIL = "❌ သော့ ဖန်တီးမှု မအောင်မြင်ပါ:\n<code>{error}</code>"

KEY_LIST_HEADER = "🔑 <b>သော့ စာရင်း</b> — {server} ({count} ခု):\n\n"
KEY_ITEM = (
    "━━━━━━━━━━━━━━━━━━━━━\n"
    "🔑 <b>{name}</b> (ID: {key_id})\n"
    "💾 ဒေတာ ကန့်သတ်: {limit}\n"
    "📅 သက်တမ်း: {expiry}\n"
    "⚠️ အခြေအနေ: {status}\n"
)
STATUS_ACTIVE = "✅ အသုံးပြုနိုင်"
STATUS_DISABLED = "🚫 ပိတ်ဆို့ထား"

SELECT_KEY_DELETE = "🗑️ ဖျက်မည့် သော့ကို ရွေးချယ်ပါ:"
CONFIRM_DELETE_KEY = (
    "⚠️ <b>သတိပေးချက်</b>\n\n"
    "သော့ <b>{name}</b> ကို ဖျက်မည်ဆိုပါ ဒီသော့ဖြင့် ချိတ်ဆက်ထားသူများ ဆက်လက် အသုံးပြုနိုင်တော့မည် မဟုတ်ပါ။\n\n"
    "အတည်ပြုပါသလား?"
)
KEY_DELETED = "✅ သော့ <b>{name}</b> ဖျက်လိုက်ပြီ။"
KEY_DELETE_FAIL = "❌ သော့ ဖျက်မှု မအောင်မြင်ပါ။"

# ── Usage ──────────────────────────────────────────────────────────────────
SELECT_KEY_USAGE = "📊 အသုံးပြုမှု ကြည့်မည့် သော့ကို ရွေးချယ်ပါ:"
KEY_USAGE_INFO = (
    "📊 <b>အသုံးပြုမှု အချက်အလက်</b>\n\n"
    "🔑 သော့: <b>{name}</b> (ID: {key_id})\n"
    "📤 အသုံးပြုထားသော ဒေတာ: <b>{used}</b>\n"
    "💾 ဒေတာ ကန့်သတ်: <b>{limit}</b>\n"
    "📅 သက်တမ်း: <b>{expiry}</b>\n"
    "⚠️ အခြေအနေ: <b>{status}</b>"
)
USAGE_FETCH_FAIL = "⚠️ ဆာဗာမှ အသုံးပြုမှု ဒေတာ မရနိုင်ပါ။"

# ── Scheduler ─────────────────────────────────────────────────────────────
KEY_EXPIRED_NOTIF = (
    "🔔 <b>သက်တမ်း ကုန်ဆုံးခြင်း</b>\n\n"
    "ဆာဗာ: <b>{server}</b>\n"
    "သော့ <b>{name}</b> (ID: {key_id}) ၏ သက်တမ်း ကုန်ဆုံးသောကြောင့် ဖျက်လိုက်ပြီ။"
)
KEY_LIMIT_NOTIF = (
    "🔔 <b>ဒေတာ ကန့်သတ် ကျော်လွန်ခြင်း</b>\n\n"
    "ဆာဗာ: <b>{server}</b>\n"
    "သော့ <b>{name}</b> (ID: {key_id}) သည် ဒေတာ ကန့်သတ် {limit} GB ကျော်လွန်သောကြောင့် ပိတ်လိုက်ပြီ။"
)
