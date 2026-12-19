"""Habit Tracker: Streamlit front end + PostgreSQL (Supabase) back end.

The SQL statements are written out inside each page function on purpose,
so every feature can be traced to the query that powers it.
"""
import calendar
import hashlib
import hmac
import html
import os
import re
from datetime import date, datetime, time, timedelta
from zoneinfo import ZoneInfo

import altair as alt
import pandas as pd
import psycopg2
import psycopg2.pool
import streamlit as st

st.set_page_config(page_title="Habit Tracker", page_icon="✅", layout="wide")

TZ = ZoneInfo("Asia/Baghdad")
EMOJIS = ["✅", "📚", "🏃", "💧", "🧘", "😴", "🥗", "💪", "🧠", "✍️", "🎯", "🎨",
          "🎵", "🚶", "🦷", "🧹", "💊", "🙏", "📖", "💻", "🌱", "☀️", "🚭", "🍎"]

# ----------------------------------------------------------------------------
# Texts (feature 3: Arabic / English)
# ----------------------------------------------------------------------------
TXT = {
    "ar": {
        "app": "متتبع العادات", "name": "الاسم", "email": "البريد الإلكتروني", "age": "العمر",
        "enter": "دخول", "password": "كلمة المرور", "tab_login": "تسجيل الدخول", "tab_signup": "حساب جديد",
        "signup": "إنشاء الحساب", "err_login": "البريد أو كلمة المرور غير صحيحة.",
        "err_pw": "كلمة المرور من 8 إلى 128 حرفاً.", "err_user_exists": "هذا البريد مسجل مسبقاً، سجّل دخولك.",
        "err_fields": "اكتب الاسم والبريد الإلكتروني.", "err_email": "صيغة البريد الإلكتروني غير صحيحة.",
        "welcome": "أهلاً", "lang_pick": "اللغة",
        "nav_today": "اليوم", "nav_habits": "عاداتي", "nav_schedule": "الجدول",
        "nav_progress": "التقدم", "nav_tasks": "المهام", "nav_calendar": "التقويم",
        "theme": "المظهر", "light": "فاتح", "dark": "داكن", "language": "اللغة",
        "logout": "تسجيل الخروج", "date": "التاريخ", "no_habits": "لا توجد عادات بعد. أضف أول عادة من صفحة «عاداتي».",
        "habit_name": "اسم العادة", "emoji": "الإيموجي", "color": "اللون",
        "set_reminder": "تفعيل التذكير", "reminder_time": "وقت التذكير", "add": "إضافة",
        "added": "تمت الإضافة", "exists": "أنت تتابع هذه العادة مسبقاً.", "name_missing": "اكتب الاسم أولاً.",
        "delete": "حذف", "confirm_delete": "تأكيد الحذف (تُحذف سجلاتها أيضاً)",
        "reminder_at": "تذكير", "no_reminder": "بدون تذكير", "new_habit": "عادة جديدة",
        "week": "أسبوعي", "month": "شهري", "view": "العرض",
        "legend": "✓ منجزة   ✕ فائتة   ○ اليوم   · قادمة",
        "overall": "الإنجاز الكلي", "completion_chart": "نسبة الإنجاز لكل عادة (%)",
        "daily_chart": "عدد العادات المنجزة يومياً (آخر 14 يوماً)", "missed": "الأيام الفائتة (آخر 30 يوماً)",
        "no_missed": "لا توجد أيام فائتة 🎉", "days_done": "أيام الإنجاز", "pct": "النسبة",
        "task_title": "عنوان المهمة", "has_due": "تحديد موعد نهائي", "due_date": "الموعد النهائي",
        "add_task": "إضافة المهمة", "remaining": "المتبقية", "completed": "المنجزة",
        "overdue": "متأخرة", "no_tasks": "لا توجد مهام.", "new_task": "مهمة جديدة",
        "due_tomorrow": "مهام موعدها غداً", "due_today": "مهام موعدها اليوم", "overdue_banner": "مهام متأخرة",
        "time_now": "حان وقت", "time_later": "تذكيرات لاحقاً اليوم", "cal_add": "أضف مهمة بموعد نهائي",
        "prev": "الشهر السابق", "next": "الشهر التالي", "task_added": "تمت إضافة المهمة",
        "habit_color_hint": "اللون والإيموجي يظهران في الجداول والرسوم", "save": "حفظ",
    },
    "en": {
        "app": "Habit Tracker", "name": "Name", "email": "Email", "age": "Age",
        "enter": "Log in", "password": "Password", "tab_login": "Log in", "tab_signup": "New account",
        "signup": "Create account", "err_login": "Wrong email or password.",
        "err_pw": "The password must be 8 to 128 characters.", "err_user_exists": "This email is already registered, please log in.",
        "err_fields": "Enter your name and email.", "err_email": "The email format is not valid.",
        "welcome": "Welcome", "lang_pick": "Language",
        "nav_today": "Today", "nav_habits": "My habits", "nav_schedule": "Schedule",
        "nav_progress": "Progress", "nav_tasks": "Tasks", "nav_calendar": "Calendar",
        "theme": "Theme", "light": "Light", "dark": "Dark", "language": "Language",
        "logout": "Log out", "date": "Date", "no_habits": "No habits yet. Add your first one from “My habits”.",
        "habit_name": "Habit name", "emoji": "Emoji", "color": "Color",
        "set_reminder": "Enable reminder", "reminder_time": "Reminder time", "add": "Add",
        "added": "Added", "exists": "You already follow this habit.", "name_missing": "Enter a name first.",
        "delete": "Delete", "confirm_delete": "Confirm delete (its logs are deleted too)",
        "reminder_at": "Reminder", "no_reminder": "No reminder", "new_habit": "New habit",
        "week": "Weekly", "month": "Monthly", "view": "View",
        "legend": "✓ done   ✕ missed   ○ today   · upcoming",
        "overall": "Overall completion", "completion_chart": "Completion per habit (%)",
        "daily_chart": "Habits completed per day (last 14 days)", "missed": "Missed days (last 30 days)",
        "no_missed": "No missed days 🎉", "days_done": "Days done", "pct": "Rate",
        "task_title": "Task title", "has_due": "Set a deadline", "due_date": "Deadline",
        "add_task": "Add task", "remaining": "Remaining", "completed": "Completed",
        "overdue": "overdue", "no_tasks": "No tasks.", "new_task": "New task",
        "due_tomorrow": "Tasks due tomorrow", "due_today": "Tasks due today", "overdue_banner": "Overdue tasks",
        "time_now": "Time for", "time_later": "Reminders later today", "cal_add": "Add a task with a deadline",
        "prev": "Previous month", "next": "Next month", "task_added": "Task added",
        "habit_color_hint": "Color and emoji appear in the tables and charts", "save": "Save",
    },
}
DAYS = {
    "ar": ["الاثنين", "الثلاثاء", "الأربعاء", "الخميس", "الجمعة", "السبت", "الأحد"],
    "en": ["Monday", "Tuesday", "Wednesday", "Thursday", "Friday", "Saturday", "Sunday"],
}
DAYS_SHORT = {
    "ar": ["إث", "ثل", "أر", "خم", "جم", "سب", "أح"],
    "en": ["Mon", "Tue", "Wed", "Thu", "Fri", "Sat", "Sun"],
}
MONTHS = {
    "ar": ["كانون الثاني", "شباط", "آذار", "نيسان", "أيار", "حزيران", "تموز", "آب",
           "أيلول", "تشرين الأول", "تشرين الثاني", "كانون الأول"],
    "en": ["January", "February", "March", "April", "May", "June", "July", "August",
           "September", "October", "November", "December"],
}
PALETTE = {
    "light": {"fg": "#1F2937", "muted": "#9CA3AF", "border": "#E5E7EB", "card": "#F9FAFB", "today": "#DBEAFE"},
    "dark": {"fg": "#FAFAFA", "muted": "#6B7280", "border": "#2D3340", "card": "#161A23", "today": "#1E3A5F"},
}


