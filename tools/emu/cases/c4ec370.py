"""0x4EC370 CtrlAltDelete_SetCurrentXP(DWORD dwCurrentXP) -- cdecl free function.

exe 0x4EC370 (docs/evidence/4EC370.md): `mov eax,[0x8CF6DC]` (g_pBaldurChitin),
`mov eax,[eax+0x1C88]` (GetScreenWorld inlined -- the screen engine pointer),
push the DWORD arg from [esp+4], call `CScreenWorld::SetCurrentXP`
(0x6906F0, thiscall, callee ret 4), handler `ret 4`.  ecx is scratch, no
other read.
ours (src/CtrlAltDelete.cpp:160) does the identical walk through a real
CBaldurChitin::GetScreenWorld() (src/CBaldurChitin.cpp:2524,
`return m_pEngineWorld;`) at its own PDB member offset and calls ours'
CScreenWorld::SetCurrentXP (src/CScreenWorld.h:87) via the map-named body --
the seam is reconciled per side by planting the screen pointer at each
side's own chitin offset (exe 0x1C88 vs ours m_pEngineWorld) so the stub's
`this` compares equal.  The XP value is the observable: sets drive 0, 1 and
the full 32-bit values 0xFFFFFFFF and 0x13579BDF to pin the plain dword
forward (no masking, no branch) on both sides.
Returns 'void' -- callee ret and EAX ignored.
"""

import struct

CASE = {
    'name': 'CtrlAltDelete_SetCurrentXP',
    'short': 'SetCurrentXP',
    'exe': 0x4EC370,
    'ours': '?CtrlAltDelete_SetCurrentXP@@YAXI@Z',
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 0,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'calle_orig': 0x6906F0,
        'calle_ours': ('map', '?SetCurrentXP@CScreenWorld@@QAEXI@Z'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from pathlib import Path

    import layout
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    chitin = blk_alloc(0x2000)
    screen = blk_alloc(0x200)
    if side == 'orig':
        screen_load = 0x1C88
    else:
        pdb = Path(pe.path).with_suffix('.pdb')
        ch = layout.our_offsets(pdb, 'CBaldurChitin')
        screen_load = ch['m_pEngineWorld'][0]
    # cdecl takes no this, but Machine zeroes a this block unconditionally
    # (c43d590 precedent): give it a small dummy blob.
    this = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'cdecl', this, 4,
                [('dwCurrentXP', blk_alloc(4), 4, 'val')])
    m.set_arg('dwCurrentXP', 0, struct.pack('<I', inp['n']))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + screen_load, struct.pack('<I', screen))
    m.add_stub({'name': 'CScreenWorld::SetCurrentXP', 'kind': 'code',
                'addr': addrs['calle_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': 'plain', 'ret': 0})
    return m


SETS = {
    'set1-one': dict(n=1),
    'set2-zero': dict(n=0),
    'set3-max': dict(n=0xFFFFFFFF),
    'set4-multibit': dict(n=0x13579BDF),
}
