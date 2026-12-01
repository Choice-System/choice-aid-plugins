#!/usr/bin/env python3
"""Fill the bundled templates for native Google Sheets and Docs import.

Usage: python build_application_sources.py candidate.json output_dir
Output: JSON with resume_xlsx, career_docx, warnings and unconfirmed.
  warnings    = 自動で対応した/切り捨てた内容など、担当者が見るべき警告
  unconfirmed = 本文に書かず「未確認リスト」に回した項目
Requires openpyxl and python-docx. Candidate data stays outside the skill folder.
Windowsでは PYTHONUTF8=1 を付けて実行する（文字化け・エンコードエラー防止）。
"""
import json
import re
import sys
from copy import copy, deepcopy
from pathlib import Path

for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding='utf-8')
    except Exception:
        pass

from openpyxl import load_workbook
from openpyxl.drawing.image import Image as SheetImage
from openpyxl.styles import Alignment
from docx import Document
from docx.oxml.ns import qn
from docx.shared import Pt
from docx.text.paragraph import Paragraph

ROOT = Path(__file__).resolve().parents[1]
FONT_NAME = 'Noto Sans JP'   # Googleに変換した後の見た目が基準（Windows/Wordには入っていない）
LEFT_ROWS = range(14, 30)    # 履歴書 左欄 row14-29 = 16行
RIGHT_ROWS = range(3, 8)     # 履歴書 右欄 row3-7  = 5行（row8は罫線の外の余白）
MAX_ROWS = len(LEFT_ROWS) + len(RIGHT_ROWS)   # 21
SLUG_RE = re.compile(r'^[0-9A-Za-z_\-぀-ヿ一-鿿ｦ-ﾟ]{1,40}$')


class InputError(Exception):
    pass


# ---------------------------------------------------------------- validation
def num(value, label, lo, hi, errors):
    if value in (None, ''):
        return None
    try:
        if isinstance(value, bool):
            raise ValueError
        if isinstance(value, str):
            if not value.strip().isdigit():
                raise ValueError
            value = int(value.strip())
        value = int(value)
    except (ValueError, TypeError):
        errors.append(f'{label}は数字だけで入力してください（例: 2015）。入力値: {value!r}')
        return None
    if not lo <= value <= hi:
        errors.append(f'{label}が範囲外です（{lo}〜{hi}）。入力値: {value}')
        return None
    return value


def validate(data):
    errors = []
    slug = data.get('slug')
    if not slug:
        errors.append('slug（出力ファイル名の頭に付ける識別名）が必須です。例: "TEST_ST"')
    elif not SLUG_RE.match(str(slug)):
        errors.append('slug に使える文字は、英数字・日本語・「_」「-」だけ（最大40字）です。'
                      f'「/」「:」「.」や空白は使えません。入力値: {slug!r}')
    if not data.get('name'):
        errors.append('name（氏名）が必須です。')
    for key, label in (('resume_rows', '学歴・職歴'), ('qualifications', '資格')):
        for n, row in enumerate(data.get(key, []), 1):
            if not isinstance(row, (list, tuple)) or len(row) != 3:
                errors.append(f'{label}の{n}行目は [年, 月, 内容] の3つ組にしてください。入力値: {row!r}')
                continue
            year_blank = row[0] in (None, '')
            row[0] = num(row[0], f'{label}{n}行目の年', 1900, 2100, errors)
            row[1] = num(row[1], f'{label}{n}行目の月', 1, 12, errors)
            if row[1] is not None and year_blank:
                errors.append(f'{label}{n}行目: 月があるのに年がありません。')
    for n, job in enumerate(data.get('jobs', []), 1):
        if not isinstance(job, dict) or not job.get('company'):
            errors.append(f'jobs の{n}件目に company（会社名）がありません。')
    photo = data.get('photo_path')
    if photo:
        p = Path(photo).expanduser()
        if not p.is_file():
            errors.append(f'photo_path の画像が見つかりません: {photo}'
                          '（写真が無いときは photo_path を JSON から外して、履歴書は「写真 未添付」と報告する）')
        else:
            try:
                from PIL import Image
                with Image.open(p) as im:
                    im.verify()
            except Exception:
                errors.append(f'photo_path のファイルを画像として開けません: {photo}')
    if errors:
        raise InputError('入力JSONに問題があります。直してからもう一度実行してください。\n- ' + '\n- '.join(errors))


