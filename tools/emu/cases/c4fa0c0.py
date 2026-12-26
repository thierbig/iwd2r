"""0x4FA0C0 CMessageClearGroupSlot::Run -- clear one group-inventory
slot.

exe (annotated listing /tmp/t183/4FA0C0.txt): everything inlined --
ecx = [0x8CF6DC] (g_pBaldurChitin), slot = movsx word [this+0xC],
pGame = [chitin + 0x1C54], item = [pGame + slot*4 + 0x4248] (inlined
GetGameSave: m_gameSave at 0x422C + CGameSave::m_groupInventory at
0x1C); if non-NULL, vcall [vptr+0] scalar deleting dtor with arg 1,
then store 0 back to the slot.  ret (no stack args).

Fixture: ours calls its real (native) GetObjectGame and GetGameSave
over the c4f8fa0 chitin seam -- [chitin + live m_pObjectGame] = game +
(0x4248 - live m_gameSave - live m_groupInventory) so ours' two
derefs land on the exe's flat game + 0x4248 array; a main layout
change can not rot the fixture.  The item blob is shared (same
address both sides) with a hand-built vtable whose slot 0 is the
DELV stub (arg 1 compared, receiver masked); the null-entry set
plants NULL and its proof is the zero DELV call count -- a wrongly
taken branch would deref the NULL and error out.

No constants, no deny/share seam, no TYPE_AIBASE (not an AIBase
gate here).  UtilAssert never fires (no assert in this body).
"""
from pathlib import Path
import struct

CASE = {
    'name': 'CMessageClearGroupSlot::Run',
    'short': 'CMessageClearGroupSlot::Run',
    'exe': 0x4FA0C0,
    'ours': 'CMessageClearGroupSlot::Run',
    'convention': 'thiscall',
    'this_class': 'CMessageClearGroupSlot',
    'this_size': 0x10,
    'members': ('m_slotNum',),
    'field_mapped': True,
    'extra': {
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
    'strings': [],
    'returns': 'void',
    'sets': ['plain', 'slot-zero', 'slot-max', 'null-entry'],
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    DELV = STUB_PAGE + 0x100            # vtable +0x00 deleting dtor

    this = blk_alloc(0x10)
    item = blk_alloc(0x40)
    ivt = blk_alloc(8)
    game = blk_alloc(0x4400)            # covers array end 0x43DC
    chitin = blk_alloc(0x1C58)          # exe m_pObjectGame @0x1C54 + 4

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [])

    # Message blob = `this`: vt dummy, m_slotNum +0xC.
    off = ctx['off'][side]
    m.uc.mem_write(this + 0x0, struct.pack('<I', 0))
    m.set_this(off['m_slotNum'], struct.pack('<H', inp['slot']))

    # Per-image layout seam: exe inlines GetGameSave to the flat
    # pGame + 0x4248 array; ours (live PDB) derefs m_gameSave then
    # m_groupInventory, so pad the receiver by the difference.  Both
    # sides land on `array`.  c4f9590/c4f8fa0 precedent.
    EXE_GI = 0x4248         # &m_gameSave.m_groupInventory[0]
    EXE_GIC = 0x1C54        # CBaldurChitin m_pObjectGame (exe)
    if side == 'ours':
        pdb = Path(pe.path).with_suffix('.pdb')
        import layout
        gs_off = layout.our_offsets(pdb, 'CInfGame')['m_gameSave'][0]
        gi_off = (layout.our_offsets(pdb, 'CGameSave')
                  ['m_groupInventory'][0])
        game_in_chitin = (layout.our_offsets(pdb, 'CBaldurChitin')
                          ['m_pObjectGame'][0])
        game_pad = EXE_GI - gs_off - gi_off
    else:
        game_in_chitin, game_pad = EXE_GIC, 0

    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + game_in_chitin,
                   struct.pack('<I', game + game_pad))

    # Group-inventory slot: shared CItem blob with fake vtable on the
    # hit sets; plain 0 on the null set -- there the DELV call count
    # is the proof (a wrongly taken branch derefs NULL and errors).
    slot_addr = game + EXE_GI + inp['slot'] * 4
    if inp['item']:
        m.uc.mem_write(slot_addr, struct.pack('<I', item))
        m.uc.mem_write(item + 0x0, struct.pack('<I', ivt))
        m.uc.mem_write(ivt + 0x0, struct.pack('<I', DELV))
    else:
        m.uc.mem_write(slot_addr, struct.pack('<I', 0))

    m.add_stub({'name': 'CItem scalar deleting dtor', 'kind': 'code',
                'addr': DELV, 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'arg_masks': [0, None], 'default': {'ret': 0}})

    return m


W = dict(slot=5, item=1)

SETS = {
    # Hit: deleting dtor vcall fires with arg 1, slot zeroed.
    'plain': dict(W),
    # First slot.
    'slot-zero': dict(W, slot=0),
    # Last valid slot (m_groupInventory[100]).
    'slot-max': dict(W, slot=99),
    # NULL entry: branch skipped -- zero DELV calls (a wrongly taken
    # branch would deref the NULL and error out).
    'null-entry': dict(W, item=0),
}
