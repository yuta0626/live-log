# 検証方法

リポジトリ直下で実行する。

- `node scripts/test-setlist.cjs` で曲順比較、模擬保存、写真の判定・並び順を検証。
- `node scripts/test-photo-manager.cjs` で保存済みの一覧と代替画像を使い、スマホ幅とPC幅で連続採用・除外・取り消し・ページをまたぐ移動を確認。playwright-core と Chromium が必要。必要なら PLAYWRIGHT_CORE にモジュールの絶対パス、CHROME_PATH にブラウザ実行ファイルを設定。
- `python scripts/photo_checkpoint.py` で写真の再試行、公開期間、判定条件、キャッシュ統合を検証。
- 公開後は GitHub Actions の該当テストと Pages の結果を確認。外部画像の配信可否は代替画像のテストと分けて確認する。
- `node scripts/test-setlist-date.cjs` は写真管理テストと同じブラウザ環境で実行。入力、カレンダー同期、無効日付、ボタンとEnterによる送信内容を模擬通信で確認する。
