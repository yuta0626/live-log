# セットリスト検索の初回設定

1. [GitHub App の登録](https://github.com/settings/apps/new)で自分のアカウントだけにインストール可能なアプリを作成。Homepage は https://yuta0626.github.io/live-log/ 、Callback URL は https://yuta0626.github.io/live-log/github-login.html 。Webhook はオフ、ユーザーアクセストークンの期限は有効。Repository permissions は Actions を Read and write、Contents を Read-only にし、live-log のみにインストール。
2. [Cloudflare](https://dash.cloudflare.com/) の Workers & Pages で新規 Worker を作り、エディターで [setlist.mjs](setlist.mjs) を全文貼り付けて公開。Settings の Variables and Secrets で GitHub App の Client ID を CLIENT_ID、生成した Client secret を **Secret 型** の CLIENT_SECRET に登録して再デプロイ。秘密値はコードやチャットに記載しない。
3. LIVE LOG の「GitHub認証設定」に自分の Worker の https://名前.サブドメイン.workers.dev を入力し、GitHub で承認。以後は同じブラウザで「転記」を使用。認可失効やサイトデータ消去時は再連携する。

ブラウザには暗号化したセッションが残り、持ち出されると検索に使えるため共有端末では使わない。設定欄を空にして確定すると端末から削除。紛失時などは GitHub の Authorized GitHub Apps で承認を取り消す。検索条件と検索結果は従来どおり公開される。
