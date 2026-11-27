import time, asyncio, pytz, re
from datetime import datetime
from samyarpy import SoroushClient, events
from samyarpy.sessions import StringSession
from samyarpy.tl.functions.account import (
    UpdateProfileRequest, SetPrivacyRequest, GetPrivacyRequest, UpdateStatusRequest
)
from samyarpy.tl.functions.messages import DeleteMessagesRequest
from samyarpy.tl.functions.users import GetFullUserRequest
from samyarpy.tl.types import (
    InputPrivacyKeyStatusTimestamp, InputPrivacyKeyProfilePhoto,
    InputPrivacyKeyPhoneCall, InputPrivacyKeyChatInvite, InputPrivacyKeyBirthday,
    InputPrivacyValueAllowAll, InputPrivacyValueDisallowAll,
)
import db
from config import SESSION, OWNER_ID

client = SoroushClient("my_new_session")


def now_time(tz_name="Asia/Tehran"):
    try:
        tz = pytz.timezone(tz_name)
    except Exception:
        tz = pytz.timezone("Asia/Tehran")
    return datetime.now(tz).strftime("%H:%M")


def self_on():
    return db.get(OWNER_ID, "self_on", True)


async def safe_edit(msg, text):
    try:
        await msg.edit(text)
    except Exception as ex:
        if "not modified" not in str(ex):
            print("edit err:", ex)


# ==================== پایه ====================

@client.on(events.NewMessage(outgoing=True, pattern=r'^فعال$'))
async def activate_self(e):
    db.set(OWNER_ID, "self_on", True)
    db.set(OWNER_ID, "activated", True)
    await e.edit("✅ سلف فعال شد و آماده‌ی کار است")


@client.on(events.NewMessage(outgoing=True, pattern=r'^پینگ$'))
async def ping(e):
    t = time.time()
    m = await e.edit("⏳")
    await safe_edit(m, f"🏓 پونگ!\n⏱ {round((time.time()-t)*1000)}ms")


@client.on(events.NewMessage(outgoing=True, pattern=r'^راهنما$'))
async def help_cmd(e):
    text = (
        "📖 راهنمای سلف\n\n"
        "🔰 پایه:\n"
        "• فعال — فعال‌سازی\n"
        "• سلف روشن / خاموش\n"
        "• پنل / وضعیت\n"
        "• پینگ\n"
        "• شناسه\n"
        "• اطلاعات / اطلاعات کامل (ریپلای)\n"
        "• وضعیت حساب\n\n"
        "🧮 ابزار:\n"
        "• حساب <عبارت>\n"
        "• ارور <کد>\n\n"
        "👑 مدیران:\n"
        "• افزودن مدیر / حذف مدیر\n"
        "• لیست مدیران / پاکسازی لیست مدیران\n\n"
        "⏰ ساعت / پروفایل / تایمر / اسپم / منشی / حذف خودکار / حریم خصوصی / کانال / ری‌اکشن / تایپینگ / انیمیشن / کلیدواژه / دشمن / سخنگو / بلاک — موجود"
    )
    await e.edit(text)


@client.on(events.NewMessage(outgoing=True, pattern=r'^(پنل|وضعیت)$'))
async def panel(e):
    admins = db.get(OWNER_ID, "admins", [])
    text = (
        "📊 پنل سلف\n\n"
        f"👤 مالک: {OWNER_ID}\n"
        f"⚡ سلف: {'🟢 روشن' if self_on() else '🔴 خاموش'}\n"
        f"👑 مدیران: {len(admins)}\n"
        f"⏰ ساعت اسم: {'✅' if db.get(OWNER_ID,'clock_name') else '❌'}\n"
        f"⏰ ساعت بیو: {'✅' if db.get(OWNER_ID,'clock_bio') else '❌'}\n"
        f"📨 منشی: {'✅' if db.get(OWNER_ID,'secretary_on') else '❌'}\n"
        f"🕐 زمان: {now_time()}"
    )
    await e.edit(text)


@client.on(events.NewMessage(outgoing=True, pattern=r'^وضعیت حساب$'))
async def account_status(e):
    me = await client.get_me()
    txt = (
        "👤 وضعیت حساب\n\n"
        f"🆔 آیدی: `{me.id}`\n"
        f"👤 نام: {me.first_name or '-'}\n"
        f"👤 فامیلی: {me.last_name or '-'}\n"
        f"📛 یوزرنیم: @{me.username if me.username else 'ندارد'}\n"
        f"📞 تلفن: {getattr(me, 'phone', None) or '-'}"
    )
    await e.edit(txt)


@client.on(events.NewMessage(outgoing=True, pattern=r'^وضعیت اشتراک$'))
async def sub_status(e):
    exp = db.get(OWNER_ID, "subscription_exp", 0)
    if not exp:
        return await e.edit("📅 اشتراکی ثبت نشده")
    remain = int(exp - time.time())
    if remain <= 0:
        return await e.edit("❌ اشتراک منقضی شده")
    days = remain // 86400
    hours = (remain % 86400) // 3600
    await e.edit(f"📅 اشتراک: {days} روز و {hours} ساعت باقی‌مانده")


@client.on(events.NewMessage(outgoing=True, pattern=r'^شناسه$'))
async def chat_id_cmd(e):
    await e.edit(f"🆔 شناسه چت: `{e.chat_id}`")


@client.on(events.NewMessage(outgoing=True, pattern=r'^اطلاعات$'))
async def user_info(e):
    if not e.reply_to_msg_id:
        return await e.edit("❌ لطفاً به پیام کاربر پاسخ دهید")
    try:
        msg = await e.get_reply_message()
        user = await msg.get_sender()
        if not user:
            return await e.edit("❌ کاربر پیدا نشد")
        full = await client(GetFullUserRequest(user.id))
        bio = getattr(full.full_user, "about", None) or "-"
        text = (
            f"👤 نام: {user.first_name or '-'}\n"
            f"👤 فامیلی: {user.last_name or '-'}\n"
            f"🆔 آیدی: `{user.id}`\n"
            f"📛 یوزرنیم: @{user.username if user.username else 'ندارد'}\n"
            f"📝 بیو: {bio}"
        )
        await e.edit(text)
    except Exception as ex:
        await e.edit(f"❌ خطا: {ex}")


@client.on(events.NewMessage(outgoing=True, pattern=r'^اطلاعات کامل$'))
async def full_user_info(e):
    if not e.reply_to_msg_id:
        return await e.edit("❌ لطفاً به پیام کاربر پاسخ دهید")
    try:
        msg = await e.get_reply_message()
        user = await msg.get_sender()
        if not user:
            return await e.edit("❌ کاربر پیدا نشد")
        full = await client(GetFullUserRequest(user.id))
        bio = getattr(full.full_user, "about", None) or "-"
        text = (
            "👤 اطلاعات کامل\n\n"
            f"🆔 آیدی: `{user.id}`\n"
            f"📛 یوزرنیم: @{user.username if user.username else 'ندارد'}\n"
            f"👤 نام: {user.first_name or '-'}\n"
            f"👤 فامیلی: {user.last_name or '-'}\n"
            f"📝 بیو: {bio}\n"
            f"📞 تلفن: {getattr(user, 'phone', None) or '-'}"
        )
        await e.edit(text)
    except Exception as ex:
        await e.edit(f"❌ خطا: {ex}")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(?:حساب|محاسبه)\s+(.+)$'))
async def calculator(e):
    expr = e.pattern_match.group(1).strip()
    if not re.fullmatch(r'[\d\s+\-*/().%]+', expr):
        return await e.edit("❌ فقط اعداد و + - * / % ( )")
    try:
        result = eval(expr, {"__builtins__": {}}, {})
        await e.edit(f"🧮 {expr} = `{result}`")
    except ZeroDivisionError:
        await e.edit("❌ تقسیم بر صفر")
    except Exception:
        await e.edit("❌ عبارت نامعتبر")


HTTP_ERRORS = {
    400: "Bad Request", 401: "Unauthorized", 403: "Forbidden",
    404: "Not Found", 406: "Not Acceptable", 420: "Flood Wait",
    429: "Too Many Requests", 500: "Internal Server Error",
    502: "Bad Gateway", 503: "Service Unavailable",
}


@client.on(events.NewMessage(outgoing=True, pattern=r'^(?:ارور|خطای|error)\s+(\d+)$'))
async def error_info(e):
    code = int(e.pattern_match.group(1))
    await e.edit(f"⚠️ خطای {code}\n{HTTP_ERRORS.get(code, 'کد ناشناخته')}")# ==================== مدیران ====================

def _admins():
    return db.get(OWNER_ID, "admins", [])


def _save_admins(lst):
    db.set(OWNER_ID, "admins", lst)


@client.on(events.NewMessage(outgoing=True, pattern=r'^افزودن مدیر$'))
async def add_admin_reply(e):
    if e.sender_id != OWNER_ID:
        return await e.edit("❌ فقط مالک")
    if not e.reply_to_msg_id:
        return await e.edit("❌ ریپلای کن یا آیدی بده")
    msg = await e.get_reply_message()
    user = await msg.get_sender()
    if not user:
        return await e.edit("❌ کاربر پیدا نشد")
    admins = _admins()
    if user.id in admins:
        return await e.edit("⚠️ قبلاً مدیر است")
    admins.append(user.id)
    _save_admins(admins)
    await e.edit(f"✅ {user.first_name or user.id} مدیر شد")


@client.on(events.NewMessage(outgoing=True, pattern=r'^افزودن مدیر\s+(-?\d+)$'))
async def add_admin_id(e):
    if e.sender_id != OWNER_ID:
        return await e.edit("❌ فقط مالک")
    uid = int(e.pattern_match.group(1))
    admins = _admins()
    if uid in admins:
        return await e.edit("⚠️ قبلاً مدیر است")
    admins.append(uid)
    _save_admins(admins)
    await e.edit(f"✅ `{uid}` مدیر شد")


@client.on(events.NewMessage(outgoing=True, pattern=r'^حذف مدیر$'))
async def del_admin_reply(e):
    if e.sender_id != OWNER_ID:
        return await e.edit("❌ فقط مالک")
    if not e.reply_to_msg_id:
        return await e.edit("❌ ریپلای کن یا آیدی بده")
    msg = await e.get_reply_message()
    user = await msg.get_sender()
    if not user:
        return await e.edit("❌ کاربر پیدا نشد")
    admins = _admins()
    if user.id not in admins:
        return await e.edit("⚠️ مدیر نیست")
    admins.remove(user.id)
    _save_admins(admins)
    await e.edit(f"✅ {user.first_name or user.id} حذف شد")


@client.on(events.NewMessage(outgoing=True, pattern=r'^حذف مدیر\s+(-?\d+)$'))
async def del_admin_id(e):
    if e.sender_id != OWNER_ID:
        return await e.edit("❌ فقط مالک")
    uid = int(e.pattern_match.group(1))
    admins = _admins()
    if uid not in admins:
        return await e.edit("⚠️ مدیر نیست")
    admins.remove(uid)
    _save_admins(admins)
    await e.edit(f"✅ `{uid}` حذف شد")


@client.on(events.NewMessage(outgoing=True, pattern=r'^لیست مدیران$'))
async def list_admins(e):
    admins = _admins()
    if not admins:
        return await e.edit("📭 خالی است")
    lines = [f"👑 مالک: `{OWNER_ID}`", "", "📋 مدیران:"]
    for i, a in enumerate(admins, 1):
        lines.append(f"{i}. `{a}`")
    await e.edit("\n".join(lines))


@client.on(events.NewMessage(outgoing=True, pattern=r'^پاکسازی لیست مدیران$'))
async def clear_admins(e):
    if e.sender_id != OWNER_ID:
        return await e.edit("❌ فقط مالک")
    _save_admins([])
    await e.edit("✅ لیست مدیران پاک شد")


# ==================== ساعت ====================

@client.on(events.NewMessage(outgoing=True, pattern=r'^ساعت$'))
async def clock(e):
    await e.edit(f"🇮🇷 ساعت ایران: {now_time()}")


@client.on(events.NewMessage(outgoing=True, pattern=r'^ساعت ([^\s]+)$'))
async def clock_country(e):
    country = e.pattern_match.group(1)
    zones = {
        "ترکیه": "Europe/Istanbul", "آلمان": "Europe/Berlin",
        "امارات": "Asia/Dubai", "عراق": "Asia/Baghdad",
        "انگلیس": "Europe/London", "آمریکا": "America/New_York",
        "فرانسه": "Europe/Paris", "روسیه": "Europe/Moscow",
        "چین": "Asia/Shanghai", "ژاپن": "Asia/Tokyo",
        "کانادا": "America/Toronto", "استرالیا": "Australia/Sydney",
    }
    tz = zones.get(country)
    if not tz:
        return await e.edit("❌ کشور پیدا نشد. مثال: ساعت ترکیه")
    await e.edit(f"🌍 ساعت {country}: {now_time(tz)}")


# ==================== پروفایل ====================

@client.on(events.NewMessage(outgoing=True, pattern=r'^تنظیم اسم (.+)$'))
async def set_name(e):
    name = e.pattern_match.group(1).strip()
    db.set(OWNER_ID, "firstname", name)
    await client(UpdateProfileRequest(first_name=name))
    await e.edit(f"✅ اسم: {name}")


@client.on(events.NewMessage(outgoing=True, pattern=r'^تنظیم بیو (.+)$'))
async def set_bio(e):
    bio = e.pattern_match.group(1).strip()
    db.set(OWNER_ID, "bio", bio)
    await client(UpdateProfileRequest(about=bio[:70]))
    await e.edit(f"✅ بیو: {bio}")


@client.on(events.NewMessage(outgoing=True, pattern=r'^حذف بیو$'))
async def del_bio(e):
    db.set(OWNER_ID, "bio", "")
    await client(UpdateProfileRequest(about=""))
    await e.edit("✅ بیو حذف شد")


@client.on(events.NewMessage(outgoing=True, pattern=r'^ساعت اسم (روشن|خاموش)$'))
async def toggle_clock_name(e):
    db.set(OWNER_ID, "clock_name", e.pattern_match.group(1) == "روشن")
    await e.edit(f"✅ ساعت اسم {e.pattern_match.group(1)} شد")


@client.on(events.NewMessage(outgoing=True, pattern=r'^ساعت بیو (روشن|خاموش)$'))
async def toggle_clock_bio(e):
    db.set(OWNER_ID, "clock_bio", e.pattern_match.group(1) == "روشن")
    await e.edit(f"✅ ساعت بیو {e.pattern_match.group(1)} شد")


@client.on(events.NewMessage(outgoing=True, pattern=r'^اعمال ساعت$'))
async def apply_clock_now(e):
    try:
        first = db.get(OWNER_ID, "firstname", "")
        last = db.get(OWNER_ID, "lastname", "")
        bio = db.get(OWNER_ID, "bio", "")
        t = now_time()
        f_clock = _apply_font(t, db.get(OWNER_ID, "font_clock", 1))
        f_name = _apply_font(f"{first} {last}".strip(), db.get(OWNER_ID, "font_name", 1))
        f_bio = _apply_font(bio, db.get(OWNER_ID, "font_bio", 1))
        emoji_n = db.get(OWNER_ID, "emoji_name", "")
        emoji_b = db.get(OWNER_ID, "emoji_bio", "")
        nf = f_name
        nb = f_bio
        if db.get(OWNER_ID, "clock_name"):
            nf = f"{f_name} {emoji_n} | {f_clock}".strip()
        if db.get(OWNER_ID, "clock_bio"):
            nb = f"{f_bio} {emoji_b} {f_clock}".strip()
        await client(UpdateProfileRequest(first_name=nf[:64] or ".", about=nb[:70]))
        await e.edit(f"✅ اعمال شد\nنام: {nf}\nبیو: {nb}")
    except Exception as ex:
        await e.edit(f"❌ خطا: {ex}")


async def apply_clock_now(e):
    try:
        first = db.get(OWNER_ID, "firstname", "")
        bio = db.get(OWNER_ID, "bio", "")
        t = now_time()
        nf = f"{first} | {t}" if db.get(OWNER_ID, "clock_name") else first
        nb = f"{bio} 🕐{t}" if db.get(OWNER_ID, "clock_bio") else bio
        await client(UpdateProfileRequest(first_name=nf[:64] or ".", about=nb[:70]))
        await e.edit("✅ اعمال شد")
    except Exception as ex:
        await e.edit(f"❌ خطا: {ex}")


@client.on(events.NewMessage(outgoing=True, pattern=r'^وضعیت ساعت$'))
async def clock_status(e):
    txt = (
        f"⏰ ساعت اسم: {'✅' if db.get(OWNER_ID,'clock_name') else '❌'}\n"
        f"⏰ ساعت بیو: {'✅' if db.get(OWNER_ID,'clock_bio') else '❌'}\n"
        f"🕐 زمان: {now_time()}"
    )
    await e.edit(txt)


# ==================== حریم خصوصی ====================

PRIVACY_KEYS = {
    "آخرین بازدید": InputPrivacyKeyStatusTimestamp,
    "پروفایل": InputPrivacyKeyProfilePhoto,
    "تماس": InputPrivacyKeyPhoneCall,
    "گروه/چنل": InputPrivacyKeyChatInvite,
    "تاریخ تولد": InputPrivacyKeyBirthday,
}


@client.on(events.NewMessage(outgoing=True, pattern=r'^وضعیت حریم خصوصی$'))
async def privacy_status(e):
    lines = ["🔐 وضعیت حریم خصوصی:\n"]
    for name, key in PRIVACY_KEYS.items():
        try:
            r = await client(GetPrivacyRequest(key=key()))
            rules = r.rules
            if any(isinstance(x, InputPrivacyValueAllowAll) for x in rules):
                state = "🌍 همه"
            elif any(isinstance(x, InputPrivacyValueDisallowAll) for x in rules):
                state = "🚫 هیچکس"
            else:
                state = "❓ نامشخص"
            lines.append(f"• {name}: {state}")
        except Exception:
            lines.append(f"• {name}: ❌")
    await e.edit("\n".join(lines))


