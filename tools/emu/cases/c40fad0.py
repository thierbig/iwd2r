"""0x40FAD0 CResHelper_Construct -- CResHelper<T,nType> default constructor.

exe 0x40FAD0 (docs/evidence/40FAD0.md, one VC6 COMDAT folded across the
CResHelper instantiations): pRes = NULL at +4, bLoading = FALSE at +0, and
cResRef at +8 = operator=(const char*) from &DAT_008c5cf8 -- an 8-zero-byte
empty RESREF (verified byte-wise in the vanilla image), so the CResRef
assignment writes 8 zero bytes.  Callers CAIScript::Read and
CRuleTables::CRuleTables.
ours (src/CRes.h CResHelper ctor): pRes = NULL; cResRef = ""; bLoading =
FALSE -- the CResRef operator=(const char*) memsets m_resRef (src/
CResRef.cpp:186) and breaks on the NUL, i.e. the same 8 zero bytes.
Body is T-independent, so ours is driven through one real template
instantiation COMDAT, CResHelper<CResText,...>.  Non-polymorphic: no
vptr lane.  The this block is prefilled 0xAA to prove every field is
initialised.
"""

CASE = {
    'name': 'CResHelper_Construct',
    'short': 'CResHelper ctor',
    'exe': 0x40FAD0,
    'ours': '??0?$CResHelper@VCResText@@$0DPE@@@QAE@XZ',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x10)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x10, [])
    m.set_this(0, b'\xAA' * 0x10)
    return m


SETS = {'set1-default': dict()}
