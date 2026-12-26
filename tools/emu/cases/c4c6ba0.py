"""0x4C6BA0 CGameJournal::CountEntries(this) -- sum of the 7 chapter counts.

exe decode (0x4C6BA0-0x4C6BE7, /tmp/t116/4C6BA0.txt): loop ebp=7 over
[ebx+4] = the m_pData of m_aChapters -- in the exe CGameJournal the
CTypedPtrArray IS the base subobject (vptr 0x84C4F4 at +0, ctor
0x4C6226; CPtrArray::SetSize 0x7FBC5F runs on ecx = this at 0x4C623B,
elements at [this+4] 0x4C626E), so this+4 is the array's m_pData
directly.  Ours (src/CGameJournal.h) makes it a member after the
CObject vptr (vptr +0, array +4, array m_pData +8): the ours-side
offset resolves LIVE as nested_offset(CGameJournal,'m_aChapters') +
our_offsets('CArray<CObject *,CObject *>')['m_pData'] -- never a
literal.  Per iteration: NULL element -> UtilAssert 0x780C00 (stubbed
both sides, noreturn, c47e970 rule -- never driven by a set), then
edi += [list+0xC] (the MFC list m_nCount; exe CPtrList ctor 0x7FB239
makes 0x1C-byte objects, m_nCount +0xC -- ours compat CList keeps the
same afxcoll.h order m_pNodeHead/m_pNodeTail/m_nCount).  Tail:
`mov ax, di` truncates the dword sum to the WORD return -- a set whose
sum exceeds 0xFFFF pins that (ours' WORD nEntries truncates each +=).
Sets: 0..6 (21), all zero (0), 7x65535 (0xFFF9 after truncation).
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CGameJournal::CountEntries',
    'short': 'CGameJournal::CountEntries',
    'exe': 0x4C6BA0,
    'ours': 'CGameJournal::CountEntries',
    'convention': 'thiscall',
    'this_class': 'CGameJournal',
    'this_size': 0x18,          # exe 0x14 (array is base), ours 0x18 (member)
    'members': (),
    'field_mapped': False,
    'extra': {
        'ua_orig': 0x780C00,    # CUtil::UtilAssert (exe returns; ours noreturn)
        'ua_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
    },
    'returns': 'u16',           # WORD return: exe `mov ax, di` leaves EAX
                                # upper dirty, ours movzx -- compare AX only
}

EXE_PD_OFF = 0x4              # exe m_aChapters base: m_pData at this+4

SETS = {
    'set1-ramp':   dict(counts=[0, 1, 2, 3, 4, 5, 6]),
    'set2-empty':  dict(counts=[0] * 7),
    'set3-overflow': dict(counts=[0xFFFF] * 7),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])

    if side == 'orig':
        off_pd = EXE_PD_OFF
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        member = layout.nested_offset(pdb, 'CGameJournal', ('m_aChapters',))
        pd_in_array = layout.our_offsets(
            pdb, 'CArray<CObject *,CObject *>', sizeof=0x14)['m_pData'][0]
        off_pd = member + pd_in_array

    # 7 slots of list pointers, then 7 list blocks (exe CPtrList 0x1C =
    # ours compat CList 0x1C; count at +0xC both)
    slots = blk_alloc(7 * 4)
    for i, count in enumerate(inp['counts']):
        lst = blk_alloc(0x1C)
        m.uc.mem_write(lst + 0xC, struct.pack('<i', count))
        m.uc.mem_write(slots + i * 4, struct.pack('<I', lst))
    m.uc.mem_write(this + off_pd, struct.pack('<I', slots))

    # UtilAssert: never driven by a set; if it fires the case fails loudly
    m.add_stub({'name': 'ua', 'kind': 'code', 'addr': addrs['ua_' + side],
                'conv': 'cdecl', 'nargs': 4, 'pop': 0,
                'arg_masks': [0, 0, 0, 0], 'noreturn': True,
                'default': {'ret': 0}})
    return m
