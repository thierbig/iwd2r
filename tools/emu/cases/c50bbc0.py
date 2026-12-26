"""0x50BBC0 CMessageSpriteEquipment::Run.

Applies an equipment-swap message to a sprite acquired through the
CGameObjectArray deny/lock protocol.  Chassis cloned from c50b3a0.py
(GetDeny/ReleaseDeny stubs, fake chitin/game/array, live .data enum
asserts); field_mapped CASE header pattern from c50b9a0.py (message
member offsets resolved per side, asserted equal to the exe literals
4 / 0xC / 0xE0).

Body per side: retry GetDeny(m_targetId, THREAD_ASYNCH, &pSprite,
INFINITE) while SHARED/DENIED; on miss (rc != SUCCESS) delete every
incoming m_equipment item (scalar dtor via fake CItem vptr slot 0) and
return; on success walk the sprite's CGameSpriteEquipment (exe inlines
GetEquipment, ours calls the real leaf accessor) -- empty selected
weapon slot -> SelectWeaponAbility(SLOT_FIST=10,0,0,0), else
Demand/GetAbility/GetLauncher/Release on the selected weapon; 51-slot
compare loop (useCount1/2/3, m_wear, m_flags, CResRef equality of
GetResRef()) -> keep current + AddDisposableItem(incoming), or Unequip
(slot<10) + AddDisposableItem(current) + adopt into the sprite's
m_items + Equip(slot<10) + SelectWeaponAbility re-select when the slot
is the selected weapon; tail sub_726810(m_nWeaponSet) + virtual
CBaldurEngine::UpdatePersonalItemStatus(m_targetId) via engine
vtbl+0xEC + ReleaseDeny.

Stub conventions:
- exe calls operator== 0x40F940 (1 = equal); ours calls the out-of-line
  operator!= ??9CResRef@@QBEHABV0@@Z (1 = different).  Same-convention
  callees with inverted return values, so each is a single-side stub
  ('exe.'/'ours.' name prefix, inline_ok) scripted to agree: equal
  resrefs keep the current item on both sides.
- UpdatePersonalItemStatus is the only virtual call: bound at a fake
  CBaldurEngine vtable block, slot 0xEC.
- GetLauncher's &nLauncherSlot stack arg is masked; CItem compare
  fields are seeded at per-side offsets asserted equal to the exe
  literals 0x18/0x1A/0x1C/0x1E/0x20 (CGameSprite::m_equipment 0x4AD8
  is pinned by an existing static_assert on ours).

Returns 'void'.
"""
import struct
from pathlib import Path

SPRITE_EQ_OFF = 0x4AD8   # CGameSprite::m_equipment (pinned static_assert)
SELW_REL = 0xCC          # CGameSpriteEquipment::m_selectedWeapon
SELA_REL = 0xCE          # CGameSpriteEquipment::m_selectedWeaponAbility
SLOT_FIST = 10

THIS_SIZE = 0xE4         # CMessageSpriteEquipment
SPRITE_SIZE = 0x4BC0     # through m_equipment's 51 slots + fields
ITEM_SIZE = 0x40
ITEM_FIELDS = (0x18, 0x1A, 0x1C, 0x1E, 0x20)  # exe useCount1/2/3, wear, flags

CHITIN_GAME = 0x1C54     # CBaldurChitin::m_pObjectGame
CHITIN_PAE = 0x3C4       # CBaldurChitin::pActiveEngine
GAME_ARRAY = 0x372C      # CInfGame::m_cObjectArray (EMBEDDED: deny receiver
# is the array's ADDRESS, game+0x372C -- exe lea [eax+0x372C], never a load)
GAME_SIZE = 0x3800       # game blob covers the embedded array region too
UPIS_SLOT = 0xEC         # CBaldurEngine::UpdatePersonalItemStatus vtbl slot

EXE_SUCCESS = 0x85186C
EXE_SHARED = 0x851870
EXE_DENIED = 0x851871
EXE_ASYNCH = 0x851873

# per-item compare fields (u1, u2, u3, wear, flags)
FIELDS_A = (1, 2, 3, 4, 0xA)   # adopted (set4)
FIELDS_B = (5, 6, 7, 8, 0xB)   # == current (set5 keep)
FIELDS_D = (5, 6, 7, 9, 0xB)   # wear differs from E (set5 replace)
FIELDS_E = (5, 6, 7, 10, 0xB)

