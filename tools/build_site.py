"""非公開の keiba の reports から、公開用のページ（site/）を作る。

- app.html → index.html（予想アプリ）、horses.html（馬データ）、bets.html（競馬収支）
- 中のリンクの claude.ai のページを、このサイトの中のページに付け替える
- 公開用のファイルは <head> を持たない（claude.ai で公開するときに包まれる）ので、
  文字コード（UTF-8）と画面幅の宣言を付けて包む（付けないと Android の Chrome などで文字化けする、2026-11-04 drive_sync と同じ）
- 検索エンジンに載らないよう noindex を付ける（robots.txt はサイトの直下でないと効かないので置かない）（リンクを知っている人に見せる用。URL を知っていれば誰でも見られる）
使い方: python3 tools/build_site.py <keiba の reports フォルダ> <出力フォルダ>
"""
import re
import sys
from pathlib import Path

PAGES = {"app.html": "index.html", "horses.html": "horses.html", "bets.html": "bets.html"}
# claude.ai のページ → このサイトの中のページ（2026-12-12 時点の 3 つ）
LINKS = {
    "8NtuojTNdyWAsMJzk6igLe": "./",            # 予想アプリ
    "AqPCr7iccpAgvKaKE1p1Ms": "horses.html",   # 馬データ
    "WXMb2q69PFmsBozy8g5MWg": "bets.html",     # 競馬収支
}
HEAD = ('<!doctype html>\n<html lang="ja"><head><meta charset="utf-8">'
        '<meta name="viewport" content="width=device-width,initial-scale=1,viewport-fit=cover">'
        '<meta name="robots" content="noindex,nofollow"></head><body>\n')
TAIL = "\n</body></html>\n"


def build(src: Path, out: Path) -> None:
    out.mkdir(parents=True, exist_ok=True)
    for name, dest in PAGES.items():
        f = src / name
        if not f.exists():
            sys.exit(f"{f} がありません")
        t = f.read_text(encoding="utf-8")
        for aid, local in LINKS.items():
            t = t.replace(f"https://claude.ai/artifact/{aid}", local)
        left = sorted(set(re.findall(r"https://claude\.ai/artifact/[A-Za-z0-9]+", t)))
        if left:
            print(f"::warning::{name} に付け替えていない claude.ai のリンク: {' '.join(left)}")
        (out / dest).write_text(HEAD + t + TAIL, encoding="utf-8")
        print(f"{name} → {dest}（{len(t):,} 文字）")


if __name__ == "__main__":
    build(Path(sys.argv[1]), Path(sys.argv[2]))