# ---------------------------------------------------------------- resume
def use_font(cell, size=None):
    font = copy(cell.font)
    font.name = FONT_NAME
    if size is not None:
        font.sz = size
    cell.font = font


def put_rows(ws, rows, ycol, mcol, ccol, size_c, size_ym, rownums, warn_clip=False):
    for rownum, (year, month, label) in zip(rownums, rows):
        if year:
            ws[f'{ycol}{rownum}'] = int(year)
        if month:
            ws[f'{mcol}{rownum}'] = int(month)
        ws[f'{ccol}{rownum}'] = label
        for col, sz in ((ycol, size_ym), (mcol, size_ym), (ccol, size_c)):
            use_font(ws[f'{col}{rownum}'], sz)
        ws[f'{ccol}{rownum}'].alignment = Alignment(horizontal='left', vertical='center',
                                                    shrink_to_fit=True)


def resume(data, dest, warnings):
    wb = load_workbook(ROOT / 'assets/resume-template.xlsm', keep_vba=False)
    ws = wb.active
    for row in ws:
        for cell in row:
            if cell.__class__.__name__ != 'MergedCell':
                use_font(cell)
    hobbies = data.get('hobbies', '') or ''
    for key, value in {
        'C1': data.get('as_of', ''), 'B2': data.get('furigana', ''),
        'B3': data.get('name', ''), 'B5': data.get('birth_and_age', ''),
        'B6': data.get('address_furigana', ''), 'B7': data.get('address', ''),
        'G6': data.get('phone', ''), 'F8': data.get('email', ''),
        'K19': data.get('nearest_station', ''), 'K18': hobbies,
    }.items():
        if value:
            ws[key] = value
            use_font(ws[key], 9 if key not in ('B3', 'B7') else 11)
    if data.get('name'):
        use_font(ws['B3'], 16)
    if data.get('address_furigana'):
        use_font(ws['B6'], 6)
        ws['B6'].alignment = Alignment(horizontal='left', vertical='center', shrink_to_fit=True)
    if hobbies:
        # K18 は1列分（約10字）しかなく右隣に「配偶者の有無」があるため、縮小して全体を見せる。
        size = 9 if len(hobbies) <= 5 else 7 if len(hobbies) <= 8 else 6
        use_font(ws['K18'], size)
        ws['K18'].alignment = Alignment(horizontal='left', vertical='center', shrink_to_fit=True)
        if len(hobbies) > 10:
            warnings.append(f'趣味・特技が{len(hobbies)}字と長く、非常に小さく縮小されます。'
                            '10字以内（5〜8字が目安）に短縮してください。')
    entries = data.get('resume_rows', [])
    if len(entries) > MAX_ROWS:
        omitted = entries[MAX_ROWS:]
        names = '／'.join(str(r[2]) for r in omitted)
        warnings.append(f'学歴・職歴が{len(entries)}行あり、履歴書の枠（左{len(LEFT_ROWS)}行＋右{len(RIGHT_ROWS)}行＝{MAX_ROWS}行）に入りません。'
                        f'{MAX_ROWS+1}行目以降の{len(omitted)}行は履歴書に入れていません: {names}。'
                        '行を統合する（例: 同一社内の異動を1行にまとめる）か、職務経歴書に回してください。'
                        '「以上」は必ず最終行に残してください。')
    put_rows(ws, entries[:len(LEFT_ROWS)], 'A', 'B', 'C', 8.5, 9, LEFT_ROWS)
    put_rows(ws, entries[len(LEFT_ROWS):MAX_ROWS], 'I', 'J', 'K', 8.5, 8.5, RIGHT_ROWS)
    quals = data.get('qualifications', [])
    if len(quals) > 6:
        warnings.append(f'資格が{len(quals)}件あり、履歴書の資格欄（6行）に入りません。7件目以降は入れていません: '
                        + '／'.join(str(q[2]) for q in quals[6:]))
    for i, (year, month, label) in enumerate(quals[:6], 10):
        if year:
            ws[f'I{i}'] = int(year)
        if month:
            ws[f'J{i}'] = int(month)
        ws[f'K{i}'] = label
        for col in 'IJK':
            use_font(ws[f'{col}{i}'], 8.5)
    ws.sheet_properties.pageSetUpPr.fitToPage = True
    ws.page_setup.fitToWidth = ws.page_setup.fitToHeight = 1
    photo_path = data.get('photo_path')
    if photo_path:
        photo = SheetImage(str(Path(photo_path).expanduser().resolve()))
        photo.width, photo.height = 100, 133
        # The supplied form has no photo box. Place the picture in the free
        # space immediately to its right, without covering any form cells.
        ws.add_image(photo, 'N2')
        ws.print_area = 'A1:O30'
    else:
        ws.print_area = 'A1:M30'
    path = dest / f"{data['slug']}_履歴書_確認用ドラフト.xlsx"
    wb.save(path)
    return path


