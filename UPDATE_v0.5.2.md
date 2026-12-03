# TOEFL Training Studio v0.5.2 — 目標レベル別模範解答

v0.5.1 に上書きする差分更新。SQLite、既存学習履歴、study_site/data/study_data.json、Vercel設定は含まない。

- 18件のEmail学習専用例題に5.0目標（従来の簡潔な解答、70–93語）と6.0目標（本文を個別に充実、111–129語）の完成メール、和訳、構成解説を収録。初期表示は6.0。語数は空白区切りで宛名・署名を含む。
- PC・Androidの共通教材画面で選択可能。インポート済みModel Answers画面とPCの演習詳細にも目標レベルのフィルターを追加。従来データはレベル未指定のまま保持。
- ChatGPTへの評価リクエストを更新し、各問題・Interview各質問に5.0/6.0の模範解答各3種類を生成する指示に変更。新規モデルには target_band (文字列 "5.0" / "6.0") を付ける。旧JSONも受け付ける。
- 学習目標の5.0/6.0は公式セクションスコアを保証するものではない。個別のWritingタスクは0–5点。語数は学習上の目安であり、長さ自体で採点されるわけではない。参考: https://www.ets.org/toefl/test-takers/ibt/about/content/writing.html

## 更新
1. アプリを停止し、既存プロジェクトにZIPを上書き展開。念のため data/ をバックアップ。
2. conda activate toefl_training → python main.py。
3. GitHubに変更ファイルをcommit/push。静的サイトのデータ再生成は教材更新だけなら不要。Vercelで認証が有効なことを維持する。

PowerShell:

```powershell
git add -- app/static/app.js study_site/modules.js study_site/modules.css study_site/study.js study_site/learning_modules.json shared/email_advanced.txt shared/evaluation.schema.json scripts/build_learning.py prompts/evaluation.md tests/test_app.py tests/browser_learning_smoke.py UPDATE_v0.5.2.md
git status --short
git commit -m "Add 5.0 and 6.0 target model answers" -- app/static/app.js study_site/modules.js study_site/modules.css study_site/study.js study_site/learning_modules.json shared/email_advanced.txt shared/evaluation.schema.json scripts/build_learning.py prompts/evaluation.md tests/test_app.py tests/browser_learning_smoke.py UPDATE_v0.5.2.md
git push
```

テスト: Python API統合テスト、3 JSファイルの構文チェック、ChromiumによるPC幅・390px幅での学習モジュール切替を確認。実機・Vercelへのpushは未実施。新規模範解答の生成は更新後の添削リクエストから行う。過去の模範解答を自動で採点・改変しない。
