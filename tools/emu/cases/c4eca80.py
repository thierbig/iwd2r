"""0x4ECA80 CtrlAltDelete_SetAreaExplored() -- cdecl free function, no args.

exe 0x4ECA80 (docs/evidence/4ECA80.md, 37 bytes 0x4ECA80-0x4ECAA4): `mov
eax,[0x8CF6DC]` (g_pBaldurChitin), `mov eax,[eax+0x1C54]` (GetObjectGame
inlined -- the CInfGame pointer), `movzx ecx,byte [eax+0x37E0]`
(m_visibleArea index), `mov edx,[eax+ecx*4+0x37E2]` (m_gameAreas pointer
array -- the tree's GetVisibleArea()), `add edx,0x860`
(CGameArea::m_visibility), `mov ecx,edx` and TAIL-JUMP to
CVisibilityMap::SetAreaExplored (0x553740).  The jmp makes the callee's
frame the handler's own; the handler takes no stack argument so the frame
stays balanced.
ours (src/CtrlAltDelete.cpp:461) walks the same chain through the real
CBaldurChitin::GetObjectGame() / CInfGame::GetVisibleArea() getters
(m_gameAreas[m_visibleArea], src/CInfGame.cpp:12186; the CInfGame offsets
are static_assert-pinned to the exe) and calls ours'
CVisibilityMap::SetAreaExplored (src/CVisibility.h:73) via the map-named
body.  Per-side offsets (exe listing constants above; ours from the PDB)
reconcile the seam; the stub's compared `this` is the observable -- it
encodes which area was resolved (area + m_visibility), so a wrong index
byte, a wrong array slot or a divergent m_visibility offset DIFFs.  Three
distinct area blobs are planted in slots 0..2 and the sets walk the index
through 0/1/2 to pin the index path.
Returns 'void' -- callee ret and EAX ignored.
"""

import struct

CASE = {
    'name': 'CtrlAltDelete_SetAreaExplored',
    'short': 'SetAreaExplored',
    'exe': 0x4ECA80,
    'ours': '?CtrlAltDelete_SetAreaExplored@@YAXXZ',
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 0,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'calle_orig': 0x553740,
        'calle_ours': ('map', '?SetAreaExplored@CVisibilityMap@@QAEXXZ'),
    },
}

# exe-side offsets from the listing above (exe constants, not ours-side):
_EXE = {'inf': 0x1C54, 'idx': 0x37E0, 'areas': 0x37E2, 'vis': 0x860}

_SUBS = {}


def _subs(side, pe):
    """Per-side offsets: chitin->CInfGame pointer, the visible-area index
    byte, the area pointer array, and CGameArea::m_visibility (ours read
    live from the build PDB -- never pinned)."""
    if side not in _SUBS:
        from pathlib import Path

        import layout
        if side == 'orig':
            _SUBS[side] = dict(_EXE)
        else:
            pdb = Path(pe.path).with_suffix('.pdb')
            ch = layout.our_offsets(pdb, 'CBaldurChitin')
            inf = layout.our_offsets(pdb, 'CInfGame')
            _SUBS[side] = {
                'inf': ch['m_pObjectGame'][0],
                'idx': inf['m_visibleArea'][0],
                'areas': inf['m_gameAreas'][0],
                'vis': layout.nested_offset(pdb, 'CGameArea',
                                            ('m_visibility',)),
            }
    return _SUBS[side]


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    s = _subs(side, pe)
    # sizes span the highest offset each blob is touched at only -- the
    # bump pool below SENT['anim'] (0x12008000) is shared with args/strings
    chitin = blk_alloc(0x1C60)
    inf = blk_alloc(0x3800)
    areas = [blk_alloc(0x100) for _ in range(3)]
    # cdecl takes no this, but Machine zeroes a this block unconditionally
    # (c43d590 precedent): give it a small dummy blob.
    this = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'cdecl', this, 4, [])
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + s['inf'], struct.pack('<I', inf))
    m.uc.mem_write(inf + s['idx'], struct.pack('<B', inp['idx']))
    for i, a in enumerate(areas):
        m.uc.mem_write(inf + s['areas'] + 4 * i, struct.pack('<I', a))
    m.add_stub({'name': 'CVisibilityMap::SetAreaExplored', 'kind': 'code',
                'addr': addrs['calle_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'action': 'plain', 'ret': 0})
    return m


SETS = {
    'set1-idx0': dict(idx=0),
    'set2-idx1': dict(idx=1),
    'set3-idx2': dict(idx=2),
}
