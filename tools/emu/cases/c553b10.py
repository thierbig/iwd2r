"""0x553B10 CVisibilityMap::Uninit() -> void.

exe (annotate.py /tmp/task203w86/553B10.txt): if [this] (m_pMap) is
nonzero, `call 0x7fc984` (operator delete, 1-arg cdecl) @0x553b19 and
store 0 back @0x553b22; then a 6-iteration fill writes the dword at
exe global 0x851878 -- 0xFFFFFFFF == CGameObjectArray::INVALID_INDEX --
over this+0x40..+0x58 (m_aCharacterIds[6], static_assert-pinned +0x40
both sides).  Ours src/CVisibility.cpp:1236 is the same shape; the
delete is ours' sized CRT ??3@YAXPAXI@Z, stubbed with the c40dae0
per-side-arity recipe (action 'free', inline_ok: a real CRT free would
walk the emu heap).

Sets: a planted non-NULL map (delete fires, m_pMap zeroed, ids reset)
and a NULL map (no delete call, ids still reset), both with the ids
pre-polluted so the compared member lane proves the fill overwrites.
"""
import struct

CASE = {
    'name': 'CVisibilityMap::Uninit',
    'short': 'VisMap::Uninit free map + INVALID_INDEX id fill',
    'exe': 0x553B10,
    'ours': 'CVisibilityMap::Uninit',
    'convention': 'thiscall',
    'this_class': 'CVisibilityMap',
    'this_size': 0x60,
    'members': ('m_pMap', 'm_aCharacterIds'),
    'field_mapped': False,
    'extra': {
        'opdel_orig': 0x7FC984,
        'opdel_ours': ('map', '??_V@YAXPAX@Z'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    mapblk = blk_alloc(0x100) if inp['map'] else 0
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])
    m.set_this(ctx['off'][side]['m_pMap'], struct.pack('<I', mapblk))
    for i, v in enumerate(inp['ids']):
        m.set_this(ctx['off'][side]['m_aCharacterIds'] + 4 * i,
                   struct.pack('<i', v))
    m.add_stub({'name': 'operator delete', 'kind': 'code',
                'addr': addrs['opdel_' + side],
                'conv': 'cdecl' if side == 'orig' else 'stdcall',
                'nargs': 1 if side == 'orig' else 2, 'pop': 0,
                'arg_masks': [0] if side == 'orig' else [0, 0xFF],
                'action': 'free', 'inline_ok': True})
    return m


POLLUTED = [1, 2, 3, 4, 5, 6]

SETS = {
    # delete arm: map freed, pointer zeroed, all six ids -> INVALID_INDEX
    'freed':   dict(map=1, ids=POLLUTED),
    # NULL arm: no delete call, the fill still runs
    'null-map': dict(map=0, ids=POLLUTED),
}