async def _set_privacy(key_cls, on: bool):
    value = [InputPrivacyValueAllowAll()] if on else [InputPrivacyValueDisallowAll()]
    await client(SetPrivacyRequest(key=key_cls(), rules=value))


@client.on(events.NewMessage(outgoing=True, pattern=r'^آخرین بازدید (روشن|خاموش)$'))
async def privacy_last_seen(e):
    on = e.pattern_match.group(1) == "روشن"
    try:
        await _set_privacy(InputPrivacyKeyStatusTimestamp, on)
        await e.edit(f"✅ آخرین بازدید {'نمایان' if on else 'مخفی'}")
    except Exception as ex:
        await e.edit(f"❌ خطا: {ex}")


@client.on(events.NewMessage(outgoing=True, pattern=r'^نمایش پروفایل (روشن|خاموش)$'))
async def privacy_profile(e):
    on = e.pattern_match.group(1) == "روشن"
    try:
        await _set_privacy(InputPrivacyKeyProfilePhoto, on)
        await e.edit(f"✅ پروفایل {'روشن' if on else 'خاموش'}")
    except Exception as ex:
        await e.edit(f"❌ خطا: {ex}")


@client.on(events.NewMessage(outgoing=True, pattern=r'^دریافت تماس (روشن|خاموش)$'))
async def privacy_call(e):
    on = e.pattern_match.group(1) == "روشن"
    try:
        await _set_privacy(InputPrivacyKeyPhoneCall, on)
        await e.edit(f"✅ تماس {'روشن' if on else 'خاموش'}")
    except Exception as ex:
        await e.edit(f"❌ خطا: {ex}")


@client.on(events.NewMessage(outgoing=True, pattern=r'^جوین گروه و چنل (روشن|خاموش)$'))
async def privacy_chat(e):
    on = e.pattern_match.group(1) == "روشن"
    try:
        await _set_privacy(InputPrivacyKeyChatInvite, on)
        await e.edit(f"✅ جوین {'روشن' if on else 'خاموش'}")
    except Exception as ex:
        await e.edit(f"❌ خطا: {ex}")


@client.on(events.NewMessage(outgoing=True, pattern=r'^تاریخ تولد (روشن|خاموش)$'))
async def privacy_birthday(e):
    on = e.pattern_match.group(1) == "روشن"
    try:
        await _set_privacy(InputPrivacyKeyBirthday, on)
        await e.edit(f"✅ تاریخ تولد {'روشن' if on else 'خاموش'}")
    except Exception as ex:
        await e.edit(f"❌ خطا: {ex}")# ==================== آنلاین همیشگی ====================

_online_task = None


@client.on(events.NewMessage(outgoing=True, pattern=r'^آنلاین همیشگی روشن$'))
async def online_on(e):
    global _online_task
    if _online_task and not _online_task.done():
        return await e.edit("⚠️ از قبل روشن است")
    _online_task = asyncio.create_task(_keep_online())
    await e.edit("✅ آنلاین همیشگی روشن شد")


@client.on(events.NewMessage(outgoing=True, pattern=r'^آنلاین همیشگی خاموش$'))
async def online_off(e):
    global _online_task
    if _online_task:
        _online_task.cancel()
        _online_task = None
        await e.edit("✅ آنلاین همیشگی خاموش شد")
    else:
        await e.edit("⚠️ از قبل خاموش است")


async def _keep_online():
    while True:
        try:
            await client(UpdateStatusRequest(offline=False))
        except Exception as ex:
            print("online err:", ex)
        await asyncio.sleep(60)


# ==================== کپی / حذف ====================

@client.on(events.NewMessage(outgoing=True, pattern=r'^کپی$'))
async def copy_msg(e):
    if not e.reply_to_msg_id:
        return await e.edit("❌ ریپلای کن")
    msg = await e.get_reply_message()
    if msg.text:
        await client.send_message('me', msg.text)
    elif msg.media:
        await client.send_file('me', msg.media)
    await e.edit("✅ کپی شد")


@client.on(events.NewMessage(outgoing=True, pattern=r'^دلیت (\d+)$'))
async def delete_msgs(e):
    count = int(e.pattern_match.group(1))
    if count > 100:
        return await e.edit("❌ حداکثر ۱۰۰")
    try:
        msgs = await client.get_messages(e.chat_id, limit=count + 1)
        ids = [m.id for m in msgs if m.out and m.id != e.id]
        if ids:
            await client(DeleteMessagesRequest(id=ids, revoke=True))
            try:
                await e.edit(f"✅ {len(ids)} پیام حذف شد")
            except Exception:
                pass
        else:
            await e.edit("❌ پیامی پیدا نشد")
    except Exception as ex:
        try:
            await e.edit(f"❌ خطا: {ex}")
        except Exception:
            pass


# ==================== تایمر ====================

def _add_timer_key(code):
    keys = db.get(OWNER_ID, "timer_keys", [])
    if str(code) not in keys:
        keys.append(str(code))
        db.set(OWNER_ID, "timer_keys", keys)


def _remove_timer_key(code):
    keys = db.get(OWNER_ID, "timer_keys", [])
    if str(code) in keys:
        keys.remove(str(code))
        db.set(OWNER_ID, "timer_keys", keys)


@client.on(events.NewMessage(outgoing=True, pattern=r'^تایمر (\d+) \| (.+)$'))
async def set_timer(e):
    sec = int(e.pattern_match.group(1))
    text = e.pattern_match.group(2).strip()
    if sec < 1:
        return await e.edit("❌ حداقل ۱ ثانیه")
    chat_id = e.chat_id
    code = int(time.time())
    db.set(OWNER_ID, f"timer_{code}", {"chat_id": chat_id, "text": text, "sec": sec, "start": time.time()})
    _add_timer_key(code)

    async def task():
        await asyncio.sleep(sec)
        try:
            await client.send_message(chat_id, text)
        except Exception as ex:
            print("timer err:", ex)
        finally:
            db.set(OWNER_ID, f"timer_{code}", None)
            _remove_timer_key(code)

    asyncio.create_task(task())
    await e.edit(f"✅ تایمر {sec}ث | {text}")


@client.on(events.NewMessage(outgoing=True, pattern=r'^لیست تایمر$'))
async def list_timers(e):
    tl = []
    for key in db.get(OWNER_ID, "timer_keys", []):
        t = db.get(OWNER_ID, f"timer_{key}")
        if t and t.get("text"):
            remaining = max(0, int(t["sec"] - (time.time() - t["start"])))
            tl.append(f"• {remaining}s → {t['text'][:20]}")
    if not tl:
        return await e.edit("📭 تایمری نیست")
    await e.edit("⏲ تایمرها:\n" + "\n".join(tl))


# ==================== اسپم ====================

@client.on(events.NewMessage(outgoing=True, pattern=r'^اسپم (\d+) \| (.+)$'))
async def spam(e):
    count = int(e.pattern_match.group(1))
    text = e.pattern_match.group(2).strip()
    if count > 20:
        return await e.edit("❌ حداکثر ۲۰")
    await e.edit(f"⏳ ارسال {count} پیام...")
    sent = 0
    try:
        for _ in range(count):
            await client.send_message(e.chat_id, text)
            sent += 1
            await asyncio.sleep(1.5)
    except Exception as ex:
        return await safe_edit(e, f"⚠️ {sent} پیام، خطا: {ex}")
    await safe_edit(e, f"✅ {sent} پیام ارسال شد")


# ==================== منشی ====================

@client.on(events.NewMessage(outgoing=True, pattern=r'^منشی (روشن|خاموش)$'))
async def toggle_sec(e):
    db.set(OWNER_ID, "secretary_on", e.pattern_match.group(1) == "روشن")
    await e.edit(f"✅ منشی {e.pattern_match.group(1)} شد")


@client.on(events.NewMessage(outgoing=True, pattern=r'^تنظیم پاسخ منشی (.+)$'))
async def set_sec_text(e):
    db.set(OWNER_ID, "secretary_text", e.pattern_match.group(1).strip())
    await e.edit("✅ متن منشی تنظیم شد")


@client.on(events.NewMessage(incoming=True))
async def sec_reply(e):
    try:
        is_private = e.is_private
    except AttributeError:
        is_private = getattr(e.peer_id, 'user_id', None) is not None
    if not is_private:
        return
    if not self_on():
        return
    if not db.get(OWNER_ID, "secretary_on", False):
        return
    last = db.get(OWNER_ID, f"last_sec_{e.sender_id}", 0)
    if time.time() - last < 30:
        return
    db.set(OWNER_ID, f"last_sec_{e.sender_id}", time.time())
    try:
        await client.send_message(e.chat_id, db.get(OWNER_ID, "secretary_text", "سلام! آفلاینم."), reply_to=e.id)
    except Exception as ex:
        print("sec err:", ex)


# ==================== ارسال فایل ====================

@client.on(events.NewMessage(outgoing=True, pattern=r'^ارسال فایل(?: (.+))?$'))
async def send_file_cmd(e):
    if not e.reply_to_msg_id:
        return await e.edit("❌ ریپلای کن")
    msg = await e.get_reply_message()
    if not msg.media:
        return await e.edit("❌ فایل ندارد")
    target = e.pattern_match.group(1) or 'me'
    try:
        await e.edit("⏳ ارسال...")
        await client.send_file(target, msg.media, caption=(msg.text or "")[:1024])
        await e.edit(f"✅ ارسال شد به {target}")
    except Exception as ex:
        await e.edit(f"❌ خطا: {ex}")


# ==================== حذف خودکار ====================

auto_delete_sec = 0


@client.on(events.NewMessage(outgoing=True, pattern=r'^حذف خودکار روشن (\d+)$'))
async def auto_del_on(e):
    global auto_delete_sec
    auto_delete_sec = int(e.pattern_match.group(1))
    await e.edit(f"✅ حذف خودکار: {auto_delete_sec}ث")


@client.on(events.NewMessage(outgoing=True, pattern=r'^حذف خودکار خاموش$'))
async def auto_del_off(e):
    global auto_delete_sec
    auto_delete_sec = 0
    await e.edit("✅ حذف خودکار خاموش")


@client.on(events.NewMessage(outgoing=True))
async def schedule_delete(e):
    if auto_delete_sec <= 0:
        return
    skip = ('حذف خودکار', 'پینگ', 'ساعت', 'تایمر', 'منشی', 'تنظیم', 'لیست', 'دشمن', 'ری‌اکشن', 'اسپم', 'کپی', 'اعمال', 'اطلاعات', 'ارسال')
    if e.text and e.text.startswith(skip):
        return
    chat_id, msg_id, sec = e.chat_id, e.id, auto_delete_sec

    async def task():
        await asyncio.sleep(sec)
        try:
            await client(DeleteMessagesRequest(id=[msg_id], revoke=True))
        except Exception as ex:
            print("auto del err:", ex)

    asyncio.create_task(task())


# ==================== کانال ====================

def _channels():
    return db.get(OWNER_ID, "channels", {})


def _save_channels(ch):
    db.set(OWNER_ID, "channels", ch)


def _parse_channel_link(link):
    link = link.strip()
    if link.startswith("@"):
        return link[1:]
    m = re.search(r'(?:t\.me|telegram\.me|splus\.ir)/(?:s/)?([A-Za-z0-9_]+)', link)
    if m:
        return m.group(1)
    return link.lstrip("@")


@client.on(events.NewMessage(outgoing=True, pattern=r'^تنظیم کانال(?:\s+#?(\d))?\s+(.+)$'))
async def set_channel(e):
    slot = e.pattern_match.group(1)
    link = e.pattern_match.group(2).strip()
    slot = int(slot) if slot else 1
    if slot < 1 or slot > 5:
        return await e.edit("❌ اسلات ۱-۵")
    username = _parse_channel_link(link)
    ch = _channels()
    ch[str(slot)] = username
    _save_channels(ch)
    await e.edit(f"✅ کانال {slot}: @{username}")


@client.on(events.NewMessage(outgoing=True, pattern=r'^حذف کانال\s+(\d)$'))
async def del_channel(e):
    slot = e.pattern_match.group(1)
    ch = _channels()
    if slot not in ch:
        return await e.edit(f"⚠️ کانال {slot} نیست")
    del ch[slot]
    _save_channels(ch)
    await e.edit(f"✅ کانال {slot} حذف شد")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(?:لیست کانال|کانال‌ها)$'))
async def list_channels(e):
    ch = _channels()
    if not ch:
        return await e.edit("📭 کانالی تنظیم نشده")
    lines = ["📢 کانال‌ها:\n"]
    for slot in sorted(ch.keys(), key=int):
        lines.append(f"{slot}. @{ch[slot]}")
    await e.edit("\n".join(lines))


@client.on(events.NewMessage(outgoing=True, pattern=r'^تنظیم کپشن\s+(.+)$'))
async def set_caption(e):
    db.set(OWNER_ID, "channel_caption", e.pattern_match.group(1).strip())
    await e.edit("✅ کپشن تنظیم شد")


@client.on(events.NewMessage(outgoing=True, pattern=r'^حذف کپشن$'))
async def del_caption(e):
    db.set(OWNER_ID, "channel_caption", None)
    await e.edit("✅ کپشن حذف شد")


@client.on(events.NewMessage(outgoing=True, pattern=r'^انتقال به کانال\s+(\d)$'))
async def forward_to_channel(e):
    slot = e.pattern_match.group(1)
    ch = _channels()
    if slot not in ch:
        return await e.edit(f"❌ کانال {slot} نیست")
    if not e.reply_to_msg_id:
        return await e.edit("❌ ریپلای کن")
    try:
        msg = await e.get_reply_message()
        caption = db.get(OWNER_ID, "channel_caption", None) or (msg.text or "")
        await client.send_message(f"@{ch[slot]}", msg, caption=caption[:1024])
        await e.edit(f"✅ به @{ch[slot]} ارسال شد")
    except Exception as ex:
        await e.edit(f"❌ خطا: {ex}")


@client.on(events.NewMessage(outgoing=True, pattern=r'^انتقال همه کانال ها$'))
async def forward_to_all_channels(e):
    ch = _channels()
    if not ch:
        return await e.edit("❌ کانالی نیست")
    if not e.reply_to_msg_id:
        return await e.edit("❌ ریپلای کن")
    try:
        msg = await e.get_reply_message()
        caption = db.get(OWNER_ID, "channel_caption", None) or (msg.text or "")
        ok, fail = 0, 0
        for slot in sorted(ch.keys(), key=int):
            try:
                await client.send_message(f"@{ch[slot]}", msg, caption=caption[:1024])
                ok += 1
            except Exception as ex:
                print(f"ch {slot} err:", ex)
                fail += 1
        await e.edit(f"✅ {ok} کانال | ❌ {fail}")
    except Exception as ex:
        await e.edit(f"❌ خطا: {ex}")


# ==================== ری‌اکشن ====================

from samyarpy.tl.functions.messages import SendReactionRequest
from samyarpy.tl.types import ReactionEmoji


@client.on(events.NewMessage(outgoing=True, pattern=r'^ری‌اکشن روشن$'))
async def reaction_on(e):
    db.set(OWNER_ID, "reaction_on", True)
    await e.edit("✅ ری‌اکشن روشن")


@client.on(events.NewMessage(outgoing=True, pattern=r'^ری‌اکشن خاموش$'))
async def reaction_off(e):
    db.set(OWNER_ID, "reaction_on", False)
    await e.edit("✅ ری‌اکشن خاموش")


@client.on(events.NewMessage(outgoing=True, pattern=r'^تنظیم ری‌اکشن (.+)$'))
async def reaction_set(e):
    emojis = e.pattern_match.group(1).split()
    db.set(OWNER_ID, "reaction_emojis", emojis)
    db.set(OWNER_ID, "reaction_random", False)
    await e.edit(f"✅ ری‌اکشن: {' '.join(emojis)}")


@client.on(events.NewMessage(outgoing=True, pattern=r'^تنظیم ری اکشن رندوم$'))
async def reaction_random(e):
    db.set(OWNER_ID, "reaction_random", True)
    await e.edit("✅ ری‌اکشن رندوم")


@client.on(events.NewMessage(incoming=True))
async def auto_react(e):
    if not db.get(OWNER_ID, "reaction_on", False):
        return
    if not self_on():
        return
    try:
        import random
        # لیست کامل ایموجی‌های مجاز برای ری‌اکشن
        ALL_EMOJIS = [
            "👍", "👎", "❤️", "🔥", "🥰", "👏", "😁", "🤔",
            "🤯", "😱", "🤬", "😢", "🎉", "🤩", "🤮", "💩",
            "🙏", "👌", "🕊", "🤡", "🥱", "🥴", "😍", "🐳",
            "❤‍🔥", "🌚", "🌭", "💯", "🤣", "⚡", "🍌", "🏆",
            "💔", "🤨", "😐", "🍓", "🍾", "💋", "🖕", "😈",
            "😴", "😭", "🤓", "👻", "👨‍💻", "👀", "🎃", "🙈",
            "😇", "😨", "🤝", "✍", "🤗", "🫡", "🎅", "🎄",
            "☃", "💅", "🤪", "🗿", "🆒", "💘", "🙉", "🦄",
            "😘", "💊", "🙊", "😎", "👾", "🤷‍♂", "🤷", "🤷‍♀",
            "😡"
        ]
        # اگه ایموجی خاصی تنظیم شده بود، ازش استفاده کن
        custom = db.get(OWNER_ID, "reaction_emojis", None)
        if custom and not db.get(OWNER_ID, "reaction_random", True):
            emojis = [x for x in custom if x in ALL_EMOJIS]
            if emojis:
                emoji = emojis[0]
            else:
                emoji = random.choice(ALL_EMOJIS)
        else:
            emoji = random.choice(ALL_EMOJIS)

        await client(SendReactionRequest(
            peer=e.chat_id,
            msg_id=e.id,
            reaction=[ReactionEmoji(emoticon=emoji)]
        ))
    except Exception as ex:
        if "Invalid reaction" not in str(ex):
            print("react err:", ex)
