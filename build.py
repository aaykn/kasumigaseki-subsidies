#!/usr/bin/env python3
"""gBizINFO「補助金情報」CSV(zip) から、省庁ごと・年ごとのJSONと、閲覧ページを作る。

使い方:
  data/ フォルダに gBizINFO の補助金情報 zip を1つ置いて  python build.py
  -> docs/index.html と docs/data/*.json ができる(GitHub Pagesで公開)
標準ライブラリだけで動く(追加インストール不要)。
"""
import csv
import json
import shutil
import sys
import zipfile
from datetime import datetime, timezone, timedelta
from pathlib import Path

ROOT = Path(__file__).parent
DATA_DIR = ROOT / "data"
OUT = ROOT / "docs"
JST = timezone(timedelta(hours=9))

# 発行元 -> 親の省庁。ここに無い発行元は、そのまま1つの省庁として扱う。
PARENT = {
    "中小企業庁": "経済産業省",
    "資源エネルギー庁": "経済産業省",
    "特許庁": "経済産業省",
    "林野庁": "農林水産省",
    "水産庁": "農林水産省",
    "国税庁": "財務省",
    "原子力規制委員会": "環境省",
    "宮内庁": "内閣府",
}
YEAR_MIN, YEAR_MAX = 2017, 2025  # これ以前/以降は1つにまとめる


def find_zip():
    zips = sorted(DATA_DIR.glob("*.zip"), key=lambda p: p.stat().st_mtime)
    if not zips:
        sys.exit("data/ フォルダに gBizINFO の補助金情報 zip を置いてください")
    return zips[-1]


def parse_amount(s):
    s = (s or "").strip()
    if not s:
        return None
    try:
        return int(float(s))
    except ValueError:
        return None


def year_key(date):
    """証明日の年。日付が空欄・不正なものは 0(「日付なし」)にする。"""
    try:
        y = int(date[:4])
    except (ValueError, TypeError):
        return 0
    return min(max(y, YEAR_MIN), YEAR_MAX)


def main():
    zpath = find_zip()
    ministries = {}  # 親 -> {"subs": {発行元: 件数}, "years": {key: [records]}, "latest": str}
    seen = set()
    total = 0
    with zipfile.ZipFile(zpath) as z:
        name = next(n for n in z.namelist() if n.lower().endswith(".csv"))
        with z.open(name) as raw:
            import io
            reader = csv.DictReader(io.TextIOWrapper(raw, encoding="utf-8-sig", newline=""))
            for r in reader:
                issuer = (r.get("発行元") or "").strip() or "不明"
                parent = PARENT.get(issuer, issuer)
                amount = parse_amount(r.get("金額"))
                date = (r.get("証明日") or "").strip()
                key = (r.get("法人番号"), r.get("名称"), amount, date, issuer)
                if key in seen:
                    continue
                seen.add(key)
                m = ministries.setdefault(parent, {"subs": {}, "years": {}, "latest": ""})
                m["subs"][issuer] = m["subs"].get(issuer, 0) + 1
                if date > m["latest"]:
                    m["latest"] = date
                m["years"].setdefault(year_key(date), []).append(
                    [(r.get("商号または名称") or "").strip(), r.get("法人番号"), (r.get("名称") or "").strip(), amount, date, issuer]
                )
                total += 1

    # 出力先を作り直す(古い分割ファイルが残らないように)
    if (OUT / "data").exists():
        shutil.rmtree(OUT / "data")
    (OUT / "data").mkdir(parents=True, exist_ok=True)

    order = sorted(ministries, key=lambda k: -sum(ministries[k]["subs"].values()))
    manifest = {
        "generated": datetime.now(JST).strftime("%Y-%m-%d"),
        "source": zpath.name,
        "total": total,
        "ministries": [],
    }
    for i, name in enumerate(order, 1):
        m = ministries[name]
        mid = f"m{i}"
        subs = sorted(m["subs"].items(), key=lambda kv: (kv[0] != name, -kv[1]))  # 本省を先頭に
        sub_names = [s for s, _ in subs]
        years = []
        for y in sorted(m["years"], reverse=True):
            recs = m["years"][y]
            for rec in recs:  # 発行元は番号にして軽くする
                rec[5] = sub_names.index(rec[5])
            (OUT / "data" / f"{mid}_{y}.json").write_text(
                json.dumps(recs, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
            label = "日付なし" if y == 0 else (f"{y}年以前" if y == YEAR_MIN else (f"{y}年以降" if y == YEAR_MAX else f"{y}年"))
            years.append({"key": str(y), "label": label, "count": len(recs)})
        manifest["ministries"].append({
            "id": mid, "name": name, "count": sum(m["subs"].values()), "latest": m["latest"],
            "subs": [{"name": s, "count": c} for s, c in subs], "years": years,
        })

    # 交付先ごとの索引(法人番号の下2桁で100ファイルに分ける)。
    # {法人番号: [名称, [[省庁の番号, 発行元の番号, 日付, 事業名, 金額], ...]]}
    # 名称は日付が一番新しい行のものを使う。
    corps = {}
    for mi, name in enumerate(order):
        for recs in ministries[name]["years"].values():
            for rec in recs:
                h = (rec[1] or "").strip()
                if not h:
                    continue
                c = corps.setdefault(h, ["", [], ""])
                c[1].append([mi, rec[5], rec[4], rec[2], rec[3]])
                if not c[0] or rec[4] > c[2]:
                    c[0], c[2] = rec[0], rec[4]
    buckets = {}
    for h, (nm, rows, _) in corps.items():
        rows.sort(key=lambda x: x[2], reverse=True)
        buckets.setdefault(h[-2:], {})[h] = [nm, rows]
    (OUT / "data" / "c").mkdir()
    for b, d in buckets.items():
        (OUT / "data" / "c" / f"{b}.json").write_text(
            json.dumps(d, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    manifest["corps"] = len(corps)

    (OUT / "data" / "manifest.json").write_text(
        json.dumps(manifest, ensure_ascii=False, separators=(",", ":")), encoding="utf-8")
    (OUT / "index.html").write_text((ROOT / "template.html").read_text(encoding="utf-8"), encoding="utf-8")
    print(f"ok: {total} rows, {len(order)} ministries, source={zpath.name}")


if __name__ == "__main__":
    main()
