#!/usr/bin/env python3
"""Devi Puranam .tex (Gemini format) -> golpoghor pathagar reader pages.

Usage: python3 tex2site.py book.tex outdir
Writes outdir/index.html (title, bhumika, TOC) and outdir/adhyay-NN.html per chapter.
"""
import re, sys, html, unicodedata, os

BN = '০১২৩৪৫৬৭৮৯'
def bn(n): return ''.join(BN[int(c)] for c in str(n))
def toint(s): return int(''.join(str(BN.index(c)) for c in s if c in BN))

def inline(s):
    s = s.replace('\\&', '&').replace('~', ' ').replace('\\,', ' ').replace('---', '—').replace('--', '–')
    s = html.escape(s, quote=False)
    for _ in range(3):
        s = re.sub(r'\\textbf\{([^{}]*)\}', r'<strong>\1</strong>', s)
        s = re.sub(r'\\textit\{([^{}]*)\}', r'<em>\1</em>', s)
        s = re.sub(r'\{\\(?:Huge|huge|LARGE|Large|large|normalsize|small|footnotesize)\s+([^{}]*)\}', r'\1', s)
    s = re.sub(r'\\(noindent|par|medskip|smallskip|bigskip|centering)\b', '', s)
    s = re.sub(r'\\vspace\*?\{[^}]*\}', '', s)
    s = s.replace('\\\\', '<br>')
    return s.strip()

CSS = open(os.path.join(os.path.dirname(__file__), 'reader.css'), encoding='utf-8').read()

def page(title, body, toolbar_title):
    return f'''<!DOCTYPE html>
<html lang="bn">
<head>
<meta charset="UTF-8"><meta name="viewport" content="width=device-width, initial-scale=1.0">
<title>{title}</title>
<meta name="description" content="দেবীপুরাণম্ — মূল সংস্কৃত শ্লোক ও শুদ্ধ বঙ্গানুবাদ, গল্পঘর পাঠাগারে অনলাইনে পড়ুন।">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Hind+Siliguri:wght@400;600;700&family=Noto+Serif+Bengali:wght@400;600;700;800&display=swap" rel="stylesheet">
<style>{CSS}</style>
</head>
<body class="two-col">
<div class="toolbar">
  <div class="toolbar-brand"><strong>📖 {toolbar_title}</strong><span>দেবীপুরাণম্ • মূল শ্লোক ও বঙ্গানুবাদ</span></div>
  <div class="toolbar-actions">
    <a class="btn" href="/pathagar/">← পাঠাগার</a>
    <a class="btn" href="./">📑 সূচীপত্র</a>
    <button class="btn btn-active" id="btnTwoCol" onclick="setLayout('two-col')">২-কলাম</button>
    <button class="btn" id="btnOneCol" onclick="setLayout('one-col')">১-কলাম</button>
    <button class="btn" onclick="changeFontSize(-1)">A−</button>
    <button class="btn" onclick="changeFontSize(1)">A+</button>
    <button class="btn btn-primary" onclick="window.print()">📄 PDF</button>
  </div>
</div>
<main class="book-container" id="bookRoot">
{body}
</main>
<script>
let fs=15;try{{fs=parseInt(localStorage.getItem('gp_fs'))||15}}catch(e){{}}
function apply(){{document.documentElement.style.setProperty('--base-size',fs+'px')}}
function changeFontSize(d){{fs=Math.max(12,Math.min(22,fs+d));apply();try{{localStorage.setItem('gp_fs',fs)}}catch(e){{}}}}
function setLayout(m){{document.body.classList.remove('two-col','one-col');document.body.classList.add(m);
document.getElementById('btnTwoCol').classList.toggle('btn-active',m==='two-col');document.getElementById('btnOneCol').classList.toggle('btn-active',m==='one-col');
try{{localStorage.setItem('gp_layout',m)}}catch(e){{}}}}
apply();try{{const l=localStorage.getItem('gp_layout');if(l)setLayout(l)}}catch(e){{}}
</script>
</body></html>'''

