"""0x50D660 CMessageSpriteUpdate::sub_50D660(this, CString sAreaString).

The message-side "does this update apply to area X?" predicate (all six
call sites are multiplayer-only blocks, docs/adr/0002-single-player-only.md,
so the unit test drives it directly).  Both images, verified per side:

  exe 0x50d660 (listing in docs/evidence/50D660.md):
    strcmp(this->m_sAreaString [esi+0x1c], "NO_AREA" 0x8abfa0) 0x7e7a54
    -> equal: TRUE arm; else CompareStrings(arg [esp+0x14],
    this->m_sAreaString) 0x7e8182 -> equal: TRUE; both exits destruct the
    by-value arg CString IN the arg slot (lea ecx,[esp+0x14] 0x7fcc1a)
    and ret 4.
  ours 0x6aaca0: identical shape -- m_sAreaString [ecx+0x1c] 0x6aaca4,
    sentinel INLINED as the byte loop against the literal 0xc55d60
    ("NO_AREA\\0", objdump .rdata) 0x6aacb0..0x6aacd5, area compare through
    the __imp__stricmp IAT slot 0x1031ec4 (call ds:0x1031ec4 0x6aacdd,
    push esi=this / push [ebp+0x8]=arg -- same operand order as the exe),
    arg-slot dtor lea ecx,[ebp+0x8] call 0x420581 (ILT thunk -> the map's
    ??1CString@@QAE@XZ 0x8fd9e0), ret 4, eax 0/1 (esi).

The by-value 4-byte MFC CString ABI matches per side: the arg-slot dword
IS the m_pchData chars pointer on both images (exe mov eax,[esp+0x14];
ours push [ebp+0x8]), so each side's arg slot is seeded with a planted
chars pointer and the dtor receiver is the stack slot on both sides.

this_class is left empty and +0x1c hardcoded: verified identical in both
listings, so no header-derived layout is consulted.

Stubbing:
  - exe's strcmp is stubbed inline_ok (ours inlines the sentinel byte
    loop) with the honest sign of strcmp(this_area, "NO_AREA") over the
    planted NUL-terminated bytes -- only zero/non-zero flows (test eax).
  - the area compare is stubbed under ONE name on both sides: exe kind
    'code' at CompareStrings 0x7e8182, ours kind 'iat' at the resolved
    ('import', '_stricmp') slot; both return the honest sign of the
    case-insensitive compare of the planted bytes.  The lstrcmpi vs
    _stricmp substitution is the evidence file's parity_waiver (asm lints
    2026-11-24 w121-g2); for ASCII bytes the zero/non-zero outcome is the
    same semantic, so one computed ret is truthful for both sides.
  - CString dtors stubbed on BOTH sides plain (one call each, the arg
    slot receiver), so the fake blocks stay stable.

Sets drive: sentinel hit exact case (arg irrelevant, incl. empty arg);
sentinel miss on case ('no_area' -- the case-sensitive sentinel falls
through) with a non-matching arg -> FALSE and with 'NO_AREA' -> TRUE via
the case-insensitive compare; exact match; case-only mismatch TRUE;
mismatch FALSE; prefix FALSE; empty/empty TRUE; empty this vs real FALSE;
trailing-space sentinel FALSE; long names; mixed-case both sides.
"""

import struct

AREA = 0x1C                         # m_sAreaString (CString), both images
THIS_SIZE = 0x40

CASE = {
    'name': 'CMessageSpriteUpdate::sub_50D660',
    'short': 'MsgSpriteUpdate::AreaMatch',
    'exe': 0x50D660,
    'ours': 'CMessageSpriteUpdate::sub_50D660',
    'convention': 'thiscall',
    'this_class': '',               # +0x1c hardcoded above (docstring)
    'this_size': THIS_SIZE,
    'members': (),
    'field_mapped': False,
    'extra': {'strcmp_orig': 0x7E7A54,          # exe CRT strcmp (sentinel)
              'cmp_orig': 0x7E8182,             # exe CompareStrings (lstrcmpi)
              'stricmp_ours': ('import', '_stricmp'),
              'cstringdtor_orig': 0x7FCC1A,
              'cstringdtor_ours': ('map', '??1CString@@QAE@XZ')},
    'returns': 'u32',
}


def _bytes(buf, s):
    out = s.ljust(buf, b'\0')[:buf]
    assert b'\0' in out or len(s) < buf
    return out


