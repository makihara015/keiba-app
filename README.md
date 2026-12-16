# keiba-app

自分用の競馬予想アプリの公開用リポジトリです。中身（予想アプリ・馬データ・収支）は非公開のリポジトリで作られ、`.github/workflows/publish.yml` が 15 分ごとに取り込んで GitHub Pages で公開します。

- 予想アプリ: https://makihara015.github.io/keiba-app/
- 馬データ: https://makihara015.github.io/keiba-app/horses.html
- 競馬収支: https://makihara015.github.io/keiba-app/bets.html

このリポジトリにはアプリの中身は入れていません（公開のたびに作り、Pages にだけ置きます）。

## 初めの準備（済み・期限切れのときに見る）

1. Settings → Pages → Build and deployment の Source を「GitHub Actions」にする。
2. Settings → Secrets and variables → Actions に `KEIBA_TOKEN`（非公開の keiba だけの fine-grained の個人用トークン。Contents は Read-only、Actions は Read and write〔dispatch.yml が keiba の仕事を起動するため、12/16〕、期限なし）を入れる。
3. 外のスケジューラー（cron-job.org）が 5 分ごとに `dispatch.yml` を API で起動する（keiba-app の Actions だけを読み書きできる別のトークンを使う）。GitHub の定期の実行は何時間も遅れたり来なかったりするため（12/16）。**トークンには期限がある**ので、切れたら作り直して入れ直す（切れると Actions が「失敗」になり、アプリの更新が止まる）。
