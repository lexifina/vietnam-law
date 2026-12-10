"""Write constitution/hien-phap/notes.json: the notes of the official consolidated text (VBHN 52/VBHN-VPQH, 2025).

    python -X utf8 tools/constitution/notes.py --src DIR     # needs `pdftotext` (poppler) on PATH; else stdlib

1. Downloads the consolidated text of the Constitution published in the Official Gazette (Công báo), văn bản hợp nhất
   số 52/VBHN-VPQH, as its PDF (SOURCE) into DIR (unless already there), and reads it with `pdftotext -enc UTF-8`.
2. Keeps, word for word (line breaks joined): the opening note that names the consolidated acts ("Hiến pháp ... được
   sửa đổi, bổ sung bởi: ..."), and every footnote ("Điều này được sửa đổi, bổ sung theo quy định tại khoản N Điều 1
   của Nghị quyết số 203/2025/QH15 ..."), each with the provision its marker is attached to. The script checks that
   each marker stands where MARKERS says (e.g. "Điều 9" followed by marker 1) before recording it.
"""
import argparse
import json
import re
import subprocess
import urllib.request
from pathlib import Path

SOURCE = 'https://congbaocdn.chinhphu.vn/CongBaoCP/VanBan/2025/7/45714/57999-1-20251045-104652-vbhn-vpqh.pdf'
PAGE = 'https://congbao.chinhphu.vn/van-ban/van-ban-hop-nhat-so-52-vbhn-vpqh-45714.htm'
# footnote number: (provision, the line start its marker is printed on in the PDF text)
MARKERS = {1: ('Điều 9', 'Điều 91\n'), 2: ('Điều 10', 'Điều 102\n'), 3: ('Điều 84 khoản 1', 'Điều 84 1.3 '),
           4: ('Điều 110', 'Điều 1104 '), 5: ('Điều 111', 'Điều 1115 ')}


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--src', required=True)
    a = ap.parse_args()
    pdf = Path(a.src) / 'vbhn-52-vbhn-vpqh.pdf'
    if not pdf.exists():
        req = urllib.request.Request(SOURCE, headers={'User-Agent': 'Mozilla/5.0'})
        pdf.write_bytes(urllib.request.urlopen(req, timeout=90).read())
    t = subprocess.run(['pdftotext', '-enc', 'UTF-8', str(pdf), '-'], capture_output=True, check=True).stdout.decode().replace('\r\n', '\n')
    lines = t.split('\n')

    def para(i):   # a paragraph: the line and the lines after it up to a blank line or the next footnote
        s, j = lines[i].strip(), i
        while j + 1 < len(lines) and lines[j + 1].strip() and not re.match(r'^\d{1,2} \S', lines[j + 1]) \
                and '\f' not in lines[j + 1]:
            j += 1
            s += ' ' + lines[j].strip()
        return s

    notes = []
    head = next(i for i, l in enumerate(lines) if l.startswith('Hiến pháp nước Cộng hòa xã hội chủ nghĩa Việt Nam được'))
    notes.append({"provision": "Hiến pháp (văn bản hợp nhất)", "note": para(head), "source": PAGE})
    for n, (prov, marker) in MARKERS.items():
        if '\n' + marker not in t:
            raise SystemExit('marker %d not where expected: %r' % (n, marker))
        i = next(k for k, l in enumerate(lines) if re.match(r'^%d (Điều|Khoản) này được sửa đổi' % n, l))
        notes.append({"provision": prov, "note": re.sub(r'^%d ' % n, '', para(i)), "source": PAGE})
    out = Path('constitution/hien-phap/notes.json')
    data = json.loads(out.read_text(encoding='utf-8')) if out.exists() else {"status": [], "notes": []}
    data['notes'] = notes
    out.write_text(json.dumps(data, ensure_ascii=False, indent=2) + '\n', encoding='utf-8', newline='\n')
    print(out, len(notes), 'notes')


if __name__ == '__main__':
    main()
