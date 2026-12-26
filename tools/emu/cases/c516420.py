"""0x516420 CMessageSetAreaExplored::MarshalMessage -- emit the 1-byte
explored flag wire image.

The exe MarshalMessage (docs/evidence/516420.md): unlike the
SetAreaRestEncounter row there is NO GetShare walk -- pData/dwSize NULL
asserts can not fire (fixture plants both non-NULL); *dwSize is
INCREMENTED (uVar1 = *param_2; *param_2 = uVar1 + 1 -- append, not
overwrite; the trailing cmp literal at 0x516470 compares the final
count against incoming + 1), the STATICBUFFER assert (dword global
0x8ABE0C >= new *dwSize, planted 0x4000 -- ours' STATICBUFFERSIZE is a
compile-time constant in CMessage.cpp) sits at 0x7c44, then a BYTE
store of m_bExplored [this+0xC] through *pData, then the trailing
*dwSize != 1 assert at 0x7c4c -- which FIRES whenever the incoming
*dwSize was nonzero.  ours wrote `*dwSize = sizeof(BOOLEAN)`
(overwrite), silently clobbering an incoming count; fixed to
`*dwSize += sizeof(BOOLEAN)` per the exe (commit with this case).

Fixture: the wire buffer and *dwSize are compared blk cells; the
incoming *dwSize is seeded 0 on both sides -- the caller contract and
the ONLY incoming value on which the trailing assert stays quiet on
both images.  UtilAssert is stubbed noreturn: ours declares it
noreturn, so an assert-firing set has no compiled continuation on the
ours side and can not be compared (task-184 precedent -- the
nonzero-incoming would-abort path is pinned by the parity asm column
instead).  Exe `ret 8` -- callee pops both stack args.

MEASURED (build 07a844b68, 2026-12-22): 2/2 EQUAL.
"""
import struct

CASE = {
    'name': 'CMessageSetAreaExplored::MarshalMessage',
    'short': 'CMessageSetAreaExplored::MarshalMessage',
    'exe': 0x516420,
    'ours': 'CMessageSetAreaExplored::MarshalMessage',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x10,        # 0xC CMessage head + BOOLEAN m_bExplored
    'members': (),
    'extra': {
        'assert_orig': 0x780C00,
        'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
    },
    'strings': [],
    'field_mapped': False,
    'returns': 'void',
    'sets': ['plain', 'explored-zero'],
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    this = blk_alloc(0x10)
    pdata_cell = blk_alloc(4)
    buf = blk_alloc(8)
    dwsize_cell = blk_alloc(4)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('pData', pdata_cell, 4, 'ref'),
                 ('dwSize', dwsize_cell, 4, 'ref')])

    # Per-image layout seam: exe m_bExplored frozen at 0xC (header
    # comment); ours live from the PDB so a layout change can not rot
    # the fixture.
    EXE_EXPLORED = 0xC
    if side == 'ours':
        from pathlib import Path
        import layout
        explored_off = (layout.our_offsets(Path(pe.path).with_suffix('.pdb'),
                                           'CMessageSetAreaExplored')
                        ['m_bExplored'][0])
    else:
        explored_off = EXE_EXPLORED

    # Message blob = `this`: vt dummy, m_bExplored +0xC.
    m.uc.mem_write(this + 0x0, struct.pack('<I', 0))
    m.uc.mem_write(this + explored_off, struct.pack('<B', inp['explored']))

    # *pData = buf; *dwSize starts 0 (caller contract); wire buffer
    # preseeded so a one-sided store can not hide behind zeros.
    m.uc.mem_write(pdata_cell, struct.pack('<I', buf))
    m.uc.mem_write(dwsize_cell, struct.pack('<I', 0))
    m.uc.mem_write(buf, struct.pack('<I', 0xBEEFBEEF))

    if side == 'orig':
        # Exe STATICBUFFER global (ours: compile-time constant).
        m.uc.mem_write(0x8ABE0C, struct.pack('<I', 0x4000))

    # UtilAssert noreturn (row-1 c514cb0 shape): never fires here; a
    # firing would abort the machine loudly on both sides.
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True})

    return m


W = dict(explored=1)

SETS = {
    # Caller contract: wire [m_bExplored] at *pData[0], *dwSize = 1, no
    # assert on either side.
    'plain': dict(W),
    # Wire payload 0.
    'explored-zero': dict(W, explored=0),
}
