# TOEFL Training Studio — v0.4.0 (initial implementation)

Windows / local browser / Python FastAPI + SQLite. 日本語の学習管理画面と英語の試験画面。対象は2026年形式の Write an Email、Write for an Academic Discussion、Take an Interview。非公式のオリジナル練習教材です。

## Windows + Conda
Anaconda Prompt または Miniforge Prompt で、ZIPを展開したフォルダに移動して実行します。

```bat
cd /d "C:\path\to\TOEFL_Training"
conda env create -f environment.yml
conda activate toefl_training
python main.py
```

ブラウザで http://127.0.0.1:8000/ を開く。終了はターミナルで Ctrl+C。2回目からは `conda activate toefl_training` → `python main.py` だけ。`start.bat` も利用可能（Condaが利用できるコマンドプロンプトから起動）。既存の `toefl_training` 環境はそのまま利用できます。必要時のみ `python -m pip install -r requirements.txt`。Windows Defenderの外部公開許可は不要です。サーバーは127.0.0.1に限定します。

## 学習
1. Dashboard または Question Bank → Start → Exam / Practice。ExamではEmail 420秒、Discussion 600秒、Interview各45秒。Practiceは開始前に時間を変更でき、Interviewを途中終了できます。
2. Writingは自動保存・語数・タイマー・提出。リロード時にサーバーの期限を維持します。Speakingは外部機器で録音し、ブラウザの英語TTSまたは同梱のオフライン合成音声で質問を再生します。最初のPlay操作後、応答時間終了時に次問へ進みます。自動再生がブラウザに制限された場合はPlay操作が必要です。外部録音機器の動作はアプリでは制御しません。
3. 提出後のReflectionで日本語の意図、未表現、論拠、疑問を記録。Interviewは各問の書き起こしも入力可能。書き起こしの文法は修正しないでください。提出原文は変更しません。各フォームを保存してください。
4. Download evaluation request JSONを押し、ファイルをChatGPTにアップロード。「添付JSONに含まれるinstructionsとoutput_schemaに従い、結果を1つのJSONファイルで出力してください」と依頼。3種の修正版、3種類の模範解答、和訳、意図の分析、表現・論拠・復習問題を要求する指示が含まれます。初期の個人向け模範解答や個人表現データは空で、添削後に蓄積します。事前学習用の Learning Modules は別途同梱。
5. Import / Export → JSONを選択または貼付 → Validate / Preview → Import。既存IDを異なる内容で上書きしません。競合は別IDの新規レコードまたは既存参照にして再生成してください。
6. Feedback、Model Answers、Expressions、My Mistakes、Reviewで学習。Expressionsは元の問題カテゴリ・適用カテゴリ・誤用の記録などを検索できます。Reviewは表現の自己評価カードです。

## Learning Modules（演習前の学習）
左側の Learning Modules から、試験形式共通の基本表現、Email 15伝達目的、Discussion 12議論形式、Interview 12質問タイプ、共通16テーマ、12論拠、6文体、20文法・語法の教材を検索できます。全96モジュール、277表現。各表現に日本語の意味、例文、例文和訳、類似表現との使い分けを付け、各モジュールに目標、組み立て方、文法上の注意2件を収録。エラー分類14件は添削用で、独立モジュールではありません。問題選択画面の Study category first でも該当教材へ移動できます。英語を隠して日本語から思い出す復習も可能。Android静的サイトで同じ教材を表示します。教材は `shared/learning_source.txt` を編集後 `python scripts/build_learning.py` で再生成。既存のSQLiteは変更しません。

## v0.4からの更新
サーバー停止 → 現在の `data/` を別の場所にバックアップ → ZIPのファイルを既存プロジェクトに上書き（`data/` は削除しない） → 既存Conda環境で `python main.py`。同梱の `study_site/data/study_data.json` は個人データのない初期スナップショットです。以前に生成した静的サイトのデータは必要ならバックアップし、PCから再生成してください。Conda環境の再作成は不要です。