def t(key):
    return TXT[st.session_state.get("lang", "ar")][key]


def esc(text):
    """Escape user text before it goes into HTML (blocks injection)."""
    return html.escape(str(text)).replace("$", "&#36;")


def safe_color(value):
    return value if re.fullmatch(r"#[0-9a-fA-F]{6}", value or "") else "#4F46E5"


# ----------------------------------------------------------------------------
# Database access: one small connection pool shared by all visitors
# ----------------------------------------------------------------------------
@st.cache_resource
def get_pool():
    return psycopg2.pool.ThreadedConnectionPool(1, 5, st.secrets["DB_URL"], client_encoding="UTF8")


def run(sql, params=()):
    """Run one parameterised SQL statement and return its rows (if any).

    Values are always passed separately from the SQL text (%s), which is what
    prevents SQL injection. A dropped connection is replaced and retried once.
    """
    for attempt in (1, 2):
        pool = get_pool()
        con = pool.getconn()
        try:
            with con.cursor() as cur:
                cur.execute(sql, params)
                rows = cur.fetchall() if cur.description else []
            con.commit()
            pool.putconn(con)
            return rows
        except (psycopg2.OperationalError, psycopg2.InterfaceError):
            pool.putconn(con, close=True)
            if attempt == 2:
                raise
        except Exception:
            con.rollback()
            pool.putconn(con)
            raise