# ==================== تایپینگ ====================

_typing_tasks = {}


@client.on(events.NewMessage(outgoing=True, pattern=r'^تایپینگ (روشن|خاموش)$'))
async def typing_toggle(e):
    on = e.pattern_match.group(1) == "روشن"
    db.set(OWNER_ID, "typing_on", on)
    chat_id = e.chat_id
    if on:
        if chat_id not in _typing_tasks or _typing_tasks[chat_id].done():
            _typing_tasks[chat_id] = asyncio.create_task(_typing_loop(chat_id))
        await e.edit("✅ تایپینگ روشن")
    else:
        if chat_id in _typing_tasks:
            _typing_tasks[chat_id].cancel()
            del _typing_tasks[chat_id]
        await e.edit("✅ تایپینگ خاموش")


async def _typing_loop(chat_id):
    from samyarpy.tl.functions.messages import SetTypingRequest
    from samyarpy.tl.types import SendMessageTypingAction
    while True:
        try:
            await client(SetTypingRequest(peer=chat_id, action=SendMessageTypingAction()))
        except Exception:
            pass
        await asyncio.sleep(4)


# ==================== انیمیشن ====================

@client.on(events.NewMessage(outgoing=True, pattern=r'^قلب$'))
async def heart_anim(e):
    frames = ["❤️","🧡","💛","💚","💙","💜","🖤","🤍","🤎","❤️"]
    msg = await e.edit(frames[0])
    for f in frames[1:]:
        await asyncio.sleep(0.5)
        try:
            await msg.edit(f)
        except Exception:
            break


@client.on(events.NewMessage(outgoing=True, pattern=r'^(?:آفتاب|افتات)$'))
async def sun_anim(e):
    frames = ["🌑","🌒","🌓","🌔","🌕","🌖","🌗","🌘","🌑"]
    msg = await e.edit(frames[0])
    for f in frames[1:]:
        await asyncio.sleep(0.4)
        try:
            await msg.edit(f)
        except Exception:
            break


@client.on(events.NewMessage(outgoing=True, pattern=r'^(?:مهتاب|ماه)$'))
async def moon_anim(e):
    frames = ["🌕","🌖","🌗","🌘","🌑","🌒","🌓","🌔","🌕"]
    msg = await e.edit(frames[0])
    for f in frames[1:]:
        await asyncio.sleep(0.4)
        try:
            await msg.edit(f)
        except Exception:
            break


# ==================== کلیدواژه / پیش‌فرض ====================

@client.on(events.NewMessage(outgoing=True, pattern=r'^(?:تنظیم پیشفرض|تنظیم پیام پیشفرض)\s+(\S+)\s*!\s*(.+)$'))
async def set_default(e):
    key = e.pattern_match.group(1).strip()
    val = e.pattern_match.group(2).strip()
    presets = db.get(OWNER_ID, "presets", {})
    presets[key] = val
    db.set(OWNER_ID, "presets", presets)
    await e.edit(f"✅ کلید «{key}» ذخیره شد")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(?:لیست پیشفرض|لیست کلید)$'))
async def list_default(e):
    presets = db.get(OWNER_ID, "presets", {})
    if not presets:
        return await e.edit("📭 خالی است")
    lines = ["🔑 کلیدها:\n"]
    for k in presets:
        lines.append(f"• {k}")
    await e.edit("\n".join(lines))


@client.on(events.NewMessage(outgoing=True, pattern=r'^(?:حذف پیام پیشفرض|حذف کلید)\s+(\S+)$'))
async def del_default(e):
    key = e.pattern_match.group(1).strip()
    presets = db.get(OWNER_ID, "presets", {})
    if key not in presets:
        return await e.edit(f"⚠️ «{key}» نیست")
    del presets[key]
    db.set(OWNER_ID, "presets", presets)
    await e.edit(f"✅ «{key}» حذف شد")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(?:پاکسازی لیست پیشفرض|پاکسازی لیست کلید)$'))
async def clear_default(e):
    db.set(OWNER_ID, "presets", {})
    await e.edit("✅ همه پاک شد")


@client.on(events.NewMessage(outgoing=True))
async def preset_auto_out(e):
    if not e.text:
        return
    presets = db.get(OWNER_ID, "presets", {})
    txt = e.text.strip()
    if txt in presets:
        try:
            await e.edit(presets[txt])
        except Exception as ex:
            print("preset err:", ex)


@client.on(events.NewMessage(incoming=True))
async def preset_auto_in(e):
    if not e.text:
        return
    presets = db.get(OWNER_ID, "presets", {})
    txt = e.text.strip()
    if txt in presets:
        try:
            await e.edit(presets[txt])
        except Exception:
            pass


# ==================== دشمن ====================

def _enemies():
    return db.get(OWNER_ID, "enemies", [])


@client.on(events.NewMessage(outgoing=True, pattern=r'^دشمن\s+(-?\d+)$'))
async def add_enemy_id(e):
    uid = int(e.pattern_match.group(1))
    lst = _enemies()
    if uid in lst:
        return await e.edit("⚠️ قبلاً دشمن است")
    lst.append(uid)
    db.set(OWNER_ID, "enemies", lst)
    await e.edit(f"✅ `{uid}` دشمن شد")


@client.on(events.NewMessage(outgoing=True, pattern=r'^دشمن$'))
async def add_enemy_reply(e):
    if not e.reply_to_msg_id:
        return await e.edit("❌ ریپلای کن یا آیدی بده")
    msg = await e.get_reply_message()
    user = await msg.get_sender()
    if not user:
        return await e.edit("❌ کاربر پیدا نشد")
    lst = _enemies()
    if user.id in lst:
        return await e.edit("⚠️ قبلاً دشمن است")
    lst.append(user.id)
    db.set(OWNER_ID, "enemies", lst)
    await e.edit(f"✅ {user.first_name or user.id} دشمن شد")


@client.on(events.NewMessage(outgoing=True, pattern=r'^حذف دشمن\s+(-?\d+)$'))
async def del_enemy_id(e):
    uid = int(e.pattern_match.group(1))
    lst = _enemies()
    if uid not in lst:
        return await e.edit("⚠️ دشمن نیست")
    lst.remove(uid)
    db.set(OWNER_ID, "enemies", lst)
    await e.edit(f"✅ `{uid}` حذف شد")


@client.on(events.NewMessage(outgoing=True, pattern=r'^حذف دشمن$'))
async def del_enemy_reply(e):
    if not e.reply_to_msg_id:
        return await e.edit("❌ ریپلای کن")
    msg = await e.get_reply_message()
    user = await msg.get_sender()
    if not user:
        return await e.edit("❌ پیدا نشد")
    lst = _enemies()
    if user.id not in lst:
        return await e.edit("⚠️ دشمن نیست")
    lst.remove(user.id)
    db.set(OWNER_ID, "enemies", lst)
    await e.edit("✅ حذف شد")


@client.on(events.NewMessage(outgoing=True, pattern=r'^لیست دشمن$'))
async def list_enemies(e):
    lst = _enemies()
    if not lst:
        return await e.edit("📭 خالی است")
    lines = ["👿 دشمنان:\n"] + [f"• `{x}`" for x in lst]
    await e.edit("\n".join(lines))


@client.on(events.NewMessage(outgoing=True, pattern=r'^پاکسازی لیست دشمن$'))
async def clear_enemies(e):
    db.set(OWNER_ID, "enemies", [])
    await e.edit("✅ پاک شد")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(?:ثبت پیام دشمن|پیام دشمن)\s+(.+)$'))
async def add_enemy_msg(e):
    txt = e.pattern_match.group(1).strip()
    msgs = db.get(OWNER_ID, "enemy_msgs", [])
    msgs.append(txt)
    db.set(OWNER_ID, "enemy_msgs", msgs)
    await e.edit(f"✅ ذخیره شد (کد {len(msgs)-1})")


@client.on(events.NewMessage(outgoing=True, pattern=r'^لیست پیام دشمن$'))
async def list_enemy_msgs(e):
    msgs = db.get(OWNER_ID, "enemy_msgs", [])
    if not msgs:
        return await e.edit("📭 خالی")
    lines = ["💬 پیام‌های دشمن:\n"] + [f"{i}. {m[:40]}" for i, m in enumerate(msgs)]
    await e.edit("\n".join(lines))


@client.on(events.NewMessage(outgoing=True, pattern=r'^حذف پیام دشمن\s+(\d+)$'))
async def del_enemy_msg(e):
    idx = int(e.pattern_match.group(1))
    msgs = db.get(OWNER_ID, "enemy_msgs", [])
    if idx < 0 or idx >= len(msgs):
        return await e.edit("❌ کد نامعتبر")
    msgs.pop(idx)
    db.set(OWNER_ID, "enemy_msgs", msgs)
    await e.edit("✅ حذف شد")


@client.on(events.NewMessage(outgoing=True, pattern=r'^پاکسازی لیست پیام دشمن$'))
async def clear_enemy_msgs(e):
    db.set(OWNER_ID, "enemy_msgs", [])
    await e.edit("✅ پاک شد")


@client.on(events.NewMessage(outgoing=True, pattern=r'^تعداد دمیج\s+(\d+)$'))
async def set_enemy_count(e):
    db.set(OWNER_ID, "enemy_count", int(e.pattern_match.group(1)))
    await e.edit("✅ تعداد دمیج تنظیم شد")


@client.on(events.NewMessage(outgoing=True, pattern=r'^سرعت دمیج\s+([\d.]+)$'))
async def set_enemy_speed(e):
    db.set(OWNER_ID, "enemy_speed", float(e.pattern_match.group(1)))
    await e.edit("✅ سرعت دمیج تنظیم شد")


@client.on(events.NewMessage(incoming=True))
async def enemy_reply(e):
    if not self_on():
        return
    if e.sender_id not in _enemies():
        return
    msgs = db.get(OWNER_ID, "enemy_msgs", [])
    if not msgs:
        return
    count = db.get(OWNER_ID, "enemy_count", 2)
    speed = db.get(OWNER_ID, "enemy_speed", 0.5)
    for m in msgs[:count]:
        try:
            await client.send_message(e.chat_id, m, reply_to=e.id)
        except Exception:
            pass
        await asyncio.sleep(speed)


# ==================== سخنگو + یادگیری ====================

@client.on(events.NewMessage(outgoing=True, pattern=r'^سخنگو (روشن|خاموش)$'))
async def toggle_talker(e):
    db.set(OWNER_ID, "talker_on", e.pattern_match.group(1) == "روشن")
    await e.edit(f"✅ سخنگو {e.pattern_match.group(1)}")


@client.on(events.NewMessage(outgoing=True, pattern=r'^پرحرفی (روشن|خاموش)$'))
async def toggle_talkative(e):
    db.set(OWNER_ID, "talkative", e.pattern_match.group(1) == "روشن")
    await e.edit(f"✅ پرحرفی {e.pattern_match.group(1)}")


@client.on(events.NewMessage(outgoing=True, pattern=r'^یادگیری\s+(\S+)\s*!\s*(.+)$'))
async def learn(e):
    word = e.pattern_match.group(1).strip()
    reply = e.pattern_match.group(2).strip()
    learns = db.get(OWNER_ID, "learns", {})
    learns[word] = reply
    db.set(OWNER_ID, "learns", learns)
    await e.edit(f"✅ یاد گرفتم: «{word}» → «{reply[:30]}»")


@client.on(events.NewMessage(outgoing=True, pattern=r'^لیست یادگیری$'))
async def list_learns(e):
    learns = db.get(OWNER_ID, "learns", {})
    if not learns:
        return await e.edit("📭 خالی")
    lines = ["📚 یادگیری‌ها:\n"] + [f"• {k}" for k in learns]
    await e.edit("\n".join(lines))


@client.on(events.NewMessage(outgoing=True, pattern=r'^حذف یادگیری\s+(\S+)$'))
async def del_learn(e):
    word = e.pattern_match.group(1).strip()
    learns = db.get(OWNER_ID, "learns", {})
    if word not in learns:
        return await e.edit("⚠️ نیست")
    del learns[word]
    db.set(OWNER_ID, "learns", learns)
    await e.edit("✅ حذف شد")


@client.on(events.NewMessage(outgoing=True, pattern=r'^پاکسازی لیست یادگیری$'))
async def clear_learns(e):
    db.set(OWNER_ID, "learns", {})
    await e.edit("✅ پاک شد")


@client.on(events.NewMessage(outgoing=True, pattern=r'^وضعیت سخنگو$'))
async def talker_status(e):
    txt = (
        f"🤖 سخنگو: {'✅' if db.get(OWNER_ID,'talker_on') else '❌'}\n"
        f"🗣 پرحرفی: {'✅' if db.get(OWNER_ID,'talkative') else '❌'}\n"
        f"📚 آموزش‌ها: {len(db.get(OWNER_ID,'learns',{}))}"
    )
    await e.edit(txt)


@client.on(events.NewMessage(incoming=True))
async def talker_reply(e):
    if not self_on() or not db.get(OWNER_ID, "talker_on", False):
        return
    if not e.text:
        return
    learns = db.get(OWNER_ID, "learns", {})
    txt = e.text.lower()
    for k, v in learns.items():
        if k.lower() in txt:
            try:
                await client.send_message(e.chat_id, v, reply_to=e.id)
            except Exception:
                pass
            return


# ==================== بلاک ====================

@client.on(events.NewMessage(outgoing=True, pattern=r'^بلاک\s+(-?\d+)$'))
async def block_id(e):
    from samyarpy.tl.functions.contacts import BlockRequest
    uid = int(e.pattern_match.group(1))
    try:
        await client(BlockRequest(id=uid))
        await e.edit(f"🚫 `{uid}` بلاک شد")
    except Exception as ex:
        await e.edit(f"❌ {ex}")


@client.on(events.NewMessage(outgoing=True, pattern=r'^بلاک$'))
async def block_reply(e):
    from samyarpy.tl.functions.contacts import BlockRequest
    if not e.reply_to_msg_id:
        return await e.edit("❌ ریپلای کن")
    msg = await e.get_reply_message()
    user = await msg.get_sender()
    if not user:
        return await e.edit("❌ پیدا نشد")
    try:
        await client(BlockRequest(id=user.id))
        await e.edit(f"🚫 {user.first_name or user.id} بلاک شد")
    except Exception as ex:
        await e.edit(f"❌ {ex}")


@client.on(events.NewMessage(outgoing=True, pattern=r'^آنبلاک\s+(-?\d+)$'))
async def unblock_id(e):
    from samyarpy.tl.functions.contacts import UnblockRequest
    uid = int(e.pattern_match.group(1))
    try:
        await client(UnblockRequest(id=uid))
        await e.edit(f"✅ `{uid}` آنبلاک شد")
    except Exception as ex:
        await e.edit(f"❌ {ex}")


@client.on(events.NewMessage(outgoing=True, pattern=r'^آنبلاک$'))
async def unblock_reply(e):
    from samyarpy.tl.functions.contacts import UnblockRequest
    if not e.reply_to_msg_id:
        return await e.edit("❌ ریپلای کن")
    msg = await e.get_reply_message()
    user = await msg.get_sender()
    if not user:
        return await e.edit("❌ پیدا نشد")
    try:
        await client(UnblockRequest(id=user.id))
        await e.edit("✅ آنبلاک شد")
    except Exception as ex:
        await e.edit(f"❌ {ex}")


@client.on(events.NewMessage(outgoing=True, pattern=r'^لیست بلاک$'))
async def list_blocked(e):
    from samyarpy.tl.functions.contacts import GetBlockedRequest
    try:
        r = await client(GetBlockedRequest(offset=0, limit=100))
        users = r.users
        if not users:
            return await e.edit("📭 لیست خالی")
        lines = ["🚫 بلاک‌شده‌ها:\n"]
        for u in users:
            lines.append(f"• {u.first_name or ''} `{u.id}`")
        await e.edit("\n".join(lines))
    except Exception as ex:
        await e.edit(f"❌ {ex}")


@client.on(events.NewMessage(outgoing=True, pattern=r'^لیست بلاک$'))
async def list_blocked(e):
    from samyarpy.tl.functions.contacts import GetBlockedRequest
    try:
        r = await client(GetBlockedRequest(offset=0, limit=100))
        users = r.users
        if not users:
            return await e.edit("📭 لیست خالی")
        lines = ["🚫 بلاک‌شده‌ها:\n"]
        for u in users:
            lines.append(f"• {u.first_name or ''} `{u.id}`")
        await e.edit("\n".join(lines))
    except Exception as ex:
        await e.edit(f"❌ {ex}")


@client.on(events.NewMessage(outgoing=True, pattern=r'^پاکسازی لیست بلاک$'))
async def clear_blocked(e):
    from samyarpy.tl.functions.contacts import GetBlockedRequest, UnblockRequest
    try:
        r = await client(GetBlockedRequest(offset=0, limit=100))
        count = 0
        for u in r.users:
            try:
                await client(UnblockRequest(id=u.id))
                count += 1
            except Exception:
                pass
        await e.edit(f"✅ {count} نفر آنبلاک شدند")
    except Exception as ex:
        await e.edit(f"❌ {ex}")
# ==================== سین ====================

@client.on(events.NewMessage(outgoing=True, pattern=r'^سین (روشن|خاموش)$'))
async def toggle_seen(e):
    db.set(OWNER_ID, "seen_on", e.pattern_match.group(1) == "روشن")
    await e.edit(f"✅ سین {e.pattern_match.group(1)}")


@client.on(events.NewMessage(outgoing=True, pattern=r'^حذف پیام (روشن|خاموش)$'))
async def toggle_delete_saved(e):
    db.set(OWNER_ID, "delete_saved", e.pattern_match.group(1) == "روشن")
    await e.edit(f"✅ حذف پیام {e.pattern_match.group(1)}")


