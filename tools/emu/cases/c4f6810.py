"""0x4F6810 CMessageStartTextScreen::ctor(ref, caller, target).

Row-10 shape (c4f6540: real CResRef plumbing, no stubs) with the
member named m_screen.  Exe 0x4F6810 (SEH frame): base-vptr 0x847B40,
caller (param_2) -> +8, target (param_3) -> +4, REAL CResRef::CResRef
0x78A960 into the member (ecx = this+0xC), derived vptr 0x84875C, REAL
by-value CResRef::operator= 0x78AC30 (Ghidra's `local_14` label is the
shared hidden retslot, not the receiver -- ecx=&m_screen on the call).
Ours (src/CMessage.cpp:23622) identical: `m_screen = ref;`,
declaration src/CMessage.h:1844, m_screen@0xC -> this_size 0x14,
identity map (m_targetId 0x4 / m_sourceId 0x8).

Both images run their own real CResRef code -- final_state compares
the whole 0x14-byte this block bytewise, so the copy is fully under
test.  m_screen stays out of `members` for the row-10 reason
(layout.exe_offsets_dir flattens POD leaves only; the byte compare
covers it).  The ref is a registered 8-byte 'ref' arg planted per set;
caller and target are 'val' cells.  vptr_norm on, returns 'ptr'.
Expected 'EQUAL(state,layout)'.

Sets: named ref, all-zero, extreme bytes.
"""

import struct

CASE = {
    'name': 'CMessageStartTextScreen::CMessageStartTextScreen',
    'short': 'CMsgStartTextScreen::ctor',
    'exe': 0x4F6810,
    'ours': 'CMessageStartTextScreen::CMessageStartTextScreen',
    'convention': 'thiscall',
    'this_class': 'CMessageStartTextScreen',
    'this_size': 0x14,
    'members': ('m_targetId', 'm_sourceId'),
    'field_mapped': True,
    'vptr_norm': True,
    'returns': 'ptr',
    'extra': {},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x14)
    ref = blk_alloc(8)
    caller = blk_alloc(4)
    target = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x14,
                [('ref', ref, 8, 'ref'), ('caller', caller, 4, 'val'),
                 ('target', target, 4, 'val')])
    m.set_arg('caller', 0, struct.pack('<i', inp['caller']))
    m.set_arg('target', 0, struct.pack('<i', inp['target']))
    m.uc.mem_write(ref, inp['ref'])
    return m


def _ref(name):
    return name.encode('latin-1')[:8].ljust(8, b'\0')


SETS = {
    'set1-named': dict(ref=_ref('TXT0001'), caller=0x222, target=0x333),
    'set2-zero': dict(ref=b'\0' * 8, caller=0, target=0),
    'set3-extremes': dict(ref=bytes([0xFF] * 8), caller=-1,
                          target=-2147483648),
}
