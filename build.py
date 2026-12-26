"""Сборка страницы: python build.py

Проверяет data.json, вставляет его в template.html и пишет index.html — один файл без внешних загрузок.
"""
import json
import re
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
# Пересказы и копии документов на чужих сайтах: в названии источника должна быть пометка «вторичный источник»
PRESS = r"//(?:www\.|en\.)?(finance\.yahoo|finviz|fool|techcrunch|tomshardware|siliconangle|datacenterdynamics|technode|techpowerup|sedaily|ksl|pubt)\."
EXTERNAL = r"<script[^>]+src=|<link[^>]+href=|@import|url\(\s*['\"]?http|\bfetch\("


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


def main():
    data = json.loads((HERE / "data.json").read_text(encoding="utf-8"))
    template = (HERE / "template.html").read_text(encoding="utf-8")
    bad = check(data)
    if template.count("__DATA__") != 1:
        bad.append("метка __DATA__ нужна в шаблоне ровно одна")
    if re.search(EXTERNAL, template):
        bad.append("внешняя загрузка в шаблоне")
    if bad:
        sys.exit("не собрано:\n  " + "\n  ".join(bad))
    packed = json.dumps(data, ensure_ascii=False, separators=(",", ":")).replace("</", "<\\/")
    page = template.replace("__DATA__", packed)
    (HERE / "index.html").write_text(page, encoding="utf-8", newline="\n")
    core = sum(n["core"] for n in data["nodes"])
    print(f"центр {core}, вокруг {len(data['nodes']) - core}, связей {len(data['edges'])}, {len(page.encode())} байт")


if __name__ == "__main__":
    sys.stdout.reconfigure(encoding="utf-8")
    sys.stderr.reconfigure(encoding="utf-8")
    main()