# ==================== پاکسازی چت‌ها ====================

@client.on(events.NewMessage(outgoing=True, pattern=r'^پاکسازی پیام$'))
async def purge_messages(e):
    try:
        count = 0
        async for m in client.iter_messages(e.chat_id, limit=400):
            if m.out and m.id != e.id:
                try:
                    await client(DeleteMessagesRequest(id=[m.id], revoke=True))
                    count += 1
                except Exception:
                    pass
        await safe_edit(e, f"✅ {count} پیام پاک شد")
    except Exception as ex:
        await safe_edit(e, f"❌ {ex}")


@client.on(events.NewMessage(outgoing=True, pattern=r'^پاکسازی پیام\s+(\d+)$'))
async def purge_messages_n(e):
    n = int(e.pattern_match.group(1))
    try:
        count = 0
        async for m in client.iter_messages(e.chat_id, limit=n + 1):
            if m.out and m.id != e.id:
                try:
                    await client(DeleteMessagesRequest(id=[m.id], revoke=True))
                    count += 1
                except Exception:
                    pass
        await safe_edit(e, f"✅ {count} پیام پاک شد")
    except Exception as ex:
        await safe_edit(e, f"❌ {ex}")


# ==================== لوپ ساعت ====================

async def clock_loop():
    while True:
        try:
            if self_on() and (db.get(OWNER_ID, "clock_name") or db.get(OWNER_ID, "clock_bio")):
                first = db.get(OWNER_ID, "firstname", "")
                last = db.get(OWNER_ID, "lastname", "")
                bio = db.get(OWNER_ID, "bio", "")
                t = now_time()
                f_clock = _apply_font(t, db.get(OWNER_ID, "font_clock", 1))
                f_name = _apply_font(f"{first} {last}".strip(), db.get(OWNER_ID, "font_name", 1))
                f_bio = _apply_font(bio, db.get(OWNER_ID, "font_bio", 1))
                emoji_n = db.get(OWNER_ID, "emoji_name", "")
                emoji_b = db.get(OWNER_ID, "emoji_bio", "")
                nf = f_name
                nb = f_bio
                if db.get(OWNER_ID, "clock_name"):
                    nf = f"{f_name} {emoji_n} | {f_clock}".strip()
                if db.get(OWNER_ID, "clock_bio"):
                    nb = f"{f_bio} {emoji_b} {f_clock}".strip()
                await client(UpdateProfileRequest(first_name=nf[:64] or ".", about=nb[:70]))
        except Exception as ex:
            print("clock err:", ex)
        await asyncio.sleep(300)


async def offline_loop():
    while True:
        try:
            if self_on() and (db.get(OWNER_ID, "offline_name") or db.get(OWNER_ID, "offline_bio")):
                first = db.get(OWNER_ID, "firstname", "")
                last = db.get(OWNER_ID, "lastname", "")
                t = now_time()
                f_off = _apply_font(t, db.get(OWNER_ID, "font_offline", 1))
                emoji_n = db.get(OWNER_ID, "emoji_name", "")
                nf = f"{first} {last}".strip()
                if db.get(OWNER_ID, "offline_name"):
                    nf = f"{nf} {emoji_n} {f_off}".strip()
                await client(UpdateProfileRequest(first_name=nf[:64] or "."))
        except Exception as ex:
            print("offline loop err:", ex)
        await asyncio.sleep(300)


async def main():
    await client.start()
    me = await client.get_me()
    print(f"✅ فعال شد: {me.first_name}")
    asyncio.create_task(offline_loop())
    await client.run_until_disconnected()



# کد اینجا


# ==================== ایموجی اسم/بیو ====================

@client.on(events.NewMessage(outgoing=True, pattern=r'^تنظیم ایموجی اسم (.+)$'))
async def set_name_emoji(e):
    db.set(OWNER_ID, "emoji_name", e.pattern_match.group(1).strip())
    await e.edit(f"✅ ایموجی اسم: {e.pattern_match.group(1).strip()}")


@client.on(events.NewMessage(outgoing=True, pattern=r'^تنظیم ایموجی بیو (.+)$'))
async def set_bio_emoji(e):
    db.set(OWNER_ID, "emoji_bio", e.pattern_match.group(1).strip())
    await e.edit(f"✅ ایموجی بیو: {e.pattern_match.group(1).strip()}")


# ==================== اسم فامیلی ====================

@client.on(events.NewMessage(outgoing=True, pattern=r'^تنظیم اسم فامیلی (.+)$'))
async def set_lastname(e):
    last = e.pattern_match.group(1).strip()
    db.set(OWNER_ID, "lastname", last)
    try:
        await client(UpdateProfileRequest(last_name=last))
        await e.edit(f"✅ فامیلی: {last}")
    except Exception as ex:
        await e.edit(f"❌ خطا: {ex}")


# ==================== نام کاربری ====================

@client.on(events.NewMessage(outgoing=True, pattern=r'^تنظیم نام کاربری (.+)$'))
async def set_username(e):
    from samyarpy.tl.functions.account import UpdateUsernameRequest
    uname = e.pattern_match.group(1).strip().lstrip("@")
    try:
        await client(UpdateUsernameRequest(username=uname))
        await e.edit(f"✅ یوزرنیم: @{uname}")
    except Exception as ex:
        await e.edit(f"❌ خطا: {ex}")


# ==================== تاریخ شمسی ====================

@client.on(events.NewMessage(outgoing=True, pattern=r'^تاریخ$'))
async def date_cmd(e):
    try:
        import jdatetime
        j = jdatetime.datetime.now()
        await e.edit(f"📅 تاریخ شمسی: {j.strftime('%Y/%m/%d')}")
    except ImportError:
        await e.edit("❌ jdatetime نصب نیست\npip install jdatetime")


# ==================== فونت‌ها ====================

FONTS = [
    lambda s: s,
    lambda s: s.translate(str.maketrans("0123456789", "𝟎𝟏𝟐𝟑𝟒𝟓𝟔𝟕𝟖𝟗")),
    lambda s: s.translate(str.maketrans("0123456789", "𝟬𝟭𝟮𝟯𝟰𝟱𝟲𝟳𝟴𝟵")),
    lambda s: s.translate(str.maketrans("0123456789", "𝟶𝟷𝟸𝟹𝟺𝟻𝟼𝟽𝟾𝟿")),
    lambda s: s.translate(str.maketrans("0123456789", "０１２３４５６７８９")),
    lambda s: s.translate(str.maketrans("0123456789", "⓪①②③④⑤⑥⑦⑧⑨")),
    lambda s: s.translate(str.maketrans("0123456789", "⓿❶❷❸❹❺❻❼❽❾")),
]


def _apply_font(text, idx):
    try:
        idx = max(0, min(len(FONTS)-1, int(idx)-1))
        return FONTS[idx](text)
    except Exception:
        return text


@client.on(events.NewMessage(outgoing=True, pattern=r'^تنظیم فونت ساعت\s+(\d+)$'))
async def set_clock_font(e):
    db.set(OWNER_ID, "font_clock", int(e.pattern_match.group(1)))
    await e.edit(f"✅ فونت ساعت: {e.pattern_match.group(1)}")


@client.on(events.NewMessage(outgoing=True, pattern=r'^تنظیم فونت اسم\s+(\d+)$'))
async def set_name_font(e):
    db.set(OWNER_ID, "font_name", int(e.pattern_match.group(1)))
    await e.edit(f"✅ فونت اسم: {e.pattern_match.group(1)}")


@client.on(events.NewMessage(outgoing=True, pattern=r'^تنظیم فونت بیو\s+(\d+)$'))
async def set_bio_font(e):
    db.set(OWNER_ID, "font_bio", int(e.pattern_match.group(1)))
    await e.edit(f"✅ فونت بیو: {e.pattern_match.group(1)}")


@client.on(events.NewMessage(outgoing=True, pattern=r'^تنظیم فونت آفلاین\s+(\d+)$'))
async def set_offline_font(e):
    db.set(OWNER_ID, "font_offline", int(e.pattern_match.group(1)))
    await e.edit(f"✅ فونت آفلاین: {e.pattern_match.group(1)}")


@client.on(events.NewMessage(outgoing=True, pattern=r'^نمایش فونت$'))
async def show_fonts(e):
    lines = ["🔤 فونت‌های موجود:\n"]
    for i in range(1, len(FONTS)+1):
        lines.append(f"{i}. {_apply_font('12:30', i)}")
    await e.edit("\n".join(lines))


# ==================== ساعت آفلاین ====================

@client.on(events.NewMessage(outgoing=True, pattern=r'^ساعت آفلاین اسم (روشن|خاموش)$'))
async def toggle_offline_name(e):
    db.set(OWNER_ID, "offline_name", e.pattern_match.group(1) == "روشن")
    await e.edit(f"✅ ساعت آفلاین اسم {e.pattern_match.group(1)}")


@client.on(events.NewMessage(outgoing=True, pattern=r'^ساعت آفلاین بیو (روشن|خاموش)$'))
async def toggle_offline_bio(e):
    db.set(OWNER_ID, "offline_bio", e.pattern_match.group(1) == "روشن")
    await e.edit(f"✅ ساعت آفلاین بیو {e.pattern_match.group(1)}")


@client.on(events.NewMessage(outgoing=True, pattern=r'^ساعت آفلاین وضعیت$'))
async def offline_status(e):
    txt = (
        f"⏰ آفلاین اسم: {'✅' if db.get(OWNER_ID,'offline_name') else '❌'}\n"
        f"⏰ آفلاین بیو: {'✅' if db.get(OWNER_ID,'offline_bio') else '❌'}"
    )
    await e.edit(txt)




# ==================== نجوا ====================

@client.on(events.NewMessage(outgoing=True, pattern=r'^نجوا\s+(-?\d+)\s*\|\s*(.+)$'))
async def whisper_id(e):
    uid = int(e.pattern_match.group(1))
    txt = e.pattern_match.group(2).strip()
    try:
        await client.send_message(uid, f"🤫 {txt}")
        await e.edit(f"✅ نجوا به `{uid}` ارسال شد")
    except Exception as ex:
        await e.edit(f"❌ {ex}")


@client.on(events.NewMessage(outgoing=True, pattern=r'^نجوا\s+@(\w+)\s*\|\s*(.+)$'))
async def whisper_username(e):
    uname = e.pattern_match.group(1)
    txt = e.pattern_match.group(2).strip()
    try:
        await client.send_message(uname, f"🤫 {txt}")
        await e.edit(f"✅ نجوا به @{uname}")
    except Exception as ex:
        await e.edit(f"❌ {ex}")


# ==================== پاکسازی چت‌ها ====================

@client.on(events.NewMessage(outgoing=True, pattern=r'^پاکسازی گپ ها$'))
async def clean_groups(e):
    try:
        count = 0
        async for d in client.iter_dialogs():
            if d.is_group:
                try:
                    await client.delete_dialog(d.id)
                    count += 1
                except Exception:
                    pass
        await e.edit(f"✅ {count} گروه پاک شد")
    except Exception as ex:
        await e.edit(f"❌ {ex}")


@client.on(events.NewMessage(outgoing=True, pattern=r'^پاکسازی چنل ها$'))
async def clean_channels(e):
    try:
        count = 0
        async for d in client.iter_dialogs():
            if d.is_channel and not d.is_group:
                try:
                    await client.delete_dialog(d.id)
                    count += 1
                except Exception:
                    pass
        await e.edit(f"✅ {count} کانال پاک شد")
    except Exception as ex:
        await e.edit(f"❌ {ex}")


@client.on(events.NewMessage(outgoing=True, pattern=r'^پاکسازی پیوی ها$'))
async def clean_privates(e):
    try:
        count = 0
        async for d in client.iter_dialogs():
            if d.is_user and not getattr(d.entity, 'bot', False):
                try:
                    await client.delete_dialog(d.id)
                    count += 1
                except Exception:
                    pass
        await e.edit(f"✅ {count} پیوی پاک شد")
    except Exception as ex:
        await e.edit(f"❌ {ex}")


# ==================== تایمر پیشرفته ====================

@client.on(events.NewMessage(outgoing=True, pattern=r'^تایمر\s+(\d{1,2}):(\d{2})\s*\|\s*(.+)$'))
async def set_timer_hhmm(e):
    hh = int(e.pattern_match.group(1))
    mm = int(e.pattern_match.group(2))
    text = e.pattern_match.group(3).strip()
    total = hh * 3600 + mm * 60
    if total < 1:
        return await e.edit("❌ زمان نامعتبر")
    chat_id = e.chat_id
    code = int(time.time() * 1000) % 1000000
    db.set(OWNER_ID, f"timer_{code}", {"chat_id": chat_id, "text": text, "sec": total, "start": time.time()})
    _add_timer_key(code)

    async def task():
        await asyncio.sleep(total)
        try:
            await client.send_message(chat_id, text)
        except Exception as ex:
            print("timer err:", ex)
        finally:
            db.set(OWNER_ID, f"timer_{code}", None)
            _remove_timer_key(code)

    asyncio.create_task(task())
    await e.edit(f"✅ تایمر {hh}:{mm:02d} | {text}")


@client.on(events.NewMessage(outgoing=True, pattern=r'^حذف تایمر\s+(\d+)$'))
async def del_timer(e):
    code = e.pattern_match.group(1)
    t = db.get(OWNER_ID, f"timer_{code}")
    if not t:
        return await e.edit("❌ تایمر پیدا نشد")
    db.set(OWNER_ID, f"timer_{code}", None)
    _remove_timer_key(code)
    await e.edit("✅ حذف شد")


@client.on(events.NewMessage(outgoing=True, pattern=r'^پاکسازی لیست تایمر$'))
async def clear_timers(e):
    for k in db.get(OWNER_ID, "timer_keys", []):
        db.set(OWNER_ID, f"timer_{k}", None)
    db.set(OWNER_ID, "timer_keys", [])
    await e.edit("✅ همه تایمرها پاک شد")


# ==================== اسپم پیشرفته ====================

@client.on(events.NewMessage(outgoing=True, pattern=r'^تنظیم سرعت اسپم\s+([\d.]+)$'))
async def set_spam_speed(e):
    speed = float(e.pattern_match.group(1))
    if speed < 0.3:
        return await e.edit("❌ حداقل ۰.۳ ثانیه")
    db.set(OWNER_ID, "spam_speed", speed)
    await e.edit(f"✅ سرعت اسپم: {speed}s")


@client.on(events.NewMessage(outgoing=True, pattern=r'^تنظیم تعداد اسپم\s+(\d+)$'))
async def set_spam_count(e):
    n = int(e.pattern_match.group(1))
    if n < 1 or n > 100:
        return await e.edit("❌ بین ۱ تا ۱۰۰")
    db.set(OWNER_ID, "spam_count", n)
    await e.edit(f"✅ تعداد اسپم: {n}")


@client.on(events.NewMessage(outgoing=True, pattern=r'^اسپم\s+(\d+)\s*\|\s*(.+?)\s*\|\s*(-?\d+)$'))
async def spam_to_target(e):
    count = int(e.pattern_match.group(1))
    text = e.pattern_match.group(2).strip()
    target = int(e.pattern_match.group(3))
    speed = db.get(OWNER_ID, "spam_speed", 1.5)
    if count > 100:
        return await e.edit("❌ حداکثر ۱۰۰")
    await e.edit(f"⏳ ارسال {count} پیام به `{target}`...")
    sent = 0
    try:
        for _ in range(count):
            await client.send_message(target, text)
            sent += 1
            await asyncio.sleep(speed)
    except Exception as ex:
        return await safe_edit(e, f"⚠️ {sent} پیام، خطا: {ex}")
    await safe_edit(e, f"✅ {sent} پیام به `{target}`")


# ==================== قیمت (placeholder) ====================

@client.on(events.NewMessage(outgoing=True, pattern=r'^قیمت دلار$'))
async def price_dollar(e):
    try:
        import aiohttp
        async with aiohttp.ClientSession() as s:
            async with s.get("https://api.exchangerate-api.com/v4/latest/USD") as r:
                data = await r.json()
                irr = data["rates"].get("IRR", 0)
                await e.edit(f"💵 دلار: {irr:,.0f} ریال")
    except Exception as ex:
        await e.edit(f"❌ خطا: {ex}")


@client.on(events.NewMessage(outgoing=True, pattern=r'^قیمت طلا$'))
async def price_gold(e):
    await e.edit("🥇 قیمت طلا: (نیاز به API جداگانه)")


# ==================== اسکی کانال ====================

@client.on(events.NewMessage(outgoing=True, pattern=r'^اسکی کانال\s+@(\w+)\s+به\s+@(\w+)$'))
async def copy_channel(e):
    src = e.pattern_match.group(1)
    dst = e.pattern_match.group(2)
    await e.edit(f"⏳ در حال اسکی از @{src} به @{dst}...")
    try:
        count = 0
        async for m in client.iter_messages(src, limit=20):
            if m.text or m.media:
                try:
                    await client.send_message(dst, m, caption=(m.text or "")[:1024])
                    count += 1
                    await asyncio.sleep(2)
                except Exception as ex:
                    print("copy err:", ex)
        await e.edit(f"✅ {count} پست کپی شد")
    except Exception as ex:
        await e.edit(f"❌ {ex}")




# ==================== دستورات جدید ====================

# --- شناسه کاربر با ریپلای یا یوزرنیم ---

@client.on(events.NewMessage(outgoing=True, pattern=r'^آیدی$'))
async def get_id_reply(e):
    if not e.reply_to_msg_id:
        return await e.edit(f"🆔 شناسه چت: `{e.chat_id}`")
    msg = await e.get_reply_message()
    user = await msg.get_sender()
    if user:
        await e.edit(f"🆔 آیدی: `{user.id}`\n📛 @{user.username if user.username else 'ندارد'}")


# --- ساعت گروه ---

@client.on(events.NewMessage(outgoing=True, pattern=r'^ساعت گپ$'))
async def group_clock(e):
    await e.edit(f"🕐 {now_time()}")


