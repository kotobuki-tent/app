---
name: gas-update
description: SEQUENCE LAB の GAS バックエンド (Code.gs) を変更・デプロイする手順。dept ハンドラ・cascade・rollup・トリガーなどサーバー側ロジックを触る時に使う。
---

# GAS (Code.gs) を変更する手順

正本は **非公開のリポジトリ `kotobuki-tent/gas`** の `Code.gs`（2026-12-17 に iCloud から移した）。手元の場所は `dev/gas`（`dev/app` の隣）。無ければ `git clone -c core.autocrlf=false https://github.com/kotobuki-tent/gas.git`。

フロント（`spa/spa.html`）は単一エンドポイント `const API=...exec` に `?dept=` で投げるだけ。サーバー側の振り分け・cascade・rollup は全部 `Code.gs`。

## 手順（Mac も Windows も同じ。Windows は Git Bash で）
1. `git pull` で最新にする。
2. `Code.gs` を要る所だけ直す。丸ごと書き直さない。
3. commit → `git push`。push だけでは本番に出ない。
4. `./deploy.sh --check`（何も出さずに確かめる）→ `./deploy.sh "説明"`。URL は変わらず、すぐ全員に効く。
5. まずければ `git revert` → push → `./deploy.sh "戻し"`。

`deploy.sh` は、書き方の間違い・commit や push の忘れ・GitHub に無い直しが本番に入っている時に、自分で止まる。止まったら理由を読む。すり抜けない。

要る物：Node.js と clasp（`npm i -g @google/clasp`）。`clasp login` は **kototen.office** で。別の名前で登録した端末は `CLASP_USER=名前 ./deploy.sh …`。

画面と GAS の両方を変える時は、GAS を先に出してから画面を push する。

## 鉄則
- **API の URL は変えない**。新しいデプロイを作らない（`deploy.sh` は今のデプロイに版を足すだけ）。変わると全画面が止まる。
- **kototen.office 以外で出さない**。出した人の権限で動く設定（`executeAs: USER_DEPLOYING`）。
- **シートの 1 行目（見出し）と A 列（`id`）を触らない**。列を足す時は右端に。
- **消さないトリガー**：`keepAlive`（5分・コールドスタート防止）、`weeklyBackup`（月4時）、`emailBackupXlsx`（月5時）。朝だけ遅い→ keepAlive を疑う。
- 鍵はスクリプト プロパティに置く。`Code.gs` には書かない。

## エディタから 1 回だけ動かす関数
- 本物の「業務管理API」は、シート `1YY_gjeSK20Ln2PdkUOfExNOymftsEBxOHgIt1We4KDI`（業務管理）の「拡張機能 → Apps Script」から開く。`業務管理_backup_*` にも同じ名前の複製が付いている。「デプロイを管理」が 0 個なら複製。
- `SpreadsheetApp.getUi().alert` はエディタからは例外になる。`Logger.log` で書く。
- 選び直した直後の 1 回目は前の関数が走ることがある。結果を確かめる。
- エディタで Code.gs を直接直さない。次の `deploy.sh` が「置き場に無い直し」として止まる。
