"""0x4F9150 CMessageAddItem::Run.

A queued "add item" message handler.  Denies the target sprite in the
game-object array (retry loop on SHARED/DENIED), then either:

- a free equipment slot exists (walks slots 18..41 of the sprite's
  equipment item list): operator new(0xEE) + CItem copy-ctor from
  this->m_item, store into the free slot, Equip(18+slot), then builds a
  CMessageSpriteEquipment via operator new(0xE2) + ctor(sprite, GetId(),
  GetId()), queues it with CMessageHandler::AddMessage(msg, 0,
  msg->GetCommType()) on chitin's embedded handler, fires
  CBaldurEngine::UpdatePersonalItemStatus(this->m_targetId) through the
  engine vtable, and releases the deny (ReleaseDeny(id, THREAD_ASYNCH
  static, -1) on game+0x372C); or
- all 24 slots occupied: sprite FeedBack(48,0,0,0,-1,0,0),
  CGameAIBase::PutItemGround(item), GetCharacterPortraitNum(sprite
  ->GetId()) -- hit feeds back CInfGame::FeedBack(8,0,1), miss goes
  straight to UpdatePersonalItemStatus -- then the ReleaseDeny tail.

A non-TYPE_SPRITE target releases immediately; a DELETED deny (2)
skips the release and just returns.

Seams (both sides stubbed, names equal):
- GetDeny/ReleaseDeny: array receivers compare EQUAL via the g2 seam
  (exe inline game+0x372C, ours real GetObjectGame+GetObjectArray with
  the plant_g2 pad).  GetDeny masks the flags arg at BYTE width (both
  sides load the 0x851873/0xc53a8f THREAD_ASYNCH static into a dirty
  register before the push) and masks the &out slot (per-side stack
  local); the stub writes the sprite through each side's real &out.
  Scripted rets drive the retry/deleted arms.
- GetObjectType (sprite vtable +4) and GetCommType (message vtable
  +4) and UpdatePersonalItemStatus (engine vtable +0xEC) dispatch on
  fake vtables; exe anchors are mapped never-executed addresses
  (GetShare / CMessage51::Run / ReleaseShare), ours hook the real
  virtual targets from the map.
- operator new: sizes drift (exe 0xE2/0xEE vs ours 0xE8/0xEE) so the
  size arg is masked; rets scripted per arm (item block first, then
  the message block).  Caller cleans (add esp,4) -> pop 0.
- CItem copy ctor returns the new'd block; the message ctor likewise
  (the fake message vtable is pre-planted into the block -- stub
  'writes' index stack args only, so the receiver cannot be written
  that way).
- AddMessage receiver is chitin's embedded handler: exe +0x4980, ours
  +0x4994 (PDB) -> receiver masked.  GetCharacterPortraitNum and
  CInfGame::FeedBack take the game itself: exe inline vs ours
  game+game_pad -> receiver masked.
- Ours' real unstubbed calls (GetId, GetObjectGame, GetObjectArray,
  GetActiveEngine, GetMessageHandler) are trivial accessors and are
  not compared (c509b80 rule); the sprite block lives in the aux
  region ('other', never replayed) because each side stores the new
  CItem into its OWN items[] offset (exe base 0x4AD8, ours PDB
  m_equipment+m_items) and the blk region's writes are compared.
"""

import struct
from pathlib import Path

THIS_SIZE = 0x100

# frozen-listing exe offsets (0x4f935b / 0x4f9319 / edi=ebp+0x4b20)
EXE_ITEMS_BASE = 0x4AD8
EXE_SPRITE_M_ID = 0x5C
EXE_ENGINE_OFF = 0x3C4