# --- شمارش پیام من ---

@client.on(events.NewMessage(outgoing=True, pattern=r'^تعداد پیامم$'))
async def my_msg_count(e):
    try:
        count = 0
        async for m in client.iter_messages(e.chat_id, limit=500):
            if m.out:
                count += 1
        await e.edit(f"📊 پیام‌های من در این چت: {count}")
    except Exception as ex:
        await e.edit(f"❌ {ex}")


# --- حذف پیام خاص با ریپلای ---

@client.on(events.NewMessage(outgoing=True, pattern=r'^حذف کن$'))
async def delete_one(e):
    if not e.reply_to_msg_id:
        return await e.edit("❌ روی پیام ریپلای کن")
    try:
        await client(DeleteMessagesRequest(id=[e.reply_to_msg_id], revoke=True))
        try:
            await e.delete()
        except Exception:
            pass
    except Exception as ex:
        await e.edit(f"❌ {ex}")


# --- ذخیره پیام (سیو) ---

@client.on(events.NewMessage(outgoing=True, pattern=r'^سیو$'))
async def save_msg(e):
    if not e.reply_to_msg_id:
        return await e.edit("❌ روی پیام ریپلای کن")
    msg = await e.get_reply_message()
    try:
        if msg.media:
            await client.send_file('me', msg.media, caption=(msg.text or "")[:1024])
        elif msg.text:
            await client.send_message('me', msg.text)
        await e.edit("✅ ذخیره شد")
    except Exception as ex:
        await e.edit(f"❌ {ex}")


# --- ارسال سریع به Saved ---

@client.on(events.NewMessage(outgoing=True, pattern=r'^برو سیو$'))
async def go_save(e):
    try:
        await client.send_message('me', "📌")
        await e.edit("✅ به Saved رفتی")
    except Exception as ex:
        await e.edit(f"❌ {ex}")


# --- سین (Seen) ساده ---

@client.on(events.NewMessage(outgoing=True, pattern=r'^سین$'))
async def seen_now(e):
    try:
        from samyarpy.tl.functions.messages import ReadHistoryRequest
        await client(ReadHistoryRequest(peer=e.chat_id, max_id=0))
        await e.edit("👁 خوانده شد")
    except Exception as ex:
        await e.edit(f"❌ {ex}")


# --- ذخیره تگ (فوروارد به Saved) ---

@client.on(events.NewMessage(outgoing=True, pattern=r'^ذخیره تگ$'))
async def save_tag(e):
    if not e.reply_to_msg_id:
        return await e.edit("❌ ریپلای کن")
    try:
        msg = await e.get_reply_message()
        await client.forward_messages('me', msg)
        await e.edit("✅ ذخیره شد")
    except Exception as ex:
        await e.edit(f"❌ {ex}")


# --- ارسال به چند مقصد ---

@client.on(events.NewMessage(outgoing=True, pattern=r'^ارسال به\s+@(\w+)$'))
async def send_to_username(e):
    if not e.reply_to_msg_id:
        return await e.edit("❌ ریپلای کن")
    uname = e.pattern_match.group(1)
    try:
        msg = await e.get_reply_message()
        await client.send_message(uname, msg)
        await e.edit(f"✅ به @{uname} ارسال شد")
    except Exception as ex:
        await e.edit(f"❌ {ex}")


# --- ترجمه (placeholder) ---

@client.on(events.NewMessage(outgoing=True, pattern=r'^ترجمه\s+(.+)$'))
async def translate_cmd(e):
    text = e.pattern_match.group(1).strip()
    try:
        import aiohttp
        url = f"https://translate.googleapis.com/translate_a/single?client=gtx&sl=auto&tl=fa&dt=t&q={text}"
        async with aiohttp.ClientSession() as s:
            async with s.get(url) as r:
                data = await r.json()
                result = ''.join([x[0] for x in data[0]])
                await e.edit(f"🌐 ترجمه:\n{result}")
    except Exception as ex:
        await e.edit(f"❌ {ex}")


# --- پین/آنپین ---

@client.on(events.NewMessage(outgoing=True, pattern=r'^پین$'))
async def pin_msg(e):
    if not e.reply_to_msg_id:
        return await e.edit("❌ ریپلای کن")
    try:
        from samyarpy.tl.functions.messages import UpdatePinnedMessageRequest
        await client(UpdatePinnedMessageRequest(peer=e.chat_id, id=e.reply_to_msg_id, silent=True))
        await e.edit("📌 پین شد")
    except Exception as ex:
        await e.edit(f"❌ {ex}")


@client.on(events.NewMessage(outgoing=True, pattern=r'^آنپین$'))
async def unpin_msg(e):
    try:
        from samyarpy.tl.functions.messages import UpdatePinnedMessageRequest
        await client(UpdatePinnedMessageRequest(peer=e.chat_id, id=0, silent=True))
        await e.edit("📌 آنپین شد")
    except Exception as ex:
        await e.edit(f"❌ {ex}")


# --- پاک کردن پیام‌های من در چت ---

@client.on(events.NewMessage(outgoing=True, pattern=r'^پاکسازی من$'))
async def purge_mine(e):
    try:
        ids = []
        async for m in client.iter_messages(e.chat_id, limit=100):
            if m.out and m.id != e.id:
                ids.append(m.id)
        if not ids:
            return await e.edit("❌ چیزی پیدا نشد")
        await client(DeleteMessagesRequest(id=ids, revoke=True))
        await e.edit(f"✅ {len(ids)} پیام پاک شد")
    except Exception as ex:
        await e.edit(f"❌ {ex}")


# --- اطلاعات کامل چت ---

@client.on(events.NewMessage(outgoing=True, pattern=r'^چت$'))
async def chat_info(e):
    try:
        chat = await e.get_chat()
        title = getattr(chat, 'title', None) or getattr(chat, 'first_name', '-')
        typ = 'گروه' if getattr(e, 'is_group', False) else ('کانال' if getattr(e, 'is_channel', False) else 'خصوصی')
        await e.edit(f"📋 چت: {title}\n🆔 {e.chat_id}\n📂 نوع: {typ}")
    except Exception as ex:
        await e.edit(f"❌ {ex}")


# --- پاک کردن کل پیام‌های یک کاربر ---

@client.on(events.NewMessage(outgoing=True, pattern=r'^پاکسازی کاربر$'))
async def purge_user(e):
    if not e.reply_to_msg_id:
        return await e.edit("❌ روی پیام کاربر ریپلای کن")
    try:
        msg = await e.get_reply_message()
        user = await msg.get_sender()
        if not user:
            return await e.edit("❌ کاربر پیدا نشد")
        ids = []
        async for m in client.iter_messages(e.chat_id, from_user=user.id, limit=100):
            ids.append(m.id)
        if ids:
            await client(DeleteMessagesRequest(id=ids, revoke=True))
        await e.edit(f"✅ {len(ids)} پیام از {user.first_name or user.id} پاک شد")
    except Exception as ex:
        await e.edit(f"❌ {ex}")




# ==================== دستورات جدید ۲ ====================

# --- ارسال فوری بنر (متن) ---

@client.on(events.NewMessage(outgoing=True, pattern=r'^بنر\s+(.+)$'))
async def quick_banner(e):
    txt = e.pattern_match.group(1).strip()
    try:
        await client.send_message(e.chat_id, txt)
        await e.edit("✅ ارسال شد")
    except Exception as ex:
        await e.edit(f"❌ {ex}")


# --- تکرار متن N بار ---

@client.on(events.NewMessage(outgoing=True, pattern=r'^تکرار\s+(\d+)\s*\|\s*(.+)$'))
async def repeat_text(e):
    n = int(e.pattern_match.group(1))
    txt = e.pattern_match.group(2).strip()
    if n > 10:
        return await e.edit("❌ حداکثر ۱۰")
    for i in range(n):
        await client.send_message(e.chat_id, txt)
        await asyncio.sleep(1)
    await e.edit(f"✅ {n} بار تکرار شد")


# --- ارسال ساعت به چت ---

@client.on(events.NewMessage(outgoing=True, pattern=r'^ساعت بفرست$'))
async def send_clock(e):
    await client.send_message(e.chat_id, f"🕐 {now_time()}")
    await safe_edit(e, "✅ ساعت ارسال شد")


# --- کپی سریع به Saved با شماره ---

@client.on(events.NewMessage(outgoing=True, pattern=r'^کپی\s+(\d+)$'))
async def copy_n(e):
    n = int(e.pattern_match.group(1))
    if n > 20:
        return await e.edit("❌ حداکثر ۲۰")
    try:
        count = 0
        async for m in client.iter_messages(e.chat_id, limit=n + 1):
            if m.id == e.id:
                continue
            try:
                if m.media:
                    await client.send_file('me', m.media, caption=(m.text or "")[:1024])
                elif m.text:
                    await client.send_message('me', m.text)
                count += 1
            except Exception:
                pass
        await e.edit(f"✅ {count} پیام کپی شد")
    except Exception as ex:
        await e.edit(f"❌ {ex}")


# --- نمایش زمان دقیق ---

@client.on(events.NewMessage(outgoing=True, pattern=r'^زمان$'))
async def full_time(e):
    from datetime import datetime
    import pytz
    tz = pytz.timezone("Asia/Tehran")
    now = datetime.now(tz)
    await e.edit(f"🕐 {now.strftime('%H:%M:%S')}\n📅 {now.strftime('%Y/%m/%d')}")


# --- اطلاعات سرور ---

@client.on(events.NewMessage(outgoing=True, pattern=r'^سرور$'))
async def server_info(e):
    try:
        from samyarpy import version
        me = await client.get_me()
        txt = (
            "🖥 اطلاعات سرور\n\n"
            f"📚 nsplusthon: {version.__version__}\n"
            f"🐍 Python: 3.13\n"
            f"👤 کاربر: {me.first_name}\n"
            f"🆔 آیدی: {me.id}"
        )
        await e.edit(txt)
    except Exception as ex:
        await e.edit(f"❌ {ex}")


# --- شمارش پیام‌های چت ---

@client.on(events.NewMessage(outgoing=True, pattern=r'^شمارش$'))
async def count_msgs(e):
    try:
        count = 0
        async for _ in client.iter_messages(e.chat_id, limit=1000):
            count += 1
        await e.edit(f"📊 {count} پیام در این چت (تا ۱۰۰۰)")
    except Exception as ex:
        await e.edit(f"❌ {ex}")


# --- ذخیره چند پیام اخیر ---

@client.on(events.NewMessage(outgoing=True, pattern=r'^سیو\s+(\d+)$'))
async def save_n(e):
    n = int(e.pattern_match.group(1))
    if n > 20:
        return await e.edit("❌ حداکثر ۲۰")
    try:
        count = 0
        async for m in client.iter_messages(e.chat_id, limit=n + 1):
            if m.id == e.id:
                continue
            try:
                if m.media:
                    await client.send_file('me', m.media, caption=(m.text or "")[:1024])
                elif m.text:
                    await client.send_message('me', m.text)
                count += 1
            except Exception:
                pass
        await e.edit(f"✅ {count} پیام ذخیره شد")
    except Exception as ex:
        await e.edit(f"❌ {ex}")


# --- نمایش پروفایل کامل با ریپلای ---

@client.on(events.NewMessage(outgoing=True, pattern=r'^پروفایل$'))
async def profile_card(e):
    if not e.reply_to_msg_id:
        return await e.edit("❌ روی پیام کاربر ریپلای کن")
    try:
        msg = await e.get_reply_message()
        user = await msg.get_sender()
        if not user:
            return await e.edit("❌ پیدا نشد")
        full = await client(GetFullUserRequest(user.id))
        bio = getattr(full.full_user, "about", None) or "-"
        common = getattr(full.full_user, "common_chats_count", 0)
        txt = (
            f"👤 {user.first_name or ''} {user.last_name or ''}\n"
            f"🆔 `{user.id}`\n"
            f"📛 @{user.username if user.username else 'ندارد'}\n"
            f"📝 بیو: {bio}\n"
            f"👥 گروه‌های مشترک: {common}"
        )
        await e.edit(txt)
    except Exception as ex:
        await e.edit(f"❌ {ex}")


# --- تنظیم ساعت دلخواه ---

@client.on(events.NewMessage(outgoing=True, pattern=r'^تنظیم ساعت\s+(\d{1,2}):(\d{2})$'))
async def set_custom_time(e):
    hh = int(e.pattern_match.group(1))
    mm = int(e.pattern_match.group(2))
    if not (0 <= hh < 24 and 0 <= mm < 60):
        return await e.edit("❌ ساعت نامعتبر")
    db.set(OWNER_ID, "custom_time", f"{hh:02d}:{mm:02d}")
    await e.edit(f"✅ ساعت تنظیم شد: {hh:02d}:{mm:02d}")


# --- حذف تنظیم ساعت دلخواه ---

@client.on(events.NewMessage(outgoing=True, pattern=r'^حذف ساعت دلخواه$'))
async def del_custom_time(e):
    db.set(OWNER_ID, "custom_time", None)
    await e.edit("✅ حذف شد")


# --- اطلاعات خودت ---

@client.on(events.NewMessage(outgoing=True, pattern=r'^خودم$'))
async def myself(e):
    me = await client.get_me()
    await e.edit(
        f"👤 {me.first_name or ''} {me.last_name or ''}\n"
        f"🆔 `{me.id}`\n"
        f"📛 @{me.username if me.username else 'ندارد'}\n"
        f"📞 {getattr(me, 'phone', '-')}"
    )


# --- ساعت دلخواه (نمایش) ---

@client.on(events.NewMessage(outgoing=True, pattern=r'^ساعت دلخواه$'))
async def show_custom_time(e):
    t = db.get(OWNER_ID, "custom_time", None)
    if not t:
        return await e.edit("❌ تنظیم نشده")
    await e.edit(f"🕐 ساعت دلخواه: {t}")


# --- خالی کردن Saved Messages (10 پیام آخر) ---

@client.on(events.NewMessage(outgoing=True, pattern=r'^پاکسازی سیو$'))
async def purge_saved(e):
    try:
        ids = []
        async for m in client.iter_messages('me', limit=50):
            ids.append(m.id)
        if ids:
            await client(DeleteMessagesRequest(id=ids, revoke=True))
        await e.edit(f"✅ {len(ids)} پیام از Saved پاک شد")
    except Exception as ex:
        await e.edit(f"❌ {ex}")




# ==================== یادداشت ====================

@client.on(events.NewMessage(outgoing=True, pattern=r'^یادداشت\s+(.+)$'))
async def add_note(e):
    txt = e.pattern_match.group(1).strip()
    notes = db.get(OWNER_ID, "notes", [])
    notes.append(txt)
    db.set(OWNER_ID, "notes", notes)
    await e.edit(f"📝 یادداشت ذخیره شد (کد {len(notes)-1})")


@client.on(events.NewMessage(outgoing=True, pattern=r'^لیست یادداشت$'))
async def list_notes(e):
    notes = db.get(OWNER_ID, "notes", [])
    if not notes:
        return await e.edit("📭 خالی")
    lines = ["📝 یادداشت‌ها:\n"]
    for i, n in enumerate(notes):
        lines.append(f"{i}. {n[:50]}")
    await e.edit("\n".join(lines))


@client.on(events.NewMessage(outgoing=True, pattern=r'^حذف یادداشت\s+(\d+)$'))
async def del_note(e):
    idx = int(e.pattern_match.group(1))
    notes = db.get(OWNER_ID, "notes", [])
    if idx < 0 or idx >= len(notes):
        return await e.edit("❌ کد نامعتبر")
    notes.pop(idx)
    db.set(OWNER_ID, "notes", notes)
    await e.edit("✅ حذف شد")


@client.on(events.NewMessage(outgoing=True, pattern=r'^پاکسازی یادداشت$'))
async def clear_notes(e):
    db.set(OWNER_ID, "notes", [])
    await e.edit("✅ همه پاک شد")


# ==================== تگ ====================

@client.on(events.NewMessage(outgoing=True, pattern=r'^تگ\s+(\S+)$'))
async def add_tag(e):
    if not e.reply_to_msg_id:
        return await e.edit("❌ روی پیام ریپلای کن")
    name = e.pattern_match.group(1).strip()
    msg = await e.get_reply_message()
    tags = db.get(OWNER_ID, "tags", {})
    tags[name] = {"text": msg.text or "", "msg_id": msg.id, "chat_id": e.chat_id}
    db.set(OWNER_ID, "tags", tags)
    await e.edit(f"🏷 تگ «{name}» ذخیره شد")


@client.on(events.NewMessage(outgoing=True, pattern=r'^لیست تگ$'))
async def list_tags(e):
    tags = db.get(OWNER_ID, "tags", {})
    if not tags:
        return await e.edit("📭 خالی")
    await e.edit("🏷 تگ‌ها:\n" + "\n".join([f"• {k}" for k in tags]))


@client.on(events.NewMessage(outgoing=True, pattern=r'^حذف تگ\s+(\S+)$'))
async def del_tag(e):
    name = e.pattern_match.group(1).strip()
    tags = db.get(OWNER_ID, "tags", {})
    if name not in tags:
        return await e.edit("⚠️ پیدا نشد")
    del tags[name]
    db.set(OWNER_ID, "tags", tags)
    await e.edit("✅ حذف شد")


@client.on(events.NewMessage(outgoing=True))
async def send_tag(e):
    if not e.text or not e.text.startswith("#"):
        return
    tag_name = e.text[1:].strip()
    tags = db.get(OWNER_ID, "tags", {})
    if tag_name in tags:
        try:
            await e.edit(tags[tag_name]["text"])
        except Exception:
            pass


# ==================== آرشیو شخصی ====================

@client.on(events.NewMessage(outgoing=True, pattern=r'^تنظیم آرشیو\s+(.+)$'))
async def set_archive(e):
    target = e.pattern_match.group(1).strip()
    db.set(OWNER_ID, "archive_target", target)
    await e.edit(f"📦 آرشیو: {target}")


