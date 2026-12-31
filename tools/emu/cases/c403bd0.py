"""0x403BD0 CAIAction::Read(CString).

Parse one action line.  The by-value CString parameter is the 4-byte
object in the argument slot on both sides (exe lea [esp+0x2c] / mov
edx,[esp+0x30] at 0x403C1A / 0x403D78, ours lea [ebp+8] / push [ebp+8]
at 0x4A1DA7 / 0x4A1EE8), its dtor runs at the end of the function.
ReadTo(line, "OB\\n", FALSE) -> strtol(., NULL, 10) -> word m_actionID
(+0); three ReadBetween(line, "OB\\n") tokens go through the by-value
CAIObjectType::Read to m_actorID / m_acteeID / m_acteeID2 (+2 / +0x3E /
+0x7A); sscanf over the remaining line fills m_specificID, m_dest.x,
m_dest.y, m_specificID2, m_specificID3 (+0xB6 / +0xCA / +0xCE / +0xBA /
+0xBE) with the format literal (exe 0x8A64B4); two ReadBetween(line, '"')
results are assigned to m_string1 / m_string2 (+0xC2 / +0xC6).

Every callee is stubbed, but the stubs work on CONTENT now (listing
0x403BD0-0x403E54 against src/CAIAction.cpp:280, no code difference):
ReadTo / ReadBetween run their own source logic in Python over the line
as each call finds it through the slot (a remainder is written back, so
the next call sees it), strtol parses the token it is given with the base
it is given, sscanf parses the buffer with the format it is given and
stores through the pointers it is given, and the three by-value
CAIObjectType::Read calls copy their token into their receiver.  The
compared records name receivers by role (actor / actee / actee2,
specific / dest.x / dest.y / specific2 / specific3, string1 / string2;
any other pointer prints as hex and DIFFs) and carry the texts.

Blind before (3 sets): strtol returned a set constant with all three
arguments masked, so neither the token nor the radix 10 was compared;
sscanf wrote five set constants with buffer, format and targets masked;
the CAIObjectType::Read receivers and tokens were masked, so which
member got which token was open; both quoted strings got the same
literal.  `this` was zeroed, so an untouched field and a stored 0 read
the same.  Now `this` starts as a byte pattern in every set but 'zeros'
and the 19 lines cover: a plain line, adjacent separators (empty
token), an empty first token, fewer numbers than conversions, a number
followed by junk, no numbers, negatives, tabs and blank runs between
the numbers, an action token with junk / with overflow, no separator, a
line shorter than the separator, the separator at the end, an empty
line, one quote only, empty quotes, text after the last quote, and a
separator inside the quotes.

DEVIATION kept: the exe's format literal 0x8A64B4 is "%ld %d %d %d %d",
ours is "%d %d %d %d %d" (src/CAIAction.cpp; LONG is int32_t there and
%ld stores 8 bytes on LP64).  Same conversions on 32-bit; the sscanf
record normalizes %ld to %d.

Expected verdict: EQUAL per set.  Ours unmodified: 19 sets, 0 DIFF.
Scratch (not committed): one-sided changes of ours' code each show in
every set -- strtol radix, ReadTo consume flag, the three Read
receivers, three sscanf targets, the ReadTo separator, a ReadBetween
separator, both quote separators, both string members, the format
literal (19 DIFF each); the word store of ax (15 DIFF); a non-NULL
strtol endptr (19 ERROR: the stub stores through it).
"""

import struct

