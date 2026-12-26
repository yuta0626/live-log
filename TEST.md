# 検証方法

リポジトリ直下で実行する。

- `node scripts/test-setlist.cjs` で曲順比較、模擬保存、写真の判定・並び順を検証。
- `node scripts/test-photo-manager.cjs` で保存済みの一覧と代替画像を使い、スマホ幅とPC幅で連続採用・除外・取り消し・ページをまたぐ移動を確認。playwright-core と Chromium が必要。必要なら PLAYWRIGHT_CORE にモジュールの絶対パス、CHROME_PATH にブラウザ実行ファイルを設定。
- `python scripts/photo_checkpoint.py` で写真の再試行、公開期間、判定条件、キャッシュ統合を検証。
- 公開後は GitHub Actions の該当テストと Pages の結果を確認。外部画像の配信可否は代替画像のテストと分けて確認する。
- Node.js 22 以上で `node scripts/test-auth.mjs` を実行し、本人限定、改ざん拒否、更新、検索要求、結果取得を模擬検証。
- `node scripts/test-concert-date.cjs` で日本語の日時欄へのTab移動・中央クリック・8桁入力・模擬送信を検証。ブラウザ設定は写真管理テストと共通。
- ver.321では年別Wikiと曲目表の別年・別日・別アーティスト・重複を検証。実ページの再解析ではBUMP 2014-07-15の3サイトで19曲が一致。


- `python scripts/test-setlist-discovery.py` で候補の再利用、リンク・サイトマップ、robots、429停止、模擬ワークフローのSerpApi不使用を検証。実ネットワークへは接続しない。
- ver.325: `node scripts/test-setlist.cjs` のまとめ公演テストでは保存・再読込・共通情報・費用・他日マーク維持・対象ID変更拒否を確認。`python scripts/test-setlist-discovery.py` で対象年月、URL重複、引用元、3サイト早期終了、キャッシュを検証。

- ver.326: `node scripts/test-setlist.cjs` で本番台帳による別名、誤照合、未知曲、候補不一致、旧スナップショットからの18曲再比較、単独・まとめ公演の保存と再読込、保存済み公演の照合を確認。`python scripts/test-setlist-discovery.py` でアーティスト別別名、アンコール未取得と相違、関連性フィルタ、従来の無料探索を検証。外部通信はなし。

- ver.327: `node scripts/test-setlist.cjs`（本番台帳、保存済み12/10・9/16、公演別キャッシュ、誤字補正と曖昧な照合の拒否、転記・再読込）、`python scripts/test-setlist-discovery.py`（通信なしの模擬探索、同一URL404、リダイレクト、引用元、補正履歴、早期終了）、`node scripts/test-auth.mjs` を検証。

- ver.328: 保存済み2019-07-13、2017-09-16、2017-12-10をJS/Pythonで再比較。SE明示/推定、正式副題優先、未知曲・実演奏の重複保持、部分先頭一致除外、異説による早期終了拒否、保存済み再利用、まとめ公演転記・再読込を検証。マーク・費用・別日・グループを維持。実サイト通信なし。

- ver.329: 保存済み3公演の再比較、個別曲支持・部分資料区別、既知の別日拒否、英語表記、robots転送・同一サイト排他、6サイト模擬通信の逐次/並列比較、相違曲の検索候補、転記・保存・再読込・認証を実行。実サイトのアクセス制限・応答時間で性能は変動する。

- ver.330: 保存済み3公演の再比較（SAVED_REPLAYに配列JSONを指定）、予想記事・複数パターンの除外、正式副題を含むアンコール注記の安全性、曲順不定の集合証拠、同一ホスト矛盾の棄権、再利用・重点探索・早期確認候補条件をオフラインテスト。GitHubのparser-testsに同じテストを追加。

### ver.331
保存済み2019-09-21・09-22を追加。番号見出し、記事リンク文字、同名正式曲の保護、部分取得、robots不正応答の反復抑制を確認。既存の単独・グループ転記、キャッシュ、曲順、誤字、SE回帰を継続。途中保存の実GitHub pushは新規公演取得時に確認。

## ver.332
- parser-tests.yml で保存済み検索を使用。scripts/test-setlist-discovery.py、scripts/test-setlist.cjs、node scripts/test-auth.mjs。別ツアー、台帳登録済み曲、異なる日付、空の検索応答、途中保存、見出し混在を確認。
- Public search smoke test は一時ディレクトリで履歴なしの短時間実検索を行う。検索条件のみ指定し、記事URLと正解は渡さない。取得と比較成立は別々に判定。公開データを変更しない。

## ver.333
- parser-tests.yml で日付表、混在、期間、数字URL、検索本文、タイムアウト、JSON-LD、曲名注記、SE根拠、台帳なし、同期CSVの昼夜区別、単独・グループ転記を確認する。
- search-probe.yml は手動実行のみ。隔離ディレクトリ、正解・記事URL・既存履歴なし。検索時間短縮版であり、RESULT compare はNodeによる比較。ブラウザでの同期CSV追加と実績への書込みは含まない。未成立時も終了コードだけで成功と見なさない。

## ver.334
- python scripts/test334.py で異なる公演の保存、古い結果の拒否、同日複数の索引、日程内のM・EN・WEN連番と再演を検証。
- node scripts/test-receive334.cjs で仮想時計、通信断、再読み込み、起動待ち、ID不一致、遅延到着、Actions失敗を検証。ローカルの空のリモートに2クローンから並行保存し、新しい基点への再試行後に2件とも残った。
- INDEX334=data/live-index334.json node scripts/test-setlist.cjs で7公演を再比較。BUMP 2017-09-16、12-10は18曲、本編16。2019-07-13、09-21は19曲、09-22は20曲、11-04は21曲、各本編17。乃木坂 2020-02-24は50曲、本編46。手動のPublic search smoke testは検索履歴にない日だけ空の作業場所で確認する。CSVは探索後の比較時のみ利用。
- 索引から乃木坂50曲をテスト用の単独実績に転記し、再構築した画面データの曲順・アンコールと既存グループの不変を照合。歌唱注記の後の補足と単独の※を区別する。

## ver.335
- REPLAY335=verify INDEX334=data/live-index334.json node scripts/test-setlist.cjs で同期CSVと索引を照合し、2022年の3公演をテスト用ストレージに転記して曲順、アンコール、再読込とグループ維持を確認。
- python scripts/test334.py で旧保存形式・新旧競合、番号欠落、追加調査を確認。node scripts/test-receive334.cjs で待機、再読込、古いID、失敗、通信断からの再試行を確認。
- 公開検索の実測は PROGRESS.md 参照。検索試験用ワークフローは手動実行に戻し、本番実績や検索履歴に書き込まない。