@client.on(events.NewMessage(outgoing=True, pattern=r'^آرشیو\s+(.+)$'))
async def archive_now(e):
    if not e.reply_to_msg_id:
        return await e.edit("❌ ریپلای کن")
    target = db.get(OWNER_ID, "archive_target", "me")
    try:
        msg = await e.get_reply_message()
        await client.send_message(target, msg)
        await e.edit("📦 آرشیو شد")
    except Exception as ex:
        await e.edit(f"❌ {ex}")


@client.on(events.NewMessage(outgoing=True, pattern=r'^ریست آرشیو$'))
async def reset_archive(e):
    db.set(OWNER_ID, "archive_target", "me")
    await e.edit("✅ آرشیو ریست شد به Saved")


# ==================== یادآوری ====================

@client.on(events.NewMessage(outgoing=True, pattern=r'^یادآوری\s+(\d+)\s*\|\s*(.+)$'))
async def set_reminder(e):
    sec = int(e.pattern_match.group(1))
    txt = e.pattern_match.group(2).strip()
    chat_id = e.chat_id
    code = int(time.time() * 1000) % 1000000
    reminders = db.get(OWNER_ID, "reminders", {})
    reminders[str(code)] = {"chat_id": chat_id, "text": txt, "sec": sec, "start": time.time()}
    db.set(OWNER_ID, "reminders", reminders)

    async def task():
        await asyncio.sleep(sec)
        try:
            await client.send_message(chat_id, f"🔔 یادآوری: {txt}")
        except Exception as ex:
            print("reminder err:", ex)
        rem = db.get(OWNER_ID, "reminders", {})
        rem.pop(str(code), None)
        db.set(OWNER_ID, "reminders", rem)

    asyncio.create_task(task())
    await e.edit(f"🔔 یادآوری {sec}ث | کد {code}")


@client.on(events.NewMessage(outgoing=True, pattern=r'^لیست یادآوری$'))
async def list_reminders(e):
    rem = db.get(OWNER_ID, "reminders", {})
    if not rem:
        return await e.edit("📭 خالی")
    lines = ["🔔 یادآوری‌ها:\n"]
    for k, v in rem.items():
        remain = max(0, int(v["sec"] - (time.time() - v["start"])))
        lines.append(f"• {k}: {remain}s → {v['text'][:30]}")
    await e.edit("\n".join(lines))


# ==================== نظرسنجی ====================

@client.on(events.NewMessage(outgoing=True, pattern=r'^نظرسنجی\s+(.+)\s*\|\s*(.+?)(?:\s*\|\s*(.+))?$'))
async def create_poll(e):
    question = e.pattern_match.group(1).strip()
    opts_raw = e.pattern_match.group(2).strip()
    extra = e.pattern_match.group(3)
    if extra:
        opts = [opts_raw, extra]
    else:
        opts = [x.strip() for x in opts_raw.split(",")]
    if len(opts) < 2:
        return await e.edit("❌ حداقل ۲ گزینه. مثال: نظرسنجی سوال؟ | گزینه1 , گزینه2")
    try:
        from samyarpy.tl.functions.messages import SendMediaRequest
        from samyarpy.tl.types import (
            InputMediaPoll, Poll, PollAnswer, TextWithEntities,
            InputPeerSelf,
        )
        answers = [PollAnswer(text=TextWithEntities(text=o, entities=[]), option=bytes([i])) for i, o in enumerate(opts)]
        poll = Poll(id=0, question=TextWithEntities(text=question, entities=[]), answers=answers, quiz=False, public_voters=True, multiple_choice=False)
        await client(SendMediaRequest(
            peer=e.chat_id,
            media=InputMediaPoll(poll=poll),
            message="",
            random_id=int(time.time()*1000) % (2**31),
        ))
        try:
            await e.delete()
        except Exception:
            pass
    except Exception as ex:
        await e.edit(f"❌ {ex}")


# ==================== QR و بارکد ====================

@client.on(events.NewMessage(outgoing=True, pattern=r'^ساخت QR\s+(.+)$'))
async def make_qr(e):
    txt = e.pattern_match.group(1).strip()
    try:
        import qrcode
        from io import BytesIO
        qr = qrcode.make(txt)
        buf = BytesIO()
        qr.save(buf, format="PNG")
        buf.seek(0)
        buf.name = "qr.png"
        await client.send_file(e.chat_id, buf, caption=f"QR: {txt}")
        try:
            await e.delete()
        except Exception:
            pass
    except ImportError:
        await e.edit("❌ نصب: pip install qrcode pillow")
    except Exception as ex:
        await e.edit(f"❌ {ex}")


# ==================== OCR ====================

@client.on(events.NewMessage(outgoing=True, pattern=r'^OCR$'))
async def do_ocr(e):
    if not e.reply_to_msg_id:
        return await e.edit("❌ روی عکس ریپلای کن")
    try:
        from PIL import Image
        import pytesseract
        msg = await e.get_reply_message()
        if not msg.photo:
            return await e.edit("❌ عکس نیست")
        path = await msg.download_media()
        text = pytesseract.image_to_string(Image.open(path), lang="fas+eng")
        await e.edit(f"📄 متن استخراج‌شده:\n{text[:3000] or '(خالی)'}")
    except ImportError:
        await e.edit("❌ نصب: pip install pytesseract pillow\n(و tesseract-ocr)")
    except Exception as ex:
        await e.edit(f"❌ {ex}")


# ==================== ساخت استیکر ====================

@client.on(events.NewMessage(outgoing=True, pattern=r'^ساخت استیکر$'))
async def make_sticker(e):
    if not e.reply_to_msg_id:
        return await e.edit("❌ روی عکس ریپلای کن")
    try:
        msg = await e.get_reply_message()
        if not msg.photo:
            return await e.edit("❌ عکس نیست")
        path = await msg.download_media()
        from PIL import Image
        img = Image.open(path).convert("RGBA")
        img.thumbnail((512, 512))
        out = "/tmp/sticker.webp"
        img.save(out, "WEBP")
        await client.send_file(e.chat_id, out, force_document=False)
        try:
            await e.delete()
        except Exception:
            pass
    except ImportError:
        await e.edit("❌ نصب: pip install pillow")
    except Exception as ex:
        await e.edit(f"❌ {ex}")


# ==================== قیمت ====================

@client.on(events.NewMessage(outgoing=True, pattern=r'^قیمت طلا و دلار$'))
async def price_combined(e):
    try:
        import aiohttp
        async with aiohttp.ClientSession() as s:
            async with s.get("https://api.exchangerate-api.com/v4/latest/USD") as r:
                data = await r.json()
                irr = data["rates"].get("IRR", 0)
                await e.edit(f"💵 دلار: {irr:,.0f} ریال\n🥇 برای طلا API جداگانه لازم است")
    except Exception as ex:
        await e.edit(f"❌ {ex}")


# ==================== بنر زمان‌دار ====================

@client.on(events.NewMessage(outgoing=True, pattern=r'^زمان ارسال بنر\s+(\d{1,2}):(\d{2})$'))
async def set_banner_time(e):
    hh = int(e.pattern_match.group(1))
    mm = int(e.pattern_match.group(2))
    if not (0 <= hh < 24 and 0 <= mm < 60):
        return await e.edit("❌ زمان نامعتبر")
    db.set(OWNER_ID, "banner_time", f"{hh:02d}:{mm:02d}")
    db.set(OWNER_ID, "banner_loop", True)
    await e.edit(f"✅ هر روز ساعت {hh:02d}:{mm:02d} بنر ارسال می‌شه")


@client.on(events.NewMessage(outgoing=True, pattern=r'^حذف زمان بنر$'))
async def del_banner_time(e):
    db.set(OWNER_ID, "banner_time", None)
    db.set(OWNER_ID, "banner_loop", False)
    await e.edit("✅ حذف شد")


async def banner_loop():
    while True:
        try:
            btime = db.get(OWNER_ID, "banner_time", None)
            if btime and db.get(OWNER_ID, "banner_loop", False) and self_on():
                t = now_time()
                if t == btime:
                    banners = db.get(OWNER_ID, "banners", [])
                    for b in banners:
                        try:
                            await client.send_message(OWNER_ID, b.get("text", ""))
                        except Exception:
                            pass
                    await asyncio.sleep(61)
        except Exception as ex:
            print("banner loop err:", ex)
        await asyncio.sleep(30)


# ==================== تقویم ====================

@client.on(events.NewMessage(outgoing=True, pattern=r'^تقویم$'))
async def calendar_cmd(e):
    try:
        import jdatetime
        now = jdatetime.datetime.now()
        month = now.month
        year = now.year
        days_in_month = jdatetime.date.j_days_in_month[month-1]
        if month <= 6:
            days_in_month = 31
        elif month <= 11:
            days_in_month = 30
        else:
            days_in_month = 30
        lines = [f"📅 {now.strftime('%B %Y')}\n"]
        # ردیف روزها
        row = "  ".join([f"{d:2d}" for d in range(1, days_in_month+1)])
        # ساده: فقط لیست روزها
        cols = 7
        for i in range(1, days_in_month+1):
            lines.append(f"{i:2d}",)
        await e.edit(f"📅 امروز: {now.strftime('%Y/%m/%d')}")
    except ImportError:
        await e.edit("❌ pip install jdatetime")
    except Exception as ex:
        await e.edit(f"❌ {ex}")




# ==================== اکشن‌های فیک ====================

def _action_class(name):
    from samyarpy.tl import types
    return getattr(types, name, None)


@client.on(events.NewMessage(outgoing=True, pattern=r'^(ریکورد ویدیو|ریکورد ویس|ارسال عکس|ارسال فایل|ارسال فیلم|تایپ) (روشن|خاموش)$'))
async def toggle_action(e):
    action_fa = e.pattern_match.group(1)
    on = e.pattern_match.group(2) == "روشن"
    mapping = {
        "ریکورد ویدیو": "SendMessageRecordVideoAction",
        "ریکورد ویس": "SendMessageRecordAudioAction",
        "ارسال عکس": "SendMessageUploadPhotoAction",
        "ارسال فایل": "SendMessageUploadDocumentAction",
        "ارسال فیلم": "SendMessageUploadVideoAction",
        "تایپ": "SendMessageTypingAction",
    }
    cls = mapping.get(action_fa)
    if on:
        db.set(OWNER_ID, f"action_{cls}", True)
        asyncio.create_task(_action_loop(e.chat_id, cls))
        await e.edit(f"✅ {action_fa} روشن")
    else:
        db.set(OWNER_ID, f"action_{cls}", False)
        await e.edit(f"✅ {action_fa} خاموش")


async def _action_loop(chat_id, cls_name):
    from samyarpy.tl.functions.messages import SetTypingRequest
    from samyarpy.tl import types as _t
    cls = getattr(_t, cls_name, None)
    if cls is None:
        return
    while db.get(OWNER_ID, f"action_{cls_name}", False):
        try:
            await client(SetTypingRequest(peer=chat_id, action=cls()))
        except Exception:
            pass
        await asyncio.sleep(4)


@client.on(events.NewMessage(outgoing=True, pattern=r'^ادیت تایپ (روشن|خاموش)$'))
async def toggle_edit_typing(e):
    db.set(OWNER_ID, "edit_typing", e.pattern_match.group(1) == "روشن")
    await e.edit(f"✅ ادیت تایپ {e.pattern_match.group(1)}")


# ==================== ری‌اکشن پیشرفته ====================

@client.on(events.NewMessage(outgoing=True, pattern=r'^ری‌اکشن روشن اینجا$'))
async def react_here(e):
    chats = db.get(OWNER_ID, "react_chats", [])
    if e.chat_id not in chats:
        chats.append(e.chat_id)
        db.set(OWNER_ID, "react_chats", chats)
    await e.edit("✅ ری‌اکشن در این چت روشن")


@client.on(events.NewMessage(outgoing=True, pattern=r'^ری‌اکشن خاموش اینجا$'))
async def react_here_off(e):
    chats = db.get(OWNER_ID, "react_chats", [])
    if e.chat_id in chats:
        chats.remove(e.chat_id)
        db.set(OWNER_ID, "react_chats", chats)
    await e.edit("✅ ری‌اکشن در این چت خاموش")


@client.on(events.NewMessage(outgoing=True, pattern=r'^پاکسازی ری‌اکشن$'))
async def clear_reactions(e):
    db.set(OWNER_ID, "react_chats", [])
    db.set(OWNER_ID, "reaction_on", False)
    await e.edit("✅ پاک شد")


# ==================== محافظ پیوی ====================

@client.on(events.NewMessage(outgoing=True, pattern=r'^محافظ پیوی (روشن|خاموش)$'))
async def toggle_pv_protect(e):
    db.set(OWNER_ID, "pv_protect", e.pattern_match.group(1) == "روشن")
    await e.edit(f"✅ محافظ پیوی {e.pattern_match.group(1)}")


@client.on(events.NewMessage(incoming=True))
async def pv_protect(e):
    if not db.get(OWNER_ID, "pv_protect", False) or not self_on():
        return
    if not getattr(e, 'is_private', False):
        return
    if e.sender_id == OWNER_ID:
        return
    blocked = db.get(OWNER_ID, "blocked_pv", [])
    if e.sender_id in blocked:
        try:
            await e.delete()
        except Exception:
            pass


# ==================== ذخیره تگ روشن/خاموش ====================

@client.on(events.NewMessage(outgoing=True, pattern=r'^ذخیره تگ (روشن|خاموش)$'))
async def toggle_save_tag(e):
    db.set(OWNER_ID, "save_tag", e.pattern_match.group(1) == "روشن")
    await e.edit(f"✅ ذخیره تگ {e.pattern_match.group(1)}")


@client.on(events.NewMessage(incoming=True))
async def auto_save_tag(e):
    if not db.get(OWNER_ID, "save_tag", False) or not self_on():
        return
    if e.mentioned:
        try:
            await client.forward_messages('me', e)
        except Exception:
            pass


# ==================== ساعت گروه ====================

@client.on(events.NewMessage(outgoing=True, pattern=r'^ساعت گروه (روشن|خاموش)$'))
async def toggle_group_clock(e):
    db.set(OWNER_ID, "group_clock", e.pattern_match.group(1) == "روشن")
    await e.edit(f"✅ ساعت گروه {e.pattern_match.group(1)}")


# ==================== اشتراک پیشرفته ====================

@client.on(events.NewMessage(outgoing=True, pattern=r'^قفل اشتراک$'))
async def lock_sub(e):
    if e.sender_id != OWNER_ID:
        return await e.edit("❌ فقط مالک")
    db.set(OWNER_ID, "sub_locked", True)
    await e.edit("🔒 اشتراک قفل شد")


@client.on(events.NewMessage(outgoing=True, pattern=r'^پایان اشتراک$'))
async def end_sub(e):
    if e.sender_id != OWNER_ID:
        return await e.edit("❌ فقط مالک")
    db.set(OWNER_ID, "sub_locked", False)
    db.set(OWNER_ID, "subscription_exp", 0)
    await e.edit("✅ اشتراک پایان یافت")


@client.on(events.NewMessage(outgoing=True, pattern=r'^اشتراک (\d+)$'))
async def set_sub(e):
    if e.sender_id != OWNER_ID:
        return await e.edit("❌ فقط مالک")
    days = int(e.pattern_match.group(1))
    db.set(OWNER_ID, "subscription_exp", time.time() + days*86400)
    await e.edit(f"✅ اشتراک {days} روزه فعال شد")


# ==================== مدیریت گروه ====================

@client.on(events.NewMessage(outgoing=True, pattern=r'^بن$'))
async def ban_user(e):
    if not e.reply_to_msg_id:
        return await e.edit("❌ ریپلای کن")
    try:
        from samyarpy.tl.functions.channels import EditBannedRequest
        from samyarpy.tl.types import ChatBannedRights
        msg = await e.get_reply_message()
        user = await msg.get_sender()
        await client(EditBannedRequest(
            channel=e.chat_id, participant=user.id,
            banned_rights=ChatBannedRights(until_date=None, view_messages=True)
        ))
        await e.edit(f"🚫 {user.first_name or user.id} بن شد")
    except Exception as ex:
        await e.edit(f"❌ {ex}")


@client.on(events.NewMessage(outgoing=True, pattern=r'^آنبن$'))
async def unban_user(e):
    if not e.reply_to_msg_id:
        return await e.edit("❌ ریپلای کن")
    try:
        from samyarpy.tl.functions.channels import EditBannedRequest
        from samyarpy.tl.types import ChatBannedRights
        msg = await e.get_reply_message()
        user = await msg.get_sender()
        await client(EditBannedRequest(
            channel=e.chat_id, participant=user.id,
            banned_rights=ChatBannedRights(until_date=None)
        ))
        await e.edit("✅ آنبن شد")
    except Exception as ex:
        await e.edit(f"❌ {ex}")


@client.on(events.NewMessage(outgoing=True, pattern=r'^سکوت$'))
async def mute_user(e):
    if not e.reply_to_msg_id:
        return await e.edit("❌ ریپلای کن")
    try:
        from samyarpy.tl.functions.channels import EditBannedRequest
        from samyarpy.tl.types import ChatBannedRights
        msg = await e.get_reply_message()
        user = await msg.get_sender()
        await client(EditBannedRequest(
            channel=e.chat_id, participant=user.id,
            banned_rights=ChatBannedRights(until_date=None, send_messages=True)
        ))
        await e.edit("🔇 سکوت شد")
    except Exception as ex:
        await e.edit(f"❌ {ex}")


@client.on(events.NewMessage(outgoing=True, pattern=r'^حذف سکوت$'))
async def unmute_user(e):
    if not e.reply_to_msg_id:
        return await e.edit("❌ ریپلای کن")
    try:
        from samyarpy.tl.functions.channels import EditBannedRequest
        from samyarpy.tl.types import ChatBannedRights
        msg = await e.get_reply_message()
        user = await msg.get_sender()
        await client(EditBannedRequest(
            channel=e.chat_id, participant=user.id,
            banned_rights=ChatBannedRights(until_date=None)
        ))
        await e.edit("🔊 سکوت برداشته شد")
    except Exception as ex:
        await e.edit(f"❌ {ex}")


