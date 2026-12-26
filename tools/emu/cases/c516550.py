"""0x516550 CMessageEndGame::MarshalMessage -- emit the two-dword
termination wire image.

The exe MarshalMessage (docs/evidence/516550.md): NULL asserts on
pData/dwSize never fire (fixture plants both non-NULL); *dwSize is
INCREMENTED (uVar1 = *param_2; *param_2 = uVar1 + 8 -- append, not
overwrite; the trailing cmp compares 8 against incoming + 8), the
STATICBUFFER assert (dword global 0x8ABE0C >= new *dwSize, planted
0x4000 -- ours' STATICBUFFERSIZE is a compile-time constant in
CMessage.cpp), then DWORD stores of field_C [this+0xC] and field_10
[this+0x10] through *pData at wire 0/4, then the trailing *dwSize != 8
assert -- which FIRES whenever the incoming *dwSize was nonzero.  ours
wrote `*dwSize = sizeof(int) + sizeof(int)` (overwrite), silently
clobbering an incoming count; fixed to `*dwSize += sizeof(int) +
sizeof(int)` per the exe -- third instance of the row-4/row-15 shape
(commit with this case).

Fixture: the wire buffer and *dwSize are compared blk cells; the
incoming *dwSize is seeded 0 on both sides -- the caller contract and
the ONLY incoming value on which the trailing assert stays quiet on
both images.  UtilAssert is stubbed noreturn: ours declares it
noreturn, so an assert-firing set has no compiled continuation on the
ours side and can not be compared (task-184 precedent -- the
nonzero-incoming would-abort path is pinned by the parity asm column
instead).  Exe `ret 8` -- callee pops both stack args.

MEASURED (build f3f5acec2 -- the += fix, 2026-12-22): 2/2 EQUAL.
"""
import struct

CASE = {
    'name': 'CMessageEndGame::MarshalMessage',
    'short': 'CMessageEndGame::MarshalMessage',
    'exe': 0x516550,
    'ours': 'CMessageEndGame::MarshalMessage',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x14,        # 0xC CMessage head + int field_C + int field_10
    'members': (),
    'extra': {
        'assert_orig': 0x780C00,
        'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
    },
    'strings': [],
    'field_mapped': False,
    'returns': 'void',
    'sets': ['plain', 'zero'],
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    this = blk_alloc(0x14)
    pdata_cell = blk_alloc(4)
    buf = blk_alloc(16)
    dwsize_cell = blk_alloc(4)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('pData', pdata_cell, 4, 'ref'),
                 ('dwSize', dwsize_cell, 4, 'ref')])

    # Per-image layout seam: exe field_C/field_10 frozen at 0xC/0x10
    # (header comment); ours live from the PDB so a layout change can
    # not rot the fixture.
    EXE_FLD_C, EXE_FLD_10 = 0xC, 0x10
    if side == 'ours':
        from pathlib import Path
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        fld_c = layout.our_offsets(pdb, 'CMessageEndGame')['field_C'][0]
        fld_10 = layout.our_offsets(pdb, 'CMessageEndGame')['field_10'][0]
    else:
        fld_c, fld_10 = EXE_FLD_C, EXE_FLD_10

    # Message blob = `this`: vt dummy, field_C +0xC, field_10 +0x10.
    m.uc.mem_write(this + 0x0, struct.pack('<I', 0))
    m.uc.mem_write(this + fld_c, struct.pack('<i', inp['fieldC']))
    m.uc.mem_write(this + fld_10, struct.pack('<i', inp['field10']))

    # *pData = buf; *dwSize starts 0 (caller contract); wire buffer
    # preseeded so one-sided stores can not hide behind zeros.
    m.uc.mem_write(pdata_cell, struct.pack('<I', buf))
    m.uc.mem_write(dwsize_cell, struct.pack('<I', 0))
    m.uc.mem_write(buf, b'\xEF\xBE\xEF\xBE' * 4)

    if side == 'orig':
        # Exe STATICBUFFER global (ours: compile-time constant).
        m.uc.mem_write(0x8ABE0C, struct.pack('<I', 0x4000))

    # UtilAssert noreturn (row-1 c514cb0 shape): never fires here; a
    # firing would abort the machine loudly on both sides.
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True})

    return m


W = dict(fieldC=0x1234, field10=0x5678)

SETS = {
    # Caller contract: wire [field_C][field_10], *dwSize = 8, no assert
    # on either side.
    'plain': dict(W),
    # Both payload dwords 0.
    'zero': dict(W, fieldC=0, field10=0),
}
