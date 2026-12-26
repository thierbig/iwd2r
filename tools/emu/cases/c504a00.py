"""0x504A00 CMessageRemoveReplies::Run() -- void, no args.

    entry = g_pBaldurChitin->m_pEngineWorld              (chitin +0x1C88)
             ->m_internalLoadedDialog                    (CScreenWorld +0xEB0)
               .m_dialogEntries                          (CGameDialogSprite +8)
               [m_entryIndex];                           (m_pData +0xEBC, [i])
    entry->RemoveReplies(m_marker, m_nameColor, m_name); (0x484730 thiscall,
                                                          callee pops 12)

All four call args come off the message (this +0x10 m_entryIndex,
+0x14 m_marker, +0x18 m_nameColor, +0xC &m_name).  The exe inlines the
whole accessor chain into raw loads ([0x8CF6DC] -> [chitin+0x1C88] ->
[world+0xEBC] -> [pData + idx*4]); ours' members are public and its
codegen does the same, so the only call is RemoveReplies itself --
checked as a stub pair at the real addresses.

Differentiation across sets is the CGameDialogEntry receiver: the
planted m_dialogEntries.m_pData holds six distinct entry blocks, so a
different m_entryIndex hands RemoveReplies a different blk token --
that flip (visible with --verbose) proves the indexing decode; the stub
is void, so no state writes happen on either side (planted bytes are
untouched, kept-writes 0/0; m_name is passed by address and never
dereferenced, so no CString lane is needed here).
"""

import struct
from pathlib import Path

# exe side: frozen-binary offsets (CGameDialog.h static_asserts pin ours to
# the same numbers; build() asserts them live anyway).
CHITIN_WORLD_ORIG = 0x1C88   # CBaldurChitin::m_pEngineWorld
WORLD_DLG_ORIG = 0xEB0       # CScreenWorld::m_internalLoadedDialog
SPRITE_ENTRIES_ORIG = 8      # CGameDialogSprite::m_dialogEntries
ENTRIES_PDATA_REL = WORLD_DLG_ORIG + SPRITE_ENTRIES_ORIG + 4  # +0xEBC = m_pData

CASE = {
    'name': 'CMessageRemoveReplies::Run',
    'short': 'MsgRemoveReplies::Run',
    'exe': 0x504A00,
    'ours': ('map', '?Run@CMessageRemoveReplies@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CMessageRemoveReplies',
    'this_size': 0x1C,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {'chitin_orig': 0x8CF6DC,
              'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'remreplies_orig': 0x484730,
              'remreplies_ours': ('map',
                                  '?RemoveReplies@CGameDialogEntry@@'
                                  'QAEXHIABVCString@@@Z')},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_PTR, BLK_LO, Machine, blk_alloc
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        chitin_world = layout.our_offsets(
            pdb, 'CBaldurChitin')['m_pEngineWorld'][0]
        world_dlg = layout.our_offsets(
            pdb, 'CScreenWorld')['m_internalLoadedDialog'][0]
        sprite_entries = layout.our_offsets(
            pdb, 'CGameDialogSprite')['m_dialogEntries'][0]
        msg = layout.our_offsets(pdb, 'CMessageRemoveReplies')
        assert msg['m_name'][0] == 0xC, 'm_name moved'
        assert msg['m_entryIndex'][0] == 0x10, 'm_entryIndex moved'
        assert msg['m_marker'][0] == 0x14, 'm_marker moved'
        assert msg['m_nameColor'][0] == 0x18, 'm_nameColor moved'
        assert chitin_world == CHITIN_WORLD_ORIG, 'm_pEngineWorld moved'
        assert world_dlg == WORLD_DLG_ORIG, 'm_internalLoadedDialog moved'
        assert sprite_entries == SPRITE_ENTRIES_ORIG, 'm_dialogEntries moved'
    else:
        chitin_world, world_dlg, sprite_entries = (
            CHITIN_WORLD_ORIG, WORLD_DLG_ORIG, SPRITE_ENTRIES_ORIG)
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x1C)
    chitin = blk_alloc(0x1D00)
    world = blk_alloc(0xF00)              # needs up to +0xEBC+4
    entries = blk_alloc(0x20)             # m_pData array, 8 slots
    epool = blk_alloc(0x180)              # 6 entry objects, 0x40 stride
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x1C, [])
    # poison the members Run reads/passes (never written by Run)
    m.set_this(4, struct.pack('<I', 0xDEADBEEF))          # m_targetId
    m.uc.mem_write(this + 0xC, struct.pack('<I', 0xDEADC0DE))  # m_name
    m.uc.mem_write(this + 0x10, struct.pack('<i', inp['idx']))
    m.uc.mem_write(this + 0x14, struct.pack('<i', inp['marker']))
    m.uc.mem_write(this + 0x18, struct.pack('<I', inp['color'] & 0xFFFFFFFF))
    # the chain: chitin global -> m_pEngineWorld -> m_dialogEntries.m_pData,
    # whose slots i point at epool + i*0x40 (distinct entry blocks)
    m.uc.mem_write(chitin + chitin_world, struct.pack('<I', world))
    m.uc.mem_write(world + world_dlg + sprite_entries + 4,
                   struct.pack('<I', entries))
    for i in range(6):
        m.uc.mem_write(entries + 4 * i,
                       struct.pack('<I', epool + 0x40 * i))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))

    m.add_stub({'name': 'CGameDialogEntry::RemoveReplies', 'kind': 'code',
                'addr': addrs['remreplies_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0}})
    return m


SETS = {
    'set1-idx0': dict(idx=0, marker=3, color=0x40),
    'set2-idx1': dict(idx=1, marker=-5, color=0xFF),
    'set3-idx5': dict(idx=5, marker=0x7FFFFFFF, color=0x89ABCDEF),
    'set4-idx2-min': dict(idx=2, marker=-0x80000000, color=0),
    'set5-idx3': dict(idx=3, marker=0x1234, color=0xFFFFFF),
}
