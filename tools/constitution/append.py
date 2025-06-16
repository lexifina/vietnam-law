"""Add Article 2 (the transitional and final provisions) of Resolution 203/2025/QH15 amending the Constitution.

Run from the repository root, with standard-library Python 3.10 or later:

    python -X utf8 tools/constitution/append.py --src DIR            # fetch, write, check
    python -X utf8 tools/constitution/append.py --src DIR --commit   # ... and commit

constitution/hien-phap/ holds the Constitution as Resolution 203/2025/QH15 (Article 1) amended it; the Resolution's
own Article 2 (entry into force; end of district-level administrative units on 1 July 2025; how the bodies of the
merged units are staffed) is not part of the amended articles. The national legal database (vbpl.vn) serves the
text only through a script, so the text is taken from the full text the National Assembly's newspaper, Đại biểu
Nhân dân, published (SOURCE).

1. Fetches SOURCE into DIR (unless already there).
2. Takes the page's paragraphs from "Điều 2" to the closing words "Nghị quyết này được Quốc hội ... thông qua ngày
   16 tháng 6 năm 2025." and the signature, and writes constitution/hien-phap/nq-203-2025-dieu-2.md
   (`# Điều 2 (Nghị quyết 203/2025/QH15)`, then one line per paragraph).
3. Checks every line against the page's paragraph and prints "N/N match".
4. --commit: one commit authored by the Resolution (as the Constitution's history names it), dated noon Hanoi time on
   16 June 2025 (it took effect on adoption, its Article 2 (1)), committer Lexifina dated now; `Kind: constitution`.
"""
import argparse
import datetime as dt
import hashlib
import html
import os
import re
import subprocess
import sys
import urllib.request
from pathlib import Path

SOURCE = 'https://daibieunhandan.vn/print/10376261.html'
OUT = Path('constitution/hien-phap/nq-203-2025-dieu-2.md')


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument('--src', required=True)
    ap.add_argument('--commit', action='store_true')
    a = ap.parse_args()
    f = Path(a.src) / 'dbnd-10376261.html'
    if not f.exists():
        req = urllib.request.Request(SOURCE, headers={'User-Agent': 'Mozilla/5.0'})
        f.write_bytes(urllib.request.urlopen(req, timeout=60).read())
    raw = f.read_bytes()
    sha = hashlib.sha256(raw).hexdigest()
    ps = [re.sub(r'\s+', ' ', html.unescape(re.sub(r'<[^>]+>', '', m))).strip()
          for m in re.findall(r'(?s)<p[^>]*>(.*?)</p>', raw.decode('utf-8'))]
    ps = [p for p in ps if p]
    i = ps.index('Điều 2')
    j = next(k for k in range(i, len(ps)) if ps[k].startswith('CHỦ TỊCH QUỐC HỘI'))
    body = ps[i + 1:j + 1]
    if not body[-2].startswith('Nghị quyết này được Quốc hội') or not body[0].startswith('1. '):
        sys.exit('unexpected structure')
    OUT.write_text('# Điều 2 (Nghị quyết 203/2025/QH15)\n' + '\n'.join(body) + '\n', encoding='utf-8', newline='\n')
    held = OUT.read_text(encoding='utf-8').splitlines()[1:]
    ok = sum(1 for x, y in zip(held, body) if x == y)
    print('%d/%d match; sha256 %s' % (ok, len(body), sha[:16]))
    if ok != len(body):
        sys.exit('mismatch')
    if not a.commit:
        return
    head_cd = int(subprocess.check_output(['git', 'log', '-1', '--format=%ct'], text=True).strip())
    now = max(int(dt.datetime.now(dt.timezone.utc).timestamp()), head_cd)
    msg = ('Hiến pháp: Điều 2 của Nghị quyết 203/2025/QH15 (transitional and final provisions)\n\n'
           'Article 2 of the Resolution amending the Constitution: entry into force on adoption, end of the\n'
           'district-level administrative units on 1 July 2025, and how the bodies of the merged units are\n'
           'staffed. Text from the full text published by Đại biểu Nhân dân, the National Assembly\'s\n'
           'newspaper (the national legal database serves it only through a script); %d/%d lines checked.\n\n'
           'In-force: 2025-06-16\nIn-force-basis: Điều 2 (1): hiệu lực thi hành từ ngày được thông qua (16 June 2025)\n'
           'Source: %s\nSource-sha256: %s\nKind: constitution\n' % (ok, len(body), SOURCE, sha))
    env = dict(os.environ, GIT_AUTHOR_NAME='Nghị quyết 203/2025/QH15', GIT_AUTHOR_EMAIL='nq-203-2025-qh15@vbpl.invalid',
               GIT_AUTHOR_DATE='2025-06-16T12:00:00+07:00', GIT_COMMITTER_NAME='Lexifina',
               GIT_COMMITTER_EMAIL='vietnam-law@lexifina.com', GIT_COMMITTER_DATE='@%d +0000' % now)
    subprocess.run(['git', 'add', str(OUT).replace(os.sep, '/'), 'tools/constitution/append.py'], check=True)
    subprocess.run(['git', '-c', 'user.name=Lexifina', '-c', 'user.email=vietnam-law@lexifina.com',
                    '-c', 'core.autocrlf=false', 'commit', '-q', '-F', '-'], input=msg, text=True, env=env, check=True)
    print(subprocess.check_output(['git', 'log', '-1', '--format=%H %ad|%cd'], text=True).strip())


if __name__ == '__main__':
    main()
