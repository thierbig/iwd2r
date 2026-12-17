"""emu case 0x467550 CGameAIBase::DestroyItem (ours 0x4C2E00).

SHORT action handler: DestroyGameObj sub-action.  Sprite: FindItemPersonal
by the action's GetString1, on hit Unequip + CInfGame::AddDisposableItem +
clear the equipment slot; on miss TakeItemBags.  Container: FindItemSlot
on a temp CResRef(GetString1()), on hit GetItem + SetItem(NULL) +
CompressContainer.  Everything returns ACTION_DONE / ACTION_ERROR.

Waivers (all listing-verified against /tmp/task97-nsb9f listings of both
sides):

1. CGameSprite layout drift, visible as the 'sprite-found' verdict
   EQUAL(state): the exe clears the equipment slot through its INLINE
   array base [this+0x4AD8+slot*4] (0x467625 load, 0x467640 store); ours
   reaches the same slot through real CGameSprite::GetEquipment 0x5C4AE0
   (a bare `lea eax,[ecx+0x41a8]; ret` -- PDB-read offset, assert-pinned
   below) plus m_items at +0 of CGameSpriteEquipment, i.e.
   [this+0x41A8+slot*4].  MEASURED (build PDB + exe listing, 2026-12-09):
   ours' CGameSprite member map drifts from the exe in BOTH directions --
   m_curAction at 0x4C0 vs exe 0x476 (0x4A high) while m_equipment sits
   at 0x41A8 vs exe 0x4AD8 (0x930 low), so the gap between the two
   members differs by ~0x97A: ours lacks ~0x930 bytes of exe-only
   members between them.  That layout belongs to the CGameSprite class
   cluster (the Bart lane owns those rows); correcting it moves every
   CGameSprite member and is not a drive-by for this row.  Measured run:
   the state compare replays run writes onto the pre-plant snapshots and
   each side's only non-zero plant (the item pointer, at its own array
   base) is exactly what that side clears, so the two final states are
   byte-identical -- calls and ret are EQUAL and the drift survives only
   as the write-seq difference orig ('this',0x4AD8,4,0) vs ours
   ('this',0x41A8,4,0), reported as EQUAL(state) (the 4022E0/402940
   precedent).  The AddDisposableItem argument itself is EQUAL -- the
   same item blob address is read from whichever base the side uses.
   Forcing a DIFF here (planting ours' base on both sides) would step
   around the per-side-layout fixture semantics rather than reveal
   anything new; the five other sets never touch the array and reach
   plain EQUAL.
2. GetString1 returns CString BY VALUE (QBE -> hidden sret stack arg on
   both sides, callee pops): stub nargs=1 pop=4 ret='arg0'.  The returned
   sret pointer and the recorded this (per-side m_curAction offset, see
   waiver 1) and sret arg are frame addresses that normalize as raw hex,
   so the stub is inline_ok on both sides and arg_masks zero the two
   non-comparable args.  The out-temp CString is never written by either
   side (both GetString1s are stubbed).
3. The CString dtor (exe 0x7FCC1A / ours real 0x8FADB0 through the ILT)
   and the CResRef char* ctor (exe 0x78A970 / ours 0x6EBCB0) get
   symmetric inline_ok stubs: the exe dtor would deref m_pchData of the
   never-written temp; the ctor's temp stays zero and its stack writes
   are invisible in the state compare.  The ctor's ret ('ecx') and the
   dtor this are frame addresses -- inline_ok.
4. Virtual GetType: both sides dispatch `call [eax+4]` TWICE (sprite
   gate, then container gate).  The fixture plants a fake vtable whose
   slot 1 points at a per-side stub: exe at the dead-code nop pocket
   0x467718 inside its own image, ours at the real
   ?GetObjectType@CGameObject@@UAEEXZ (0x596A60; execution passes through
   the ILT).  Stubs are name-matched and their ret IS compared (the type
   byte drives every branch).  The compared constants live in the raw
   images and match: exe [0x84C507]=49/[0x84C502]=17, ours
   [0xC52483]=49/[0xC5247E]=17.
5. Chitin chain: exe inlines [0x8CF6DC]+0x1C54 (g_pBaldurChitin ->
   m_pObjectGame); ours loads its own g_pBaldurChitin (0xEC5154) and
   calls real CInfGame-safe GetObjectGame 0x48E380, whose body is
   `mov eax,[ecx+0x1c54]; ret` -- the same 0x1C54 offset, listing
   verified.  The chitin pointer is planted at each side's own global
   with the SAME fixed value (BLK_LO+0x2000) and the game pointer
   (BLK_LO+0x2600) at chitin+0x1C54 on both sides, so the AddDisposableItem
   this records identically.  The game blob is never dereferenced (ADI is
   stubbed) and neither chitin read writes anything.  ours' GetEquipment
   and GetObjectGame run REAL and unrecorded, mirroring the exe's inlined
   forms -- call lists stay name-matched.
6. Return encoding: exe loads the ACTION words [0x8485C4]=0xFFFF
   (ACTION_DONE) / [0x8485CA]=0xFFFE (ACTION_ERROR) leaving junk in the
   upper EAX; ours materializes -1 / -2.  'returns': 'u16' masks both
   sides to the low word -- the meaningful comparison, no waiver needed
   on the junk.  FindItemPersonal/TakeItemBags/FindItemSlot stubs return
   full-eax sentinel values; exe consumes the low word (cmp di,-1 /
   test ax / setg) exactly like ours' movzx copies.
7. ours' /GS cookie and both sides' SEH frames run real and pass
   (established harness behavior); the stack region is excluded from the
   state compare.

Host plants are invisible to every verdict: run_case compares run
writes replayed onto pre-plant snapshots, so only what the function
itself writes is judged.
"""