@client.on(events.NewMessage(outgoing=True, pattern=r'^تنظیم اسم گروه\s+(.+)$'))
async def set_group_title(e):
    try:
        from samyarpy.tl.functions.channels import EditTitleRequest
        await client(EditTitleRequest(channel=e.chat_id, title=e.pattern_match.group(1).strip()))
        await e.edit("✅ اسم گروه تنظیم شد")
    except Exception as ex:
        await e.edit(f"❌ {ex}")


@client.on(events.NewMessage(outgoing=True, pattern=r'^تنظیم بیو گروه\s+(.+)$'))
async def set_group_bio(e):
    try:
        from samyarpy.tl.functions.messages import EditChatAboutRequest
        await client(EditChatAboutRequest(peer=e.chat_id, about=e.pattern_match.group(1).strip()[:255]))
        await e.edit("✅ بیو گروه تنظیم شد")
    except Exception as ex:
        await e.edit(f"❌ {ex}")


# ==================== دستورات انگلیسی ====================

@client.on(events.NewMessage(outgoing=True, pattern=r'^(help|commands)$'))
async def help_en(e):
    await e.edit("📖 Use Persian commands. Type «راهنما» for full list.")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(on|enable)$'))
async def on_en(e):
    db.set(OWNER_ID, "self_on", True)
    await e.edit("✅ Selfbot ON")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(off|disable)$'))
async def off_en(e):
    db.set(OWNER_ID, "self_on", False)
    await e.edit("❌ Selfbot OFF")


@client.on(events.NewMessage(outgoing=True, pattern=r'^ping$'))
async def ping_en(e):
    t = time.time()
    m = await e.edit("⏳")
    await safe_edit(m, f"🏓 Pong! {round((time.time()-t)*1000)}ms")


@client.on(events.NewMessage(outgoing=True, pattern=r'^version$'))
async def version_en(e):
    await e.edit("📦 Selfbot v1.0 | nsplusthon")


@client.on(events.NewMessage(outgoing=True, pattern=r'^(creator|dev)$'))
async def creator_en(e):
    await e.edit(f"👤 Creator: {OWNER_ID}")




# ==================== شکل و حرف و علامت ====================

SHAPES = [
    lambda s: s,
    lambda s: s.replace("ا", "آ").replace("ی", "ي"),
    lambda s: s.translate(str.maketrans("ابپتثجچحخدذرزژسشصضطظعغفقکگلمنوهی", "ٱﺏپتثجچحخدذرزژسشصضطظعغفقکگلمنوهی")),
    lambda s: s,
    lambda s: s,
    lambda s: s,
    lambda s: s,
    lambda s: s,
]


@client.on(events.NewMessage(outgoing=True, pattern=r'^تنظیم شکل\s+(\d+)$'))
async def set_shape(e):
    n = int(e.pattern_match.group(1))
    db.set(OWNER_ID, "shape", n)
    await e.edit(f"✅ شکل {n}")


@client.on(events.NewMessage(outgoing=True, pattern=r'^تنظیم شکل خاموش$'))
async def off_shape(e):
    db.set(OWNER_ID, "shape", 0)
    await e.edit("✅ خاموش")


@client.on(events.NewMessage(outgoing=True, pattern=r'^راهنمای شکل$'))
async def help_shape(e):
    await e.edit("🔤 شکل‌ها: ۱-۸ (پیش‌فرض) — بیشتر در دست توسعه")


@client.on(events.NewMessage(outgoing=True, pattern=r'^تنظیم حرف\s+(\d+)$'))
async def set_letter(e):
    db.set(OWNER_ID, "letter_style", int(e.pattern_match.group(1)))
    await e.edit(f"✅ حرف {e.pattern_match.group(1)}")


@client.on(events.NewMessage(outgoing=True, pattern=r'^تنظیم حرف خاموش$'))
async def off_letter(e):
    db.set(OWNER_ID, "letter_style", 0)
    await e.edit("✅ خاموش")


@client.on(events.NewMessage(outgoing=True, pattern=r'^تنظیم علامت\s+(\d+)$'))
async def set_mark(e):
    db.set(OWNER_ID, "mark", int(e.pattern_match.group(1)))
    await e.edit(f"✅ علامت {e.pattern_match.group(1)}")


@client.on(events.NewMessage(outgoing=True, pattern=r'^تنظیم علامت خاموش$'))
async def off_mark(e):
    db.set(OWNER_ID, "mark", 0)
    await e.edit("✅ خاموش")


MARKS = {
    1: ("✨", "✨"),
    2: ("⭐", "⭐"),
    3: ("🔥", "🔥"),
    4: ("💫", "💫"),
    5: ("•", "•"),
    6: ("▪", "▪"),
    7: ("═", "═"),
    8: ("◈", "◈"),
    9: ("❃", "❃"),
}


# ==================== متن استایل ====================

@client.on(events.NewMessage(outgoing=True, pattern=r'^تنظیم متن (بولد|ایتالیک|زیرخط|خط خورده|اسپویلر|مونو|نقل قول)$'))
async def set_text_style(e):
    db.set(OWNER_ID, "text_style", e.pattern_match.group(1))
    await e.edit(f"✅ استایل: {e.pattern_match.group(1)}")


@client.on(events.NewMessage(outgoing=True, pattern=r'^تنظیم متن خاموش$'))
async def off_text_style(e):
    db.set(OWNER_ID, "text_style", None)
    await e.edit("✅ استایل متن خاموش")


# ==================== قیمت‌ها ====================

@client.on(events.NewMessage(outgoing=True, pattern=r'^قیمت سکه$'))
async def price_coin(e):
    await e.edit("🥇 قیمت سکه: (نیاز به API)")


@client.on(events.NewMessage(outgoing=True, pattern=r'^قیمت طلای 18 عیار$'))
async def price_gold18(e):
    await e.edit("🥇 طلای ۱۸ عیار: (نیاز به API)")


# ==================== تقویم ====================

@client.on(events.NewMessage(outgoing=True, pattern=r'^تقویم شمسی$'))
async def calendar_full(e):
    try:
        import jdatetime
        now = jdatetime.datetime.now()
        await e.edit(f"📅 امروز: {now.strftime('%A %d %B %Y')}")
    except ImportError:
        await e.edit("❌ pip install jdatetime")


# ==================== نشست‌ها و امنیت ====================

@client.on(events.NewMessage(outgoing=True, pattern=r'^نشست ها$'))
async def active_sessions(e):
    try:
        from samyarpy.tl.functions.account import GetAuthorizationsRequest
        r = await client(GetAuthorizationsRequest())
        lines = ["🔐 نشست‌های فعال:\n"]
        for a in r.authorizations[:10]:
            lines.append(f"• {a.device_model} | {a.country} | {'✅' if a.current else '⚪'}")
        await e.edit("\n".join(lines))
    except Exception as ex:
        await e.edit(f"❌ {ex}")


@client.on(events.NewMessage(outgoing=True, pattern=r'^چک لیست امنیت$'))
async def security_check(e):
    await e.edit(
        "🔐 چک‌لیست امنیت:\n\n"
        "1. تایید دو مرحله‌ای رو فعال کن\n"
        "2. نشست‌های ناشناس رو ببند\n"
        "3. رمز قوی بذار\n"
        "4. از نشست ها استفاده کن"
    )


# ==================== ساخت زیپ ====================

@client.on(events.NewMessage(outgoing=True, pattern=r'^ساخت زیپ$'))
async def make_zip(e):
    if not e.reply_to_msg_id:
        return await e.edit("❌ ریپلای کن")
    try:
        import zipfile
        msg = await e.get_reply_message()
        path = await msg.download_media()
        if not path:
            return await e.edit("❌ فایل نیست")
        zip_path = path + ".zip"
        with zipfile.ZipFile(zip_path, "w", zipfile.ZIP_DEFLATED) as z:
            z.write(path)
        await client.send_file(e.chat_id, zip_path)
        try:
            await e.delete()
        except Exception:
            pass
    except Exception as ex:
        await e.edit(f"❌ {ex}")


# ==================== جستجو آرشیو ====================

@client.on(events.NewMessage(outgoing=True, pattern=r'^جستجو آرشیو\s+(.+)$'))
async def search_archive(e):
    q = e.pattern_match.group(1).strip()
    try:
        results = []
        async for m in client.iter_messages('me', search=q, limit=10):
            if m.text:
                results.append(f"• {m.text[:60]}")
        if not results:
            return await e.edit(f"❌ «{q}» پیدا نشد")
        await e.edit(f"🔍 نتایج برای «{q}»:\n\n" + "\n".join(results))
    except Exception as ex:
        await e.edit(f"❌ {ex}")


# ==================== پاکسازی چت با تایید ====================

@client.on(events.NewMessage(outgoing=True, pattern=r'^پاکسازی کل$'))
async def clean_all(e):
    await e.edit("⚠️ برای تایید بنویس: پاکسازی کل تایید")


@client.on(events.NewMessage(outgoing=True, pattern=r'^پاکسازی کل تایید$'))
async def clean_all_confirm(e):
    await e.edit("⏳ در حال پاکسازی...")
    try:
        count = 0
        async for d in client.iter_dialogs():
            try:
                await client.delete_dialog(d.id)
                count += 1
            except Exception:
                pass
        await safe_edit(e, f"✅ {count} چت پاک شد")
    except Exception as ex:
        await safe_edit(e, f"❌ {ex}")


@client.on(events.NewMessage(outgoing=True, pattern=r'^پاکسازی گپ ها تایید$'))
async def clean_groups_confirm(e):
    try:
        count = 0
        async for d in client.iter_dialogs():
            if d.is_group:
                try:
                    await client.delete_dialog(d.id)
                    count += 1
                except Exception:
                    pass
        await e.edit(f"✅ {count} گروه پاک شد")
    except Exception as ex:
        await e.edit(f"❌ {ex}")


@client.on(events.NewMessage(outgoing=True, pattern=r'^پاکسازی چنل ها تایید$'))
async def clean_channels_confirm(e):
    try:
        count = 0
        async for d in client.iter_dialogs():
            if d.is_channel and not d.is_group:
                try:
                    await client.delete_dialog(d.id)
                    count += 1
                except Exception:
                    pass
        await e.edit(f"✅ {count} کانال پاک شد")
    except Exception as ex:
        await e.edit(f"❌ {ex}")


@client.on(events.NewMessage(outgoing=True, pattern=r'^پاکسازی پیوی ها تایید$'))
async def clean_pvs_confirm(e):
    try:
        count = 0
        async for d in client.iter_dialogs():
            if d.is_user and not getattr(d.entity, 'bot', False):
                try:
                    await client.delete_dialog(d.id)
                    count += 1
                except Exception:
                    pass
        await e.edit(f"✅ {count} پیوی پاک شد")
    except Exception as ex:
        await e.edit(f"❌ {ex}")


# ==================== تعداد کل پیامم ====================

@client.on(events.NewMessage(outgoing=True, pattern=r'^تعداد کل پیامم$'))
async def total_msgs(e):
    try:
        total = 0
        async for d in client.iter_dialogs():
            async for m in client.iter_messages(d.id, limit=100):
                if m.out:
                    total += 1
        await e.edit(f"📊 تعداد کل پیام‌های تو (تخمینی): {total}")
    except Exception as ex:
        await e.edit(f"❌ {ex}")


# ==================== ورژن ====================

@client.on(events.NewMessage(outgoing=True, pattern=r'^ورژن$'))
async def version_fa(e):
    await e.edit("📦 نسخه: v1.0 | سلف سروش پلاس")


@client.on(events.NewMessage(outgoing=True, pattern=r'^سازنده$'))
async def creator_fa(e):
    await e.edit(f"👤 مالک: {OWNER_ID}")


# ==================== لغو ====================

@client.on(events.NewMessage(outgoing=True, pattern=r'^لغو$'))
async def cancel_cmd(e):
    await e.edit("✅ لغو شد")




# ==================== ساخت گیف ====================

@client.on(events.NewMessage(outgoing=True, pattern=r'^ساخت گیف$'))
async def make_gif(e):
    if not e.reply_to_msg_id:
        return await e.edit("❌ روی ویدیو/عکس ریپلای کن")
    try:
        msg = await e.get_reply_message()
        path = await msg.download_media()
        if not path:
            return await e.edit("❌ فایل نیست")
        await client.send_file(e.chat_id, path, force_document=False)
        try:
            await e.delete()
        except Exception:
            pass
    except Exception as ex:
        await e.edit(f"❌ {ex}")


# ==================== ساخت ویس ====================

@client.on(events.NewMessage(outgoing=True, pattern=r'^ساخت ویس$'))
async def make_voice(e):
    if not e.reply_to_msg_id:
        return await e.edit("❌ روی ویس/آهنگ/ویدیو ریپلای کن")
    try:
        msg = await e.get_reply_message()
        path = await msg.download_media()
        if not path:
            return await e.edit("❌ فایل نیست")
        await client.send_file(e.chat_id, path, voice_note=True)
        try:
            await e.delete()
        except Exception:
            pass
    except Exception as ex:
        await e.edit(f"❌ {ex}")


# ==================== ساخت ویدیو گرد ====================

@client.on(events.NewMessage(outgoing=True, pattern=r'^ساخت ویدیو گرد$'))
async def make_round_video(e):
    if not e.reply_to_msg_id:
        return await e.edit("❌ روی ویدیو ریپلای کن")
    try:
        msg = await e.get_reply_message()
        path = await msg.download_media()
        if not path:
            return await e.edit("❌ فایل نیست")
        await client.send_file(e.chat_id, path, video_note=True)
        try:
            await e.delete()
        except Exception:
            pass
    except Exception as ex:
        await e.edit(f"❌ {ex}")


# ==================== ساخت بارکد ====================

@client.on(events.NewMessage(outgoing=True, pattern=r'^ساخت بارکد\s+(.+)$'))
async def make_barcode(e):
    txt = e.pattern_match.group(1).strip()
    try:
        from barcode import EAN13
        from barcode.writer import ImageWriter
        code = ''.join(c for c in txt if c.isdigit())
        if len(code) < 12:
            code = code.ljust(12, '0')
        code = code[:12]
        path = f"/tmp/barcode_{int(time.time())}"
        EAN13(code, writer=ImageWriter()).save(path)
        await client.send_file(e.chat_id, path + ".png", caption=f"بارکد: {code}")
        try:
            await e.delete()
        except Exception:
            pass
    except ImportError:
        await e.edit("❌ pip install python-barcode pillow")
    except Exception as ex:
        await e.edit(f"❌ {ex}")


# ==================== فوروارد/الصاق ====================

@client.on(events.NewMessage(outgoing=True, pattern=r'^فوروارد\s+@(\w+)$'))
async def do_forward(e):
    if not e.reply_to_msg_id:
        return await e.edit("❌ ریپلای کن")
    try:
        msg = await e.get_reply_message()
        await client.forward_messages(e.pattern_match.group(1), msg)
        await e.edit("✅ فوروارد شد")
    except Exception as ex:
        await e.edit(f"❌ {ex}")


@client.on(events.NewMessage(outgoing=True, pattern=r'^الصاق\s+(.+)$'))
async def do_paste(e):
    txt = e.pattern_match.group(1).strip()
    try:
        from samyarpy.tl.functions.contacts import GetContactsRequest
        targets = []
        r = await client(GetContactsRequest(hash=0))
        for u in r.users[:20]:
            try:
                await client.send_message(u.id, txt)
                targets.append(u.first_name or str(u.id))
                await asyncio.sleep(2)
            except Exception:
                pass
        await e.edit(f"✅ به {len(targets)} نفر ارسال شد")
    except Exception as ex:
        await e.edit(f"❌ {ex}")


# ==================== نجوا پیشرفته ====================

@client.on(events.NewMessage(outgoing=True, pattern=r'^نجوا\s+@(\w+)\s*&\s*(\d+)\s*\|\s*(.+)$'))
async def whisper_with_timer(e):
    uname = e.pattern_match.group(1)
    sec = int(e.pattern_match.group(2))
    txt = e.pattern_match.group(3).strip()
    try:
        msg = await client.send_message(uname, f"🤫 {txt}")
        await e.edit(f"✅ نجوا با حذف بعد {sec} ثانیه")
        async def del_task():
            await asyncio.sleep(sec)
            try:
                await client(DeleteMessagesRequest(id=[msg.id], revoke=True))
            except Exception:
                pass
        asyncio.create_task(del_task())
    except Exception as ex:
        await e.edit(f"❌ {ex}")


# ==================== پروفایل متغیر ====================

@client.on(events.NewMessage(outgoing=True, pattern=r'^تنظیم پروف متغیر$'))
async def add_variable_profile(e):
    if not e.reply_to_msg_id:
        return await e.edit("❌ روی عکس ریپلای کن")
    try:
        msg = await e.get_reply_message()
        if not msg.photo:
            return await e.edit("❌ عکس نیست")
        profiles = db.get(OWNER_ID, "variable_profiles", [])
        profiles.append({"msg_id": msg.id, "chat_id": e.chat_id})
        db.set(OWNER_ID, "variable_profiles", profiles)
        await e.edit(f"✅ پروفایل {len(profiles)} ذخیره شد")
    except Exception as ex:
        await e.edit(f"❌ {ex}")


@client.on(events.NewMessage(outgoing=True, pattern=r'^پروفایل متحرک (روشن|خاموش)$'))
async def toggle_variable_profile(e):
    on = e.pattern_match.group(1) == "روشن"
    db.set(OWNER_ID, "variable_profile_on", on)
    if on:
        asyncio.create_task(_variable_profile_loop())
    await e.edit(f"✅ پروفایل متحرک {e.pattern_match.group(1)}")


