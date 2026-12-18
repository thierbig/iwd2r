"""A small Lua 5.1/LuaJIT tokenizer for the IEex inventory tools.

Yields (kind, value, line) tuples. kinds: 'name', 'number', 'string' (value
is the decoded body for quoted strings and the raw body for long strings),
'op' (punctuation and keywords are both 'name' / 'op'). Comments are dropped.
Only what the inventory needs: no escape decoding beyond the common ones.
"""
import re

_LONG_OPEN = re.compile(r'\[(=*)\[')
_NAME = re.compile(r'[A-Za-z_][A-Za-z0-9_]*')
_NUM = re.compile(r'0[xX][0-9A-Fa-f]+|(?:\d+\.?\d*|\.\d+)(?:[eE][+-]?\d+)?')
_OPS = ('...', '..', '==', '~=', '<=', '>=', '::')


def tokens(text):
    i, n, line = 0, len(text), 1
    while i < n:
        c = text[i]
        if c == '\n':
            line += 1
            i += 1
            continue
        if c in ' \t\r\f\v':
            i += 1
            continue
        if text.startswith('--', i):
            m = _LONG_OPEN.match(text, i + 2)
            if m:
                close = ']' + m.group(1) + ']'
                j = text.find(close, m.end())
                j = n if j < 0 else j + len(close)
                line += text.count('\n', i, j)
                i = j
            else:
                j = text.find('\n', i)
                i = n if j < 0 else j
            continue
        m = _LONG_OPEN.match(text, i)
        if m:
            close = ']' + m.group(1) + ']'
            j = text.find(close, m.end())
            if j < 0:
                j = n
            body = text[m.end():j]
            yield ('string', body, line)
            line += text.count('\n', i, j + len(close))
            i = j + len(close)
            continue
        if c in '"\'':
            j, buf = i + 1, []
            start_line = line
            while j < n and text[j] != c:
                if text[j] == '\\' and j + 1 < n:
                    e = text[j + 1]
                    if e == 'z':
                        j += 2
                        while j < n and text[j] in ' \t\r\n':
                            if text[j] == '\n':
                                line += 1
                            j += 1
                        continue
                    if e == '\n':
                        line += 1
                    buf.append({'n': '\n', 't': '\t', 'r': '\r'}.get(e, e))
                    j += 2
                    continue
                if text[j] == '\n':
                    line += 1
                buf.append(text[j])
                j += 1
            yield ('string', ''.join(buf), start_line)
            i = j + 1
            continue
        m = _NAME.match(text, i)
        if m:
            yield ('name', m.group(0), line)
            i = m.end()
            continue
        m = _NUM.match(text, i)
        if m:
            yield ('number', m.group(0), line)
            i = m.end()
            continue
        for op in _OPS:
            if text.startswith(op, i):
                yield ('op', op, line)
                i += len(op)
                break
        else:
            yield ('op', c, line)
            i += 1


def number_value(tok):
    s = tok.lower()
    if s.startswith('0x'):
        return int(s, 16)
    try:
        v = float(s)
        return int(v) if v == int(v) else v
    except ValueError:
        return None