# ----------------------------------------------------------------------------
# Look and feel (features 2 and 4)
# ----------------------------------------------------------------------------
def inject_css(theme, lang):
    css = ["footer{visibility:hidden}"]
    if theme == "dark":
        css.append("""
.stApp,[data-testid="stHeader"],[data-testid="stAppViewContainer"]{background-color:#0E1117}
[data-testid="stSidebar"],[data-testid="stSidebar"]>div{background-color:#161A23}
.stApp h1,.stApp h2,.stApp h3,.stApp h4,.stApp p,.stApp label,.stApp li,.stApp span,.stApp small,
.stApp [data-testid="stMetricValue"],.stApp [data-testid="stMetricLabel"]{color:#FAFAFA}
.stApp input,.stApp textarea,.stApp [data-baseweb="select"]>div,.stApp [data-baseweb="input"]>div,
.stApp [data-baseweb="base-input"]{background-color:#262B38;color:#FAFAFA}
.stApp button{background-color:#262B38;color:#FAFAFA;border:1px solid #3A4152}
[data-baseweb="popover"] ul,[data-baseweb="popover"] li,[data-baseweb="calendar"],
[data-baseweb="popover"] [role="listbox"]{background-color:#262B38;color:#FAFAFA}
[data-testid="stExpander"]{border-color:#3A4152}
""")
    if lang == "ar":
        css.append("""
[data-testid="stAppViewContainer"],[data-testid="stSidebar"]{direction:rtl;text-align:right}
""")
    st.markdown("<style>" + "".join(css) + "</style>", unsafe_allow_html=True)


def chart_style(chart, theme):
    p = PALETTE[theme]
    return (chart.configure(background="transparent")
            .configure_axis(labelColor=p["fg"], titleColor=p["fg"], gridColor=p["border"], domainColor=p["border"])
            .configure_view(stroke=None))


# ----------------------------------------------------------------------------
# Reminders (feature 13: reminder one day before the deadline)
# ----------------------------------------------------------------------------
def banners(uid, today):
    rows = run(
        "SELECT t.title, ut.due_date FROM user_tasks ut JOIN tasks t ON t.task_id = ut.task_id "
        "WHERE ut.user_id = %s AND NOT ut.is_done AND ut.due_date <= %s::date + 1 "
        "ORDER BY ut.due_date",
        (uid, today),
    )
    late = [r[0] for r in rows if r[1] < today]
    now_ = [r[0] for r in rows if r[1] == today]
    soon = [r[0] for r in rows if r[1] == today + timedelta(days=1)]
    if soon:
        st.warning(f"🔔 {t('due_tomorrow')}: " + " ، ".join(soon))
    if now_:
        st.warning(f"⏰ {t('due_today')}: " + " ، ".join(now_))
    if late:
        st.error(f"❗ {t('overdue_banner')}: " + " ، ".join(late))


# ----------------------------------------------------------------------------
# Sign up / log in (feature 1)
# ----------------------------------------------------------------------------
def hash_password(password, salt=None):
    """Salted PBKDF2 hash, stored as 'salt:hash'. The password itself is never stored."""
    salt = salt or os.urandom(16)
    return salt.hex() + ":" + hashlib.pbkdf2_hmac("sha256", password.encode(), salt, 200_000).hex()


def check_password(password, stored):
    salt = bytes.fromhex(stored.split(":")[0])
    return hmac.compare_digest(hash_password(password, salt), stored)


def enter(row):
    uid, full_name, theme, language = row[:4]
    st.session_state["user"] = {"id": uid, "name": full_name, "theme": theme}
    st.session_state["lang"] = language
    st.rerun()


def login_screen():
    st.title("✅ " + t("app"))
    choice = st.radio(t("lang_pick"), ["ar", "en"], index=0 if st.session_state.get("lang", "ar") == "ar" else 1,
                      format_func=lambda x: "العربية" if x == "ar" else "English", horizontal=True)
    if choice != st.session_state.get("lang", "ar"):
        st.session_state["lang"] = choice
        st.rerun()
    tab_in, tab_up = st.tabs([t("tab_login"), t("tab_signup")])

    with tab_in:
        with st.form("login"):
            email = st.text_input(t("email"), key="in_email").strip().lower()
            pw = st.text_input(t("password"), type="password", key="in_pw")
            go = st.form_submit_button(t("enter"))
        if go:
            row = run("SELECT user_id, full_name, theme, language, password_hash FROM users WHERE email = %s",
                      (email,))
            if row and check_password(pw, row[0][4]):
                enter(row[0])
            else:
                st.error(t("err_login"))  # same message for a wrong email or a wrong password

    with tab_up:
        with st.form("signup"):
            name = st.text_input(t("name"), key="up_name").strip()
            email = st.text_input(t("email"), key="up_email").strip().lower()
            age = st.number_input(t("age"), min_value=5, max_value=120, value=18, step=1, key="up_age")
            pw = st.text_input(t("password"), type="password", key="up_pw")
            go = st.form_submit_button(t("signup"))
        if go:
            if not name or not email:
                st.error(t("err_fields"))
            elif not re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", email):
                st.error(t("err_email"))
            elif not 8 <= len(pw) <= 128:
                st.error(t("err_pw"))
            else:
                row = run(
                    "INSERT INTO users (full_name, email, password_hash, age) VALUES (%s, %s, %s, %s) "
                    "ON CONFLICT (email) DO NOTHING RETURNING user_id, full_name, theme, language",
                    (name, email, hash_password(pw), int(age)),
                )
                if row:
                    enter(row[0])
                else:
                    st.error(t("err_user_exists"))


