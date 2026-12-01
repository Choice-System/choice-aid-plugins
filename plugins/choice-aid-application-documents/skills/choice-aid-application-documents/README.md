# choice aid 応募書類スキル 導入と担当者運用

Claude Chat、Claude Cowork、Claude Code向けの**履歴書・職務経歴書専用**スキルです。候補者のデータは入っていません。履歴書の元書式、職務経歴書の元書式、写真抽出・管理表抽出・書類入力スクリプト、開始指示文が入っています。

## 1 入れ方（各担当者が1回）

1. Claudeの 設定 → カスタマイズ → **プラグイン** → **＋追加** → **マーケットプレイスを追加** → **リポジトリから追加** に `Choice-System/choice-aid-skills` を入れて同期する（面接FBスキルを入れた人は済んでいる）。
2. 一覧の **Choice aid application documents** の **追加** を押す。スイッチが青になれば完了。
3. Team／Enterpriseの場合は、管理者が組織にまとめて配ることもできる。

## 2 担当者ごとの使い方

1. スキルが有効か確認する。Claude ChatまたはCoworkでは、`prompts/start-prompt.md` の文章を新しい会話に貼る。
2. 求職者のIndeed等のレジュメPDF、Gemini面接メモ・逐語録、CA手打ちメモ、管理表の該当行を添付する。管理表は環境で取得方法が違う。**Claude Chat・Coworkは、Driveに接続できれば指定ファイルIDの現在版をコネクタで読む。Claude Codeはコネクタでファイルを保存できないので、担当者が管理表をXLSXでダウンロードして渡す。**求人票がある場合は加える。
3. 候補者名、担当CA、作成日を指示文へ入力する。書類を受け取ったら写真・氏名・メール・電話・年月を確認する。
4. 写真入りXLSXとDOCXがチャットに出る。それぞれファイルの右の「∨」→「Google Driveで開く」を押すと、Googleスプレッドシート／Googleドキュメントとして自分のDriveに作られる。写真と印刷表示を確認する。
5. 本人確認後、作成CAと別担当者のダブルチェックを済ませてから企業提出する。

## 3 Claude Code

claude.aiアカウントにアップロード・有効化したスキルがClaude Codeへ同期される設定なら、`/skills` で表示を確認して `/choice-aid-application-documents` を呼び出す。同期しない環境ではZIPを展開して、スキルフォルダをプロジェクトの `.claude/skills/choice-aid-application-documents/` または個人の `~/.claude/skills/choice-aid-application-documents/` に配置する。`SKILL.md` と `assets/`、`scripts/`、`references/` を同じフォルダに保つ。候補者ファイルと出力先はこのスキルフォルダ外に置く。

## 4 Claude Cowork

ClaudeのCustomizeで有効にしたスキルを使う。Coworkはローカルの `~/.claude/skills/` を自動では読み込まないため、Claude Codeの個人フォルダへ置くだけではCoworkに共有されない。開始指示文と資料をCoworkタスクに渡し、候補者ごとに作業する。

## 5 確認手順（作ったあとに必ず）

1. `build_application_sources.py` の結果JSONの `warnings`・`unconfirmed` を読む（行数超過、趣味が長い、担当未確認など）。
2. XLSX/DOCXを `openpyxl` / `python-docx` で読み戻し、氏名・メール・電話・年月を原資料と照合する。
3. 画像にして目で見る。
   - **LibreOfficeがあれば**: `soffice --headless --convert-to pdf 出力.xlsx`（DOCXも同じ）でPDFにし、`pdftoppm -png` で画像にする。
   - **LibreOfficeが無いWindows（Microsoft Officeあり）**: Wordは COM の `Document.ExportAsFixedFormat(path, 17)` でPDFに書き出す。**ExcelのPDF書き出し（`ExportAsFixedFormat`）は、プリンターが未設定だと応答しないことがある**。その場合は `Range.CopyPicture(1, 2)` で印刷範囲を画像にして、クリップボードから保存する（PowerShellを `-STA` で起動し、`System.Windows.Forms.Clipboard.GetImage()`）。この方法はクリップボードの中身を上書きする。PowerShellのスクリプトファイルに日本語を書くときは「UTF-8（BOM付き）」で保存する（BOM無しだと文字化けする）。
   - どちらも使えないときは、読み戻した本文と罫線・結合セルの確認だけ行い、「画像での目視は未実施」と報告する。
4. 写真が記入欄を覆っていないか、印刷範囲に入っているかを見る。写真が無い場合は「未添付」と報告する。
5. 見た目の基準は**Googleに変換したあとの画面**。フォント（Noto Sans JP）はWindowsやWordには入っていないため、手元のExcel/Wordでは別の書体で表示されることがある（崩れではない）。担当者がGoogle形式にしたあとに崩れがあれば、そのURLで確認する。

## 6 受け入れ条件

- 履歴書は元テンプレートの記入欄を維持したGoogleスプレッドシート（学歴・職歴は最大21行）。職務経歴書は元テンプレートに沿ったGoogleドキュメント。
- 元レジュメの本人写真が履歴書に表示され、印刷時にも残る。見つからないとき（候補0件・スキャンPDF）は未添付と明記し、別の画像を貼らない。
- 管理表から対象者だけを抽出し、提案企業・選考日を職歴に混ぜない。
- 氏名、ふりがな、メール、電話、生年月日、学歴、入退社年月を一次資料に照合する。
- 本人確認と別担当者チェックが終わるまでは「確認用ドラフト」。

## 7 必要な環境

Python実行時は `openpyxl`、`python-docx`、`Pillow` と、写真抽出用に **PyMuPDF（Windows推奨）または Popplerの `pdfimages`** が必要です。

**Windowsの手順**（一度だけ）:

1. `python -m pip install --user openpyxl python-docx Pillow pymupdf`（`pip` 単体はPATHに無いことがあるので `python -m pip` と書く）。
2. スクリプトを実行する前に `PYTHONUTF8=1` を設定する（PowerShell: `$env:PYTHONUTF8=1`、Git Bash: `export PYTHONUTF8=1`）。全スクリプトは標準出力をUTF-8にするが、コンソールの文字コードに依存した問題を避けるため。
3. JSONはBOM付きでも読める。ファイル名に使う `slug` は英数字・日本語・`_`・`-` のみ。
4. Popplerは不要（PyMuPDFがあれば `pdfimages` が無くても写真を抽出する）。

Claude Chatでコード実行やDrive書き込みが使えない場合は、スキルの判断基準とテンプレートを使ってXLSX/DOCXを作り、ネイティブ変換は担当者が実施します。Google Driveへの接続は各担当者の権限に従います。
