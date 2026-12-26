"""0x515810 CMessageToggleInterface::MarshalMessage -- emit the 1-byte
hide flag wire image.

The exe MarshalMessage (docs/evidence/515810.md): NULL asserts on
pData/dwSize never fire (fixture plants both non-NULL); *dwSize is
INCREMENTED (uVar1 = *param_2; *param_2 = uVar1 + 1 -- append, not
overwrite), the STATICBUFFER assert (dword global 0x8ABE0C >= new
*dwSize, planted 0x4000 -- ours' STATICBUFFERSIZE is a compile-time
constant in CMessage.cpp), then a BYTE store of m_bHide [this+0xC]
through *pData, then the trailing *dwSize != 1 assert -- which FIRES
whenever the incoming *dwSize was nonzero (new *dwSize = incoming+1
> 1).  ours wrote `*dwSize = sizeof(BOOLEAN)` (overwrite), silently
clobbering an incoming count; fixed to `*dwSize += sizeof(BOOLEAN)`
per the exe (commit with this case).

Fixture: the wire buffer and *dwSize are compared blk cells; the
incoming *dwSize is seeded 0 on both sides -- the caller contract and
the ONLY incoming value on which the trailing assert stays quiet on
both images.  UtilAssert is stubbed noreturn: ours declares it
noreturn, so an assert-firing set has no compiled continuation on the
ours side and can not be compared (task-184 precedent -- the
nonzero-incoming would-abort path is pinned by the parity asm column
instead).  Exe `ret 8` -- callee pops both stack args.
"""
import struct

CASE = {
    'name': 'CMessageToggleInterface::MarshalMessage',
    'short': 'CMessageToggleInterface::MarshalMessage',
    'exe': 0x515810,
    'ours': 'CMessageToggleInterface::MarshalMessage',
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
    'returns': 'void',
    'sets': ['plain', 'hide-zero'],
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

    # Message blob = `this`: vt dummy, m_bHide +0xC.
    m.uc.mem_write(this + 0x0, struct.pack('<I', 0))
    m.uc.mem_write(this + hide_off, struct.pack('<B', inp['hide']))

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


W = dict(hide=1)

SETS = {
    # Caller contract: wire [m_bHide] at *pData[0], *dwSize = 1, no
    # assert on either side.
    'plain': dict(W),
    # Wire payload 0.
    'hide-zero': dict(W, hide=0),
}