# ----------------------------------------------------------------------------
# Page: today's check-in (habits ticked per day)
# ----------------------------------------------------------------------------
def page_today(uid, today, now):
    st.header(t("nav_today"))
    banners(uid, today)
    day = st.date_input(t("date"), value=today, max_value=today)
    # Habits that exist on this day, with a flag telling whether a log row exists for it.
    rows = run(
        "SELECT uh.user_habit_id, h.habit_name, uh.emoji, uh.color, uh.reminder_time, (l.log_id IS NOT NULL) AS done "
        "FROM user_habits uh JOIN habits h ON h.habit_id = uh.habit_id "
        "LEFT JOIN habit_logs l ON l.user_habit_id = uh.user_habit_id AND l.log_date = %s "
        "WHERE uh.user_id = %s AND uh.start_date <= %s ORDER BY uh.user_habit_id",
        (day, uid, day),
    )
    if not rows:
        st.info(t("no_habits"))
        return
    if day == today:
        due_now = [f"{r[2]} {r[1]} ({r[4]:%H:%M})" for r in rows if r[4] and not r[5] and r[4] <= now.time()]
        later = [f"{r[2]} {r[1]} ({r[4]:%H:%M})" for r in rows if r[4] and not r[5] and r[4] > now.time()]
        if due_now:
            st.warning(f"⏰ {t('time_now')}: " + " ، ".join(due_now))
        if later:
            st.info(f"🕒 {t('time_later')}: " + " ، ".join(later))
    bar = st.empty()
    ticked = 0
    for hid, name, emoji, color, _rem, done in rows:
        c1, c2 = st.columns([0.03, 0.97])
        c1.markdown(f'<div style="width:6px;height:30px;border-radius:3px;background:{safe_color(color)}"></div>',
                    unsafe_allow_html=True)
        checked = c2.checkbox(f"{emoji} {name}", value=done, key=f"chk_{hid}_{day}")
        if checked and not done:
            # Ownership check: only insert if this habit belongs to the logged-in user.
            run("INSERT INTO habit_logs (user_habit_id, log_date) "
                "SELECT user_habit_id, %s FROM user_habits "
                "WHERE user_habit_id = %s AND user_id = %s AND start_date <= %s "
                "ON CONFLICT (user_habit_id, log_date) DO NOTHING", (day, hid, uid, day))
        elif done and not checked:
            run("DELETE FROM habit_logs WHERE user_habit_id = %s AND log_date = %s "
                "AND user_habit_id IN (SELECT user_habit_id FROM user_habits WHERE user_id = %s)", (hid, day, uid))
        ticked += 1 if checked else 0
    bar.progress(ticked / len(rows), text=f"{ticked} / {len(rows)}")


