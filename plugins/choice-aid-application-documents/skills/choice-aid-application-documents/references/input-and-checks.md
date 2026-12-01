# 入力と確認

## JSONの主要項目

`slug`, `name`, `as_of`, `furigana`, `birth_and_age`, `address_furigana`, `address`, `phone`, `email`, `nearest_station`, `hobbies`, `resume_rows`, `qualifications`, `summary`, `jobs`, `skills`, `self_pr`, `photo_path`。

- `slug` は必須。使える文字は英数字・日本語・`_`・`-` のみ（最大40字。`/` `:` `.` 空白は不可）。出力ファイル名の頭になる。
- **年・月は数字だけ**（例: `2015`、`4`。`"2015年"` はエラー）。見出し行は `null`。月があるのに年が無いのもエラー。
- `resume_rows` は `[年, 月, 内容]` を古い順に並べる。学歴と職歴の見出し、最後の「以上」も必要な行として入力する。**履歴書の枠は最大21行（左16行＋右5行）**。超えると警告が出て、22行目以降は履歴書に入らない。
- `qualifications` は `[年, 月, 名称]`。資格なし・年月不明を推測で埋めない。
- `jobs` は `{company, period, role, duties}` の配列。雇用形態や退職理由が不明なときは本文に勝手に追加しない。`role` が空なら本文に「未確認」と書かず、結果JSONの `unconfirmed` に出る。`duties` は改行ごとに1段落になる（箇条書きは「・」で始める）。
- `management`（任意）はマネジメント経験。空なら「該当なし」と書き、`unconfirmed` に出る。
- `hobbies` は短く（5〜8字が目安）。履歴書のK18は1列分で、縮小表示されるが、10字を超えると警告が出る。
- `photo_path` はPDFから抽出して本人と確認した画像の絶対パス。存在しないパスはエラーになる。未取得（候補0件・スキャンPDF）なら省略し、「写真 未添付」と報告する。
- JSONは UTF-8（BOMあり・なしどちらも可）で保存する。
- 作業用JSONには個人情報が入るため、候補者別の作業領域に置き、スキルのZIPには含めない。

## 写真

```bash
python scripts/extract_resume_photo.py レジュメ.pdf 本人写真.jpg
```

終了コード: 0＝保存／2＝候補0件（未添付と報告。別の画像を貼らない）／3＝候補が複数（`photo_candidates/` を目視）／4＝ツール無し。Windowsは `python -m pip install --user pymupdf`（Popplerは不要）。

本人写真を目視確認してからJSONの `photo_path` に指定する。画像が複数のときは自動で選ばず、書き出された候補を目視する。埋め込み写真が見つからない（0件）ときはPDFを目視して切り出すか、写真を未添付として報告する。写真を生成・修整して別人の顔にしない。

## 管理表

Claude Chat・Cowork では、指定のDriveファイルをコネクタで読み、現在版をXLSXとして一時取得する。**Claude Code ではコネクタでファイルを保存できない**ので、担当者がダウンロードしたXLSXを受け取る。

```bash
python scripts/extract_candidate_management.py 管理表.xlsx '求職者名' '担当CA'
```

`found:false` は該当行なしを意味する。氏名は一致して担当CAだけ違うときも `found:false` だが、`message` に氏名の一致件数と管理表上の担当CA一覧が出る（表記ゆれか同姓同名かを担当者に確認する）。`案件管理` の年齢、市区町村、希望条件、CA備考は照合用。`選考管理` は応募先別の選考進捗。面接日・推薦日・入社予定日は職歴の入退社年月ではない。`今日対応` は重複表示、KPIは集計なので読まない。

## 書類作成

```bash
python scripts/build_application_sources.py candidate.json output_dir
```

必要なPythonライブラリ：`openpyxl`, `python-docx`, `Pillow`。写真抽出は `pymupdf`（推奨。Windowsはこれ）か `pdfimages`（Poppler）のどちらか。全スクリプトは標準出力をUTF-8にする。Windowsでは `PYTHONUTF8=1` も付ける。結果のJSONには `warnings`・`unconfirmed` も入る。コードを使えないClaude Chatでは、テンプレート・元資料を添付して同じ入力項目と検証条件を指示し、XLSX/DOCXを受け取り、チャットのファイルの「∨」→「Google Driveで開く」でGoogle形式にする。

## 確認

- 原本の見出し、罫線、結合セル、配置が保たれている。
- 写真が本人のものとして履歴書に表示され、印刷時も欠落しない。
- 氏名、ふりがな、メール、電話、生年月日、学校名、入退社年月を一次資料と照合した。
- 企業別版では求人との接点が事実だけで説明されている。
- 未確認事項を別リストにし、応募先へ送る前に作成CAと別担当者が確認する。