def convert_chapter(seg):
    """seg: tex text of one chapter. returns (title, html)."""
    out = []
    lines = seg.split('\n')
    i = 0
    open_block = False
    def close_block():
        nonlocal open_block
        if open_block:
            out.append('</div>'); open_block = False
    while i < len(lines):
        l = lines[i].strip()
        if not l or l.startswith('%') or l in ('\\newpage', '\\bookrule', '\\medskip', '\\smallskip', '\\bigskip'):
            if l == '\\bookrule':
                close_block()
            i += 1; continue
        if l.startswith('\\begin{center}'):
            j = i + 1; buf = []
            while not lines[j].strip().startswith('\\end{center}'):
                buf.append(lines[j]); j += 1
            txt = '\n'.join(buf)
            if '\\Huge' in txt:
                parts = [inline(x) for x in buf if x.strip()]
                parts = [re.sub(r'</?strong>', '', p) for p in parts if p]
                out.append('<div class="chapter-banner"><h2 class="book-name">%s</h2><div class="chapter-name">%s</div></div>'
                           % (parts[0], ' '.join(parts[1:])))
            else:
                t = inline(txt)
                if 'সমাপ্ত' in t and not open_block:
                    out.append('<div class="colophon">%s</div>' % t)
                elif re.search(r'নারায়ণং নমস্কৃত্য', t):
                    out.append('<div class="mangalacharan">%s</div>' % t)
                else:
                    out.append('<div class="colophon">%s</div>' % t)
            i = j + 1; continue
        m = re.match(r'\\noindent\\textbf\{\[(.*)\]\}', l)
        if m:
            close_block()
            out.append('<div class="page-block"><span class="orig-page-badge">%s</span>' % inline(m.group(1)))
            open_block = True
            i += 1; continue
        if l.startswith('\\begin{shlokas}'):
            j = i + 1; buf = []
            while not lines[j].strip().startswith('\\end{shlokas}'):
                buf.append(lines[j]); j += 1
            items = []
            for chunk in re.split(r'\n\s*\n', '\n'.join(buf)):
                chunk = chunk.strip()
                if not chunk: continue
                for piece in re.split(r'(\\speaker\{[^}]*\})', chunk):
                    piece = piece.strip()
                    if not piece: continue
                    sm = re.match(r'\\speaker\{([^}]*)\}', piece)
                    if sm:
                        items.append('<div class="speaker">%s</div>' % inline(sm.group(1)))
                    else:
                        items.append('<p class="shloka-item">%s</p>' % inline(piece))
            out.append('<div class="shloka-section"><span class="shloka-label">মূল শ্লোক</span><div class="shloka-body">%s</div></div>' % ''.join(items))
            i = j + 1; continue
        if l.startswith('\\begin{anubad}'):
            j = i + 1; buf = []
            while not lines[j].strip().startswith('\\end{anubad}'):
                buf.append(lines[j]); j += 1
            paras = [inline(p) for p in re.split(r'\n\s*\n', '\n'.join(buf)) if p.strip()]
            out.append('<div class="anubad-section"><span class="anubad-label">বঙ্গানুবাদ</span><div class="anubad-body">%s</div></div>'
                       % ''.join('<p>%s</p>' % p for p in paras))
            i = j + 1; continue
        if l.startswith('\\begin{quote}'):
            j = i + 1; buf = []
            while not lines[j].strip().startswith('\\end{quote}'):
                buf.append(lines[j]); j += 1
            paras = [inline(p) for p in re.split(r'\n\s*\n', '\n'.join(buf)) if p.strip()]
            out.append('<div class="mantra-block">%s</div>' % ''.join('<p>%s</p>' % p for p in paras))
            i = j + 1; continue
        if l.startswith('{\\footnotesize'):
            buf = [l]; j = i
            while buf[-1].count('{') - buf[-1].count('}') > 0 and ''.join(buf).count('{') > ''.join(buf).count('}'):
                j += 1; buf.append(lines[j].strip())
            t = ' '.join(buf)
            t = t[len('{\\footnotesize'):].rstrip()
            if t.endswith('}'): t = t[:-1]
            out.append('<div class="footnotes">%s</div>' % inline(t))
            i = j + 1; continue
        # plain paragraph
        out.append('<p class="plain">%s</p>' % inline(l))
        i += 1
    close_block()
    return '\n'.join(out)