# ----------------------------------------------------------------------------
# Page: add / manage habits (features 5, 6, 7)
# ----------------------------------------------------------------------------
def page_habits(uid, today):
    st.header(t("nav_habits"))
    banners(uid, today)
    st.subheader(t("new_habit"))
    st.caption(t("habit_color_hint"))
    with st.form("add_habit", clear_on_submit=True):
        name = st.text_input(t("habit_name")).strip()
        c1, c2 = st.columns(2)
        emoji = c1.selectbox(t("emoji"), EMOJIS)
        color = c2.color_picker(t("color"), "#4F46E5")
        want = st.checkbox(t("set_reminder"))
        rem = st.time_input(t("reminder_time"), value=time(21, 0))
        if st.form_submit_button(t("add")):
            if not name:
                st.error(t("name_missing"))
            else:
                # One statement, two steps: (1) put the name in the shared catalog if it is new
                # (the unique index ignores case and spaces), (2) link it to this user with their own settings.
                add_sql = (
                    "WITH new_h AS ("
                    "  INSERT INTO habits (habit_name) VALUES (%s) ON CONFLICT DO NOTHING RETURNING habit_id), "
                    "h AS ("
                    "  SELECT habit_id FROM new_h "
                    "  UNION ALL SELECT habit_id FROM habits WHERE lower(btrim(habit_name)) = lower(btrim(%s))) "
                    "INSERT INTO user_habits (user_id, habit_id, color, emoji, reminder_time, start_date) "
                    "SELECT %s, habit_id, %s, %s, %s, %s FROM h LIMIT 1 "
                    "ON CONFLICT (user_id, habit_id) DO NOTHING RETURNING user_habit_id")
                args = (name, name, uid, color, emoji, rem if want else None, today)
                created = run(add_sql, args)
                if not created and not run(
                        "SELECT 1 FROM user_habits uh JOIN habits h ON h.habit_id = uh.habit_id "
                        "WHERE uh.user_id = %s AND lower(btrim(h.habit_name)) = lower(btrim(%s))", (uid, name)):
                    created = run(add_sql, args)  # rare race: two people created the same new name at once
                st.success(t("added")) if created else st.error(t("exists"))
    st.divider()
    habits = run("SELECT uh.user_habit_id, h.habit_name, uh.emoji, uh.color, uh.reminder_time "
                 "FROM user_habits uh JOIN habits h ON h.habit_id = uh.habit_id "
                 "WHERE uh.user_id = %s ORDER BY uh.user_habit_id", (uid,))
    for hid, name, emoji, color, rem in habits:
        c1, c2, c3, c4 = st.columns([0.03, 0.5, 0.27, 0.2])
        c1.markdown(f'<div style="width:6px;height:30px;border-radius:3px;background:{safe_color(color)}"></div>',
                    unsafe_allow_html=True)
        c2.markdown(f"**{emoji} {esc(name)}**")
        c3.caption(f"⏰ {rem:%H:%M}" if rem else t("no_reminder"))
        with c4.popover(t("delete")):
            if st.button(t("confirm_delete"), key=f"del_h{hid}"):
                # Only this user's link (and their logs) is removed; the catalog name stays for others.
                run("DELETE FROM user_habits WHERE user_habit_id = %s AND user_id = %s", (hid, uid))
                st.rerun()


# ----------------------------------------------------------------------------
# Page: weekly / monthly table (feature 8)
# ----------------------------------------------------------------------------
def render_grid(rows, days, lang, theme, today):
    p = PALETTE[theme]
    habits = {}
    for hid, emoji, name, color, start, day, done in rows:
        h = habits.setdefault(hid, {"emoji": emoji, "name": name, "color": safe_color(color), "start": start, "d": {}})
        h["d"][day.date() if isinstance(day, datetime) else day] = done
    cell = f"border:1px solid {p['border']};padding:6px 4px;text-align:center;min-width:30px;"
    head = f'<th style="{cell}"></th>'
    for d in days:
        label = f"{DAYS_SHORT[lang][d.weekday()]}<br>{d.day}" if len(days) <= 7 else str(d.day)
        bg = f"background:{p['today']};" if d == today else ""
        head += f'<th style="{cell}{bg}font-weight:600;color:{p["fg"]}">{label}</th>'
    body = ""
    for h in habits.values():
        tds = (f'<td style="{cell}text-align:start;white-space:nowrap;padding:6px 10px;'
               f'border-inline-start:5px solid {h["color"]};color:{p["fg"]}">{h["emoji"]} {esc(h["name"])}</td>')
        for d in days:
            if d < h["start"]:
                sym, bg, col = "–", "transparent", p["muted"]
            elif h["d"].get(d):
                sym, bg, col = "✓", h["color"], "#FFFFFF"
            elif d > today:
                sym, bg, col = "·", "transparent", p["muted"]
            elif d == today:
                sym, bg, col = "○", "transparent", p["fg"]
            else:
                sym, bg, col = "✕", "transparent", "#EF4444"
            tds += f'<td style="{cell}background:{bg};color:{col};font-weight:700">{sym}</td>'
        body += f"<tr>{tds}</tr>"
    direction = "rtl" if lang == "ar" else "ltr"
    st.markdown(f'<div dir="{direction}" style="overflow-x:auto"><table style="border-collapse:collapse;'
                f'width:100%;color:{p["fg"]}"><tr>{head}</tr>{body}</table></div>', unsafe_allow_html=True)


