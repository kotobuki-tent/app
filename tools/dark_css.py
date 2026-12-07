#!/usr/bin/env python3
# spa/spa.html のダークモード用の色の表を作る道具（2026-12-07）。
#
#   python3 tools/dark_css.py          … 直書きの色を変数に置き換え、<style id="darkAuto"> の表を作り直す
#   python3 tools/dark_css.py --check  … 置き換えずに、まだ直書きの色が何個あるかだけ出す
#
# やる事：
#   1. 行の頭から始まる <style>（id が dark… の物と、印刷用の別窓を作る JS の中の物は除く）の宣言から
#      直書きの色（#fff、rgba(…)）を拾い、var(--b-ffffff) のような変数に置き換える。
#      b＝地（background）、l＝線（border・outline）、t＝文字ほか。影（box-shadow など）と、
#      白文字の載る塗り（color:#fff と background を両方持つ規則）は触らない。
#   2. <style id="darkAuto"> に、明るい側の値（:root）と暗い側の値（html[data-theme=dark]）の表を書く。
#      暗い側は dark() が色から作る。気に入らない色は <style id="darkHand"> で上書きする（この道具は触らない）。
# 明るい側の見た目は変わらない（変数の中身が元の色そのもの）。新しく CSS に色を直書きしたら、もう一度これを回す。
import re, colorsys, sys, os

P = os.path.join(os.path.dirname(os.path.abspath(__file__)), '..', 'spa', 'spa.html')
COLOR = re.compile(r'#[0-9a-fA-F]{8}\b|#[0-9a-fA-F]{6}\b|#[0-9a-fA-F]{3,4}\b|rgba?\([^()]*\)')
SHADOW = ('box-shadow', 'text-shadow', 'filter', '-webkit-filter', 'backdrop-filter', '-webkit-backdrop-filter')


def parse(c):
    c = c.strip().lower()
    if c.startswith('#'):
        h = c[1:]
        if len(h) in (3, 4): h = ''.join(x * 2 for x in h)
        r, g, b = (int(h[i:i + 2], 16) for i in (0, 2, 4))
        a = int(h[6:8], 16) / 255 if len(h) == 8 else 1.0
        return r, g, b, a
    m = re.match(r'rgba?\(([^)]*)\)', c)
    p = [x.strip() for x in re.split(r'[,/\s]+', m.group(1).strip()) if x.strip()]
    if len(p) not in (3, 4): return None
    try:
        r, g, b = (int(round(float(x))) for x in p[:3])
        a = (float(p[3].rstrip('%')) / (100 if p[3].endswith('%') else 1)) if len(p) > 3 else 1.0
    except ValueError:
        return None
    return r, g, b, a


def fmt(r, g, b, a):
    r, g, b = (max(0, min(255, int(round(x)))) for x in (r, g, b))
    if a >= 0.999: return '#%02x%02x%02x' % (r, g, b)
    return 'rgba(%d,%d,%d,%s)' % (r, g, b, ('%.3f' % a).rstrip('0').rstrip('.'))


def key(v):
    r, g, b, a = v
    if a >= 0.999: return '%02x%02x%02x' % (r, g, b)
    return '%02x%02x%02x-a%s' % (r, g, b, ('%.3f' % a).rstrip('0').rstrip('.').replace('0.', '').replace('.', '') or '0')


def ctx_of(prop):
    if prop.startswith('background'): return 'b'
    if 'border' in prop or 'outline' in prop or prop in ('column-rule', 'column-rule-color', 'text-decoration-color'): return 'l'
    return 't'


