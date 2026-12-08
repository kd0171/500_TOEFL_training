# TOEFL Training Studio v0.5.3 — Discussion / Interview learning examples

## 更新内容

- 16の共通テーマすべてにAcademic Discussionの学習専用例題（教授＋学生2名）を1問ずつ追加。5.0／6.0目標の回答各1件、合計32件。構成解説、全文和訳、重要表現の強調表示を含む。
- 16テーマのTake an Interviewに4問ずつの学習用セットを追加。64質問、5.0／6.0目標の回答各1件、合計128件。各質問の和訳、全文和訳、重要表現、6.0で追加した展開を表示する。個人経験は架空の学習例。
- 12種類のDiscussion機能、12種類のInterview質問機能、12種類の論拠カテゴリと両タスクの基本モジュールからも関連する学習例を参照できる。同じ例はカテゴリをまたいで再利用する。Interviewの機能・論拠モジュールでは1問ずつ抽出する。
- 既存96モジュール・293表現・18メール例題・86模擬試験セットは保持。
- PC版とAndroid向け静的サイトで共通の教材JSON/レンダラを利用。個人的な学習データやDB、Vercel設定は変更しない。

## 語数について

- Academic Discussion: 5.0目標 120～133語、6.0目標 155～166語。
- Take an Interview: 5.0目標 61～69語、6.0目標 80～91語。45秒で自然に発話するため5.0は短め。
- 目標レベルは学習上の区別であり、ETS認定スコアではない。発話速度には個人差がある。例題は独自作成で、既存模擬試験と類似テーマを含む。模擬試験の採点対象には追加しない。

## 更新方法

v0.5.2適用済みのルートディレクトリにこのZIPを上書き展開する。先にローカルサーバーを停止。データベースのバックアップは推奨。Conda環境再構築は不要。

```powershell
conda activate toefl_training
python main.py
```

Learning Modules から Task を Academic Discussion または Take an Interview に変更し、Moduleを選ぶ。テーマ、議論形式、質問タイプからアクセス可能。既定表示は6.0目標。

### Vercel（既存GitHub連携）

```powershell
git add -- study_site/modules.js study_site/modules.css study_site/learning_modules.json shared/discussion_models.txt shared/interview_models.txt scripts/study_models.py scripts/build_learning.py tests/test_app.py tests/browser_learning_smoke.py UPDATE_v0.5.3.md
git status --short
git commit -m "Add discussion and interview study model answers" -- study_site/modules.js study_site/modules.css study_site/learning_modules.json shared/discussion_models.txt shared/interview_models.txt scripts/study_models.py scripts/build_learning.py tests/test_app.py tests/browser_learning_smoke.py UPDATE_v0.5.3.md
git push
```

Generate static siteの実行は不要。公開済み `study_site/data/study_data.json` を変更しない。Vercelのデプロイ完了後、既存URLを再読み込みする。

## 教材の再生成

```powershell
python scripts/build_learning.py
```

`shared/discussion_models.txt` と `shared/interview_models.txt` は教材の編集用ソース。JSONは生成物。

## 確認

生成時のカテゴリ網羅・語数・和訳・ハイライト検証、Python API統合テスト、Node構文チェック、Chromium 1366px/390px共通レンダラの切替・和訳・復習表示テスト成功。実際のVercelデプロイやWindows/Android実機の確認は未実施。