def page_schedule(uid, today, lang, theme):
    st.header(t("nav_schedule"))
    banners(uid, today)
    c1, c2 = st.columns(2)
    view = c1.radio(t("view"), ["week", "month"], format_func=lambda x: t(x), horizontal=True, key="view")
    ref = c2.date_input(t("date"), value=today)
    if view == "week":
        first = ref - timedelta(days=(ref.weekday() - (5 if lang == "ar" else 0)) % 7)
        days = [first + timedelta(days=i) for i in range(7)]
    else:
        days = [date(ref.year, ref.month, i) for i in range(1, calendar.monthrange(ref.year, ref.month)[1] + 1)]
    # Every habit x every day (CROSS JOIN), with the log row if one exists (LEFT JOIN).
    rows = run(
        "SELECT uh.user_habit_id, uh.emoji, h.habit_name, uh.color, uh.start_date, d::date AS day, "
        "       (l.log_id IS NOT NULL) AS done "
        "FROM user_habits uh JOIN habits h ON h.habit_id = uh.habit_id "
        "CROSS JOIN generate_series(%s::date, %s::date, '1 day') d "
        "LEFT JOIN habit_logs l ON l.user_habit_id = uh.user_habit_id AND l.log_date = d::date "
        "WHERE uh.user_id = %s ORDER BY uh.user_habit_id, d",
        (days[0], days[-1], uid),
    )
    if not rows:
        st.info(t("no_habits"))
        return
    st.caption(f"{MONTHS[lang][days[0].month - 1]} {days[0].year}" if view == "month" else t("legend"))
    render_grid(rows, days, lang, theme, today)
    if view == "month":
        st.caption(t("legend"))


# ----------------------------------------------------------------------------
# Page: progress charts + missed days (feature 9)
# ----------------------------------------------------------------------------
def page_progress(uid, today, lang, theme):
    st.header(t("nav_progress"))
    banners(uid, today)
    prog = run(
        "SELECT uh.user_habit_id, uh.emoji, h.habit_name, uh.color, COUNT(l.log_id) AS done_days, "
        "       GREATEST(%s::date - uh.start_date + 1, 1) AS total_days, "
        "       ROUND(100.0 * COUNT(l.log_id) / GREATEST(%s::date - uh.start_date + 1, 1), 1) AS pct "
        "FROM user_habits uh JOIN habits h ON h.habit_id = uh.habit_id "
        "LEFT JOIN habit_logs l ON l.user_habit_id = uh.user_habit_id AND l.log_date <= %s "
        "WHERE uh.user_id = %s GROUP BY uh.user_habit_id, uh.emoji, h.habit_name, uh.color, uh.start_date "
        "ORDER BY uh.user_habit_id",
        (today, today, today, uid),
    )
    if not prog:
        st.info(t("no_habits"))
        return
    df = pd.DataFrame(
        [(f"{r[1]} {r[2]}", safe_color(r[3]), int(r[4]), int(r[5]), min(float(r[6]), 100.0)) for r in prog],
        columns=["habit", "color", "done", "total", "pct"],
    )
    st.metric(t("overall"), f"{round(100 * df['done'].sum() / df['total'].sum(), 1)}%")
    st.subheader(t("completion_chart"))
    bars = alt.Chart(df).mark_bar(cornerRadiusTopLeft=4, cornerRadiusTopRight=4).encode(
        x=alt.X("habit:N", sort=None, title=None, axis=alt.Axis(labelAngle=0, labelLimit=140)),
        y=alt.Y("pct:Q", title=None, scale=alt.Scale(domain=[0, 100])),
        color=alt.Color("habit:N", scale=alt.Scale(domain=df["habit"].tolist(), range=df["color"].tolist()),
                        legend=None),
        tooltip=[alt.Tooltip("habit:N"), alt.Tooltip("done:Q", title=t("days_done")),
                 alt.Tooltip("total:Q", title="/"), alt.Tooltip("pct:Q", title=t("pct"))],
    ).properties(height=300)
    st.altair_chart(chart_style(bars, theme), width="stretch", theme=None)

    daily = run(
        "SELECT d::date AS day, COUNT(l.log_id) AS n "
        "FROM generate_series(%s::date - 13, %s::date, '1 day') d "
        "LEFT JOIN habit_logs l ON l.log_date = d::date "
        "     AND l.user_habit_id IN (SELECT user_habit_id FROM user_habits WHERE user_id = %s) "
        "GROUP BY d ORDER BY d",
        (today, today, uid),
    )
    ddf = pd.DataFrame(daily, columns=["day", "n"])
    ddf["day"] = pd.to_datetime(ddf["day"])
    st.subheader(t("daily_chart"))
    line = alt.Chart(ddf).mark_area(line=True, opacity=0.25, color="#4F46E5").encode(
        x=alt.X("day:T", title=None, axis=alt.Axis(format="%d/%m")),
        y=alt.Y("n:Q", title=None, axis=alt.Axis(tickMinStep=1)),
        tooltip=[alt.Tooltip("day:T", format="%Y-%m-%d"), alt.Tooltip("n:Q")],
    ).properties(height=220)
    st.altair_chart(chart_style(line, theme), width="stretch", theme=None)

    # Days with no log row = days the habit was not done (today excluded: it is still open).
    missed = run(
        "SELECT uh.user_habit_id, d::date FROM user_habits uh "
        "CROSS JOIN generate_series(GREATEST(uh.start_date, %s::date - 29), %s::date - 1, '1 day') d "
        "WHERE uh.user_id = %s AND NOT EXISTS "
        "  (SELECT 1 FROM habit_logs l WHERE l.user_habit_id = uh.user_habit_id AND l.log_date = d::date) "
        "ORDER BY uh.user_habit_id, d",
        (today, today, uid),
    )
    by = {}
    for hid, d in missed:
        by.setdefault(hid, []).append(d)
    st.subheader(t("missed"))
    for r in prog:
        days = by.get(r[0], [])
        with st.expander(f"{r[1]} {r[2]}  ({len(days)})"):
            if days:
                st.write(" ، ".join(f"{DAYS_SHORT[lang][d.weekday()]} {d.day}/{d.month}" for d in days))
            else:
                st.write(t("no_missed"))