def _scmp(a, b):
    sa = bytes(a).split(b'\0', 1)[0]
    sb = bytes(b).split(b'\0', 1)[0]
    for x, y in zip(sa, sb):
        if x != y:
            return x - y
    return len(sa) - len(sb)


def _icmp(a, b):
    sa = bytes(a).split(b'\0', 1)[0].lower()
    sb = bytes(b).split(b'\0', 1)[0].lower()
    for x, y in zip(sa, sb):
        if x != y:
            return x - y
    return len(sa) - len(sb)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(THIS_SIZE)
    argblk = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, THIS_SIZE,
                [('sAreaString', argblk, 4, 'val')])
    m.set_arg('sAreaString', 0, b'\0' * 4)

    this_area = inp['this_area']
    arg_area = inp['arg_area']
    # fake CString: member/slot dword = chars pointer, chars NUL-terminated
    chars_t = blk_alloc(16)
    chars_a = blk_alloc(16)
    m.set_this(AREA, struct.pack('<I', chars_t))
    m.uc.mem_write(chars_t, _bytes(16, this_area))
    m.uc.mem_write(argblk, struct.pack('<I', chars_a))
    m.uc.mem_write(chars_a, _bytes(16, arg_area))

    if side == 'orig':
        # ours inlines the sentinel byte loop against its own "NO_AREA"
        # literal 0xc55d60; the exe stub returns the honest sign of the
        # same byte compare (docstring).
        m.add_stub({'name': 'strcmp', 'kind': 'code', 'addr': addrs['strcmp_orig'],
                    'conv': 'cdecl', 'nargs': 2, 'pop': 0, 'inline_ok': True,
                    'rets': [_scmp(this_area, b'NO_AREA')],
                    'default': {'ret': 0}})
    m.add_stub({'name': 'AreaCompare', 'kind': 'code' if side == 'orig' else 'iat',
                'addr': addrs['cmp_orig' if side == 'orig' else 'stricmp_ours'],
                'conv': 'cdecl', 'nargs': 2, 'pop': 0,
                'rets': [_icmp(arg_area, this_area)],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['cstringdtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    return m


SETS = {
    # sentinel hit, exact case -> TRUE whatever the argument says
    's01-sentinel-hit': dict(this_area=b'NO_AREA', arg_area=b'AR1000'),
    's02-sentinel-hit-empty-arg': dict(this_area=b'NO_AREA', arg_area=b''),
    # sentinel is CASE-SENSITIVE: 'no_area' is an ordinary area name
    's03-no_area-lower-nomatch': dict(this_area=b'no_area', arg_area=b'AR1000'),
    # ... but the case-insensitive area compare still matches it
    's04-no_area-lower-caseless-hit': dict(this_area=b'no_area',
                                           arg_area=b'NO_AREA'),
    # plain exact match -> TRUE
    's05-exact-match': dict(this_area=b'AR1000', arg_area=b'AR1000'),
    # case-only mismatch -> TRUE (compare is case-insensitive)
    's06-case-only-mismatch': dict(this_area=b'ar1000', arg_area=b'AR1000'),
    # mixed case on both sides -> TRUE
    's07-mixed-case-both': dict(this_area=b'Ar1000', arg_area=b'aR1000'),
    # real mismatch -> FALSE
    's08-mismatch': dict(this_area=b'AR1001', arg_area=b'AR1000'),
    # prefix is not a match -> FALSE
    's09-prefix': dict(this_area=b'AR10', arg_area=b'AR1000'),
    # empty message area vs empty argument -> TRUE
    's10-empty-empty': dict(this_area=b'', arg_area=b''),
    # empty message area vs real argument -> FALSE
    's11-empty-this-real-arg': dict(this_area=b'', arg_area=b'AR1000'),
    # trailing space defeats both the sentinel and the compare -> FALSE
    's12-sentinel-trailing-space': dict(this_area=b'NO_AREA ',
                                        arg_area=b'NO_AREA'),
    # longer real area names, differing only in the last char -> FALSE
    's13-long-names': dict(this_area=b'AR4103', arg_area=b'AR4104'),
    # full 8-byte names, equal -> TRUE
    's14-full8-equal': dict(this_area=b'AREALINK', arg_area=b'AREALINK'),
    # boundary bytes: 0x01 vs 0xFF difference in the last position -> FALSE
    's15-boundary-bytes': dict(this_area=b'AR1000\x01', arg_area=b'AR1000\xff'),
}
