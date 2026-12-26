# ver.337 AI調査結果取り込み — JSON v1

ChatGPTで公演を調査したら、以下の形式で出力する。コードフェンスも貼り付け可。複数公演は concerts 配列へ追加する。
次は架空のテスト例であり、実公演として登録しない。

```json
{
  "schemaVersion": 1,
  "concerts": [
    {
      "artist": "架空バンド",
      "date": "2025-01-01",
      "showId": "single",
      "showLabel": "",
      "liveName": "架空ライブ",
      "venue": "架空会場",
      "prefecture": "東京",
      "officialUrl": "",
      "logoUrl": "",
      "logoSourceUrl": "",
      "confidence": "medium",
      "status": "candidate",
      "songs": [
        {"order": 1, "title": "曲A", "section": "main"},
        {"order": 2, "title": "曲B", "section": "encore"},
        {"order": 3, "title": "曲A", "section": "encore2"}
      ],
      "sources": [],
      "differences": [],
      "unresolved": [],
      "reviewedAt": ""
    }
  ]
}
```

- 必須：schemaVersion=1、concerts（単一は concert でも可）、artist、date、showId、confidence、status、songs、各曲の order/title/section。date は YYYY-MM-DD 推奨（日本語、スラッシュ等も対応）、showId は単一公演なら single、同日複数なら実際の識別子（例 18:00）。公演日・区分は必ず確認。
- confidence: high / medium / low / hold。status: confirmed / candidate / hold。high+confirmed は2以上の別ホスト（転載元が明示されれば集約）の full/normalized が必要。未解決事項がある場合や hold は転記不可。確定と称する貼り付け内容は外部での根拠確認が前提であり、アプリ自体は原文を再調査しない。
- sources: {url（HTTPS）, name, result, count（補正後曲数）, rawCount（原曲数・任意）, originUrl（既知の転載元・任意）, detail（根拠）}. result: full（補正前から全順・境界一致）, normalized（補正後に全順・境界一致）, order（曲順一致・境界不明）, partial, unordered, different, found, failed。full/normalized/order の count は推奨曲数と同じこと。補正前件数は full のみ。異なるサイトの独立性は未確認の場合がある。different は detail に相違解消根拠を明記し未解決なら unresolved に記録する。
- 曲目は配列。order は1から連番、section は main, encore, encore2（順序を戻さない）。記事番号 articleNumber、rawTitle、medley（グループ名）、version は任意。再演は別項目のまま。SE等を先に判断。メドレーは実演順で展開する。
- logoUrl を指定する場合は officialUrl と logoSourceUrl も必須。すべてHTTPS。公演に対応する公式画像だけを使用する。
- differences/unresolved は文字列配列。重大な矛盾が残るなら status=hold または unresolved に理由を残す。取り込み済み候補の手動確定はUIで確認理由を入力する（外部入力の userReview は信用しない）。
- 公開DBは data/researched-setlists337.json。初期登録は今回本文照合済みの公演のみ。個人のデータを一切入れない。端末DBは localStorage の liveLogResearch337。既存確定データに弱い更新は禁止。競合時は理由と確認が必要。端末DBはJSON出力・通常バックアップに対応。
- 簡易テキスト：アーティスト：乃木坂46、日付：YYYY-MM-DD、公演区分：single、公演名：…、会場：…、都道府県：… に続け本編、曲名（1行ずつ）、アンコール、曲名、ダブルアンコール等。省略されたアーティスト・日付は画面の入力から引き継ぐ。簡易入力は候補扱い、確定には明示的な確認理由が必要。
- AI調査結果取り込み→内容確認→詳細・台帳照合→選択公演DB登録（実績変更なし）または転記（実績が変わる）。通常「転記」はDB、信頼性の十分な保存済み比較のみを優先。外部検索は「旧検索（補助）」を押すまで起動しない。
- 同日複数の新規公演は showId を区別する。既存の同日実績に区分が付いておらず識別できない場合は安全のため保留。楽曲マークは従来どおりの日単位で、個別公演ごとのマークには未対応。
