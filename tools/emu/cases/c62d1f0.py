"""0x62D1F0 CUIControlButtonInventorySlot::UpdateWeaponHighlight(x, y) --
weapon/quiver highlight (thiscall, 2 stack args).

pGame/pInventory asserts; selected character via the inventory vtable slot
+0xD0 -> GetCharacterId -> GetShare loop (miss calls UpdateHighlight(x,y)
and returns).  Success: MapButtonIdToInventoryId(m_nID) gives nSlot;
selected weapon slot's item (if any) is Demanded, GetAbility(selectedWeapon
Ability) -> GetLauncher(..., &nLauncher) -> Release, and a non-NULL
launcher sets nLauncherSlot = m_nWeaponSet*2 + 43.  When not STATE_DEAD:
a non-matching slot calls UpdateHighlight; a matching slot sets frame 3 when
no cursor item, else CanPortraitEquipInSlot decides -> frame 3, or frame 1
outside the control rect, or frame 2 inside.  FrameSet + virtual
InvalidateRect (+0x50) run only on frame changes.  ReleaseShare at the end.
"""

import struct
from pathlib import Path

CHITIN = 0x1C000000
GAME = 0x1A000000
INV = 0x1B000000
SPRITE = 0x1D000000
WEAPON = 0x1E000000
ABIL = 0x20000000
LAUNCH = 0x1F000000
VTAB = 0x21000000
TVT = 0x21001000
ITEM = 0x22000000

