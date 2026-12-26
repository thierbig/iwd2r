"""0x40A1D0 CAIIdList::CAIIdList() (evidence docs/evidence/40A1D0.md).

Both sides: default-construct the CResHelper<CResText, 1008> base
(cResRef default-ctor then op= of the empty static, pRes = 0, bLoading = 0),
default-construct m_fileName (exe stores the empty-CString static ptr
PTR_DAT_008c1758 at 0x40A1F9; ours stores its own empty-CString static),
construct the CTypedPtrList m_idList (exe CPtrList_Construct(10) + vtable
0x847C28 at 0x40A1FE-0x40A203), zero m_pIdArray/m_nArray/m_faster, and
store the class vtable 0x847C24 at +0 last (0x40A214).  One path, no
branches -- the exe decompile is straight-line (40A1D0.c).

Fixture notes:
- this seeded 0xAA so any field the two inits disagree about shows as a
  kept-garbage cell instead of an accidental zero match (c40fa30 shape).
- No stubs: every callee (CResRef ctor / op=, CPtrList_Construct, the
  CString default) runs REAL both sides under the standing CResRef/CString
  waivers (c40a280 docstring).  ours' compiled ctor has no frame cookie
  check here (no local arrays), same as c40fa30's ours ctor.
- Expected verdict EQUAL(state), not EQUAL: vptr_norm zeroes the three
  own-image stores (class vtable at +0, CPtrList vtable at +0x18, the
  empty-CString static ptr at +0x14) but the ORDER in which the sides
  reach those stores still differs (ours' class vptr lands mid-ctor, the
  exe's last), so the state lane keeps a trace marker.
"""

import struct

CASE = {
    'name': 'CAIIdList::CAIIdList',
    'short': 'CAIIdList::ctor()',
    'exe': 0x40A1D0,
    'ours': ('map', '??0CAIIdList@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CAIIdList',
    'this_size': 0x40,
    'members': ('m_fileName', 'm_idList', 'm_faster', 'm_pIdArray',
                'm_nArray'),
    'field_mapped': False,
    'extra': {},
    'vptr_norm': True,
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [])
    m.set_this(0, struct.pack('<I', 0xAAAAAAAA) * (CASE['this_size'] // 4))
    return m


SETS = {'set1-default': dict()}
