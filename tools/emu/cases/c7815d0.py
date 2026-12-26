"""0x7815D0 CUtil::IsDBCSTrailByte(sString, end) [static, cdecl].

Answers "is the char at sString[end] the trail byte of a DBCS pair" by
replaying lead-byte positions up to end (src/CUtil.cpp).  Exe listing
(0x7815D0):

- guard BEFORE the loop: 0x7815E2 cmp end, [m_pchData-8] (VC6
  CStringData nDataLength) with jl 0x7815ED continuing only when
  end < len; end >= len returns FALSE at 0x7815E7-0x7815EC without a
  single IsDBCSLeadByte call (no out-of-bounds char reads).
- loop 0x7815F4: per char call IsDBCSLeadByte(s[i]) via the IAT slot
  0x8472AC; a hit records v1 = i (0x78160C mov ebp,esi) and skips the
  trail byte (0x78160E inc esi); 0x78160F inc esi is the loop step.
  end <= 0 short-circuits to the return at 0x781614 (test edi,edi;
  jle) with v1 still -2.
- return 0x781614: eax = end - v1, dec/neg/sbb eax,eax/inc eax
  materializes (end - v1 == 1) as a FULL eax 0/1 -- so the return
  compares as u32, no AL-only garbage (c7940c0-style).

Fixtures (both sides identical, all case-owned): the CString object is
the 'sString' arg cell ('ref'): [cell] = m_pchData -> a VC6
CStringData block (nRefs -1 at pch-12, nDataLength at pch-8, chars at
pch; c410b40 recipe -- GetLength/operator[] read it inlined on both
compilers).  IsDBCSLeadByte is hooked on both sides (exe at the IAT
slot 0x8472AC, stdcall; ours at the win32_stubs shim
?IsDBCSTrailByte@@'s sibling ?IsDBCSLeadByte@@YAHE@Z, cdecl),
inline_ok (hook addresses differ), with a per-set scripted 'rets'
sequence consumed in the same order on both sides.

Sets 'end-past-len' / 'end-eq-len-notlead' pin the guard: at end == len
the exe returns FALSE with ZERO stub calls while the pre-fix ours
scanned four chars and returned TRUE when the last char was a lead --
the fix adds the exe's guard (0x7815E2-0x7815EC) to ours.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CUtil::IsDBCSTrailByte',
    'short': 'IsDBCSTrailByte',
    'exe': 0x7815D0,
    'ours': 'CUtil::IsDBCSTrailByte',
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 8,
    'members': (),
    'field_mapped': False,
    'extra': {
        'isdbcs': 0x8472AC,           # exe IAT slot of IsDBCSLeadByte
        'isdbcs_ours': ('map', '?IsDBCSLeadByte@@YAHE@Z'),
    },
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']

    BLK_PTR[0] = BLK_LO
    anchor = blk_alloc(8)
    cs = blk_alloc(4)              # the CString object: [cs] = m_pchData
    endb = blk_alloc(4)
    s = inp['str']
    sdata = blk_alloc(12 + len(s))  # VC6 CStringData header + chars
    pch = sdata + 12

    m = Machine(side, pe, addrs['orig' if side == 'orig' else 'ours'],
                'cdecl', anchor, 8,
                [('sString', cs, 4, 'ref'),
                 ('end', endb, 4, 'val')])
    m.set_arg('sString', 0, struct.pack('<I', pch))
    m.set_arg('end', 0, struct.pack('<i', inp['end']))

    m.uc.mem_write(sdata, struct.pack('<iii', -1, len(s), len(s)))
    m.uc.mem_write(pch, s)

    m.add_stub({'name': 'IsDBCSLeadByte',
                'kind': 'iat' if side == 'orig' else 'code',
                'addr': a('isdbcs'),
                'conv': 'stdcall' if side == 'orig' else 'cdecl',
                'nargs': 1, 'pop': 4 if side == 'orig' else 0,
                'inline_ok': True,
                'rets': inp['lead_rets']})
    return m


SETS = {
    # end=1, s[0] lead -> s[1] is its trail: TRUE
    'plain-trail':  dict(str=b'\x81ab', end=1, lead_rets=[1]),
    # full scan, no lead: v1 stays -2 -> FALSE
    'plain-notrail': dict(str=b'abc', end=2, lead_rets=[0, 0]),
    # FINDING: end == len and s[3] reads lead -> exe bails (0 calls),
    # pre-fix ours scanned 4 chars and returned TRUE
    'end-past-len': dict(str=b'abXc', end=4, lead_rets=[0, 0, 0, 1]),
    # same end == len but no lead anywhere: both FALSE (ours scans,
    # exe still bails -- ret equal, call counts differ pre-fix)
    'end-eq-len-notlead': dict(str=b'abXc', end=4, lead_rets=[0, 0, 0, 0]),
    # end <= 0: loop skipped, v1 = -2, end - v1 == 1 -> TRUE both sides
    'end-neg':      dict(str=b'\x81ab', end=-1, lead_rets=[1]),
    # two lead hits with the trail-skip advance: last lead at index 2
    'multi-lead':   dict(str=b'\x81a\x82b', end=3, lead_rets=[1, 0, 1]),
}