SETS = {
    # deny miss (rc=SHARED): both incoming items deleted via vptr slot 0,
    # early return -- no weapon path, no tail
    'set1-deny-miss-deletes': dict(
        deny=[2], target=0x777, wset=0x11, selw=3, sela=0x1234,
        this_items={1: 'A', 2: 'B'},
        fields={'A': FIELDS_A, 'B': FIELDS_B}),
    # deny success, equipment empty: SelectWeaponAbility(SLOT_FIST) + tail
    'set2-empty-fist': dict(
        deny=[0], target=0x777, wset=0x22, selw=3, sela=0x1234),
    # SHARED then DENIED then success, weapon in selected slot:
    # Demand / GetAbility / GetLauncher / Release + tail
    'set3-retry-weapon': dict(
        deny=[4, 5, 0], target=0x777, wset=0x33, selw=3, sela=0x1234,
        sprite_items={3: 'W'}, have_ability=True),
    # incoming item adopted into the empty selected slot:
    # Equip(3) + SelectWeaponAbility(3, selA, 0, 1) + tail
    'set4-adopt-reselect': dict(
        deny=[0], target=0x777, wset=0x44, selw=3, sela=0x1234,
        this_items={3: 'A'}, fields={'A': FIELDS_A}),
    # compare loop: slot5 fields equal + equal resref -> keep current,
    # AddDisposableItem(incoming); slot7 m_wear differs -> Unequip(7) +
    # AddDisposableItem(current) + adopt + Equip(7); tail
    'set5-keep-unequip-adopt': dict(
        deny=[0], target=0x777, wset=0x55, selw=3, sela=0x1234,
        this_items={5: 'B', 7: 'D'}, sprite_items={5: 'C', 7: 'E'},
        fields={'B': FIELDS_B, 'C': FIELDS_B, 'D': FIELDS_D, 'E': FIELDS_E}),
}