# ---------------------------------------------------------------- career
def apply_font(run, size=None, bold=None):
    run.font.name = FONT_NAME
    rfonts = run._element.get_or_add_rPr().get_or_add_rFonts()
    rfonts.set(qn('w:eastAsia'), FONT_NAME)
    if size is not None:
        run.font.size = Pt(size)
    if bold is not None:
        run.bold = bold


def clear_runs(p):
    for r in list(p.runs):
        r._element.getparent().remove(r._element)


def set_para(p, value, size=9.5):
    p.text = value
    for run in p.runs:
        apply_font(run, size)


def find_para(doc, prefix):
    for p in doc.paragraphs:
        if p.text.strip().startswith(prefix):
            return p
    return None


def is_boundary(p):
    t = p.text.strip()
    return t.startswith('■') or t == '以上'


def clear_body(heading):
    """見出しの直後から次の見出し／「以上」の手前までの段落を削除する。"""
    el = heading._element.getnext()
    while el is not None and el.tag == qn('w:p'):
        p = Paragraph(el, heading._parent)
        if is_boundary(p):
            break
        nxt = el.getnext()
        el.getparent().remove(el)
        el = nxt


def add_lines(after_el, proto, lines, parent, size=9.5):
    """after_el の直後に、proto の体裁を複製した段落を1行1段落で並べる。最後の要素を返す。"""
    cur = after_el
    for text, bold in lines:
        new = deepcopy(proto)
        cur.addnext(new)
        p = Paragraph(new, parent)
        clear_runs(p)
        run = p.add_run(text)
        apply_font(run, size, bold=bold)
        p.paragraph_format.space_after = Pt(5)
        p.paragraph_format.line_spacing = 1.15
        cur = new
    return cur


def split_lines(text):
    return [t.strip() for t in str(text or '').replace('\r', '').split('\n') if t.strip()]


def make_heading(after_el, template_heading, text, parent):
    new = deepcopy(template_heading._element)
    after_el.addnext(new)
    p = Paragraph(new, parent)
    runs = p.runs
    if runs:
        runs[0].text = text
        for r in runs[1:]:
            r._element.getparent().remove(r._element)
    else:
        p.add_run(text)
    for r in p.runs:
        apply_font(r)
    p.paragraph_format.space_before = Pt(11)
    p.paragraph_format.space_after = Pt(5)
    return p