# ----------------------------------------------------------------------------
# Tasks (features 10, 11, 12)
# ----------------------------------------------------------------------------
def task_form(uid, today, key):
    with st.form(key, clear_on_submit=True):
        title = st.text_input(t("task_title")).strip()
        has_due = st.checkbox(t("has_due"), value=True)
        due = st.date_input(t("due_date"), value=today)
        if st.form_submit_button(t("add_task")) and title:
            # One statement: create the task (remembering its creator), then give THIS user their own deadline.
            run("WITH new_t AS (INSERT INTO tasks (created_by, title) VALUES (%s, %s) RETURNING task_id) "
                "INSERT INTO user_tasks (user_id, task_id, due_date) SELECT %s, task_id, %s FROM new_t",
                (uid, title, uid, due if has_due else None))
            st.toast(t("task_added"))
            st.rerun()  # redraw so the reminder banners include the new task


def page_tasks(uid, today):
    st.header(t("nav_tasks"))
    banners(uid, today)
    with st.expander(t("new_task"), expanded=True):
        task_form(uid, today, "task_form")
    counts = run("SELECT COUNT(*) FILTER (WHERE NOT is_done), COUNT(*) FILTER (WHERE is_done) "
                 "FROM user_tasks WHERE user_id = %s", (uid,))[0]
    m1, m2 = st.columns(2)
    m1.metric(t("remaining"), counts[0])
    m2.metric(t("completed"), counts[1])
    tasks = run("SELECT t.task_id, t.title, ut.due_date, ut.is_done FROM user_tasks ut "
                "JOIN tasks t ON t.task_id = ut.task_id WHERE ut.user_id = %s "
                "ORDER BY ut.is_done, ut.due_date NULLS LAST, t.task_id", (uid,))
    if not tasks:
        st.info(t("no_tasks"))
        return
    for section, flag in ((t("remaining"), False), (t("completed"), True)):
        group = [x for x in tasks if x[3] == flag]
        if not group:
            continue
        st.subheader(section)
        for tid, title, due, done in group:
            c1, c2, c3, c4 = st.columns([0.5, 0.25, 0.13, 0.12])
            checked = c1.checkbox(title, value=done, key=f"task_{tid}")
            if checked != done:
                run("UPDATE user_tasks SET is_done = %s WHERE task_id = %s AND user_id = %s", (checked, tid, uid))
                st.rerun()
            if due:
                late = (not done) and due < today
                c2.caption(f"📅 {due}" + (f" — :red[{t('overdue')}]" if late else ""))
            with c3.popover("📅"):
                has = st.checkbox(t("has_due"), value=due is not None, key=f"hd_{tid}")
                new_due = st.date_input(t("due_date"), value=due or today, key=f"dd_{tid}")
                if st.button(t("save"), key=f"sv_{tid}"):
                    # Only this user's own deadline changes.
                    run("UPDATE user_tasks SET due_date = %s WHERE task_id = %s AND user_id = %s",
                        (new_due if has else None, tid, uid))
                    st.rerun()
            if c4.button("🗑", key=f"del_t{tid}"):
                run("DELETE FROM user_tasks WHERE task_id = %s AND user_id = %s", (tid, uid))
                # A task nobody follows any more is removed from the tasks table.
                run("DELETE FROM tasks WHERE NOT EXISTS "
                    "(SELECT 1 FROM user_tasks ut WHERE ut.task_id = tasks.task_id)")
                st.rerun()


def shift_month(delta, today):
    y, m = st.session_state.get("cal", (today.year, today.month))
    m += delta
    if m == 0:
        y, m = y - 1, 12
    elif m == 13:
        y, m = y + 1, 1
    st.session_state["cal"] = (y, m)


