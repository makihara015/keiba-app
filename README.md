# keiba-app

自分用の競馬予想アプリの公開用リポジトリです。中身（予想アプリ・馬データ・収支）は非公開のリポジトリで作られ、`.github/workflows/publish.yml` が 15 分ごとに取り込んで GitHub Pages で公開します。

- 予想アプリ: https://makihara015.github.io/keiba-app/
- 馬データ: https://makihara015.github.io/keiba-app/horses.html
- 競馬収支: https://makihara015.github.io/keiba-app/bets.html

このリポジトリにはアプリの中身は入れていません（公開のたびに作り、Pages にだけ置きます）。

## 初めの準備（済み・期限切れのときに見る）

1. Settings → Pages → Build and deployment の Source を「GitHub Actions」にする。
2. Settings → Secrets and variables → Actions に `KEIBA_TOKEN`（非公開の keiba だけを読める fine-grained の個人用トークン、Contents は Read-only）を入れる。**トークンには期限がある**ので、切れたら作り直して入れ直す（切れると Actions が「失敗」になり、アプリの更新が止まる）。