def dark(v, ctx):
    """ 明るい側の色 → 暗い側の色 """
    R, G, B, a = v
    r, g, b = R / 255, G / 255, B / 255
    h, l, s = colorsys.rgb_to_hls(r, g, b)
    neutral = (max(r, g, b) - min(r, g, b)) < 0.075
    if a < 0.999:
        if neutral and l < 0.35:                              # 黒の薄掛け → 白の薄掛け（少し強く）。幕（モーダルの後ろ）は黒のまま
            if a >= 0.3: return fmt(R, G, B, a)
            return fmt(255, 255, 255, min(0.5, a * 1.6 + 0.02))
        if neutral:                                           # 白・灰の半透明（すりガラス・幕）→ 暗い半透明
            return fmt(28, 28, 30, a)
        r2, g2, b2 = colorsys.hls_to_rgb(h, max(l, 0.68), min(s, 0.9))   # 色の薄掛け → 明るめの色で少し強く
        return fmt(r2 * 255, g2 * 255, b2 * 255, min(0.6, a * 1.7 + 0.02))
    if neutral:                                               # 無彩色：白→#1c1c1e、濃い灰ほど明るく、文字の黒→白
        if ctx == 'b' and l < 0.3: return fmt(R, G, B, 1)     # 濃い地（黒っぽい札）はそのまま
        l2 = 0.11 + (1 - l) * 0.84
        return fmt(l2 * 255, l2 * 255, min(1, l2 * 1.03) * 255, 1)
    if ctx == 'b':
        if l >= 0.8: l2, s2 = 0.15 + (1 - l) * 0.6, min(s, 0.45)      # 淡い色の地 → 同じ色みの暗い地
        elif l > 0.45: l2, s2 = 0.24 + (0.8 - l) * 0.2, min(s, 0.5)   # 中くらいの色の地 → 暗めの地
        else: return fmt(R, G, B, 1)                                  # 濃い色の地はそのまま
    elif ctx == 'l':
        if l >= 0.8: l2, s2 = 0.32, min(s, 0.4)
        else: l2, s2 = max(l, 0.5), min(s, 0.7)
    else:
        if l <= 0.45: l2, s2 = 0.66 + (0.45 - l) * 0.35, min(s, 0.75)  # 濃い色の文字 → 明るい色の文字
        elif l < 0.75: l2, s2 = max(l, 0.68), min(s, 0.8)
        else: return fmt(R, G, B, 1)
    r2, g2, b2 = colorsys.hls_to_rgb(h, l2, s2)
    return fmt(r2 * 255, g2 * 255, b2 * 255, 1)


def spans(t):
    """ コメント・文字列・url(…) の範囲（ここは触らない） """
    out, i, n = [], 0, len(t)
    while i < n:
        if t.startswith('/*', i):
            j = t.find('*/', i + 2); j = n if j < 0 else j + 2
            out.append((i, j, 'c')); i = j; continue
        if t[i] in '"\'':
            j = i + 1
            while j < n and t[j] != t[i]:
                j += 2 if t[j] == '\\' else 1
            out.append((i, j + 1, 's')); i = j + 1; continue
        if t.startswith('url(', i):
            j = t.find(')', i); j = n if j < 0 else j + 1
            out.append((i, j, 'u')); i = j; continue
        i += 1
    return out


def inside(sp, pos): return any(a <= pos < b for a, b, _ in sp)