def page_calendar(uid, today, lang, theme):
    st.header(t("nav_calendar"))
    banners(uid, today)
    with st.expander(t("cal_add")):
        task_form(uid, today, "cal_form")
    y, m = st.session_state.get("cal", (today.year, today.month))
    c1, c2, c3 = st.columns([1, 2, 1])
    c1.button("◀ " + t("prev"), on_click=shift_month, args=(-1, today))
    c3.button(t("next") + " ▶", on_click=shift_month, args=(1, today))
    c2.markdown(f"### {MONTHS[lang][m - 1]} {y}")
    first, last = date(y, m, 1), date(y, m, calendar.monthrange(y, m)[1])
    tasks = run("SELECT t.title, ut.due_date, ut.is_done FROM user_tasks ut JOIN tasks t ON t.task_id = ut.task_id "
                "WHERE ut.user_id = %s AND ut.due_date BETWEEN %s AND %s ORDER BY ut.due_date, t.task_id",
                (uid, first, last))
    by = {}
    for title, due, done in tasks:
        by.setdefault(due, []).append((title, done))
    p = PALETTE[theme]
    fw = 5 if lang == "ar" else 0
    head = "".join(f'<th style="border:1px solid {p["border"]};padding:6px;color:{p["fg"]}">'
                   f'{DAYS[lang][(fw + i) % 7]}</th>' for i in range(7))
    body = ""
    for week in calendar.Calendar(firstweekday=fw).monthdatescalendar(y, m):
        tds = ""
        for d in week:
            inside = d.month == m
            bg = f"background:{p['today']};" if d == today else (f"background:{p['card']};" if not inside else "")
            pills = ""
            for title, done in by.get(d, []):
                short = title if len(title) <= 20 else title[:19] + "…"
                pills += (f'<div style="font-size:12px;margin-top:3px;padding:2px 5px;border-radius:4px;'
                          f'background:{"#10B98133" if done else "#F59E0B44"};color:{p["fg"]};'
                          f'{"text-decoration:line-through;" if done else ""}">{esc(short)}</div>')
            num_col = p["fg"] if inside else p["muted"]
            tds += (f'<td style="border:1px solid {p["border"]};{bg}vertical-align:top;height:86px;padding:4px;'
                    f'width:14.28%;text-align:start"><b style="color:{num_col}">{d.day}</b>{pills}</td>')
        body += f"<tr>{tds}</tr>"
    direction = "rtl" if lang == "ar" else "ltr"
    st.markdown(f'<div dir="{direction}" style="overflow-x:auto"><table style="border-collapse:collapse;'
                f'width:100%;table-layout:fixed;color:{p["fg"]}"><tr>{head}</tr>{body}</table></div>',
                unsafe_allow_html=True)


# ----------------------------------------------------------------------------
# Main
# ----------------------------------------------------------------------------
def main():
    st.session_state.setdefault("lang", "ar")
    user = st.session_state.get("user")
    inject_css(user["theme"] if user else "light", st.session_state["lang"])
    if not user:
        login_screen()
        return
    uid, lang, theme = user["id"], st.session_state["lang"], user["theme"]
    now = datetime.now(TZ)
    today = now.date()

    with st.sidebar:
        st.markdown(f"### 👤 {esc(user['name'])}")
        pages = ["today", "habits", "schedule", "progress", "tasks", "calendar"]
        page = st.radio("menu", pages, format_func=lambda k: t("nav_" + k), label_visibility="collapsed", key="page")
        st.divider()
        new_theme = st.radio(t("theme"), ["light", "dark"], index=["light", "dark"].index(theme),
                             format_func=lambda x: t(x), horizontal=True)
        new_lang = st.radio(t("language"), ["ar", "en"], index=["ar", "en"].index(lang),
                            format_func=lambda x: "العربية" if x == "ar" else "English", horizontal=True)
        if st.button(t("logout")):
            st.session_state.clear()
            st.rerun()
    if new_theme != theme or new_lang != lang:
        # Preferences are saved in the users table, so they follow the person to any device.
        run("UPDATE users SET theme = %s, language = %s WHERE user_id = %s", (new_theme, new_lang, uid))
        user["theme"] = new_theme
        st.session_state["lang"] = new_lang
        st.rerun()

    st.title("✅ " + t("app"))
    if page == "today":
        page_today(uid, today, now)
    elif page == "habits":
        page_habits(uid, today)
    elif page == "schedule":
        page_schedule(uid, today, lang, theme)
    elif page == "progress":
        page_progress(uid, today, lang, theme)
    elif page == "tasks":
        page_tasks(uid, today)
    else:
        page_calendar(uid, today, lang, theme)


main()