def main(tex, outdir):
    T = unicodedata.normalize('NFC', open(tex, encoding='utf-8').read())
    body = T.split('\\begin{document}', 1)[1].split('\\end{document}', 1)[0]
    # chapter starts: center block containing \Huge and ঽধ্যায়ঃ
    starts = [m.start() for m in re.finditer(r'\\begin\{center\}\s*\{\\Huge[^\n]*\n[^\n]*\n[^\n]*ঽধ্যায়ঃ', body)]
    front = body[:starts[0]] if starts else body
    chapters = []
    for k, s in enumerate(starts):
        e = starts[k + 1] if k + 1 < len(starts) else len(body)
        seg = body[s:e]
        # drop trailing banner comment of next chapter
        seg = re.sub(r'\n%\s*=+\n%[^\n]*\n%\s*=+\s*$', '\n', seg.rstrip())
        chapters.append(seg)
    os.makedirs(outdir, exist_ok=True)
    names = []
    for k, seg in enumerate(chapters, 1):
        nm = re.search(r'\{\\Large \\textbf\{([^}]*)\}\}', seg).group(1)
        names.append(nm)
    # TOC rows
    toc = re.findall(r'^\s*([০-৯]+[^&]*?অঃ)\s*&\s*(.*?)\s*&\s*([০-৯]+)\s*\\\\\s*$', front, re.M)
    n = len(chapters)
    for k, seg in enumerate(chapters, 1):
        nav = '<nav class="ch-nav">'
        nav += ('<a href="adhyay-%02d.html">← %s</a>' % (k - 1, names[k - 2])) if k > 1 else '<span></span>'
        nav += '<a href="./">সূচীপত্র</a>'
        nav += ('<a href="adhyay-%02d.html">%s →</a>' % (k + 1, names[k])) if k < n else '<span class="soon">পরের অধ্যায় শীঘ্রই আসছে</span>'
        nav += '</nav>'
        b = '<section class="sheet">' + nav + convert_chapter(seg) + nav + '</section>'
        title = '%s — দেবীপুরাণম্ | গল্পঘর পাঠাগার' % names[k - 1]
        open(os.path.join(outdir, 'adhyay-%02d.html' % k), 'w', encoding='utf-8').write(
            page(title, b, 'দেবীপুরাণম্ — %s' % names[k - 1]))
    # index page: title page + bhumika + toc
    fr = front
    tp = '''<section class="sheet"><div class="title-page"><div>
<div class="title-ornament">❖ ওঁ শ্রীশ্রীদুর্গায়ৈ নমঃ ❖</div>
<h1 class="main-title">দেবীপুরাণম্।</h1><div class="sub-author">মহর্ষি বেদব্যাস-বিরচিতম্।</div>
<div class="edition-pill">(মূল ও বঙ্গানুবাদ।)</div></div>
<div class="editor-block"><div>ভট্টপল্লী-নিবাসি-</div><div>পণ্ডিতপ্রবর</div><div class="editor-name">শ্রীযুক্ত পঞ্চানন তর্করত্ন</div><div>সম্পাদিত।</div>
<div style="margin-top:18px;font-weight:700;color:#8b1e24">দ্বিতীয় সংস্করণ।</div></div>
<div class="publisher-block"><div style="font-weight:700;font-size:18px">কলিকাতা</div>
<div>৬ নং ভবানী দত্ত লেন, “বঙ্গবাসী-ইলেক্ট্রো মেসিন”-যন্ত্রে</div><div>শ্রীনটবর চক্রবর্তী দ্বারা মুদ্রিত ও প্রকাশিত।</div>
<div style="margin-top:10px;font-weight:700">সন ১৩৩৪ সাল।</div></div></div></section>'''
    # bhumika + prakashak
    def prose(between_a, between_b):
        s = fr.split(between_a, 1)[1].split(between_b, 1)[0]
        s = s.split('\\bookrule', 1)[1]
        sig = re.search(r'\\begin\{flushright\}(.*?)\\end\{flushright\}', s, re.S)
        txt = s[:sig.start()] if sig else s
        ps = ''.join('<p>%s</p>' % inline(p) for p in re.split(r'\n\s*\n', txt) if p.strip() and not p.strip().startswith('%'))
        sg = '<div class="signature">%s</div>' % inline(sig.group(1)) if sig else ''
        return ps, sg
    p1, s1 = prose('ভূমিকা।}}', 'প্রকাশকের নিবেদন।}}')
    p2, s2 = prose('প্রকাশকের নিবেদন।}}', 'সূচীপত্র।}}')
    bh = ('<section class="sheet"><h2 class="section-heading">ভূমিকা।</h2><div class="prose">%s</div>%s'
          '<hr class="dbl"><h2 class="section-heading">প্রকাশকের নিবেদন।</h2><div class="prose">%s</div>%s</section>') % (p1, s1, p2, s2)
    rows = []
    for idx, (ch, subj, pg) in enumerate(toc, 1):
        if idx <= n:
            rows.append('<tr class="avail"><td class="ch-col"><a href="adhyay-%02d.html">%s</a></td><td><a href="adhyay-%02d.html">%s</a></td><td class="pg-col">%s</td></tr>' % (idx, ch, idx, subj, pg))
        else:
            rows.append('<tr class="na"><td class="ch-col">%s</td><td>%s</td><td class="pg-col">%s</td></tr>' % (ch, subj, pg))
    tocs = ('<section class="sheet"><h2 class="section-heading">সূচীপত্র।</h2>'
            '<p class="toc-note">লাল রঙের অধ্যায়গুলো এখন পড়া যাবে ({0}টি অধ্যায়)। বাকি অধ্যায় ধাপে ধাপে যোগ হচ্ছে।</p>'
            '<table class="toc-table"><thead><tr><th>অধ্যায়</th><th>বিষয়বস্তু</th><th style="text-align:right">পত্রাঙ্ক</th></tr></thead><tbody>{1}</tbody></table>'
            '<div style="text-align:center;margin-top:18px"><a class="read-btn" href="adhyay-01.html">📖 প্রথম অধ্যায় থেকে পড়া শুরু করুন</a></div></section>').format(bn(n), ''.join(rows))
    open(os.path.join(outdir, 'index.html'), 'w', encoding='utf-8').write(
        page('দেবীপুরাণম্ (মূল ও বঙ্গানুবাদ) — গল্পঘর পাঠাগার', tp + tocs + bh, 'দেবীপুরাণম্ — সূচীপত্র'))
    print('chapters', n, 'toc rows', len(toc))

if __name__ == '__main__':
    main(sys.argv[1], sys.argv[2])
