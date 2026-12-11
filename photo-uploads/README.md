# LIVE LOG 写真ZIPのアップロード

このフォルダに写真をまとめたZIPファイルをアップロードしてください。

## アップロード方法

1. GitHubでリポジトリ `yuta0626/live-log` を開きます。
2. `photo-uploads` フォルダを開きます。
3. **Add file → Upload files** を選びます。
4. PC内のZIPファイルをドラッグ＆ドロップします。
5. 下部の **Commit changes** を押します。ブランチは `main` を選んでください。

ZIPはこのフォルダの直下に置いてください。例：`nogizaka-photos.zip`

## ZIPの中身

ZIP内には画像ファイルを入れてください。サブフォルダに分けても構いません。

対応形式：JPG / JPEG / PNG / WebP

PDF、動画、文書は画像として取り込みません。ZIP内の画像はGitHub Actionsで検査し、最大1600px程度に縮小してWebPに変換します。画像の重複は除外します。

## 自動処理

ZIPをコミットすると「Process uploaded LIVE LOG photos」が自動実行されます。成功すると、次の場所に画像と一覧が追加されます。

- `photos/*.webp`：最適化された画像
- `photos/manifest.json`：LIVE LOGが読み込む画像一覧

処理が終わると、アップロードした元ZIPはリポジトリ容量を節約するため削除されます。元ZIPは念のためPCにも保管してください。

GitHubの **Actions** タブでワークフローが緑色のチェックになっていることを確認してください。その後、GitHub Pagesの更新完了を待ち、LIVE LOGを再読み込みします。

## 注意

- 画像の著作権・利用許諾はアップロードする人が確認してください。
- 公開リポジトリに登録した写真は、インターネット上に公開されます。
- ZIPは小さくまとめ、まずは数十枚程度で動作確認してください。