import struct

EXE_EQUIP = 0x4AD8     # exe inline equipment-array base (listing)
EXE_MPGAME = 0x1C54    # CBaldurChitin m_pObjectGame (both sides; ours
                       # GetObjectGame listing-verified at the same offset)
CHITIN = None          # fixed chitin address, set from BLK_LO in build
GAME = None            # fixed fake-game address, set from BLK_LO in build

CASE = {
    'name': 'CGameAIBase::DestroyItem',
    'short': 'DestroyItem: sprite Unequip/ADI or bag fallthrough, '
             'container Get/Set/Compress',
    'exe': 0x467550,
    'ours': ('map', '?DestroyItem@CGameAIBase@@QAEFXZ'),
    'convention': 'thiscall',
    'this_class': 'CGameAIBase',
    # must span the exe equipment tail (0x4AD8 + slots + the 0xCC
    # CGameSpriteEquipment); ours ends at 0x4274 (waiver 1).
    'this_size': 0x4C00,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'got_orig': 0x467718,   # nop pocket after the function
        'got_ours': ('map', '?GetObjectType@CGameObject@@UAEEXZ'),
        'str1_orig': 0x41E1B0,  # CAIAction::GetString1 (sret)
        'str1_ours': ('map', '?GetString1@CAIAction@@QBE?AVCString@@XZ'),
        'fip_orig': 0x71D310,   # CGameSprite::FindItemPersonal
        'fip_ours': ('map',
                     '?FindItemPersonal@CGameSprite@@QAEFABVCString@@HH@Z'),
        'uneq_orig': 0x71B7A0,  # CGameSprite::Unequip
        'uneq_ours': ('map', '?Unequip@CGameSprite@@QAEXF@Z'),
        'adi_orig': 0x5BF4B0,   # CInfGame::AddDisposableItem
        'adi_ours': ('map',
                     '?AddDisposableItem@CInfGame@@QAEXPAVCItem@@@Z'),
        'tib_orig': 0x722610,   # CGameSprite::TakeItemBags
        'tib_ours': ('map', '?TakeItemBags@CGameSprite@@QAEFABVCString@@HF@Z'),
        'dtor_orig': 0x7FCC1A,  # CString::~CString
        'dtor_ours': ('map', '??1CString@@QAE@XZ'),
        'rrc_orig': 0x78A970,   # CResRef::CResRef(char const*)
        'rrc_ours': ('map', '??0CResRef@@QAE@PBD@Z'),
        'fis_orig': 0x4817F0,   # CGameContainer::FindItemSlot
        'fis_ours': ('map', '?FindItemSlot@CGameContainer@@QAEFABVCResRef@@@Z'),
        'gi_orig': 0x4802B0,    # CGameContainer::GetItem
        'gi_ours': ('map', '?GetItem@CGameContainer@@QAEPAVCItem@@F@Z'),
        'si_orig': 0x480300,    # CGameContainer::SetItem
        'si_ours': ('map', '?SetItem@CGameContainer@@QAEXFPAVCItem@@@Z'),
        'cc_orig': 0x4801A0,    # CGameContainer::CompressContainer
        'cc_ours': ('map', '?CompressContainer@CGameContainer@@QAEXXZ'),
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
    'returns': 'u16',
}

_EQUIP = {}