CASE = {
    'name': 'CAIAction::Read(CString)',
    'short': 'Read: strtol + sscanf + CAIObjectType::Read + strings',
    'exe': 0x403BD0,
    'ours': ('map', '?Read@CAIAction@@QAEXVCString@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CAIAction',
    'this_size': 0xD6,
    'members': (),
    'field_mapped': False,
    'vptr_norm': False,
    'returns': 'void',
    'extra': {
        'readto_orig': 0x421260,     # CAIUtil::ReadTo
        'readto_ours': ('map', '?ReadTo@CAIUtil@@SA?AVCString@@AAV2@V2@H@Z'),
        'readbet_orig': 0x421390,    # CAIUtil::ReadBetween
        'readbet_ours': ('map', '?ReadBetween@CAIUtil@@SA?AVCString@@AAV2@V2@@Z'),
        'strtol_orig': 0x7E7BCD,     # CRT strtol (exe import thunk)
        'strtol_ours': ('import', 'strtol'),   # PE import name
        'sscanf_orig': 0x7E7B99,     # CRT sscanf (exe import thunk)
        'sscanf_ours': ('map', '_sscanf'),
        'objread_orig': 0x40D450,    # CAIObjectType::Read(CString)
        'objread_ours': ('map', '?Read@CAIObjectType@@QAEXVCString@@@Z'),
        'copy_orig': 0x7FC98F,       # CString::CString(CString const&)
        'copy_ours': ('map', '??0CString@@QAE@ABV0@@Z'),
        'pbd_orig': 0x7FCC88,        # CString::CString(char const*)
        'pbd_ours': ('map', '??0CString@@QAE@PBD@Z'),
        'dh_orig': 0x7FA7C1,         # CString::CString(char, int)
        'dh_ours': ('map', '??0CString@@QAE@DH@Z'),
        'dtor_orig': 0x7FCC1A,       # ~CString
        'dtor_ours': ('map', '??1CString@@QAE@XZ'),
        'xz_ours': ('map', '??0CString@@QAE@XZ'),
        'opstr_orig': 0x7FCD07,      # CString::operator=(const CString&)
        'opstr_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
    },
}

LINE = 0x10020000            # the parameter's chars (CStringData header before)
SCR = 0x10030000             # stub-built texts, one 0x100 slot per distinct text
SIZE = 0xD6
FILL = bytes((0x5A + i * 7) & 0xFF for i in range(SIZE))   # non-zero pre-state

W = dict(pre=FILL)
PL = b'100OB\n[PC]OB\nXOB\nGOBLINOB\nXOB\nORCOB\n15 100 200 7 9 "Hello" "World"'
NUM = b'7OB\nAOB\nXOB\nBOB\nXOB\nCOB\n'   # three tokens, then the numbers
SETS = {
    'plain': dict(W, line=PL),
    'zeros': dict(line=PL, pre=bytes(SIZE)),
    'adjacent-seps': dict(W, line=b'7OB\nAOB\nBOB\nCOB\n1 2 3 4 5 "x" "y"'),
    'empty-first-token': dict(W, line=b'OB\nOB\nXOB\nBOB\nXOB\nCOB\nOB\n1 2 3 4 5 "x" "y"'),
    'partial-numbers': dict(W, line=NUM + b'1 2'),
    'one-number-then-junk': dict(W, line=NUM + b'12abc 2 3 4 5 "a" "b"'),
    'no-numbers': dict(W, line=NUM + b'"x" "y"'),
    'negative': dict(W, line=NUM + b'-15 -100 -200 -7 -9 "a" "b"'),
    'number-spaces': dict(W, line=NUM + b'\t 15   100\n200 7 9 "a" "b"'),
    'action-junk': dict(W, line=b'  -12abcOB\nAOB\nXOB\nBOB\nXOB\nCOB\n1 2 3 4 5 "a" "b"'),
    'action-overflow': dict(W, line=b'99999999999OB\nAOB\nXOB\nBOB\nXOB\nCOB\n1 2 3 4 5 "a" "b"'),
    'no-sep': dict(W, line=b'just a line 1 2 3'),
    'short-line': dict(W, line=b'ab'),
    'sep-at-end': dict(W, line=b'100OB\n'),
    'empty-line': dict(W, line=b''),
    'one-quote': dict(W, line=NUM + b'1 2 3 4 5 "Hello"'),
    'empty-quotes': dict(W, line=NUM + b'1 2 3 4 5 "" ""'),
    'after-last-quote': dict(W, line=NUM + b'1 2 3 4 5 "a b" "c" tail'),
    'sep-inside-quotes': dict(W, line=NUM + b'1 "OB\n" "x"'),
}

WS = b' \t\n\v\f\r'
DIGITS = b'0123456789abcdefghijklmnopqrstuvwxyz'


def _read_to(line, sep, consume):
    """CAIUtil::ReadTo (0x421260) on bytes -> (result, line after)"""
    if len(line) < len(sep):
        return line, line
    index = line.find(sep)
    if index < 0:
        return b'', line
    text = line[:index]
    if consume:                     # line.Right(len - sep - index)
        line = line[index + len(sep):] if len(line) > len(sep) + index else b''
    return text, line


def _read_between(line, sep):
    """CAIUtil::ReadBetween (0x421390) on bytes -> (result, line after)"""
    if len(line) < len(sep):
        return b'', line
    start = line.find(sep)
    if start < 0:
        return b'', line
    if len(line) <= len(sep) + start:
        temp = b''                   # line.Right(len - sep - start)
    else:
        temp = line[start + len(sep):]
    end = temp.find(sep)
    if end < 0:
        return temp, line            # nothing consumed
    if len(temp) <= len(sep) + end:
        return temp[:end], b''
    return temp[:end], temp[end + len(sep):]      # Right(len - sep - end)


def _strtol(s, base):
    """CRT strtol on bytes -> (value, chars used); the overflow result is
    the C standard's (LONG_MAX / LONG_MIN)"""
    i, n = 0, len(s)
    while i < n and s[i:i + 1] in WS:
        i += 1
    neg = False
    if i < n and s[i:i + 1] in (b'+', b'-'):
        neg = s[i] == 0x2D
        i += 1
    if base == 16 and s[i:i + 2].lower() == b'0x' and DIGITS.find(s[i + 2:i + 3].lower()) < 16:
        i += 2
    val, used = 0, 0
    while i < n:
        d = DIGITS.find(s[i:i + 1].lower())
        if d < 0 or d >= base:
            break
        val = val * base + d
        used += 1
        i += 1
    if used == 0:
        return 0, 0
    if val > 0x7FFFFFFF:
        return (-(1 << 31) if neg else 0x7FFFFFFF), i
    return (-val if neg else val), i


def _sscanf(buf, fmt):
    """CRT sscanf for %d / %ld conversions and literal text -> (values,
    EOF before the first conversion); anything else in the format is not
    modelled and fails loudly"""
    out, pos, i, eof = [], 0, 0, False
    while i < len(fmt):
        c = fmt[i:i + 1]
        if c in WS:
            while pos < len(buf) and buf[pos:pos + 1] in WS:
                pos += 1
            i += 1
            continue
        if c != b'%':
            if pos < len(buf) and buf[pos:pos + 1] == c:
                pos += 1
                i += 1
                continue
            break
        j = i + 1
        while fmt[j:j + 1] in b'lh':
            j += 1
        if fmt[j:j + 1] != b'd':
            raise AssertionError('format not modelled: %r' % fmt)
        while pos < len(buf) and buf[pos:pos + 1] in WS:
            pos += 1
        k, neg = pos, False
        if k < len(buf) and buf[k:k + 1] in (b'+', b'-'):
            neg = buf[k] == 0x2D
            k += 1
        val, used = 0, 0
        while k < len(buf) and 0x30 <= buf[k] <= 0x39:
            val = val * 10 + (buf[k] - 0x30)
            used += 1
            k += 1
        if used == 0:
            if k == pos and pos >= len(buf) and not out:
                eof = True
            break
        pos = k
        val = (-val if neg else val) & 0xFFFFFFFF
        out.append(val - (1 << 32) if val & 0x80000000 else val)
        i = j + 1
    return out, eof


def _at(m, addr):
    data = bytearray()
    while len(data) < 4000:
        b = bytes(m.uc.mem_read(addr + len(data), 1))
        if b == b'\0':
            break
        data += b
    return bytes(data)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    u32 = lambda m, a: struct.unpack('<I', m.uc.mem_read(a, 4))[0]
    this = blk_alloc(SIZE)
    dblk = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, SIZE,
                [('sdata', dblk, 4, 'val')])
    m.uc.mem_write(this, inp['pre'])
    m.this_init = bytes(m.uc.mem_read(this, SIZE))
    line = inp['line']
    m.uc.mem_write(LINE - 12, pack('<iii', 1, len(line), len(line)) + line + b'\0')
    # the by-value parameter: the CString object in the argument slot
    m.set_arg('sdata', 0, pack('<I', LINE))

    def a(key):
        return addrs[key + ('_orig' if side == 'orig' else '_ours')]

    # slot 0 is the empty string (set up, so the side that constructs more
    # empties does not move the other slots)
    m.uc.mem_write(SCR, pack('<iii', 1, 0, 0) + b'\0')
    cache, nxt = {b'': SCR + 12}, [SCR + 0x100]

    def put(text):
        """chars for a CString holding text.  Content-addressed and handed
        out in call order, so the pointer a member ends up with is the same
        on both sides only when the same texts were asked for in the same
        order."""
        if text not in cache:
            assert len(text) < 0xF0, len(text)
            m.uc.mem_write(nxt[0], pack('<iii', 1, len(text), len(text)) + text + b'\0')
            cache[text] = nxt[0] + 12
            nxt[0] += 0x100
        return cache[text]

    def store(addr, data):
        """emulated store: into the machine and into the compared write log
        (a plain uc.mem_write would be invisible to final_state)"""
        m.uc.mem_write(addr, data)
        m._rec_write_bytes(addr, data)

    def text(m, obj):
        """text of the CString object at obj"""
        return _at(m, u32(m, obj))

    roles = {this + 0x02: 'actor', this + 0x3E: 'actee', this + 0x7A: 'actee2'}
    troles = {this + 0xB6: 'specific', this + 0xCA: 'dest.x', this + 0xCE: 'dest.y',
              this + 0xBA: 'specific2', this + 0xBE: 'specific3'}
    sroles = {this + 0xC2: 'string1', this + 0xC6: 'string2'}

    def read_to(m, raw):             # cdecl (sret, &line, pattern by value, consume)
        s, pat = text(m, raw[1]), _at(m, raw[2])
        res, rest = _read_to(s, pat, raw[3] != 0)
        if rest != s:
            m.uc.mem_write(raw[1], pack('<I', put(rest)))
        m.uc.mem_write(raw[0], pack('<I', put(res)))
        return raw[0], [s.decode('latin-1'), pat.decode('latin-1'), raw[3]]

    def read_between(m, raw):        # cdecl (sret, &line, sep by value)
        s, sep = text(m, raw[1]), _at(m, raw[2])
        res, rest = _read_between(s, sep)
        if rest != s:
            m.uc.mem_write(raw[1], pack('<I', put(rest)))
        m.uc.mem_write(raw[0], pack('<I', put(res)))
        return raw[0], [s.decode('latin-1'), sep.decode('latin-1')]

    def obj_read(m, raw):            # thiscall (this, by-value CString)
        s = _at(m, raw[1])
        if raw[0] in roles:          # witness: the token lands in its receiver
            store(raw[0], s[:0x38].ljust(0x38, b'\0'))
        return 0, [roles.get(raw[0], '%08x' % raw[0]), s.decode('latin-1')]

    def copy(m, raw):                # copy-ctor: this = the by-value argument slot
        m.uc.mem_write(raw[0], pack('<I', u32(m, raw[1])))
        return raw[0], ['STACK*', text(m, raw[1]).decode('latin-1')]

    def assign(m, raw):              # operator=(const CString&)
        store(raw[0], pack('<I', u32(m, raw[1])))
        return raw[0], [sroles.get(raw[0], 'STACK*'), text(m, raw[1]).decode('latin-1')]

    def strtol_act(m, raw):          # cdecl (nptr, endptr, base)
        s = _at(m, raw[0])
        val, used = _strtol(s, raw[2] if raw[2] < 0x80000000 else raw[2] - (1 << 32))
        if raw[1]:
            m.uc.mem_write(raw[1], pack('<I', raw[0] + used))
        return val & 0xFFFFFFFF, [s.decode('latin-1'), raw[1], raw[2]]

    def sscanf_act(m, raw):          # cdecl (buf, fmt, five int pointers)
        buf, fmt = _at(m, raw[0]), _at(m, raw[1])
        vals, eof = _sscanf(buf, fmt)
        for p, v in zip(raw[2:], vals):
            store(p, pack('<i', v))
        # DEVIATION: exe "%ld %d %d %d %d" vs ours "%d %d %d %d %d" (LONG is
        # int32_t in ours; same conversions on 32-bit)
        shown = fmt.decode('latin-1').replace('%ld', '%d')
        return (-1 if eof else len(vals)) & 0xFFFFFFFF, \
            [shown, [troles.get(p, '%08x' % p) for p in raw[2:7]], buf.decode('latin-1')]

    def ctor_pbd(m, raw):            # thiscall (this, char*)
        m.uc.mem_write(raw[0], pack('<I', put(_at(m, raw[1]))))
        return raw[0], None

    def ctor_dh(m, raw):             # thiscall (this, char, repeat)
        m.uc.mem_write(raw[0], pack('<I', put(bytes([raw[1] & 0xFF]) * raw[2])))
        return raw[0], None

    def ctor_empty(m, raw):          # ours' default ctor
        m.uc.mem_write(raw[0], pack('<I', put(b'')))
        return raw[0], None

    m.add_stub({'name': 'CAIUtil::ReadTo', 'addr': a('readto'), 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'action': read_to})
    m.add_stub({'name': 'CAIUtil::ReadBetween', 'addr': a('readbet'), 'conv': 'cdecl',
                'nargs': 3, 'pop': 0, 'action': read_between})
    m.add_stub({'name': 'strtol', 'addr': a('strtol'),
                'kind': 'iat' if side == 'ours' else None,
                'conv': 'cdecl', 'nargs': 3, 'pop': 0, 'action': strtol_act})
    m.add_stub({'name': 'sscanf', 'addr': a('sscanf'), 'conv': 'cdecl', 'nargs': 7,
                'pop': 0, 'action': sscanf_act})
    m.add_stub({'name': 'CAIObjectType::Read', 'addr': a('objread'), 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': obj_read})
    m.add_stub({'name': 'CString::copy-ctor', 'addr': a('copy'), 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': copy})
    m.add_stub({'name': 'CString::op=', 'addr': a('opstr'), 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': assign})
    m.add_stub({'name': 'CString::ctor(PBD)', 'addr': a('pbd'), 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': ctor_pbd})
    m.add_stub({'name': 'CString::ctor(DH)', 'addr': a('dh'), 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'action': ctor_dh})
    m.add_stub({'name': 'CString::dtor', 'addr': a('dtor'), 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'action': lambda m, raw: (0, None)})
    if side == 'ours':
        m.add_stub({'name': 'CString::ctor-default', 'addr': addrs['xz_ours'],
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0, 'action': ctor_empty})
    return m