CASE = {
    'name': 'CMessageAddItem::Run',
    'short': 'CMessageAddItem::Run',
    'exe': 0x4F9150,
    'ours': 'CMessageAddItem::Run',
    'convention': 'thiscall',
    'this_class': 'CMessageAddItem',
    'this_size': THIS_SIZE,
    'members': ('m_targetId', 'm_item'),
    'field_mapped': True,
    'extra': {
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'getdeny_orig': 0x599C70,
        'getdeny_ours': ('map', '?GetDeny@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
        'reldeny_orig': 0x59A010,
        'reldeny_ours': ('map', '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z'),
        'gettype_orig': 0x599A50,
        'gettype_ours': ('map', '?GetObjectType@CGameObject@@UAEEXZ'),
        'equip_orig': 0x71B770,
        'equip_ours': ('map', '?Equip@CGameSprite@@QAEXF@Z'),
        'fbspr_orig': 0x7349A0,
        'fbspr_ours': ('map', '?FeedBack@CGameSprite@@QAEXGHHHHHH@Z'),
        'putitem_orig': 0x463310,
        'putitem_ours': ('map', '?PutItemGround@CGameAIBase@@QAEXPAVCItem@@@Z'),
        'portrait_orig': 0x5AF4E0,
        'portrait_ours': ('map', '?GetCharacterPortraitNum@CInfGame@@QAEFH@Z'),
        'fbgame_orig': 0x5C2630,
        'fbgame_ours': ('map', '?FeedBack@CInfGame@@QAEXFHE@Z'),
        'itemctor_orig': 0x4E7900,
        'itemctor_ours': ('map', '??0CItem@@QAE@ABV0@@Z'),
        'msgctor_orig': 0x50B510,
        'msgctor_ours': ('map', '??0CMessageSpriteEquipment@@QAE@PAVCGameSprite@@HH@Z'),
        'new_orig': 0x7FC95B,
        'new_ours': ('map', '??2@YAPAXI@Z'),
        'addmsg_orig': 0x4F7530,
        'addmsg_ours': ('map', '?AddMessage@CMessageHandler@@QAEFPAVCMessage@@HF@Z'),
        'getcomm_orig': 0x509B80,
        'getcomm_ours': ('map', '?GetCommType@CMessage@@UAEFXZ'),
        'upis_orig': 0x599E70,
        'upis_ours': ('map', '?UpdatePersonalItemStatus@CBaldurEngine@@UAEXH@Z'),
    },
    'returns': 'void',
}

W = dict(id=0x1234, sprite_id=0x5678, sprite_type=0x31, share=(),
         empty_at=0, portrait=0xFFFF, commtype=1, tstop=0, tcast=0)

SETS = {
    'placed': dict(W),                                   # slot 18 free
    'placed-late': dict(W, empty_at=23, id=0xFFFFFFFF),  # walk 23, Equip(41)
    'full': dict(W, empty_at=None),                      # drop + portrait miss
    'portrait-hit': dict(W, empty_at=None, portrait=3),  # + game FeedBack
    'not-sprite': dict(W, sprite_type=0x20),             # bare release
    'deny-fail': dict(W, share=(2,)),                    # DELETED: no release
    'retry': dict(W, share=(4, 5)),                      # SHARED, DENIED, place
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    import g2

    g2.AUX_PTR[0] = g2.AUX_LO
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        g2offs = g2.ours_g2_offsets(pdb)
        chitin_off = layout.our_offsets(pdb, 'CBaldurChitin')
        engine_off = chitin_off['pActiveEngine'][0]
        spr_m_id = layout.our_offsets(pdb, 'CGameObject')['m_id'][0]
        items_base = (layout.our_offsets(pdb, 'CGameSprite')['m_equipment'][0]
                      + layout.our_offsets(pdb, 'CGameSpriteEquipment')['m_items'][0])
    else:
        g2offs = None
        engine_off = EXE_ENGINE_OFF
        spr_m_id = EXE_SPRITE_M_ID
        items_base = EXE_ITEMS_BASE

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(THIS_SIZE)
    citem = blk_alloc(0x100)
    msgblk = blk_alloc(0x100)

    m = Machine(side, pe, addrs[side], 'thiscall', this, THIS_SIZE, [])
    m.uc.mem_map(g2.AUX_LO, g2.AUX_SZ)
    chitin = g2.aux_alloc(g2.CHITIN_SZ)
    game = g2.aux_alloc(g2.GAME_SZ)
    # sprite + fake vtables live in 'other': the exe writes the new CItem
    # into its own items[] offset and ours into ours, so the write log
    # must not compare this region
    sprite = g2.aux_alloc(0x4C00)
    vtbl_spr = g2.aux_alloc(0x100)
    engine = g2.aux_alloc(0x40)
    vtbl_eng = g2.aux_alloc(0x100)
    vtbl_msg = g2.aux_alloc(0x40)

    off = ctx['off'][side]
    if side == 'orig':
        assert off['m_targetId'] == 4
        assert off['m_item'] == 0xC
    m.set_this(off['m_targetId'], struct.pack('<I', inp['id']))

    game_pad, _arrobj = g2.plant_g2(m, side, addrs, game, chitin, inp,
                                    offs=g2offs)
    del game_pad

    # chitin's active-engine slot (exe inline [chitin+0x3c4]; ours real
    # GetActiveEngine reads the PDB offset -- same 0x3c4)
    m.uc.mem_write(chitin + engine_off, struct.pack('<I', engine))

    # sprite: fake vtable (+4 type check), inline-read m_id, items 18..41
    slots = {0x4: addrs['gettype_' + side]}
    for s in range(0, 0x100, 4):
        m.uc.mem_write(vtbl_spr + s,
                       struct.pack('<I', slots.get(s, 0xDEADBEEF)))
    m.uc.mem_write(sprite, struct.pack('<I', vtbl_spr))
    m.uc.mem_write(sprite + spr_m_id, struct.pack('<I', inp['sprite_id']))
    for s in range(24):
        if s == inp['empty_at']:
            continue
        m.uc.mem_write(sprite + items_base + 4 * (18 + s),
                       struct.pack('<I', 0x20000000 + s))

    # engine block + fake vtable (+0xec UpdatePersonalItemStatus)
    m.uc.mem_write(engine, struct.pack('<I', vtbl_eng))
    eslots = {0xEC: addrs['upis_' + side]}
    for s in range(0, 0x100, 4):
        m.uc.mem_write(vtbl_eng + s,
                       struct.pack('<I', eslots.get(s, 0xDEADBEEF)))

    # fake message vtable (+4 GetCommType), pre-planted into the block
    # operator new will hand back
    mslots = {0x4: addrs['getcomm_' + side]}
    for s in range(0, 0x40, 4):
        m.uc.mem_write(vtbl_msg + s,
                       struct.pack('<I', mslots.get(s, 0xDEADBEEF)))
    m.uc.mem_write(msgblk, struct.pack('<I', vtbl_msg))

    # receiver, id, flags(byte), &out(masked; sprite written through it),
    # timeout -- rets scripted per arm
    gd = {'name': 'CGameObjectArray::GetDeny', 'kind': 'code',
          'addr': addrs['getdeny_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16, 'arg_masks': [None, None, 0xFF, 0, None],
          'default': {'writes': [(2, [sprite])], 'ret': 0}}
    if inp['share']:
        gd['rets'] = list(inp['share'])
    m.add_stub(gd)
    m.add_stub({'name': 'CGameObjectArray::ReleaseDeny', 'kind': 'code',
                'addr': addrs['reldeny_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0}})
    m.add_stub({'name': 'CGameObject::GetObjectType', 'kind': 'code',
                'addr': addrs['gettype_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0,
                'default': {'ret': inp['sprite_type']}})
    m.add_stub({'name': 'CGameSprite::Equip', 'kind': 'code',
                'addr': addrs['equip_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    m.add_stub({'name': 'CGameSprite::FeedBack', 'kind': 'code',
                'addr': addrs['fbspr_' + side], 'conv': 'thiscall',
                'nargs': 7, 'pop': 28, 'default': {'ret': 0}})
    m.add_stub({'name': 'CGameAIBase::PutItemGround', 'kind': 'code',
                'addr': addrs['putitem_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    m.add_stub({'name': 'CInfGame::GetCharacterPortraitNum', 'kind': 'code',
                'addr': addrs['portrait_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
                'default': {'ret': inp['portrait']}})
    m.add_stub({'name': 'CInfGame::FeedBack', 'kind': 'code',
                'addr': addrs['fbgame_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'arg_masks': [0, None, None, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CItem::CItem(copy)', 'kind': 'code',
                'addr': addrs['itemctor_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': citem}})
    m.add_stub({'name': 'CMessageSpriteEquipment::CMessageSpriteEquipment',
                'kind': 'code', 'addr': addrs['msgctor_' + side],
                'conv': 'thiscall', 'nargs': 3, 'pop': 12,
                'default': {'ret': msgblk}})
    # size arg masked (exe 0xE2/0xEE vs ours 0xE8/0xEE); scripted rets:
    # placed [item, msg], full [item]
    nw = {'name': 'operator new', 'kind': 'code',
          'addr': addrs['new_' + side], 'conv': 'cdecl',
          'nargs': 1, 'pop': 0, 'arg_masks': [0], 'default': {'ret': 0}}
    nw['rets'] = [citem] if inp['empty_at'] is None else [citem, msgblk]
    m.add_stub(nw)
    # receiver = embedded handler member (exe +0x4980 vs ours +0x4994)
    m.add_stub({'name': 'CMessageHandler::AddMessage', 'kind': 'code',
                'addr': addrs['addmsg_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'arg_masks': [0, None, None, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CMessage::GetCommType', 'kind': 'code',
                'addr': addrs['getcomm_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0,
                'default': {'ret': inp['commtype']}})
    m.add_stub({'name': 'CBaldurEngine::UpdatePersonalItemStatus',
                'kind': 'code', 'addr': addrs['upis_' + side],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'default': {'ret': 0}})
    return m