class Conv:
    def __init__(self, check): self.table, self.left, self.done, self.check = {}, 0, [], check

    def body(self, body):
        """ 宣言ブロックの中身。色を変数に置き換えた文字列を返す """
        sp = spans(body)
        # 宣言ごとの範囲
        decls, start, d = [], 0, 0
        for i, ch in enumerate(body):
            if inside(sp, i): continue
            if ch == '(': d += 1
            elif ch == ')': d -= 1
            elif ch == ';' and d == 0: decls.append((start, i)); start = i + 1
        decls.append((start, len(body)))
        info = []
        for a, b in decls:
            c = None
            for i in range(a, b):
                if body[i] == ':' and not inside(sp, i): c = i; break
            if c is None: info.append(None); continue
            prop = re.sub(r'/\*.*?\*/', '', body[a:c], flags=re.S).strip().lower()
            info.append((prop, c + 1, b))
        props = {x[0]: body[x[1]:x[2]] for x in info if x}
        white_on_fill = bool(re.match(r'\s*#fff(fff)?\b', props.get('color', ''), re.I)) and any(k.startswith('background') for k in props)
        out, last = [], 0
        for x in info:
            if not x: continue
            prop, va, vb = x
            if prop.startswith('--') or prop in SHADOW or white_on_fill: continue
            ctx = ctx_of(prop)
            for m in COLOR.finditer(body, va, vb):
                if inside(sp, m.start()): continue
                v = parse(m.group(0))
                if v is None: continue
                self.left += 1
                name = '--%s-%s' % (ctx, key(v))
                self.table[name] = (v, ctx)
                out.append(body[last:m.start()]); out.append('\x00%d\x00' % len(self.done)); last = m.end()
                self.done.append((m.group(0), name))
        out.append(body[last:])
        return body if self.check else ''.join(out)

    def css(self, t):
        """ <style> の中身全体 """
        sp = [x for x in spans(t) if x[2] != 'u']
        out, i, n = [], 0, len(t)
        stack = []            # 'group'（@media など、中に規則が入る）／'decl'（宣言が入る）／'skip'
        seg = 0               # 今のブロックの中身の始まり
        pre = 0               # 直前の ; { } の次
        while i < n:
            hit = next(((a, b) for a, b, _ in sp if a == i), None)
            if hit: i = hit[1]; continue
            ch = t[i]
            if ch == '{':
                prelude = re.sub(r'/\*.*?\*/', '', t[pre:i], flags=re.S).strip()
                if stack and stack[-1][0] in ('decl', 'skip'): raise SystemExit('入れ子の CSS は扱えません: ' + prelude[:60])
                if prelude.startswith(('@media', '@supports')): kind = 'group'
                elif prelude.startswith('@keyframes') or prelude.startswith('@-webkit-keyframes'): kind = 'group'
                elif prelude.startswith('@'): kind = 'skip'
                else: kind = 'decl'
                stack.append((kind, i + 1)); pre = i + 1
            elif ch == '}':
                kind, a = stack.pop()
                if kind == 'decl':
                    out.append(t[seg:a]); out.append(self.body(t[a:i])); seg = i
                pre = i + 1
            elif ch == ';' and (not stack or stack[-1][0] == 'group'):
                pre = i + 1
            i += 1
        out.append(t[seg:])
        return ''.join(out)


def main():
    check = '--check' in sys.argv
    s = open(P, encoding='utf-8').read()
    conv = Conv(check)
    # もう変数になっている色（CSS の中も、JS が style に書く var(--b-…) も）。名前が色そのものなので、名前から表を作り直せる
    for nm, hx, al in re.findall(r'var\((--[blt]-([0-9a-f]{6})(?:-a(\d+))?)\)', s):
        conv.table[nm] = ((int(hx[0:2], 16), int(hx[2:4], 16), int(hx[4:6], 16), float('0.' + al) if al else 1.0), nm[2])
    pieces, last = [], 0
    for m in re.finditer(r'(?m)^[ \t]*<style(?P<attr>[^>]*)>', s):
        if 'id="dark' in m.group('attr'): continue
        a = m.end(); b = s.index('</style>', a)
        pieces.append(s[last:a]); pieces.append(conv.css(s[a:b])); last = b
    pieces.append(s[last:])
    s2 = ''.join(pieces)
    if check:
        print('まだ直書きの色：%d 個' % conv.left); return
    # 確かめ：置き換えた所を元の字へ戻すと、元の文と一字も違わない事（＝色のほかは何も変えていない）
    if re.sub(r'\x00(\d+)\x00', lambda m: conv.done[int(m.group(1))][0], s2) != s: raise SystemExit('元に戻りません。何も書き換えていません')
    s2 = re.sub(r'\x00(\d+)\x00', lambda m: 'var(%s)' % conv.done[int(m.group(1))][1], s2)
    names = sorted(conv.table)
    light = ':root{\n' + '\n'.join('%s:%s;' % (nm, fmt(*conv.table[nm][0])) for nm in names) + '\n}'
    dk = '@media screen{\nhtml[data-theme=dark]{\n' + '\n'.join('%s:%s;' % (nm, dark(*conv.table[nm])) for nm in names) + '\n}\n}'
    a = s2.index('<style id="darkAuto">') + len('<style id="darkAuto">'); b = s2.index('</style>', a)
    s3 = s2[:a] + '\n' + light + '\n' + dk + '\n' + s2[b:]
    if s3 != s: open(P, 'w', encoding='utf-8').write(s3)
    print('置き換えた色：%d 個／変数：%d 個' % (len(conv.done), len(names)))


if __name__ == '__main__': main()
