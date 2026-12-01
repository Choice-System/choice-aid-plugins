#!/usr/bin/env python3
"""Extract one embedded headshot from a candidate's PDF resume.

Usage: python extract_resume_photo.py resume.pdf output.jpg
Uses Poppler pdfimages when installed, otherwise PyMuPDF (pip install --user pymupdf).
Exit codes: 0 = 1枚だけ見つかり保存した / 2 = 候補0件（写真は未添付で報告する）
            3 = 候補が複数（自動選択しない。目視して選ぶ） / 4 = 必要なツールが無い
Windowsでは PYTHONUTF8=1 を付けて実行する。
"""
import shutil
import subprocess
import sys
import tempfile
from pathlib import Path

for _stream in (sys.stdout, sys.stderr):
    try:
        _stream.reconfigure(encoding='utf-8')
    except Exception:
        pass

from PIL import Image

INSTALL_HELP = (
    '写真の抽出に必要なツールがありません。次のどちらかを入れてください。\n'
    '  (1) 推奨・Windows: python -m pip install --user pymupdf\n'
    '  (2) Poppler の pdfimages（macOS: brew install poppler）\n'
    '入れられない場合は、PDFを目視して写真を切り出すか、写真は「未添付」と報告してください。'
    '顔写真以外の画像（ロゴ・QR等）を代わりに貼らないでください。')


class ToolMissing(Exception):
    pass


def plausible(path):
    try:
        with Image.open(path) as image:
            width, height = image.size
            return 120 <= width <= 800 and 160 <= height <= 1100 and .64 <= width / height <= .85
    except (OSError, ZeroDivisionError):
        return False


def dump_with_pdfimages(source, folder):
    subprocess.run(['pdfimages', '-j', str(source), str(folder / 'image')], check=True, capture_output=True)
    return sorted(folder.glob('image-*'))


def dump_with_pymupdf(source, folder):
    try:
        import pymupdf
    except ImportError:
        try:
            import fitz as pymupdf
        except ImportError:
            raise ToolMissing(INSTALL_HELP)
    doc = pymupdf.open(str(source))
    seen, paths = set(), []
    for page in doc:
        for img in page.get_images(full=True):
            xref = img[0]
            if xref in seen:
                continue
            seen.add(xref)
            info = doc.extract_image(xref)
            out = folder / f"image-{xref:05d}.{info['ext']}"
            out.write_bytes(info['image'])
            paths.append(out)
    return paths


def save(path, output):
    if path.suffix.lower() in ('.jpg', '.jpeg') and Path(output).suffix.lower() in ('.jpg', '.jpeg'):
        shutil.copyfile(path, output)
    else:
        with Image.open(path) as image:
            image.convert('RGB').save(output, quality=95)


def extract(source, output):
    with tempfile.TemporaryDirectory(prefix='candidate_photo_') as tmp:
        folder = Path(tmp)
        if shutil.which('pdfimages'):
            paths = dump_with_pdfimages(source, folder)
        else:
            paths = dump_with_pymupdf(source, folder)
        matches = [p for p in paths if plausible(p)]
        if not matches:
            print('写真候補が0件でした（スキャンPDF、または写真が画像として埋め込まれていません）。\n'
                  '→ 履歴書は「写真 未添付」と報告してください。ロゴ・QR等の別の画像を代わりに貼らないでください。\n'
                  '  PDFを目視して写真を切り出せる場合だけ、本人と確認してから photo_path に指定します。',
                  file=sys.stderr)
            return 2
        if len(matches) > 1:
            folder_out = Path(output).resolve().parent / 'photo_candidates'
            folder_out.mkdir(parents=True, exist_ok=True)
            for i, p in enumerate(matches, 1):
                save(p, folder_out / f'candidate_{i}.jpg')
            print(f'写真候補が{len(matches)}件あります。自動では選びません。'
                  f'{folder_out} の candidate_*.jpg を目視して本人の顔写真を選び、photo_path に指定してください。',
                  file=sys.stderr)
            return 3
        save(matches[0], output)
    print(output)
    return 0


def main():
    if len(sys.argv) != 3:
        raise SystemExit(__doc__)
    source = Path(sys.argv[1])
    if not source.is_file():
        raise SystemExit(f'PDFが見つかりません: {source}')
    try:
        code = extract(source, Path(sys.argv[2]))
    except ToolMissing as e:
        print(e, file=sys.stderr)
        code = 4
    except subprocess.CalledProcessError as e:
        print('pdfimages がエラーで終了しました: ' + (e.stderr or b'').decode('utf-8', 'replace'), file=sys.stderr)
        code = 4
    raise SystemExit(code)


if __name__ == '__main__':
    main()
