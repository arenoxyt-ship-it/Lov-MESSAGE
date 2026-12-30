# Taklif sayti uchun Telegram bot. Qo'shimcha kutubxona kerak emas.
import base64, json, os, time, urllib.parse, urllib.request

TOKEN = os.environ["BOT_TOKEN"]   # @BotFather bergan token
SAYT = os.environ["SAYT_URL"]     # https://username.github.io/repo-nomi/
KANAL = "@uououjh"                # bot shu kanalda ADMIN bo'lishi shart

def api(method, **data):
    req = urllib.request.Request(
        f"https://api.telegram.org/bot{TOKEN}/{method}",
        json.dumps(data).encode(), {"Content-Type": "application/json"})
    with urllib.request.urlopen(req, timeout=60) as r:
        return json.load(r)["result"]

def send(chat, text, buttons=None):
    extra = {"reply_markup": {"inline_keyboard": buttons}} if buttons else {}
    api("sendMessage", chat_id=chat, text=text, **extra)

def obuna_bormi(user):
    try:
        m = api("getChatMember", chat_id=KANAL, user_id=user)
    except Exception:
        print("Obunani tekshirib bo'lmadi: bot kanalda adminmi?")
        return False
    return m["status"] in ("creator", "administrator", "member") or m.get("is_member", False)

def obuna_sora(chat):
    send(chat, "Botdan foydalanish uchun avval kanalga obuna bo‘ling 👇", [
        [{"text": "📢 Obuna bo‘lish", "url": "https://t.me/" + KANAL[1:]}],
        [{"text": "✅ Tekshirish", "callback_data": "check"}]])

ISM_SAVOL = "Kimga taklif yubormoqchisiz? Ismini yozing ✍️"
BOT = api("getMe")["username"]

def xabar(m):
    if m["chat"]["type"] != "private":
        return
    chat, user = m["chat"]["id"], m["from"]["id"]
    text = m.get("text", "").strip()
    if not text:
        return send(chat, ISM_SAVOL)

    if text.startswith("/start"):
        kod = text[6:].strip()
        if kod:   # havola orqali kelgan odam: obuna so'ralmaydi
            try:
                ism = base64.urlsafe_b64decode(kod + "=" * (-len(kod) % 4)).decode()
            except ValueError:
                return send(chat, "Havola noto‘g‘ri 🙁")
            url = SAYT + "?ism=" + urllib.parse.quote(ism)
            return send(chat, f"{ism}, senga bir gapim bor 💌",
                        [[{"text": "Ochish ❤️", "web_app": {"url": url}}]])
        send(chat, f"Salom, {m['from'].get('first_name', '')}! 👋 Men chiroyli taklifnoma yasab beraman 💌")
        return send(chat, ISM_SAVOL) if obuna_bormi(user) else obuna_sora(chat)

    if text.startswith("/"):
        return send(chat, ISM_SAVOL)
    if not obuna_bormi(user):
        return obuna_sora(chat)
    if len(text) > 25 or len(text.encode()) > 45:
        return send(chat, "Ism juda uzun, qisqaroq yozing 🙂")

    kod = base64.urlsafe_b64encode(text.encode()).decode().rstrip("=")
    link = f"https://t.me/{BOT}?start={kod}"
    share = "https://t.me/share/url?" + urllib.parse.urlencode({"url": link, "text": "Senga bir gapim bor 💌"})
    send(chat, f"Tayyor! ❤️ Havola:\n{link}", [
        [{"text": "📤 Yuborish", "url": share}],
        [{"text": "👀 Ko‘rish", "web_app": {"url": SAYT + "?ism=" + urllib.parse.quote(text)}}]])

offset = 0
while True:
    try:
        updates = api("getUpdates", offset=offset, timeout=30)
    except Exception as e:
        print("Aloqa xatosi:", type(e).__name__)
        time.sleep(3)
        continue
    for u in updates:
        offset = u["update_id"] + 1
        try:
            if "message" in u:
                xabar(u["message"])
            elif "callback_query" in u:
                q = u["callback_query"]
                ok = obuna_bormi(q["from"]["id"])
                api("answerCallbackQuery", callback_query_id=q["id"],
                    text="Rahmat! ✅" if ok else "Hali obuna bo‘lmadingiz ❌", show_alert=not ok)
                if ok:
                    send(q["from"]["id"], ISM_SAVOL)
        except Exception as e:
            print("Xato:", type(e).__name__)