def career(data, dest, warnings, unconfirmed):
    doc = Document(ROOT / 'assets/career-template.docx')
    # Google Docs conversion lays the template out more loosely than Word.
    for section in doc.sections:
        section.top_margin = Pt(24)
        section.bottom_margin = Pt(24)
    parent = doc.paragraphs[0]._parent
    h_summary = find_para(doc, '■職務要約')
    h_skills = find_para(doc, '■活かせる')
    h_mgmt = find_para(doc, '■マネジメント')
    h_pr = find_para(doc, '■自己PR')
    missing = [n for n, h in (('■職務要約', h_summary), ('■活かせる経験', h_skills), ('■自己PR', h_pr)) if h is None]
    if missing:
        raise InputError('職務経歴書テンプレートに見出しが見つかりません: ' + '、'.join(missing)
                         + '。assets/career-template.docx が書き換えられていないか確認してください。')
    # 本文の体裁の見本（見出し直後の空段落）。無ければ見出しの次の段落。
    nxt = h_summary._element.getnext()
    proto = deepcopy(nxt if nxt is not None and nxt.tag == qn('w:p') else h_summary._element)
    clear_runs(Paragraph(proto, parent))

    as_of = find_para(doc, '年月日現在')
    if as_of is None:
        for p in doc.paragraphs:
            if '現在' in p.text and not is_boundary(p):
                as_of = p
                break
    if as_of is not None:
        set_para(as_of, data.get('as_of', ''), 9)
    name_p = find_para(doc, '氏名')
    if name_p is not None:
        set_para(name_p, '氏名　' + data.get('name', ''), 10)

    # 職務要約
    clear_body(h_summary)
    last = add_lines(h_summary._element, proto, [(t, None) for t in split_lines(data.get('summary'))], parent)
    if not data.get('summary'):
        unconfirmed.append('職務要約が未入力です。')

    # 職務経歴（見出しは職務要約の見出しを複製。テンプレートに無いので新設）
    h_jobs = find_para(doc, '■職務経歴')
    if h_jobs is None:
        h_jobs = make_heading(last, h_summary, '■職務経歴', parent)
    else:
        clear_body(h_jobs)
    lines = []
    for n, job in enumerate(data.get('jobs', []), 1):
        period = job.get('period', '')
        lines.append((f"{job['company']}　{period}".rstrip('　'), True))
        if job.get('role'):
            lines.append(('職種・担当：' + job['role'], None))
        else:
            unconfirmed.append(f"職務経歴{n}（{job['company']}）: 職種・担当が未確認のため本文に書いていません。")
        if not period:
            unconfirmed.append(f"職務経歴{n}（{job['company']}）: 在籍期間が未入力です。")
        for t in split_lines(job.get('duties')):
            lines.append((t, None))
        if not job.get('duties'):
            unconfirmed.append(f"職務経歴{n}（{job['company']}）: 業務内容が未入力です。")
    if not data.get('jobs'):
        unconfirmed.append('職務経歴（jobs）が空です。')
    add_lines(h_jobs._element, proto, lines, parent)

    # スキル
    clear_body(h_skills)
    add_lines(h_skills._element, proto, [(t, None) for t in split_lines(data.get('skills'))], parent)
    if not data.get('skills'):
        unconfirmed.append('活かせる経験・資格・スキルが未入力です。')

    # マネジメント経験：削除せず、無ければ「該当なし」
    if h_mgmt is not None:
        clear_body(h_mgmt)
        mg = split_lines(data.get('management')) or ['該当なし']
        add_lines(h_mgmt._element, proto, [(t, None) for t in mg], parent)
        if not data.get('management'):
            unconfirmed.append('マネジメント経験が未入力のため「該当なし」と書いています。本人に確認してください。')

    # 自己PR
    clear_body(h_pr)
    add_lines(h_pr._element, proto, [(t, None) for t in split_lines(data.get('self_pr'))], parent)
    if not data.get('self_pr'):
        unconfirmed.append('自己PRが未入力です。')

    # 見出しの体裁をそろえ、全文のフォントを設定
    for p in doc.paragraphs:
        if p.text.strip().startswith('■'):
            for r in p.runs:
                apply_font(r)
            p.paragraph_format.space_before = Pt(11)
            p.paragraph_format.space_after = Pt(5)
        else:
            for r in p.runs:
                apply_font(r)
    path = dest / f"{data['slug']}_職務経歴書_確認用ドラフト.docx"
    doc.save(path)
    return path


def main():
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    try:
        data = json.loads(Path(sys.argv[1]).read_text(encoding='utf-8-sig'))
    except FileNotFoundError:
        raise SystemExit(f'JSONファイルが見つかりません: {sys.argv[1]}')
    except json.JSONDecodeError as e:
        raise SystemExit(f'JSONの書式が壊れています: {e}')
    try:
        validate(data)
    except InputError as e:
        raise SystemExit(str(e))
    dest = Path(sys.argv[2]).resolve()
    dest.mkdir(parents=True, exist_ok=True)
    warnings, unconfirmed = [], []
    try:
        xlsx = resume(data, dest, warnings)
        docx_path = career(data, dest, warnings, unconfirmed)
    except InputError as e:
        raise SystemExit(str(e))
    for w in warnings:
        print('警告: ' + w, file=sys.stderr)
    print(json.dumps({'resume_xlsx': str(xlsx), 'career_docx': str(docx_path),
                      'photo': 'あり' if data.get('photo_path') else '未添付',
                      'warnings': warnings, 'unconfirmed': unconfirmed},
                     ensure_ascii=False))


if __name__ == '__main__':
    main()