CASE = {
    'name': 'CUIControlButtonInventorySlot::UpdateWeaponHighlight',
    'short': 'InvSlot::UpdateWeaponHighlight',
    'exe': 0x62D1F0,
    'ours': ('map',
             '?UpdateWeaponHighlight@CUIControlButtonInventorySlot@@QAEXHH@Z'),
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x700,
    'members': (),
    'field_mapped': False,
    'extra': {
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'gsc_ours': ('map', '?GetSelectedCharacter@CBaldurEngine@@UAEHXZ'),
        'gcid_ours': ('map', '?GetCharacterId@CInfGame@@QAEHF@Z'),
        'uh_orig': 0x62D0B0,
        'uh_ours': ('map',
                    '?UpdateHighlight@CUIControlButtonInventorySlot@@QAEXHH@Z'),
        'mapid_orig': 0x630BD0,
        'mapid_ours': ('map', '?MapButtonIdToInventoryId@CScreenInventory@@QAEHH@Z'),
        'gs_orig': 0x599A50,
        'gs_ours': ('map', '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'rel_orig': 0x599E70,
        'rel_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
        'invr_orig': 0x4D4E10,
        'demand_orig': 0x4E82B0,
        'demand_ours': ('map', '?Demand@CItem@@QAEHXZ'),
        'release_orig': 0x4E82F0,
        'release_ours': ('map', '?Release@CItem@@QAEHXZ'),
        'getability_orig': 0x4E9610,
        'getability_ours': ('map', '?GetAbility@CItem@@QAEPAUItem_ability_st@@H@Z'),
        'getlauncher_orig': 0x718650,
        'getlauncher_ours': ('map', '?GetLauncher@CGameSprite@@QAEPAVCItem@@PBUItem_ability_st@@AAF@Z'),
        'equip_orig': 0x5BA230,
        'equip_ours': ('map', '?CanPortraitEquipInSlot@CInfGame@@QAEHFFPAPAVCItem@@PAI@Z'),
        'frameset_orig': 0x7ADFF0,
        'frameset_ours': ('map', '?FrameSet@CVidCell@@QAEHF@Z'),
        'inval_ours': ('map', '?InvalidateRect@CUIControlButton@@UAEXXZ'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x700)
    xb = blk_alloc(4)
    yb = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x700,
                [('x', xb, 4, 'val'), ('y', yb, 4, 'val')])
    m.set_arg('x', 0, struct.pack('<i', inp['x']))
    m.set_arg('y', 0, struct.pack('<i', inp['y']))
    for base, size in ((CHITIN, 0x3000), (GAME, 0x8000), (INV, 0x1000),
                       (SPRITE, 0x8000), (WEAPON, 0x1000), (ABIL, 0x1000),
                       (LAUNCH, 0x1000), (VTAB, 0x1000), (TVT, 0x1000),
                       (ITEM, 0x1000)):
        m.uc.mem_map(base, size)

    pdb = Path(pe.path).with_suffix('.pdb')
    if side == 'orig':
        off_game, off_inv = 0x1C54, 0x1C68
        off_tempitem = 0x110
        off_count, off_chars = 0x3846, 0x382E
        eq = 0x4AD8
        off_wset = 0x4C68
        sel_off, abil_off = 0xCC, 0xCE
        off_der_gen = 0x920
        off_frame = 0x52 + 0xC4
    else:
        import layout
        cb = layout.our_offsets(pdb, 'CBaldurChitin')
        off_game = cb['m_pObjectGame'][0]
        off_inv = cb['m_pEngineInventory'][0]
        si = layout.our_offsets(pdb, 'CScreenInventory')
        off_tempitem = si['m_pTempItem'][0]
        ig = layout.our_offsets(pdb, 'CInfGame')
        off_count = ig['m_nCharacters'][0]
        off_chars = ig['m_characters'][0]
        gs = layout.our_offsets(pdb, 'CGameSprite')
        eq = gs['m_equipment'][0]
        off_wset = gs['m_nWeaponSet'][0]
        eqo = layout.our_offsets(pdb, 'CGameSpriteEquipment')
        sel_off = eqo['m_selectedWeapon'][0]
        abil_off = eqo['m_selectedWeaponAbility'][0]
        off_der_gen = (gs['m_derivedStats'][0]
                       + layout.our_offsets(pdb, 'CDerivedStats')
                       ['m_generalState'][0])
        off_frame = layout.nested_offset(
            pdb, 'CUIControlButtonInventorySlot',
            ('m_cVidCell', 'm_nCurrentFrame'))

    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', CHITIN))
    m.uc.mem_write(CHITIN + off_game, struct.pack('<I', GAME))
    m.uc.mem_write(CHITIN + off_inv, struct.pack('<I', INV))

    # this control fields (same offsets both images for these inherited ones)
    m.uc.mem_write(this + 0x0A, struct.pack('<I', inp.get('nid', 15)))
    m.uc.mem_write(this + 0x0E, struct.pack('<ii', inp['rect'][0], inp['rect'][1]))
    m.uc.mem_write(this + 0x16, struct.pack('<ii', inp['rect'][2], inp['rect'][3]))
    m.uc.mem_write(this + off_frame, struct.pack('<i', inp.get('frame', -1)))

    # inventory + vtable
    m.uc.mem_write(INV, struct.pack('<I', VTAB))
    m.uc.mem_write(VTAB + 0xD0,
                   struct.pack('<I', STUB_PAGE + 0x310 if side == 'orig'
                               else addrs['gsc_ours']))
    temp_item = 0 if inp.get('item_null', 0) else ITEM
    m.uc.mem_write(INV + off_tempitem, struct.pack('<I', temp_item))
    # control + invalidation vtable
    m.uc.mem_write(this, struct.pack('<I', TVT))
    inval_addr = (STUB_PAGE + 0x320 if side == 'orig'
                  else addrs['inval_ours'])
    m.uc.mem_write(TVT + 0x50, struct.pack('<I', inval_addr))

    # game table
    count = inp.get('count', 6)
    sel = inp.get('selected', 1)
    cid = inp.get('char_id', 0x55)
    m.uc.mem_write(GAME + off_count, struct.pack('<H', count))
    if 0 <= sel < count:
        m.uc.mem_write(GAME + off_chars + 4 * sel, struct.pack('<I', cid & 0xFFFFFFFF))

    # sprite fields
    m.uc.mem_write(SPRITE + off_der_gen,
                   struct.pack('<I', inp.get('general_state', 0)))
    ps = inp.get('selected_weapon', 0x2B)
    if inp.get('weapon_item_null', 0):
        m.uc.mem_write(SPRITE + eq + 4 * ps, struct.pack('<I', 0))
    else:
        m.uc.mem_write(SPRITE + eq + 4 * ps, struct.pack('<I', WEAPON))
    m.uc.mem_write(SPRITE + eq + sel_off, struct.pack('<B', ps))
    m.uc.mem_write(SPRITE + eq + abil_off,
                   struct.pack('<H', inp.get('ability', 0)))
    nslot = inp.get('nSlot', 0x2B)
    if 0 <= nslot < 51:
        m.uc.mem_write(SPRITE + eq + 4 * nslot,
                       struct.pack('<I', 0 if inp.get('slot_null', 1)
                                   else 0xDEADBEEF))
    m.uc.mem_write(SPRITE + off_wset, struct.pack('<I', inp.get('weapon_set', 0)))

    # stubs
    gsc_addr = STUB_PAGE + 0x310 if side == 'orig' else addrs['gsc_ours']
    m.add_stub({'name': 'CBaldurEngine::GetSelectedCharacter', 'kind': 'code',
                'addr': gsc_addr, 'conv': 'thiscall', 'nargs': 0,
                'pop': 0, 'arg_masks': [None], 'default': {'ret': sel}})
    if side == 'ours':
        npc_id = cid if 0 <= sel < count else -1
        m.add_stub({'name': 'CInfGame::GetCharacterId', 'kind': 'code',
                    'addr': addrs['gcid_ours'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'arg_masks': [None, 0xFFFF],
                    'default': {'ret': npc_id}, 'inline_ok': True})
    m.add_stub({'name': 'CUIControlButtonInventorySlot::UpdateHighlight',
                'kind': 'code', 'addr': addrs['uh_' + side],
                'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'arg_masks': [None, None, None], 'default': {'ret': 0}})
    m.add_stub({'name': 'CScreenInventory::MapButtonIdToInventoryId',
                'kind': 'code', 'addr': addrs['mapid_' + side],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [None, None], 'default': {'ret': nslot}})
    rcs = inp.get('rcs') or [inp.get('rc', 0)]
    m.add_stub({'name': 'CGameObjectArray::GetShare', 'kind': 'code',
                'addr': addrs['gs_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [0, None, 0xFF, 0, None],
                'rets': rcs,
                'rets_writes': [[(2, [SPRITE])] for _ in rcs]})
    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['rel_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [0, None, 0xFF, None], 'default': {'ret': 0}})
    m.add_stub({'name': 'CItem::Demand', 'kind': 'code',
                'addr': addrs['demand_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CItem::Release', 'kind': 'code',
                'addr': addrs['release_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CItem::GetAbility', 'kind': 'code',
                'addr': addrs['getability_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, None],
                'default': {'ret': ABIL}})
    m.add_stub({'name': 'CGameSprite::GetLauncher', 'kind': 'code',
                'addr': addrs['getlauncher_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'arg_masks': [None, None, 0],
                'default': {'ret': 0 if inp.get('launcher_null', 0) else LAUNCH,
                            'writes': [(1, [(inp.get('launcher_slot', 0), 2)])]}})
    m.add_stub({'name': 'CInfGame::CanPortraitEquipInSlot', 'kind': 'code',
                'addr': addrs['equip_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [None, 0xFFFF, 0xFFFF, 0, 0],
                'default': {'ret': inp.get('equip', 1)}})
    m.add_stub({'name': 'CVidCell::FrameSet', 'kind': 'code',
                'addr': addrs['frameset_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, 0xFFFF],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CUIControlButton::InvalidateRect', 'kind': 'code',
                'addr': inval_addr, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [None],
                'default': {'ret': 0}})
    return m


RECT = (10, 20, 30, 40)
INSIDE = (25, 30)
OUTSIDE = (8, 30)

W = dict(x=INSIDE[0], y=INSIDE[1], rect=RECT, nid=15, frame=-1,
         selected=1, count=6, char_id=0x55, nSlot=0x2B,
         selected_weapon=0x2B, slot_null=1, item_null=0, weapon_item_null=1,
         weapon_set=0, launcher_null=0, launcher_slot=0, equip=1,
         general_state=0)

SETS = {
    'share-miss': dict(W, rc=1),
    'retry-shared': dict(W, rcs=[4, 0]),
    'dead-state': dict(W, general_state=0x800, nSlot=0x2B,
                       selected_weapon=0x2B),
    'update-other-slot': dict(W, nSlot=0x2C, selected_weapon=0x2B,
                              selected=2),
    'match-no-item-frame3': dict(W, nSlot=0x2B, selected_weapon=0x2B,
                                 item_null=1, frame=0),
    'match-already-frame3': dict(W, nSlot=0x2B, selected_weapon=0x2B,
                                 item_null=1, frame=3),
    'cursor-item-wrong-slot-frame3': dict(W, nSlot=0x2B, selected_weapon=0x2B,
                                          item_null=0, equip=0, frame=0),
    'cursor-item-outside-frame1': dict(W, nSlot=0x2B, selected_weapon=0x2B,
                                       item_null=0, equip=1, x=OUTSIDE[0],
                                       frame=0),
    'cursor-item-inside-frame2': dict(W, nSlot=0x2B, selected_weapon=0x2B,
                                      item_null=0, equip=1, frame=0),
    'launcher-slot-match': dict(W, nSlot=0x2B, selected_weapon=0x30,
                                weapon_item_null=0, weapon_set=1,
                                launcher_slot=5, launcher_null=0,
                                item_null=1, frame=0),
    'launcher-null': dict(W, nSlot=0x2B, selected_weapon=0x30,
                          weapon_item_null=0, weapon_set=1,
                          launcher_null=1, item_null=1, frame=0),
    'magic-weapon-quiver': dict(W, nSlot=0x2B, selected_weapon=10,
                                weapon_item_null=1, slot_null=1,
                                item_null=1, frame=0),
    'weapon-item-demand': dict(W, nSlot=0x2B, selected_weapon=0x2B,
                               weapon_item_null=0, launcher_null=1,
                               item_null=1, frame=0),
}
