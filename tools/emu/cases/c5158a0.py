"""0x5158A0 CMessageToggleInterface::UnmarshalMessage -- read the 1-byte
hide flag wire image.

The exe UnmarshalMessage (docs/evidence/5158A0.md): NULL assert on
pData never fires (fixture plants a real buffer); BYTE store
m_bHide [this+0xC] = pData[3] (cnt = CNetwork::SPEC_MSG_HEADER_LENGTH
= 3); returns TRUE.  No dwSize guard -- the decompile never reads
param_2 (EDX) -- and ours matches (NOTE: Missing trailing guard
comment).  The no-dwsize-guard set seeds dwSize=0 to pin that absence:
a guard would hit the UtilAssert stub and abort loudly.

Fixture: the wire buffer is a compared blk cell preseeded so a
one-sided store can not hide behind zeros; this blob is preseeded 0x66
with m_bHide = 0xA5 so the store must land.  Exe `ret 8` -- callee
pops both stack args.
"""
import struct

CASE = {
    'name': 'CMessageToggleInterface::UnmarshalMessage',
    'short': 'CMessageToggleInterface::UnmarshalMessage',
    'exe': 0x5158A0,
    'ours': 'CMessageToggleInterface::UnmarshalMessage',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x10,        # 0xC CMessage head + BOOLEAN m_bHide
    'members': (),
    'extra': {
        'assert_orig': 0x780C00,
        'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
    },
    'strings': [],
    'field_mapped': False,
    'returns': 'u32',
    'sets': ['hide-1', 'hide-0', 'hide-ff', 'no-dwsize-guard'],
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    this = blk_alloc(0x10)
    pdata = blk_alloc(8)
    pdata_cell = blk_alloc(4)
    dwsize_cell = blk_alloc(4)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('pData', pdata_cell, 4, 'val'),
                 ('dwSize', dwsize_cell, 4, 'val')])

    # Per-image layout seam: exe m_bHide frozen at 0xC (header comment);
    # ours live from the PDB so a layout change can not rot the fixture.
    EXE_HIDE = 0xC
    if side == 'ours':
        from pathlib import Path
        import layout
        hide_off = (layout.our_offsets(Path(pe.path).with_suffix('.pdb'),
                                       'CMessageToggleInterface')
                    ['m_bHide'][0])
    else:
        hide_off = EXE_HIDE

    # Message blob = `this`: vt dummy, m_bHide +0xC seeded 0xA5 so the
    # store must land.
    m.uc.mem_write(this + 0x0, struct.pack('<I', 0))
    m.uc.mem_write(this + hide_off, struct.pack('<B', 0xA5))

    # Wire buffer: SPEC_MSG_HEADER_LENGTH header, payload byte at +3;
    # rest of the blob preseeded so a wrong-offset store shows.
    m.uc.mem_write(pdata, bytes([0xC7, 0xC6, 0xC5, inp['hide'],
                                 0xDD, 0xDD, 0xDD, 0xDD]))
    m.uc.mem_write(pdata_cell, struct.pack('<I', pdata))
    m.uc.mem_write(dwsize_cell, struct.pack('<I', inp['dwsize']))

    # UtilAssert noreturn (row-1 c514cb0 shape): never fires here.
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True})

    return m


W = dict(hide=1, dwsize=2)

SETS = {
    # Payload 1: m_bHide = 1, ret TRUE.
    'hide-1': dict(W),
    # Payload 0: m_bHide = 0 (store must still land over 0xA5).
    'hide-0': dict(W, hide=0),
    # Payload 0xFF: full byte width.
    'hide-ff': dict(W, hide=0xFF),
    # dwSize=0 with no guard: an added dwSize check would abort loudly.
    'no-dwsize-guard': dict(W, hide=0x33, dwsize=0),
}
