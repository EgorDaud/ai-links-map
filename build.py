"""Сборка страниц: python build.py

Проверяет data.json, вставляет его в template.html и пишет index.html, а с переводом из i18n/en.json — en/index.html.
Каждая страница — один файл без внешних загрузок.
"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
# Пересказы и копии документов на чужих сайтах: в названии источника должна быть пометка «вторичный источник»
PRESS = r"//(?:www\.|en\.)?(finance\.yahoo|finviz|fool|techcrunch|tomshardware|siliconangle|datacenterdynamics|technode|techpowerup|sedaily|ksl|pubt|trendforce|koreajoongangdaily|businesstoday|thenextweb|investingnews|automotiveworld|9to5mac|pbs|bisnow|stockanalysis)\."
EXTERNAL = r"<script[^>]+src=|<link[^>]+href=|@import|url\(\s*['\"]?http|\bfetch\("


CYRILLIC = re.compile("[А-Яа-яЁё]")


def check(data):
    bad = []
    nodes, edges, meta = data["nodes"], data["edges"], data["meta"]
    ids = {n["id"] for n in nodes}
    zones = {z["key"]: z["core"] for z in meta["zones"]}
    for name, items in (("компании", nodes), ("связи", edges)):
        if len({x["id"] for x in items}) != len(items):
            bad.append(f"повтор id: {name}")
    for x in nodes + edges:
        bad += [f"{x['id']}: пустое поле {k}" for k, v in x.items() if v in (None, "", [])]
        for s in x["sources"]:
            if not s["url"].startswith("https://"):
                bad.append(f"{x['id']}: источник не https: {s['url']}")
            if re.search(PRESS, s["url"]) and "вторичн" not in s["title"]:
                bad.append(f"{x['id']}: нет пометки «вторичный источник»: {s['url']}")
    for n in nodes:
        if zones.get(n["zone"]) is not n["core"]:
            bad.append(f"{n['id']}: зона {n['zone']} не подходит")
    for e in edges:
        if not {e["from"], e["to"]} <= ids or e["from"] == e["to"]:
            bad.append(f"{e['id']}: неверные стороны связи")
        if e["type"] not in meta["types"]:
            bad.append(f"{e['id']}: неизвестный тип {e['type']}")
    return bad


def translate(value, text, missing):
    if isinstance(value, dict):
        return {k: translate(v, text, missing) for k, v in value.items()}
    if isinstance(value, list):
        return [translate(v, text, missing) for v in value]
    if isinstance(value, str) and CYRILLIC.search(value):
        if value not in text:
            missing.add(value)
        return text.get(value, value)
    return value


def translate_template(template, ui, bad):
    # Сначала длинные куски, чтобы короткие не попали внутрь них
    for ru, en in sorted(ui, key=lambda x: -len(x[0])):
        if ru not in template:
            bad.append(f"в шаблоне нет куска из i18n/en.json: {ru}")
        template = template.replace(ru, en)
    # Русские комментарии в английскую страницу не попадают
    template = re.sub(r"/\*[^*]*[А-Яа-яЁё][^*]*\*/\n?", "", template)
    template = re.sub(r"[ \t]*(?<![:'\"])// [^\n]*[А-Яа-яЁё][^\n]*", "", template)
    for line in template.splitlines():
        if m := CYRILLIC.search(line):
            bad.append("в шаблоне остался русский текст: " + line[max(0, m.start() - 60):m.end() + 60])
    return template


def stop(bad):
    if bad:
        sys.exit("не собрано:\n  " + "\n  ".join(bad))


def write(path, template, data):
    packed = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    page = template.replace("__DATA__", packed)
    path.parent.mkdir(exist_ok=True)
    path.write_text(page, encoding="utf-8", newline="\n")
    return len(page.encode())


def main():
    data = json.loads((HERE / "data.json").read_text(encoding="utf-8"))
    template = (HERE / "template.html").read_text(encoding="utf-8")
    bad = check(data)
    if template.count("__DATA__") != 1:
        bad.append("метка __DATA__ нужна в шаблоне ровно одна")
    if re.search(EXTERNAL, template):
        bad.append("внешняя загрузка в шаблоне")
    en = json.loads((HERE / "i18n/en.json").read_text(encoding="utf-8"))
    missing = set()
    data_en = translate(data, en["text"], missing)
    bad += [f"нет перевода в i18n/en.json: {x}" for x in sorted(missing)]
    template_en = translate_template(template, en["ui"], bad)
    stop(bad)
    sizes = write(HERE / "index.html", template, data), write(HERE / "en/index.html", template_en, data_en)
    core = sum(n["core"] for n in data["nodes"])
    print(f"центр {core}, вокруг {len(data['nodes']) - core}, связей {len(data['edges'])}, байт: русская {sizes[0]}, английская {sizes[1]}")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    main()