def off(ctx, side, name):
    return ctx['off'][side][name]


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        spr = layout.our_offsets(pdb, 'CGameSprite')
        assert spr['m_equipment'][0] == SPRITE_EQ_OFF, spr['m_equipment']
        cse = layout.our_offsets(pdb, 'CGameSpriteEquipment')
        assert cse['m_items'][0] == 0
        assert cse['m_selectedWeapon'][0] == SELW_REL
        assert cse['m_selectedWeaponAbility'][0] == SELA_REL
        ci = layout.our_offsets(pdb, 'CItem')
        for nm, want in zip(('m_useCount1', 'm_useCount2', 'm_useCount3',
                             'm_wear', 'm_flags'), ITEM_FIELDS):
            assert ci[nm][0] == want, (nm, ci[nm])
        chit = layout.our_offsets(pdb, 'CBaldurChitin')
        assert chit['m_pObjectGame'][0] == CHITIN_GAME, chit['m_pObjectGame']
        assert chit['pActiveEngine'][0] == CHITIN_PAE, chit['pActiveEngine']
        assert layout.our_offsets(
            pdb, 'CInfGame')['m_cObjectArray'][0] == GAME_ARRAY
        assert off(ctx, side, 'm_targetId') == 0x4
        assert off(ctx, side, 'm_equipment') == 0xC
        assert off(ctx, side, 'm_nWeaponSet') == 0xE0

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(THIS_SIZE)
    itemA = blk_alloc(ITEM_SIZE)
    itemB = blk_alloc(ITEM_SIZE)
    itemC = blk_alloc(ITEM_SIZE)
    itemD = blk_alloc(ITEM_SIZE)
    itemE = blk_alloc(ITEM_SIZE)
    weapon = blk_alloc(ITEM_SIZE)
    launcher = blk_alloc(ITEM_SIZE)
    ability = blk_alloc(0x20)
    vt_item = blk_alloc(0x10)   # fake CItem vtable: slot 0 = scalar dtor
    dtor = blk_alloc(0x10)      # scalar-dtor stub body
    game = blk_alloc(GAME_SIZE)
    engine = blk_alloc(0x40)
    vt_eng = blk_alloc(0x100)   # fake CBaldurEngine vtable
    upis = blk_alloc(0x10)      # UpdatePersonalItemStatus stub body
    chitin = blk_alloc(0x1C58)
    # no separate arr block: CGameObjectArray is EMBEDDED in CInfGame and the
    # deny receiver is &game->m_cObjectArray on BOTH sides (exe inlines the
    # lea; ours goes through the GetObjectArray stub reting game+GAME_ARRAY)
    m = Machine(side, pe, addrs[side], 'thiscall', this, THIS_SIZE, [])
    # the sprite lives in a preseeded HEAP block: the adoption/keep/zero
    # writes into its m_equipment slots go through real code on both
    # sides and are compared via the heap lane of final_state
    sprite = m.preseed_heap(SPRITE_SIZE, b'', 0)

    blobmap = {'A': itemA, 'B': itemB, 'C': itemC, 'D': itemD, 'E': itemE,
               'W': weapon}
    tgt = off(ctx, side, 'm_targetId')
    meq = off(ctx, side, 'm_equipment')
    wset = off(ctx, side, 'm_nWeaponSet')

    m.set_this(tgt, struct.pack('<I', inp['target'] & 0xFFFFFFFF))
    m.set_this(wset, bytes([inp['wset']]))
    for slot, key in inp.get('this_items', {}).items():
        m.set_this(meq + 4 * slot, struct.pack('<I', blobmap[key]))

    m.uc.mem_write(sprite + SPRITE_EQ_OFF + SELW_REL, bytes([inp['selw']]))
    m.uc.mem_write(sprite + SPRITE_EQ_OFF + SELA_REL,
                   struct.pack('<H', inp['sela']))
    for slot, key in inp.get('sprite_items', {}).items():
        m.uc.mem_write(sprite + SPRITE_EQ_OFF + 4 * slot,
                       struct.pack('<I', blobmap[key]))

    # every fake CItem: vptr -> vt_item -> dtor (delete loop, set1)
    for blob in blobmap.values():
        m.uc.mem_write(blob, struct.pack('<I', vt_item))
    m.uc.mem_write(vt_item, struct.pack('<I', dtor))
    for key, fields in inp.get('fields', {}).items():
        m.uc.mem_write(blobmap[key] + ITEM_FIELDS[0],
                       struct.pack('<HHHHI', *fields))

    # globals: chitin -> game / engine; game -> array; engine vtbl slot
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + CHITIN_GAME, struct.pack('<I', game))
    m.uc.mem_write(chitin + CHITIN_PAE, struct.pack('<I', engine))
    m.uc.mem_write(engine, struct.pack('<I', vt_eng))
    m.uc.mem_write(vt_eng + UPIS_SLOT, struct.pack('<I', upis))

    gd = {'name': 'CGameObjectArray::GetDeny', 'kind': 'code',
          'addr': addrs['getdeny_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16,
          'default': {'writes': [(2, [sprite])], 'ret': 0},
          # threadNum / ppObject: exe &stack-local vs ours arg-home garbage
          'arg_masks': [None, None, 0, 0, None]}
    if inp.get('deny'):
        gd['rets'] = list(inp['deny'])
    m.add_stub(gd)
    m.add_stub({'name': 'CGameObjectArray::ReleaseDeny', 'kind': 'code',
                'addr': addrs['releasedeny_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0},
                'arg_masks': [None] * 4})

    m.add_stub({'name': 'CGameSprite::SelectWeaponAbility', 'kind': 'code',
                'addr': addrs['swa_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16, 'default': {'ret': 0},
                'arg_masks': [None, 0xFF, 0xFF, 0xFF, 0xFF]})
    m.add_stub({'name': 'CItem::Demand', 'kind': 'code',
                'addr': addrs['demand_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 1}})
    m.add_stub({'name': 'CItem::GetAbility', 'kind': 'code',
                'addr': addrs['getability_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'default': {'ret': ability if inp.get('have_ability') else 0}})
    m.add_stub({'name': 'CGameSprite::GetLauncher', 'kind': 'code',
                'addr': addrs['getlauncher_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8,
                'default': {'ret': launcher if inp.get('have_ability') else 0},
                'arg_masks': [None, None, 0]})  # &nLauncherSlot stack arg
    m.add_stub({'name': 'CItem::Release', 'kind': 'code',
                'addr': addrs['release_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CGameSprite::Unequip', 'kind': 'code',
                'addr': addrs['unequip_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0},
                'arg_masks': [None, 0xFFFF]})   # SHORT slot
    m.add_stub({'name': 'CGameSprite::Equip', 'kind': 'code',
                'addr': addrs['equip_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0},
                'arg_masks': [None, 0xFFFF]})
    m.add_stub({'name': 'CInfGame::AddDisposableItem', 'kind': 'code',
                'addr': addrs['adddisp_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    # inverted-return callee pair: exe operator== (1 = equal) vs ours
    # operator!= (1 = different); single-side, scripted to agree (equal
    # resrefs -> keep current on both sides)
    m.add_stub({'name': 'exe.CResRef_operator_equ_equ', 'kind': 'code',
                'addr': addrs['equality_orig'], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'inline_ok': True, 'rets': [1]})
    m.add_stub({'name': 'ours.CResRef::operator!=', 'kind': 'code',
                'addr': addrs['equality_ours'], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'inline_ok': True, 'rets': [0]})
    m.add_stub({'name': 'CGameSprite::sub_726810', 'kind': 'code',
                'addr': addrs['sub726810_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0},
                'arg_masks': [None, 0xFF]})
    m.add_stub({'name': 'CBaldurEngine::UpdatePersonalItemStatus',
                'kind': 'code', 'addr': upis, 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    m.add_stub({'name': 'CItem::scalar-dtor', 'kind': 'code',
                'addr': dtor, 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    if side == 'ours':
        # exe inlines both accessors down to field loads
        m.add_stub({'name': 'CBaldurChitin::GetObjectGame', 'kind': 'code',
                    'addr': addrs['getobj_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': game}})
        m.add_stub({'name': 'CInfGame::GetObjectArray', 'kind': 'code',
                    'addr': addrs['getarr_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': game + GAME_ARRAY}})

    # live .data enum witnesses on each side's own image
    for nm, addr, want in (('success', addrs['success_' + side], 0),
                           ('shared', addrs['shared_' + side], 4),
                           ('denied', addrs['denied_' + side], 5),
                           ('asynch', addrs['asynch_' + side], 0)):
        got = bytes(m.uc.mem_read(addr, 1))
        assert got == bytes([want]), (side, nm, got.hex())
    return m


CASE = {
    'name': 'CMessageSpriteEquipment::Run',
    'short': 'CMessageSpriteEquipment::Run',
    'exe': 0x50BBC0,
    'ours': 'CMessageSpriteEquipment::Run',
    'convention': 'thiscall',
    'this_class': 'CMessageSpriteEquipment',
    'this_size': THIS_SIZE,
    'members': ('m_targetId', 'm_equipment', 'm_nWeaponSet'),
    'field_mapped': True,
    'returns': 'void',
    'extra': {
        'getdeny_orig': 0x599C70,
        'getdeny_ours': ('map',
                         '?GetDeny@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'releasedeny_orig': 0x59A010,
        'releasedeny_ours': ('map',
                             '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z'),
        'swa_orig': 0x74F830,
        'swa_ours': ('map', '?SelectWeaponAbility@CGameSprite@@QAEXEEEE@Z'),
        'demand_orig': 0x4E82B0,
        'demand_ours': ('map', '?Demand@CItem@@QAEHXZ'),
        'getability_orig': 0x4E9610,
        'getability_ours': ('map',
                            '?GetAbility@CItem@@QAEPAUItem_ability_st@@H@Z'),
        'getlauncher_orig': 0x718650,
        'getlauncher_ours': ('map',
                             '?GetLauncher@CGameSprite@@QAEPAVCItem@@PBUItem_ability_st@@AAF@Z'),
        'release_orig': 0x4E82F0,
        'release_ours': ('map', '?Release@CItem@@QAEHXZ'),
        'unequip_orig': 0x71B7A0,
        'unequip_ours': ('map', '?Unequip@CGameSprite@@QAEXF@Z'),
        'equip_orig': 0x71B770,
        'equip_ours': ('map', '?Equip@CGameSprite@@QAEXF@Z'),
        'adddisp_orig': 0x5BF4B0,
        'adddisp_ours': ('map', '?AddDisposableItem@CInfGame@@QAEXPAVCItem@@@Z'),
        'sub726810_orig': 0x726810,
        'sub726810_ours': ('map', '?sub_726810@CGameSprite@@QAEXE@Z'),
        'equality_orig': 0x40F940,
        'equality_ours': ('map', '??9CResRef@@QBEHABV0@@Z'),
        'getobj_ours': ('map',
                        '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'getarr_ours': ('map',
                        '?GetObjectArray@CInfGame@@QAEPAVCGameObjectArray@@XZ'),
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'success_orig': EXE_SUCCESS,
        'success_ours': ('map', '?SUCCESS@CGameObjectArray@@2EB'),
        'shared_orig': EXE_SHARED,
        'shared_ours': ('map', '?SHARED@CGameObjectArray@@2EB'),
        'denied_orig': EXE_DENIED,
        'denied_ours': ('map', '?DENIED@CGameObjectArray@@2EB'),
        'asynch_orig': EXE_ASYNCH,
        'asynch_ours': ('map', '?THREAD_ASYNCH@CGameObjectArray@@2EB'),
    },
    'sets': SETS,
    'build': build,
}
