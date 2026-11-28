"""Record / replay provider pages and snapshot parsing output.

usage: python parse_snapshot.py record|replay <out.json>
Run from repo root with bot/ on sys.path (script inserts it).
"""
import asyncio, hashlib, json, os, sys, pathlib

HERE = pathlib.Path(__file__).parent
CACHE = HERE / ".cache" / "http"
CACHE.mkdir(parents=True, exist_ok=True)
sys.path.insert(0, os.environ.get("BOT_DIR") or str(HERE.parent / "bot"))

os.environ.setdefault("BOT_TOKEN", "123456:TEST_TOKEN_NOT_REAL")
os.environ.setdefault("ADMINS", "1")
os.environ.setdefault("DATABASE_URL", "postgresql://localhost:1/none")

mode, out = sys.argv[1], sys.argv[2]

import requests
_real_get = requests.get

class R:
    def __init__(self, status, text, url):
        self.status_code, self.text, self.url = status, text, url
        self.ok = status < 400
    def json(self):
        return json.loads(self.text)

def fake_get(url, *a, **kw):
    key = hashlib.sha1(url.strip().encode()).hexdigest()
    f = CACHE / key
    if mode == "replay":
        if not f.exists():
            raise RuntimeError(f"not cached: {url}")
        d = json.loads(f.read_text(encoding='utf-8')); return R(d['s'], d['t'], d['u'])
    r = _real_get(url, *a, **kw)
    resp = R(r.status_code, r.text, url)
    f.write_text(json.dumps({'s': resp.status_code, 't': resp.text, 'u': url}), encoding='utf-8')
    return resp

requests.get = fake_get

from bot import i18n  # noqa
from utils.weather import get_weather_provider_module_by_

CITIES = {"ua": ["київ", "львів"], "en": ["london"], "ru": ["одесса"]}
SLUGS_FILE = HERE / ".cache" / "slugs.json"

async def resolve():
    if mode == "replay":
        return json.loads(SLUGS_FILE.read_text(encoding="utf-8"))
    mod = get_weather_provider_module_by_("meteoprog")
    slugs = {}
    for lang, cities in CITIES.items():
        for c in cities:
            res, exact = await mod.get_searched_data_with_(c, lang)
            if not exact:
                res = list(res.values())[0] if res else None
            slugs[f"{lang}:{c}"] = res
    SLUGS_FILE.write_text(json.dumps(slugs, ensure_ascii=False), encoding="utf-8")
    return slugs

def cases(mod):
    S = mod.SelectedInfo
    periods = [("now", S.now), ("today", S.today), ("tomorrow", S.tomorrow),
               ("week", S.week), ("fortnight", S.fortnight)]
    for title, time in periods:
        for hourly in (False, True):
            yield dict(time=time, time_title=title, hourly=hourly,
                       type="weather" if time != "review" else time)
    for d in (0, 2, 3, 7, 13):
        for hourly in (False, True):
            yield dict(time="tomorrow", time_title=str(d), day_index=d,
                       hourly=hourly and d <= 3, type="weather")

def main():
    slugs = asyncio.run(resolve())
    mod = get_weather_provider_module_by_("meteoprog")
    result = {}
    for key, slug in slugs.items():
        lang, city = key.split(":")
        for case in cases(mod):
            data = dict(case, city=slug, city_title=city.capitalize(), lang_code=lang)
            name = f"{key}|{case['time_title']}|h={case['hourly']}"
            with i18n.context(), i18n.use_locale(lang):
                try:
                    text = mod.get_information_about_weather_by_(dict(data))
                    many = mod.INFO.about_many_days
                    result[name] = {"text": text, "many": many,
                                    "max": dict(mod.MAX_TEMPS) if many else None,
                                    "min": dict(mod.MIN_TEMPS) if many else None}
                except Exception as e:
                    result[name] = {"error": f"{type(e).__name__}: {e}"}
    pathlib.Path(out).write_text(json.dumps(result, ensure_ascii=False, indent=1), encoding="utf-8")
    errs = [k for k, v in result.items() if "error" in v]
    print(len(result), "cases,", len(errs), "errors")
    for k in errs[:10]:
        print(" ", k, result[k]["error"][:150])

main()