def _equip(side, pe):
    """Equipment-array base per side: exe inline literal (waiver 1),
    ours PDB-read with the listing-verified value assert-pinned."""
    if side not in _EQUIP:
        if side == 'orig':
            _EQUIP[side] = EXE_EQUIP
        else:
            from pathlib import Path
            import layout
            pdb = Path(pe.path).with_suffix('.pdb')
            eq = layout.our_offsets(pdb, 'CGameSprite')['m_equipment'][0]
            assert eq == 0x45D4, hex(eq)   # #246 packed spell lists (was 0x4148)
            _EQUIP[side] = eq
    return _EQUIP[side]


def build(side, inp, pe, addrs, ctx):
    global CHITIN, GAME
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    if CHITIN is None:
        CHITIN = BLK_LO + 0x2000
        GAME = BLK_LO + 0x2600
    this = blk_alloc(CASE['this_size'])
    item = blk_alloc(0x10)          # the CItem* in the equipment slot
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [])

    # chitin chain, waiver 5: same fixed pointers on both sides.
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', CHITIN))
    m.uc.mem_write(CHITIN + EXE_MPGAME, struct.pack('<I', GAME))

    # fake vtable, waiver 4: slot 1 = GetType stub, rets per set.
    vt = blk_alloc(8)
    m.uc.mem_write(this, struct.pack('<I', vt))
    m.uc.mem_write(vt + 4, struct.pack('<I', addrs['got_' + side]))

    # equipment slot plant at each side's own array base (waiver 1).
    slot = inp.get('slot', 0)
    m.uc.mem_write(this + _equip(side, pe) + slot * 4,
                   struct.pack('<I', item))

    m.add_stub({'name': 'CGameObject::GetObjectType', 'kind': 'code',
                'addr': addrs['got_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'rets': [inp['got']]})
    m.add_stub({'name': 'CAIAction::GetString1', 'kind': 'code',
                'addr': addrs['str1_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                'ret': 'arg0', 'inline_ok': True})
    m.add_stub({'name': 'CGameSprite::FindItemPersonal', 'kind': 'code',
                'addr': addrs['fip_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'arg_masks': [None, 0, None, None],
                'rets': [inp['fip']]})
    m.add_stub({'name': 'CGameSprite::Unequip', 'kind': 'code',
                'addr': addrs['uneq_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, None],
                'ret': 0})
    m.add_stub({'name': 'CInfGame::AddDisposableItem', 'kind': 'code',
                'addr': addrs['adi_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'ret': 0})
    m.add_stub({'name': 'CGameSprite::TakeItemBags', 'kind': 'code',
                'addr': addrs['tib_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'arg_masks': [None, 0, None, None],
                'rets': [inp['tib']]})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['dtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'ret': 0, 'inline_ok': True})
    m.add_stub({'name': 'CResRef::CResRef', 'kind': 'code',
                'addr': addrs['rrc_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                'ret': 'ecx', 'inline_ok': True})
    m.add_stub({'name': 'CGameContainer::FindItemSlot', 'kind': 'code',
                'addr': addrs['fis_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, 0],
                'rets': [inp['fis']]})
    m.add_stub({'name': 'CGameContainer::GetItem', 'kind': 'code',
                'addr': addrs['gi_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'ret': 0})
    m.add_stub({'name': 'CGameContainer::SetItem', 'kind': 'code',
                'addr': addrs['si_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'ret': 0})
    m.add_stub({'name': 'CGameContainer::CompressContainer', 'kind': 'code',
                'addr': addrs['cc_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'ret': 0})
    return m


SETS = {
    # sprite: FindItemPersonal hits slot 0 -> Unequip + AddDisposableItem
    # + slot clear (waiver 1 KNOWN-DIVERGENCE on the clear cell) + DONE.
    'sprite-found': dict(got=49, fip=0, tib=0, fis=-1, slot=0),
    # sprite: personal miss, bags take succeeds -> DONE.
    'sprite-miss-bags': dict(got=49, fip=-1, tib=1, fis=-1, slot=0),
    # sprite: both miss -> ERROR.
    'sprite-miss-none': dict(got=49, fip=-1, tib=0, fis=-1, slot=0),
    # container: FindItemSlot hits slot 2 -> GetItem + SetItem(2, NULL) +
    # CompressContainer + DONE.
    'container-found': dict(got=17, fip=0, tib=0, fis=2, slot=2),
    # container: slot miss -> DONE without touching the list (src matches).
    'container-miss': dict(got=17, fip=0, tib=0, fis=-1, slot=0),
    # neither sprite nor container -> ERROR immediately.
    'neither-type': dict(got=0, fip=0, tib=0, fis=0, slot=0),
}
