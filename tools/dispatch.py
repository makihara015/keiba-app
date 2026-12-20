"""外のスケジューラーから 5 分ごとに呼ばれ、非公開の keiba の定期の仕事を時刻どおりに起動する（2026-12-16）。

GitHub の定期の実行（schedule）は 2026 年 8 月ごろから、何時間も遅れたり来なかったりする（12/12〜15 に keiba でも起きた）。
手動の起動（workflow_dispatch）は確実に動くので、外のスケジューラー（cron-job.org）→ この keiba-app の dispatch.yml →
keiba の各 workflow を inputs.slot＝cron で起動する。keiba 側は slot の回を定期の回と同じに判定する（tools/actions_guard.py）。

- 時刻表は keiba の .github/workflows/*.yml の「# dispatch-cron: "..."」の行をそのまま読む（ここに写さない。時刻を変えても直すのは keiba 側だけ）。
  keiba 側は GitHub の定期（schedule）をやめた（二重に来て順番待ちの取り消し・分数の無駄が起きるため、12/16 確かめ役）。
- 予定の時刻から WINDOW 分以内で、その回（回の名前の「[cron]」で見分ける）が「予定の 5 分前」以後に無ければ起動する。
  取り消された回（順番待ちで押し出された回）は無かったものとして起動し直す。失敗した回は起動し直さない（netkeiba に断られた回を
  試し直さない決まりのため）。5 分ごとに呼ばれるので、取りこぼしても次で拾う。
- 1 つの起動が失敗しても残りは続け、最後に失敗があれば exit 1（Actions に失敗と出る）。
使い方: python3 tools/dispatch.py <keiba の .github/workflows フォルダ>   環境変数 GH_TOKEN（keiba の Actions を起動できるトークン）
"""
from __future__ import annotations

import datetime as dt
import json
import os
import re
import subprocess
import sys
from pathlib import Path

REPO = "makihara015/keiba"
WINDOW = 60      # 予定の時刻からこの分数までは起動する（5 分ごとに呼ばれるので何度も機会がある。遅すぎる回は keiba 側の遅れの上限で何もせずに終わる）
JST = dt.timezone(dt.timedelta(hours=9))


def field(spec: str, lo: int, hi: int) -> set[int]:
    vals: set[int] = set()
    for part in spec.split(","):
        step = 1
        if "/" in part:
            part, s = part.split("/")
            step = int(s)
        if part == "*":
            a, b = lo, hi
        elif "-" in part:
            a, b = (int(x) for x in part.split("-"))
        else:
            a = b = int(part)
        vals.update(range(a, b + 1, step))
    return vals


def matches(cron: str, t: dt.datetime) -> bool:
    """cron（UTC、5 つの欄）が時刻 t（UTC）に当たるか。日と曜日の両方を指定したときは cron と同じく「どちらか」。"""
    mi, ho, dom, mon, dow = cron.split()
    if t.minute not in field(mi, 0, 59) or t.hour not in field(ho, 0, 23) or t.month not in field(mon, 1, 12):
        return False
    dows = {d % 7 for d in field(dow, 0, 7)}
    d_ok, w_ok = t.day in field(dom, 1, 31), (t.isoweekday() % 7) in dows
    if dom != "*" and dow != "*":
        return d_ok or w_ok
    return d_ok and w_ok


def last_fire(cron: str, now: dt.datetime) -> dt.datetime | None:
    t = now.replace(second=0, microsecond=0)
    for _ in range(WINDOW + 1):
        if matches(cron, t):
            return t
        t -= dt.timedelta(minutes=1)
    return None


def gh(*args: str) -> str:
    return subprocess.check_output(["gh", *args], text=True)


def main() -> int:
    wf_dir = Path(sys.argv[1])
    now = dt.datetime.now(dt.timezone.utc)
    print(f"今 {now.astimezone(JST):%m/%d %H:%M} JST")
    started = failed = 0
    for f in sorted(wf_dir.glob("*.yml")):
        text = f.read_text(encoding="utf-8")
        crons = re.findall(r'^\s*#\s*dispatch-cron:\s*"([^"]+)"', text, flags=re.M)
        if not crons or not re.search(r"^\s*workflow_dispatch:", text, flags=re.M):
            continue
        state = None
        for cron in crons:
            at = last_fire(cron, now)
            if at is None:
                continue
            if state is None:
                # 手で止めた workflow（12/20 予算切れで止めた nk_predict など）は失敗にせず飛ばす
                try:
                    state = json.loads(gh("api", f"repos/{REPO}/actions/workflows/{f.name}")).get("state") or ""
                except subprocess.CalledProcessError as e:
                    print(f"::warning::{f.name}: 状態を読めなかった（{e}）。起動を試す")
                    state = ""
            if state and state != "active":
                print(f"{f.name} [{cron}]: 止めてある（{state}）ので起動しない")
                continue
            since = (at - dt.timedelta(minutes=5)).strftime("%Y-%m-%dT%H:%M:%SZ")
            label = f"{f.name} [{cron}]（予定 {at.astimezone(JST):%H:%M} JST）"
            try:
                runs = json.loads(gh("api", f"repos/{REPO}/actions/workflows/{f.name}/runs?per_page=50&created=>={since}"))
                mine = [r for r in runs.get("workflow_runs", [])
                        if f"[{cron}]" in (r.get("display_title") or "") and r.get("conclusion") != "cancelled"]
                if mine:
                    print(f"{label}: もう回がある（{mine[0]['status']} {mine[0].get('conclusion') or ''}）ので起動しない")
                    continue
                gh("workflow", "run", f.name, "-R", REPO, "--ref", "main", "-f", f"slot={cron}")
                print(f"{label}: 起動した")
                started += 1
            except subprocess.CalledProcessError as e:
                print(f"::error::{label}: 起動できなかった（{e}）")
                failed += 1
    print(f"起動 {started} 件、失敗 {failed} 件")
    summary = os.environ.get("GITHUB_STEP_SUMMARY")
    if summary:
        with open(summary, "a") as s:
            s.write(f"{now.astimezone(JST):%m/%d %H:%M} JST 起動 {started} 件、失敗 {failed} 件\n")
    return 1 if failed else 0


if __name__ == "__main__":
    sys.exit(main())
