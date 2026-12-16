"""0x40FA30 CAIResponseSet::CAIResponseSet() -- default constructor.

exe 0x40FA30 (docs/evidence/40FA30.md): CPtrList_Construct(10) inlines the
MFC list layout init, then the CAIResponseSet vtable lands at +0 and
m_weightTotal = 0 at +0x1C (in_ECX[7]=0 -- the finding that ours had left
it uninitialised, fixed in src/CAIResponse.cpp:138).
ours is the same ctor: CTypedPtrList<CPtrList, CAIResponse*> base ctor
(compat/mfc_list.h CList, deliberately MFC-shaped: vptr, head/tail NULL,
count 0, free/blocks NULL, block size 10 = 0x1C bytes) then
m_weightTotal = 0 at +0x1C.  Layout matches, so no field_map; vptr_norm
zeroes each image's own vtable value so the comparison asks "vptr stored
at +0", not "same address".  The this block is prefilled 0xAA to prove
the ctor initialises every base member (no garbage pass-through).
"""

CASE = {
    'name': 'CAIResponseSet::CAIResponseSet',
    'short': 'CAIResponseSet ctor',
    'exe': 0x40FA30,
    'ours': '??0CAIResponseSet@@QAE@XZ',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x20,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'vptr_norm': True,
    'extra': {},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x20)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x20, [])
    m.set_this(0, b'\xAA' * 0x20)
    return m


SETS = {'set1-default': dict()}
