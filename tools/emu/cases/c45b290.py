"""0x45B290 sub_45B290(psName, szName) [static].

The fist-name strcmp wrapper behind CGameAIBase's unarmed-slot checks
(call sites 0x458BCF "00FIST" and 0x458C09 "00MFIST" -- both ask "is
this NOT the default fist?"): inline CString::operator LPCTSTR
([eax] 0x45B298 both sides -- VC6 AFX_INLINE, ours 0x4dc739), then
strcmp(a, b) != 0.  Exe tail neg/sbb/neg (0x45B2A4..0x45B2AA) == ours
setne (0x4dc762 equal arm / 0x4dc770 mismatch arm): 1 iff the strings
differ.  Vanilla cdecl free function; ours the map-named file-static in
src/CGameAIBase.cpp (?sub_45B290@@YAHPBVCString@@PBD@Z).

MECHANISM DIVERGENCE (waiver): the exe calls its in-image static CRT
strcmp (0x45B29C -> 0x7E7A54) while ours inlines the whole CRT loop at
the call site (0x4dc740..0x4dc770, two-bytes-per-iteration scan).  Ours
has no call to record, so the exe's is hooked one-sided inline_ok with
the scripted signed byte difference of the same planted fixtures
(zero-ness is the only bit the wrapper's tail consumes).  pop 0: MSVC
cdecl call sites clean their own args (`add esp,8` 0x45B2A1).

The CString object is the c41DFE0 fixture shape (4-byte m_pchData into
a CStringData block: alloc/length/refs header + text + NUL pad).  SETS
cover the call-site literals (equal -> wrapper 0, "is fist") plus
first-byte/mid-byte mismatch, shorter prefix, longer overhang and the
empty-vs-literal shape -> 1.
"""

CASE = {
    'name': 'sub_45B290',
    'short': 'fist-name strcmp wrapper: strcmp(a, b) != 0 over '
             'CString/LPCTSTR',
    'exe': 0x45B290,
    'ours': ('map', '?sub_45B290@@YAHPBVCString@@PBD@Z'),
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 8,          # anchor only; never dereferenced
    'members': (),
    'field_mapped': False,
    'extra': {
        # exe static CRT strcmp body (VC6 in-image); ours: no such call
        'strcmp_orig': 0x7E7A54,
    },
    'returns': 'u8',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    a = inp['a'].encode()
    b = inp['b'].encode()
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    sdata = blk_alloc(12 + len(a) + 8)   # CStringData + text + NUL pad
    cstr = blk_alloc(4)                  # the CString object (m_pchData)
    lit = blk_alloc(len(b) + 1)          # szName literal
    m = Machine(side, pe, addrs[side], 'cdecl', this, size,
                [('psName', cstr, 4, 'ref'), ('szName', lit, 4, 'ref')])

    # same deterministic fixture shape as c41DFE0: exe static-empty
    # header vs ours image literals never matter here -- both sides get
    # the identical planted block.
    m.uc.mem_write(sdata, pack('<iii', 0, len(a), 1) + a + b'\0' * 8)
    m.uc.mem_write(cstr, pack('<I', sdata + 12))
    m.uc.mem_write(lit, b + b'\0')

    if side == 'orig':
        # exe-only: the in-image CRT strcmp the wrapper calls (ours
        # inlined it -- nothing to record on that side).  Scripted signed
        # byte difference from the same planted fixtures; pop 0 (cdecl
        # caller cleans, `add esp,8` at 0x45B2A1).
        m.add_stub({'name': 'CRT::strcmp', 'kind': 'code',
                    'addr': addrs['strcmp_orig'], 'conv': 'cdecl',
                    'nargs': 2, 'pop': 0,
                    'default': {'ret': _sdiff(a, b)}, 'inline_ok': True})
    return m


def _sdiff(a, b):
    for x, y in zip(a, b):
        if x != y:
            return x - y
    return len(a) - len(b)


import struct

SETS = {
    # the actual call-site shape, equal -> 0 ("this IS the fist")
    'equal': dict(a='00FIST', b='00FIST'),
    # first byte differs (typical resref vs literal)
    'diff-first': dict(a='ARWN01', b='00FIST'),
    # mid-string mismatch: the 00MFIST-vs-00FIST call site
    'diff-mid': dict(a='00MFIST', b='00FIST'),
    # a is a shorter prefix of b (NUL vs 'T')
    'prefix': dict(a='00FIS', b='00FIST'),
    # a runs past b's NUL
    'longer': dict(a='00FISTX', b='00FIST'),
    # empty CString against a literal (resref never filled)
    'empty-vs': dict(a='', b='00FIST'),
}
