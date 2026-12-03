# GitHub Private Repository → Vercel（学習サイトのみ）

## 0. 重要：認証を先に設定
GitHubのPrivate設定はVercelの公開サイトには引き継がれません。Vercel AuthenticationのAll Deploymentsで保護するまで、個人の回答・誤用・振り返りを含むJSONをpushしないでください。同梱の初期スナップショットにはオリジナル練習問題とカテゴリのみが含まれます。Learning Modulesも個人情報を含みません。

## 1. GitHub（個人アカウント）のPrivateリポジトリ
https://github.com/new で空のPrivate repositoryを作成（README等の初期化はオフ）。PowerShellでプロジェクトのルートから：

```powershell
git init
git branch -M main
git add .
git status --short
git commit -m "Initial TOEFL Training Studio"
git remote add origin https://github.com/YOUR_USERNAME/YOUR_REPOSITORY.git
git push -u origin main
```
既にGit管理中であれば `git init` と `git remote add origin` は不要。既存リモートは `git remote -v` で確認。既存のステージ済みファイルや追跡済みの個人情報がないことを確認してからcommit。`.gitignore` はSQLite、環境変数、バックアップ、交換ファイル等を除外しますが、すでに追跡されたファイルは自動では除外されません。

## 2. VercelでGitHub連携
https://vercel.com/new → Import Git Repository → GitHubを選択し、必要ならGitHub側でVercelに対象のPrivate repositoryへの権限を付与。対象リポジトリの Import を選択。

- Framework Preset: Other
- Root Directory: `study_site`
- Build Command: 無効 / 空
- Install Command: 無効 / 空
- Output Directory: `.`
- Production Branch: `main`
- Environment Variables: 不要

同梱の `study_site/vercel.json` は静的配信の設定、検索エンジン向けnoindexヘッダーと学習JSONのキャッシュ抑制を設定します。認証を設定するものではありません。Deployを押す。PC版Pythonコード・DBを公開する必要はありません。

## 3. Vercel Authentication
Vercel Project → Security → Deployment Protection（画面によって Settings 内）→ Vercel Authentication → All Deployments。2026-09-09以降、本番URLの保護はHobbyを含む全プランで提供されています。
https://vercel.com/changelog/protect-production-deployments-for-free-on-every-plan

ログアウトまたはシークレットブラウザで本番URL、プレビューURL、`/data/study_data.json` に直接アクセスし、ログインが必要になることを確認してください。もし All Deployments を設定できない場合、個人データの公開は中止してください。Androidでは自分のVercelアカウントにログインして閲覧します。学習データをGitにコミットすると、削除してもGitの履歴や古いデプロイに残る可能性があります。

## 4. 毎回の学習データ更新
PCの Mobile Study Site → 必要な項目（過去の間違いには `expression_occurrences`、添削は `feedback`/`corrections` 等）→ Generate static site → Preview site。公開してよい内容だけ含むことを確認。

```powershell
git add -- study_site/data/study_data.json
git diff --cached --stat
git commit -m "Update TOEFL study data" -- study_site/data/study_data.json
git push
```
Vercelはmainへのpushで自動デプロイ。Androidで同じURLを開いて更新。学習サイトのソースを変更した場合は対応するファイルも別途コミットする。個人の学習履歴をGitに残したくない場合はCLI直接デプロイなど別方式が必要（本仕様のGit連携とは別）。

## 5. 更新前の確認
`git ls-files data` でSQLite等が追跡されていないことを確認。個人情報が過去に追跡されていた場合は履歴からも除去する必要がある。認証を再設定・解除する際も個人データの公開事故に注意。PWA・双方向同期は未実装。

参考: https://vercel.com/docs/git/vercel-for-github / https://vercel.com/docs/deployment-protection
