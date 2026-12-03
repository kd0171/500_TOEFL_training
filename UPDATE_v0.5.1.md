# TOEFL Training Studio v0.5.1 — 学習教材・表示更新

## 更新方法（v0.5.0から）
1. PC版を停止（Ctrl+C）。
2. この更新ZIPを現在のプロジェクトのルートに展開し、同名ファイルを上書きします。`study_site/` 等の既存フォルダに内容を重ねてください。フォルダ全体を削除しないでください。
3. 既存のConda環境 `toefl_training` で `python main.py` を実行。
4. Learning Modules → Write an Email → Email — 基本表現と構成。

SQLite、学習履歴、study_site/data/study_data.json、Vercel設定は更新ZIPに含めていません。依存ライブラリの追加はありません。

## Vercel更新
プロジェクトルートで以下を実行（既にGitHub連携済みの場合）。

```powershell
git add -- study_site/modules.js study_site/modules.css study_site/learning_modules.json shared/learning_source.txt shared/email_formats.txt scripts/build_learning.py tests/test_app.py tests/browser_learning_smoke.py UPDATE_v0.5.1.md
git diff --cached --stat
git commit -m "Improve learning modules and email format examples" -- study_site/modules.js study_site/modules.css study_site/learning_modules.json shared/learning_source.txt shared/email_formats.txt scripts/build_learning.py tests/test_app.py tests/browser_learning_smoke.py UPDATE_v0.5.1.md
git push
```

Vercelの既存Git連携設定で新しいデプロイが実行されます。完了後、Androidでページを更新。今回の教材だけの変更には Generate static site は不要です。既存の認証設定は維持してください。

## 変更内容
- 96モジュール、293表現（旧277に16表現を追加）。
- 基礎Emailの例題3件と、15のEmail機能カテゴリそれぞれに1件、合計18件の新規学習専用例題・完成メール・全文和訳・5段階の解説。
- 宛名、書き出し、本文、締めの一文、結び・署名の順で基礎表現を分類。
- 全表現に明示ラベルと例文内の対象表現の強調（活用形・可変部分を考慮）。
- PC、Androidで共通の表示。英語を隠すモードも維持。
- 公式問題ではなく独自の例題。メールの形式は学習用の推奨であり、固定の形式をETSが必須としているという意味ではありません。

## 教材の再生成（開発用）
`python scripts/build_learning.py` でJSONを再生成できます。

## 検証
- 教材生成・対象表現の文字列一致検証、JavaScript構文、既存API統合テスト成功。
- Playwright/Chromiumで実際の共通レンダラーをPC幅と390px幅で表示し、カテゴリ切替、例文強調、完成メール、英語非表示・再表示を確認。
- ブラウザのlocalhost直接アクセスは実行環境の制限で不可。UI検証はローカル教材と実際の共通JS/CSSを読み込む方式。Windows/Android実機およびVercelへのpush・デプロイは未実施。
