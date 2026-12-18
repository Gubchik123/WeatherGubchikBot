"""Fake Telegram for the checks: nothing goes to Telegram,
Bot API requests are recorded in T.calls; provider pages are cached.

Usage in a scenario (env vars are set by run.sh):
    h = Harness(); await h.start()          # dispatcher startup
    await h.send(1, "/start")               # message from user 1
    await h.press(1, "btn_start_lang_ua")   # button press
    T.texts(1), T.names(), T.calls          # what the bot sent
"""
import os, sys, json, hashlib, pathlib, itertools, datetime as dt

HERE = pathlib.Path(__file__).parent
sys.path.insert(0, os.environ.get("BOT_DIR") or str(HERE.parent / "bot"))
CACHE = HERE / ".cache" / "http"; CACHE.mkdir(parents=True, exist_ok=True)
MODE = os.environ.get("HTTP_MODE", "replay")  # replay | record

# ---- provider HTTP: record / replay ----
import requests
_real_get = requests.get
class R:
    def __init__(s, status, text, url): s.status_code, s.text, s.url, s.ok = status, text, url, status < 400
    def json(s): return json.loads(s.text)
def fake_get(url, *a, **kw):
    f = CACHE / hashlib.sha1(url.strip().encode()).hexdigest()
    if f.exists(): d = json.loads(f.read_text(encoding='utf-8')); return R(d['s'], d['t'], d['u'])
    if MODE == "replay": raise RuntimeError(f"not cached: {url}")
    r = _real_get(url, *a, **kw); resp = R(r.status_code, r.text, url); f.write_text(json.dumps({'s': resp.status_code, 't': resp.text, 'u': url}), encoding='utf-8'); return resp
requests.get = fake_get

# ---- Telegram ----
from aiogram.client.session.aiohttp import AiohttpSession
from aiogram import types as tt

class Tele:
    def __init__(self):
        self.calls = []
        self.ids = itertools.count(1000)
        self.upd = itertools.count(1)
        self.blocked = set()
        self.gone = set()      # chat not found
        self.migrated = {}     # old group id -> supergroup id
    def _msg(self, bot, chat_id, **extra):
        chat_id = int(chat_id) if str(chat_id).lstrip("-").isdigit() else -1
        data = dict(message_id=next(self.ids), date=int(dt.datetime.now().timestamp()),
                    chat=dict(id=chat_id, type="private" if chat_id > 0 else "group", title=None if chat_id > 0 else "G"),
                    from_user=dict(id=999, is_bot=True, first_name="Bot", username="test_bot"), **extra)
        return tt.Message.model_validate(data, context={"bot": bot})
    async def make_request(self, session, bot, method, timeout=None):
        name = type(method).__name__
        d = {k: v for k, v in method.model_dump().items() if v is not None}
        self.calls.append((name, d))
        from aiogram.exceptions import TelegramForbiddenError
        if d.get("chat_id") in self.blocked:
            raise TelegramForbiddenError(method=method, message="Forbidden: bot was blocked by the user")
        if d.get("chat_id") in self.gone:
            from aiogram.exceptions import TelegramBadRequest
            raise TelegramBadRequest(method=method, message="Bad Request: chat not found")
        if d.get("chat_id") in self.migrated:
            from aiogram.exceptions import TelegramMigrateToChat
            raise TelegramMigrateToChat(method=method, message="Bad Request: group chat was upgraded to a supergroup chat",
                                        migrate_to_chat_id=self.migrated[d["chat_id"]])
        if name == "GetMe":
            return tt.User(id=999, is_bot=True, first_name="Bot", username="test_bot")
        if name in ("SendMessage", "SendPhoto", "SendSticker", "SendDocument", "EditMessageText", "EditMessageReplyMarkup", "SendWidget"):
            return self._msg(bot, d.get("chat_id", 1), text=d.get("text"))
        return True
    # helpers
    def texts(self, chat_id=None):
        return [d.get("text") for n, d in self.calls if n in ("SendMessage", "EditMessageText") and (chat_id is None or d.get("chat_id") == chat_id)]
    def names(self): return [n for n, _ in self.calls]
    def clear(self): self.calls.clear()

T = Tele()
async def _mr(self, bot, method, timeout=None): return await T.make_request(self, bot, method, timeout)
async def _close(self): pass
AiohttpSession.make_request = _mr
AiohttpSession.close = _close

# meteoprog / meteofor search via aiohttp -> cache by (module, args)
def patch_search():
    from utils.weather import meteoprog
    import utils.weather.meteoprog.search as ms
    orig = ms._get_response_json_by_
    async def cached(user_input, lang_code):
        f = CACHE / ("search_" + hashlib.sha1(f"{user_input}|{lang_code}".encode()).hexdigest())
        if f.exists(): return json.loads(f.read_text(encoding="utf-8"))
        if MODE == "replay": raise RuntimeError(f"search not cached: {user_input}")
        res = await orig(user_input, lang_code); f.write_text(json.dumps(res, ensure_ascii=False), encoding="utf-8"); return res
    ms._get_response_json_by_ = cached

class Harness:
    def __init__(self):
        import run
        from bot import bot
        self.run, self.bot, self.T = run, bot, T
        patch_search()
    async def start(self):
        await self.run.dispatcher.emit_startup()
    async def stop(self):
        await self.run.dispatcher.emit_shutdown()
        try: self.run.scheduler.shutdown(wait=False)
        except Exception: pass
    def _user(self, uid, lang="uk"):
        return dict(id=uid, is_bot=False, first_name=f"U{uid}", username=f"user{uid}", language_code=lang)
    def _chat(self, cid):
        return dict(id=cid, type="private" if cid > 0 else "group", title=None if cid > 0 else "Group")
    async def send(self, uid, text, chat_id=None):
        cid = chat_id or uid
        upd = tt.Update.model_validate(dict(update_id=next(T.upd), message=dict(
            message_id=next(T.ids), date=int(dt.datetime.now().timestamp()), chat=self._chat(cid),
            from_user=self._user(uid), text=text,
            entities=[dict(type="bot_command", offset=0, length=len(text.split()[0]))] if text.startswith("/") else None)),
            context={"bot": self.bot})
        return await self.run.dispatcher.feed_update(self.bot, upd)
    async def press(self, uid, data, chat_id=None, msg_text="old", age_seconds=0, inaccessible=False):
        cid = chat_id or uid
        message = dict(message_id=next(T.ids), date=int(dt.datetime.now().timestamp()) - age_seconds,
                       chat=self._chat(cid), from_user=dict(id=999, is_bot=True, first_name="Bot"), text=msg_text)
        if inaccessible:  # deleted / too old message: date=0
            message = dict(message_id=message["message_id"], date=0, chat=self._chat(cid))
        upd = tt.Update.model_validate(dict(update_id=next(T.upd), callback_query=dict(
            id=str(next(T.ids)), from_user=self._user(uid), chat_instance="ci", data=data,
            message=message)), context={"bot": self.bot})
        return await self.run.dispatcher.feed_update(self.bot, upd)
    async def widget_query(self, uid, data, chat_id=None):
        cid = chat_id or uid
        upd = tt.Update.model_validate(dict(update_id=next(T.upd), widget_query=dict(
            id=str(next(T.ids)), from_user=self._user(uid), chat_instance="ci", type=dict(type="data"),
            data=data, chat=self._chat(cid), message_id=next(T.ids))), context={"bot": self.bot})
        return await self.run.dispatcher.feed_update(self.bot, upd)