## 問題バンク
86セット、Interview 128個別質問、計182回答機会。Email 15伝達目的×2=30、Discussion 12議論形式×2=24、Interview 16テーマ×2=32セット。Interviewの12個別質問機能も各2問以上タグ付け（種別は推定による教育用分類）。合計107のカテゴリ定義。補助カテゴリ（文法、誤り、文体、論拠）はフィルタ用で、各々に独立した問題2問を追加したという意味ではありません。各問題は新形式の構造と時間に合わせたオリジナルであり、ETS本番難易度との等価性は未検証です。出典: https://www.ets.org/toefl/test-takers/ibt/about/content/writing.html / https://www.ets.org/toefl/test-takers/ibt/about/content/speaking.html

問題追加は `shared/seed.json` を参照して、次の形式のJSONをImport / Exportからインポート。既存のカテゴリIDを使用。新しいカテゴリを同じパッケージに追加することも可能。

```json
{"schema_version":1,"package_id":"new-unique-id","package_type":"question_bank","data":{"questions":[{"id":"my-email-001","revision":1,"task_type":"email","title":"Request a meeting","primary_category":"email.request","category_ids":["email.request","topic.education","register.Formal"],"scenario":"You would like to discuss your course project with your instructor.","recipient":"Instructor","subject":"Project meeting","requirements":["Explain your project","Request a meeting","Suggest two available times"],"time_limit_seconds":420,"source":"original_practice"}]}}
```

## 保存とバックアップ
`data/toefl.sqlite` が正本。初回起動でseedを登録。SQLiteはWAL利用時に一時的な `-wal` / `-shm` を作ります。起動時の日次バックアップ（その日未作成の場合）とインポート前、手動バックアップを最大30ファイル保持。Import / Exportで全JSON・問題・表現・SQLiteをダウンロード。SQLite復元はサーバーを停止し、現在のdataディレクトリを別名に保存し、新しいdataディレクトリに取得したバックアップを `toefl.sqlite` としてコピーして再起動。古いWAL/SHMを混ぜないでください。別ストレージにもバックアップしてください。全JSONは新規DBへの追加インポートが可能ですが、同一IDで異なるデータは自動上書きしません。`TOEFL_DATA_DIR` 環境変数で保存先を変更可。

## Android 学習用サイト
PCの Mobile Study Site → 必要な項目にチェック → Generate static site → Preview / Download ZIP。`study_site/data/study_data.json` を作成し、静的HTML/CSS/JSで閲覧・検索・カード復習。Androidで入力・同期はしません。サイトに過去の誤用を含めるなら `expression_occurrences` も選択。全回答・振り返り等は初期値で除外。GitHub連携によるVercelデプロイに対応するため、生成した `study_site/data/study_data.json` のみGit管理対象です（SQLiteやバックアップは対象外）。まず個人データのない初期スナップショットでVercel認証を設定し、ログアウト状態で保護を確認してから個人データを生成・コミット・pushしてください。アプリが自動でGit操作することはありません。公開手順は `docs/DEPLOYMENT.md` を参照。

## テスト
`python -m unittest discover -s tests -p test_app.py`。一時DBを使用し、テスト完了時に静的サイトJSONを元に戻します。異常終了に備えて、個人データのある場合はプロジェクトのコピーでテストしてください。API統合テスト通過、JS構文チェック通過。ブラウザ実画面の自動テストは作成しましたが、この環境のChromiumポリシーでlocalhostへのアクセスを拒否され、完走未確認。Windows/Conda実機未検証（作成環境にCondaなし）。

## 初期版の制約
- ETSの公式画面そのものではなく近似UI。音声はブラウザTTS優先、フォールバックは機械的なeSpeak音声（本番録画の再現ではない）。追加問題のオフライン音声は同梱されないため、利用可能な英語TTSが必要。
- ChatGPT APIや公式採点なし。模範解答・添削・語法集は手動JSON連携で追加する。音声がない場合の発音評価不可。
- 初期版は既存データの更新・削除、競合マージ、高度な間隔反復、詳細スコア分析、復習問題の自動採点、PWAオフラインキャッシュ、静的サイトの自動公開、UI上の復元を未実装。復習問題はデータとして保存し、表現カードによる復習を先行実装。
