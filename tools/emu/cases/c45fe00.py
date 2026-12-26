"""0x45FE00 CAIScript::CAIScript(CResRef) -- differential emu case.

exe 0x45FE00 (SEH-framed, ret 8, returns this): CResRef default ctor
0x78A960 on m_cResRef (this+0), the inlined default-ctor list init =
CPtrList_Construct(10) 0x7FB239 on m_caList (this+0xC) with vtable
0x847D8C, then m_cResRef = cNewResRef via 0x78AC30 through a local
temp copy (row 9 / c40a8f0 hand-checked both exe variants against
src/CResRef.cpp: zero-fill + copy-until-NUL), then the tail
CAIScript::Read(cNewResRef byval, FALSE) 0x40F160.  field_8 is NOT
initialized by this ctor on either side (only the default ctor sets
it) -- the 0xAA-prefilled this proves it: every byte the ctor writes
lands equal, field_8 stays 0xAA on both sides.

ours (src/CAIScript.cpp: CAIScript::CAIScript(CResRef cNewResRef)
{ m_cResRef = cNewResRef; Read(cNewResRef, FALSE); }): same shape --
CResRef ctor 0x6F0C70 + compat list construct 0x6F0C80 + the inlined
CResRef operator= copy + the real out-of-line
?Read@CAIScript@@QAEXVCResRef@@H@Z 0x476E20 (void Read(CResRef, BOOL),
same by-value arg shape as the exe's push edi/ebx/0).

Stub treatment:
- 'CAIScript::Read' symmetric checked seam (exe 0x40F160, ours
  0x476E20, thiscall, 12 bytes of stack args = the 8-byte by-value
  CResRef + BOOL): Read is the whole script-file parser (file I/O,
  unbounded walk), far out of emulation scope; the calls lane proves
  both sides receive the same caller-passed ref bytes and FALSE.
- Everything else runs REAL on both sides and is unstubbed: the CResRef
  ctors, the list construct, the operator= copies -- their writes land
  in the write lane (this+0..7 = the ref bytes, this+0xC..0x28 = the
  zeroed list with the vptr-slot store normalized under vptr_norm).

The by-value CResRef argument is passed as two consecutive val-mode
arg blocks (row 9 / c40a8f0 pattern: first list entry = arg1 = the low
dword).

Sets: 'ref-ar0001' (a full-length ref) and 'ref-short' (a 2-char ref,
exercising the copy-until-NUL zero-fill tail).  A one-trigger/
non-empty-script set is out of scope by construction: Read is stubbed
on both sides, so no script content can be driven through either body.
"""
import struct
from pathlib import Path

CASE = {
    'name': 'CAIScript::CAIScript(CResRef)',
    'short': 'CAIScript CResRef ctor: init members, copy ref, Read',
    'exe': 0x45FE00,
    'ours': ('map', '??0CAIScript@@QAE@VCResRef@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CAIScript',
    'this_size': 0x28,
    'members': ('m_cResRef', 'field_8', 'm_caList'),
    'field_mapped': False,
    'extra': {
        'rd_orig': 0x40F160,   # exe CAIScript::Read(CResRef byval, BOOL)
        'rd_ours': ('map', '?Read@CAIScript@@QAEXVCResRef@@H@Z'),
    },
    'returns': 'ptr',          # returns this
    'vptr_norm': True,
}

EXE = {'head': 0x10, 'tail': 0x14, 'count': 0x18,
       'nfree': 0x1C, 'pblocks': 0x20, 'nblocksize': 0x24}


def _ref_words(s):
    b = s.encode('ascii')[:6]
    b = b + b'\x00' * (8 - len(b))
    return struct.unpack('<II', b)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    this = blk_alloc(0x28)
    w1, w2 = _ref_words(inp['ref'])
    ref_lo = blk_alloc(4)
    ref_hi = blk_alloc(4)

    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x28,
                [('ref_lo', ref_lo, 4, 'val'), ('ref_hi', ref_hi, 4, 'val')])
    # 0xAA seed, nothing pre-zeroed: the ctor must write every byte it
    # initializes on both sides (field_8 stays 0xAA on both sides)
    m.set_this(0, b'\xAA' * 0x28)
    m.uc.mem_write(ref_lo, pack('<I', w1))
    m.uc.mem_write(ref_hi, pack('<I', w2))

    # Read seam: symmetric checked, neither real body runs
    m.add_stub({'name': 'CAIScript::Read', 'kind': 'code',
                'addr': addrs['rd_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [None, None, None],
                'default': {'ret': 0}})
    return m


SETS = {
    'ref-ar0001': dict(ref='AR0001'),
    'ref-short': dict(ref='AB'),
}
