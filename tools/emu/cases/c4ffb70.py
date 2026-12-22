"""0x4FFB70 CMessageExitDialogMode::Run -- straight-line engine-world
teardown: field_1150 = 0, EndDialog(TRUE, TRUE), field_54 = 0; ret.

exe (disasm 0x4FFB70): `mov eax,[0x8CF6DC]; mov ecx,[eax+0x1C88];
mov byte [ecx+0x1150],0` 0x4ffb7b; reload chitin/engine 0x4ffb82-88,
`push 1; push 1; call 0x68F9D0` 0x4ffb92 (CScreenWorld::EndDialog,
NON-virtual per src/CScreenWorld.h:84 -- direct call both sides);
reload again, `mov byte [ecx+0xF04],0` 0x4ffba2 (m_internalLoadedDialog
0xEB0 + field_54 0x54, CScreenWorld.h/CGameDialog.h static_assert
pins); ret.  BRANCH-FREE -- no stub-ret flip can exist; the reach
proof is the EndDialog call (count 1, args 1/1, receiver engine) plus
the two kept zero-lane writes.

Fixture: chitin seam ([chitin cell] -> chitin, m_pEngineWorld ->
engine) with per-image offsets (exe 0x1C88 frozen; ours live from the
PDB -- c4fe2e0 seam); the two write lanes are compared in layout mode
as real field WRITES, so ours' static_assert-pinned layout must match
the exe (a DIFF here is a finding).  Cells preseeded nonzero so the
clearing stores change state.  EndDialog is stubbed (exe 0x68F9D0 vs
ours' mapped symbol) -- call count/args are the observables; ret 0.
"""
import struct

CASE = {
    'name': 'CMessageExitDialogMode::Run',
    'short': 'field_1150=0, EndDialog(1,1), field_54=0 (branch-free)',
    'exe': 0x4FFB70,
    'ours': 'CMessageExitDialogMode::Run',
    'convention': 'thiscall',
    'this_class': 'CMessageExitDialogMode',
    'this_size': 0x10,
    'members': ('m_targetId', 'm_sourceId', 'm_bButtonPushed'),
    'field_mapped': True,
    'extra': {
        'ed_orig': 0x68F9D0,
        'ed_ours': ('map', '?EndDialog@CScreenWorld@@QAEXEE@Z'),
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
    'strings': [],
    'returns': 'void',
    'sets': ['plain', 'zero-preseed', 'extreme-preseed'],
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    this = blk_alloc(0x10)
    engine = blk_alloc(0x1210)          # fictive CScreenWorld (0x1204)
    chitin = blk_alloc(0x1D00)          # covers exe m_pEngineWorld 0x1C88

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [])
    off = ctx['off'][side]

    # Per-image layout seam (exe frozen; ours live from the PDB).
    EXE_EW_IN_CHITIN = 0x1C88           # CBaldurChitin m_pEngineWorld
    EXE_F1150 = 0x1150                  # CScreenWorld field_1150
    EXE_F54 = 0xF04                     # 0xEB0 m_internalLoadedDialog
                                        # + 0x54 field_54
    if side == 'ours':
        from pathlib import Path
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        ew_in_chitin = (layout.our_offsets(pdb, 'CBaldurChitin')
                        ['m_pEngineWorld'][0])
        f1150 = (layout.our_offsets(pdb, 'CScreenWorld')
                 ['field_1150'][0])
        f54 = ((layout.our_offsets(pdb, 'CScreenWorld')
                ['m_internalLoadedDialog'][0])
               + layout.our_offsets(pdb, 'CGameDialogSprite')
               ['field_54'][0])
    else:
        ew_in_chitin = EXE_EW_IN_CHITIN
        f1150 = EXE_F1150
        f54 = EXE_F54

    # Message blob: vt dummy; Run never reads members (wire format
    # only) -- preseeded, state-stable.
    m.uc.mem_write(this + 0x0, struct.pack('<I', 0))
    m.set_this(off['m_targetId'], struct.pack('<I', 0xDEAD0BEE))
    m.set_this(off['m_sourceId'], struct.pack('<I', 0x5678))
    m.set_this(off['m_bButtonPushed'], struct.pack('<B', inp['bp']))

    # Chitin seam + nonzero preseeds on both cleared lanes.
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + ew_in_chitin, struct.pack('<I', engine))
    m.uc.mem_write(engine + f1150, struct.pack('<B', inp['p1150']))
    m.uc.mem_write(engine + f54, struct.pack('<B', inp['p54']))

    ed = {'name': 'CScreenWorld::EndDialog', 'kind': 'code',
          'addr': addrs['ed_' + side], 'conv': 'thiscall',
          'nargs': 2, 'pop': 8, 'arg_masks': [None, 0xFF, 0xFF],
          'default': {'ret': 0}}
    m.add_stub(ed)

    return m


SETS = {
    # Nonzero preseeds: both stores clear real state.
    'plain': dict(bp=0x1, p1150=0x55, p54=0x66),
    # Zero preseeds: stores still recorded (same-value writes count).
    'zero-preseed': dict(bp=0x0, p1150=0x0, p54=0x0),
    # Extreme preseeds: 0xFF lanes cleared.
    'extreme-preseed': dict(bp=0xFF, p1150=0xFF, p54=0xFF),
}
