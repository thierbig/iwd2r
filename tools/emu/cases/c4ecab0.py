"""0x4ECAB0 CtrlAltDelete_AddGold(DWORD dwGold) -- cdecl free function.

exe 0x4ECAB0 (docs/evidence/4ECAB0.md): `mov eax,[0x8CF6DC]` (g_pBaldurChitin),
`mov eax,[eax+0x1C88]` (GetScreenWorld inlined -- the screen engine pointer),
push the DWORD arg from [esp+4], call `CScreenWorld::AddGold` (0x6907E0,
thiscall, callee ret 4), handler `ret 4`.  ecx is scratch, no other read --
the sibling of 0x4EC370 with the gold callee.
ours (src/CtrlAltDelete.cpp:470) does the identical walk through a real
CBaldurChitin::GetScreenWorld() at its own PDB member offset and calls ours'
CScreenWorld::AddGold (src/CScreenWorld.h:88) via the map-named body -- the
seam is reconciled per side by planting the screen pointer at each side's
own chitin offset (exe 0x1C88 vs ours m_pEngineWorld) so the stub's `this`
compares equal.  The gold value is the observable: sets drive 0, 1, the
command's typical 500 and the full 32-bit 0xFFFFFFFF (a DWORD, no sign
handling in the handler) to pin the plain dword forward on both sides.
Returns 'void' -- callee ret and EAX ignored.
"""

import struct

CASE = {
    'name': 'CtrlAltDelete_AddGold',
    'short': 'AddGold',
    'exe': 0x4ECAB0,
    'ours': '?CtrlAltDelete_AddGold@@YAXI@Z',
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 0,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'calle_orig': 0x6907E0,
        'calle_ours': ('map', '?AddGold@CScreenWorld@@QAEXI@Z'),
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
                [('dwGold', blk_alloc(4), 4, 'val')])
    m.set_arg('dwGold', 0, struct.pack('<I', inp['n']))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + screen_load, struct.pack('<I', screen))
    m.add_stub({'name': 'CScreenWorld::AddGold', 'kind': 'code',
                'addr': addrs['calle_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': 'plain', 'ret': 0})
    return m


SETS = {
    'set1-zero': dict(n=0),
    'set2-one': dict(n=1),
    'set3-typical': dict(n=500),
    'set4-max': dict(n=0xFFFFFFFF),
}
