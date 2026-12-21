"""0x4ED230 CtrlAltDelete_AddGold500() -- cdecl free function, no arguments.

exe 0x4ED230 (docs/evidence/4ED230.md, 22 bytes 0x4ED230-0x4ED245): `mov
eax,[0x8CF6DC]` (g_pBaldurChitin), `mov eax,[eax+0x1C88]` (GetScreenWorld
inlined), `push 500` (the command's fixed amount), `mov ecx,eax`, call
`CScreenWorld::AddGold` (0x6907E0, thiscall, callee ret 4), handler `ret`.
ecx is scratch, no other read.
ours (src/CtrlAltDelete.cpp:477) does the identical walk through a real
CBaldurChitin::GetScreenWorld() at its own PDB member offset and calls ours'
CScreenWorld::AddGold (src/CScreenWorld.h:88) with the literal 500 via the
map-named body.  The observable is the stub call: the `this` (screen,
planted at each side's own chitin offset so it compares equal) and the
constant amount -- the stub's arg compare pins the 500 on both sides (a
wrong constant, a different callee or a dropped forward DIFFs).
Returns 'void' -- callee ret and EAX ignored.
"""

import struct

CASE = {
    'name': 'CtrlAltDelete_AddGold500',
    'short': 'AddGold500',
    'exe': 0x4ED230,
    'ours': '?CtrlAltDelete_AddGold500@@YAXXZ',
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
    m = Machine(side, pe, addrs[side], 'cdecl', this, 4, [])
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + screen_load, struct.pack('<I', screen))
    m.add_stub({'name': 'CScreenWorld::AddGold', 'kind': 'code',
                'addr': addrs['calle_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': 'plain', 'ret': 0})
    return m


SETS = {
    'set1-const500': dict(),
}