async def _variable_profile_loop():
    while db.get(OWNER_ID, "variable_profile_on", False):
        profiles = db.get(OWNER_ID, "variable_profiles", [])
        if profiles:
            import random
            p = random.choice(profiles)
            try:
                msg = await client.get_messages(p["chat_id"], ids=p["msg_id"])
                if msg and msg.photo:
                    path = await msg.download_media()
                    await client(UpdateProfileRequest(first_name=db.get(OWNER_ID, "firstname", "")))
            except Exception as ex:
                print("var prof err:", ex)
        await asyncio.sleep(600)


@client.on(events.NewMessage(outgoing=True, pattern=r'^لیست پروف متغیر$'))
async def list_variable_profiles(e):
    profiles = db.get(OWNER_ID, "variable_profiles", [])
    if not profiles:
        return await e.edit("📭 خالی")
    await e.edit(f"📋 {len(profiles)} پروفایل ذخیره شده")


# ==================== اسکی دائم کانال ====================

@client.on(events.NewMessage(outgoing=True, pattern=r'^اسکی دائم کانال\s+@(\w+)\s+به\s+@(\w+)$'))
async def permanent_copy_channel(e):
    src = e.pattern_match.group(1)
    dst = e.pattern_match.group(2)
    db.set(OWNER_ID, "copy_channel_src", src)
    db.set(OWNER_ID, "copy_channel_dst", dst)
    db.set(OWNER_ID, "copy_channel_loop", True)
    asyncio.create_task(_copy_channel_loop())
    await e.edit(f"✅ اسکی دائم از @{src} به @{dst}")


async def _copy_channel_loop():
    last_id = db.get(OWNER_ID, "copy_channel_last_id", 0)
    while db.get(OWNER_ID, "copy_channel_loop", False):
        try:
            src = db.get(OWNER_ID, "copy_channel_src")
            dst = db.get(OWNER_ID, "copy_channel_dst")
            if not src or not dst:
                break
            async for m in client.iter_messages(src, min_id=last_id, limit=5):
                if m.text or m.media:
                    try:
                        await client.send_message(dst, m, caption=(m.text or "")[:1024])
                        last_id = m.id
                        db.set(OWNER_ID, "copy_channel_last_id", last_id)
                    except Exception:
                        pass
                await asyncio.sleep(3)
        except Exception as ex:
            print("copy channel err:", ex)
        await asyncio.sleep(60)


# ==================== تبچی/بنر کامل ====================

@client.on(events.NewMessage(outgoing=True, pattern=r'^ثبت بنر کامل$'))
async def add_banner_full(e):
    if not e.reply_to_msg_id:
        return await e.edit("❌ ریپلای کن")
    msg = await e.get_reply_message()
    banners = db.get(OWNER_ID, "banners_full", [])
    banners.append({"msg_id": msg.id, "chat_id": e.chat_id, "text": msg.text or ""})
    db.set(OWNER_ID, "banners_full", banners)
    await e.edit(f"✅ بنر {len(banners)-1} ثبت شد")


@client.on(events.NewMessage(outgoing=True, pattern=r'^ارسال بنر کامل\s+(\d+)$'))
async def send_banner_full(e):
    idx = int(e.pattern_match.group(1))
    banners = db.get(OWNER_ID, "banners_full", [])
    if idx < 0 or idx >= len(banners):
        return await e.edit("❌ کد نامعتبر")
    b = banners[idx]
    try:
        await client.forward_messages(e.chat_id, b["msg_id"], b["chat_id"])
        await e.edit("✅ ارسال شد")
    except Exception as ex:
        await e.edit(f"❌ {ex}")


# ==================== یادآوری پیشرفته ====================

@client.on(events.NewMessage(outgoing=True, pattern=r'^یادآوری\s+(\d{1,2}):(\d{2})\s*\|\s*(.+)$'))
async def reminder_hhmm(e):
    hh = int(e.pattern_match.group(1))
    mm = int(e.pattern_match.group(2))
    txt = e.pattern_match.group(3).strip()
    total = hh * 3600 + mm * 60
    if total < 1:
        return await e.edit("❌ زمان نامعتبر")
    chat_id = e.chat_id
    code = int(time.time() * 1000) % 1000000
    reminders = db.get(OWNER_ID, "reminders", {})
    reminders[str(code)] = {"chat_id": chat_id, "text": txt, "sec": total, "start": time.time()}
    db.set(OWNER_ID, "reminders", reminders)
    async def task():
        await asyncio.sleep(total)
        try:
            await client.send_message(chat_id, f"🔔 یادآوری: {txt}")
        except Exception:
            pass
        rem = db.get(OWNER_ID, "reminders", {})
        rem.pop(str(code), None)
        db.set(OWNER_ID, "reminders", rem)
    asyncio.create_task(task())
    await e.edit(f"🔔 یادآوری {hh}:{mm:02d} تنظیم شد")


# ==================== صف تایید پست ====================

@client.on(events.NewMessage(outgoing=True, pattern=r'^پیشنهاد پست$'))
async def suggest_post(e):
    if not e.reply_to_msg_id:
        return await e.edit("❌ ریپلای کن")
    posts = db.get(OWNER_ID, "pending_posts", [])
    posts.append({"msg_id": e.reply_to_msg_id, "chat_id": e.chat_id, "time": time.time()})
    db.set(OWNER_ID, "pending_posts", posts)
    await e.edit(f"📝 پیشنهاد ثبت شد (کد {len(posts)-1})")


@client.on(events.NewMessage(outgoing=True, pattern=r'^صف تایید$'))
async def pending_queue(e):
    posts = db.get(OWNER_ID, "pending_posts", [])
    if not posts:
        return await e.edit("📭 صف خالی")
    lines = ["📋 صف تایید:\n"]
    for i, p in enumerate(posts):
        lines.append(f"{i}. چت: {p['chat_id']}")
    await e.edit("\n".join(lines))


# ==================== ساعت گروه ====================

async def group_clock_loop():
    while True:
        try:
            if db.get(OWNER_ID, "group_clock", False) and self_on():
                group_targets = db.get(OWNER_ID, "group_clock_targets", [])
                for gid in group_targets:
                    try:
                        await client.send_message(gid, f"🕐 {now_time()}")
                        await asyncio.sleep(2)
                    except Exception:
                        pass
        except Exception as ex:
            print("group clock err:", ex)
        await asyncio.sleep(3600)


@client.on(events.NewMessage(outgoing=True, pattern=r'^ساعت گروه اینجا$'))
async def add_group_clock(e):
    if not getattr(e, 'is_group', False):
        return await e.edit("❌ فقط در گروه")
    targets = db.get(OWNER_ID, "group_clock_targets", [])
    if e.chat_id not in targets:
        targets.append(e.chat_id)
        db.set(OWNER_ID, "group_clock_targets", targets)
    await e.edit("✅ این گروه به لیست ساعت اضافه شد")









# ==================== 🎮 بازی دوز ====================

import hashlib as _hashlib
import random as _random

DOZ_X = "❌"
DOZ_O = "⭕"
DOZ_EMPTY = "⬜"
DOZ_NUM = ["1️⃣","2️⃣","3️⃣","4️⃣","5️⃣","6️⃣","7️⃣","8️⃣","9️⃣"]
DOZ_TIMEOUT = 600  # 10 دقیقه

DOZ_WINS = [
    [0,1,2],[3,4,5],[6,7,8],
    [0,3,6],[1,4,7],[2,5,8],
    [0,4,8],[2,4,6],
]


def _doz_render(board):
    lines = []
    for r in range(3):
        row = []
        for c in range(3):
            i = r*3 + c
            cell = board[i]
            if cell == "X": row.append(DOZ_X)
            elif cell == "O": row.append(DOZ_O)
            else: row.append(DOZ_NUM[i])
        lines.append(" │ ".join(row))
        if r < 2: lines.append("──┼──┼──")
    return "\n".join(lines)


def _doz_check(board):
    for line in DOZ_WINS:
        a,b,c = line
        if board[a] and board[a] == board[b] == board[c]:
            return board[a], line
    if all(c for c in board):
        return "draw", None
    return None, None


def _doz_best(board, me="O", opp="X"):
    """minimax"""
    empty = [i for i in range(9) if not board[i]]
    if not empty: return None

    def minimax(b, depth, maxing):
        w, _ = _doz_check(b)
        if w == me: return 10 - depth
        if w == opp: return depth - 10
        if w == "draw": return 0
        if maxing:
            best = -100
            for i in range(9):
                if not b[i]:
                    b[i] = me
                    best = max(best, minimax(b, depth+1, False))
                    b[i] = ""
            return best
        else:
            best = 100
            for i in range(9):
                if not b[i]:
                    b[i] = opp
                    best = min(best, minimax(b, depth+1, True))
                    b[i] = ""
            return best

    best_score = -100
    best_move = empty[0]
    for i in empty:
        board[i] = me
        score = minimax(board, 0, False)
        board[i] = ""
        if score > best_score:
            best_score = score
            best_move = i
    return best_move


def _doz_ai(board, diff="medium"):
    empty = [i for i in range(9) if not board[i]]
    if not empty: return None
    if diff == "easy":
        return _random.choice(empty)
    if diff == "hard":
        return _doz_best(board, "O", "X")
    # medium
    for i in empty:
        board[i] = "O"
        w, _ = _doz_check(board)
        board[i] = ""
        if w == "O": return i
    for i in empty:
        board[i] = "X"
        w, _ = _doz_check(board)
        board[i] = ""
        if w == "X": return i
    if 4 in empty: return 4
    corners = [c for c in [0,2,6,8] if c in empty]
    if corners: return _random.choice(corners)
    return _random.choice(empty)


def _doz_games(): return db.get(OWNER_ID, "doz_games", {})
def _doz_save(g): db.set(OWNER_ID, "doz_games", g)
def _doz_stats(): return db.get(OWNER_ID, "doz_stats", {"win":0,"loss":0,"draw":0})
def _doz_save_stats(s): db.set(OWNER_ID, "doz_stats", s)


def _doz_new():
    return {
        "board": [""]*9,
        "turn": "X",
        "id": _hashlib.md5(str(time.time()).encode()+str(_random.random()).encode()).hexdigest()[:8].upper(),
        "start": time.time(),
        "last_move": time.time(),
        "moves": [],
        "ended": False,
        "difficulty": "medium",
        "undo_stack": [],
    }


@client.on(events.NewMessage(outgoing=True, pattern=r'^دوز(?:\s+(.+))?$'))
async def doz_main(e):
    arg = (e.pattern_match.group(1) or "").strip()
    key = str(e.chat_id)
    games = _doz_games()

    # --- ریست ---
    if arg == "ریست":
        if key in games:
            del games[key]
            _doz_save(games)
        return await e.edit("🔄 ریست شد. `دوز` بزن")

    # --- آمار ---
    if arg == "آمار":
        s = _doz_stats()
        total = s["win"] + s["loss"] + s["draw"]
        rate = (s["win"]/total*100) if total else 0
        return await e.edit(
            f"📊 **آمار دوز**\n\n🏆 برد: {s['win']}\n"
            f"💔 باخت: {s['loss']}\n🤝 مساوی: {s['draw']}\n"
            f"📈 نرخ برد: {rate:.1f}%\n🎮 کل: {total}"
        )

    # --- راهنما ---
    if arg in ("راهنما", "help", "?"):
        return await e.edit(
            "🎮 **راهنمای دوز**\n\n"
            "🔹 `دوز` — بازی جدید\n"
            "🔹 `دوز <1-9>` — حرکت\n"
            "🔹 `دوز وضعیت` — وضعیت\n"
            "🔹 `دوز ریست` — ریست\n"
            "🔹 `دوز آمار` — آمار\n"
            "🔹 `دوز سختی آسان/متوسط/سخت`\n"
            "🔹 `دوز بک` — برگشت حرکت\n"
            "🔹 `دوز اشاره` — پیشنهاد حرکت\n"
            "🔹 `دوز راهنما` — این پیام"
        )

    # --- وضعیت ---
    if arg == "وضعیت":
        if key not in games:
            return await e.edit("📭 بازی فعال نیست. `دوز` بزن")
        g = games[key]
        age = int(time.time() - g["last_move"])
        return await e.edit(
            f"🎮 **بازی {g['id']}**\n"
            f"🎯 نوبت: {'❌ تو' if g['turn']=='X' else '⭕ ربات'}\n"
            f"⏱ آخرین حرکت: {age}s پیش\n"
            f"🎲 سختی: {g['difficulty']}\n\n"
            f"{_doz_render(g['board'])}"
        )

    # --- سختی ---
    if arg.startswith("سختی"):
        level = arg.replace("سختی", "").strip()
        m = {"آسان":"easy","متوسط":"medium","سخت":"hard"}
        if level not in m:
            return await e.edit("❌ آسان / متوسط / سخت")
        if key not in games or games[key]["ended"]:
            return await e.edit("❌ اول `دوز` بزن")
        games[key]["difficulty"] = m[level]
        _doz_save(games)
        return await e.edit(f"✅ سختی: {level}")

    # --- بک (undo) ---
    if arg == "بک":
        if key not in games or games[key]["ended"]:
            return await e.edit("❌ بازی فعال نیست")
        g = games[key]
        if len(g["undo_stack"]) < 2:
            return await e.edit("❌ نمی‌تونی برگردی")
        for _ in range(2):
            pos = g["undo_stack"].pop()
            g["board"][pos] = ""
            if g["moves"]: g["moves"].pop()
        g["turn"] = "X"
        g["last_move"] = time.time()
        _doz_save(games)
        return await e.edit(f"↩️ برگشت\n\n{_doz_render(g['board'])}")

    # --- اشاره (hint) ---
    if arg == "اشاره":
        if key not in games or games[key]["ended"]:
            return await e.edit("❌ بازی فعال نیست")
        g = games[key]
        if g["turn"] != "X":
            return await e.edit("⏳ نوبت تو نیست")
        best = _doz_best(g["board"], "X", "O")
        if best is None:
            return await e.edit("❌ حرکتی نمونده")
        return await e.edit(f"💡 پیشنهاد: خونه {best+1}\n\n{_doz_render(g['board'])}")

    # --- حرکت ---
    if arg.isdigit():
        n = int(arg)
        if not (1 <= n <= 9):
            return await e.edit("❌ عدد ۱ تا ۹")
        if key not in games:
            return await e.edit("❌ اول `دوز` بزن")
        g = games[key]

        # امنیت ۱: تموم شده؟
        if g["ended"]:
            return await e.edit("🚫 بازی تموم شده. `دوز` بزن")
        # امنیت ۲: نوبت تو؟
        if g["turn"] != "X":
            return await e.edit("⏳ نوبت رباته")
        # امنیت ۳: timeout
        if time.time() - g["last_move"] > DOZ_TIMEOUT:
            g["ended"] = True
            _doz_save(games)
            return await e.edit("⏱ منقضی شد (۱۰ دقیقه)")
        # امنیت ۴: rate limit
        recent = [m for m in g["moves"] if time.time()-m["t"] < 2]
        if len(recent) >= 3:
            return await e.edit("🚫 آروم‌تر!")
        # امنیت ۵: خونه خالی؟
        idx = n - 1
        if g["board"][idx]:
            return await e.edit("🚫 خونه پره!")

        # حرکت بازیکن
        g["board"][idx] = "X"
        g["undo_stack"].append(idx)
        g["moves"].append({"who":"X","pos":idx,"t":time.time()})
        g["last_move"] = time.time()
        g["turn"] = "O"

        w, _ = _doz_check(g["board"])
        if w == "X":
            g["ended"] = True
            s = _doz_stats(); s["win"] += 1
            _doz_save_stats(s); _doz_save(games)
            return await e.edit(f"🎉 **بردی!**\n\n{_doz_render(g['board'])}\n\n🆔 {g['id']}")
        if w == "draw":
            g["ended"] = True
            s = _doz_stats(); s["draw"] += 1
            _doz_save_stats(s); _doz_save(games)
            return await e.edit(f"🤝 **مساوی!**\n\n{_doz_render(g['board'])}")

        await asyncio.sleep(0.4)
        ai = _doz_ai(g["board"], g["difficulty"])
        if ai is not None:
            g["board"][ai] = "O"
            g["undo_stack"].append(ai)
            g["moves"].append({"who":"O","pos":ai,"t":time.time()})
            g["last_move"] = time.time()
            g["turn"] = "X"

            w, _ = _doz_check(g["board"])
            if w == "O":
                g["ended"] = True
                s = _doz_stats(); s["loss"] += 1
                _doz_save_stats(s); _doz_save(games)
                return await e.edit(f"😢 **باختی!**\n\n{_doz_render(g['board'])}\n\n🆔 {g['id']}")
            if w == "draw":
                g["ended"] = True
                s = _doz_stats(); s["draw"] += 1
                _doz_save_stats(s); _doz_save(games)
                return await e.edit(f"🤝 **مساوی!**\n\n{_doz_render(g['board'])}")

        _doz_save(games)
        return await e.edit(
            f"🎮 بازی {g['id']}\n🎯 نوبت: {DOZ_X} (تو)\n\n"
            f"{_doz_render(g['board'])}"
        )

    # --- شروع بازی جدید ---
    if arg == "":
        if key in games and not games[key]["ended"]:
            g = games[key]
            return await e.edit(f"⚠️ بازی فعال!\n\n{_doz_render(g['board'])}\n\n`دوز ریست` برای جدید")
        g = _doz_new()
        games[key] = g
        _doz_save(games)
        return await e.edit(
            f"🎮 **بازی دوز — شروع!**\n"
            f"🆔 {g['id']}\n"
            f"🎯 نوبت: ❌ تو\n"
            f"🎲 سختی: متوسط\n\n"
            f"{_doz_render(g['board'])}\n\n"
            f"📝 `دوز <1-9>` برای حرکت"
        )

    await e.edit("❌ ناشناخته. `دوز راهنما`")


if __name__ == "__main__":
    with client:
        client.loop.run_until_complete(main())
