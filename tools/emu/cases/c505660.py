"""0x505660 CMessageSetAISpeed::Run -- emulator case.

Shape (exe 0x505660..0x5056B5, evidence 505660.md; ours
CMessageSetAISpeed::Run in src/CMessage.cpp):

    do { do { rc = GetDeny(m_targetId, THREAD_ASYNCH, &pSprite, INFINITE); }
    while (rc == SHARED); } while (rc == DENIED);      -- GetDeny 0x599C70
        stubbed: stack slot 2 = &pSprite gets the sprite pointer on the
        scripted SUCCESS fall-through only.
    if (rc == SUCCESS) {
        if (pSprite->GetObjectType() == TYPE_SPRITE)   -- virtual dispatch
            through vtable slot +4 (exe compares '1' = 0x31 = the image's
            TYPE_SPRITE; src/CGameObject.cpp: TYPE_SPRITE = 49).  The exe
            anchor 0x599A50 is mapped-but-never-run (c509b80 pattern);
            ours hooks its real ?GetObjectType@CGameObject@@UAEEXZ.
            pSprite->m_AISpeed = m_nAISpeed;           -- BYTE at +0x6A
                (exe 0x50568d mov [esi+0x6a],al; ours writes its live
                CGameObject::m_AISpeed offset -- both compared).
        ReleaseDeny(m_targetId, THREAD_ASYNCH, INFINITE);  -- 0x59A010,
            arg_masks[0]=0: ours embeds m_cObjectArray at a different
            CInfGame offset, raw array `this` can never match.
    }                                                  -- 'void' return.

Ours runs CBaldurChitin::GetObjectGame + CInfGame::GetObjectArray for
real: the chitin global <- chitin blob, [chitin+m_pObjectGame] <- game
blob (exe +0x1C54, ours live).  c502570/c509b80 pattern.

SETS cover:
  success      GetDeny SUCCESS first try, type 0x31: m_AISpeed written,
               ReleaseDeny runs.
  not-sprite   type 0x20 != TYPE_SPRITE: NO write, ReleaseDeny still runs.
  retry        SHARED(4) -> DENIED(5) -> SUCCESS: three GetDeny calls,
               one write, one ReleaseDeny.
  deny-fail    DELETED(2): no write, NO ReleaseDeny.
  edges        id -1, speed byte 0 boundary, type 0x31.
  speed-ff     speed byte 0xFF (full-width store), type 0x31.
"""
import struct
from pathlib import Path

CHITIN_GAME_ORIG = 0x1C54     # exe [chitin+0x1c54] = CInfGame*
AISPEED_ORIG = 0x6A           # exe 0x50568d: mov byte [esi+0x6a], al

CASE = {
    'name': 'CMessageSetAISpeed::Run',
    'short': 'SetAISpeed::Run',
    'exe': 0x505660,
    'ours': 'CMessageSetAISpeed::Run',
    'convention': 'thiscall',
    'this_class': 'CMessageSetAISpeed',
    'this_size': 0x10,
    'members': ('m_targetId', 'm_nAISpeed'),
    'field_mapped': True,
    'extra': {'chitin_orig': 0x8CF6DC,
              'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'getdeny_orig': 0x599C70,
              'getdeny_ours': ('map',
                               '?GetDeny@CGameObjectArray@@QAEEHEPAPAVCGame'
                               'Object@@I@Z'),
              'releasedeny_orig': 0x59A010,
              'releasedeny_ours': ('map',
                                   '?ReleaseDeny@CGameObjectArray@@QAEEHEI@'
                                   'Z'),
              # vtable slot +4 type check: exe anchor mapped-but-never-run
              # (c509b80 pattern); ours hooks its real virtual.
              'objtype_orig': 0x599A50,
              'objtype_ours': ('map', '?GetObjectType@CGameObject@@UAEEXZ')},
    'returns': 'void',
}

W = dict(id=0x1234, speed=7, sprite_type=0x31, share=())

SETS = {
    'success': dict(W),
    # type 0x20 != TYPE_SPRITE(0x31): no m_AISpeed write, ReleaseDeny runs
    'not-sprite': dict(W, sprite_type=0x20),
    # SHARED(4) -> DENIED(5) -> default SUCCESS: three GetDeny calls
    'retry': dict(W, share=(4, 5)),
    # DELETED(2): epilogue only -- no write, NO ReleaseDeny
    'deny-fail': dict(W, share=(2,)),
    # boundaries: id -1, speed byte 0, hit type
    'edges': dict(W, id=-1, speed=0),
    # full-width speed byte 0xFF
    'speed-ff': dict(W, speed=0xFF),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        chitin_game = layout.our_offsets(
            pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        aispeed = layout.our_offsets(pdb, 'CGameObject')['m_AISpeed'][0]
    else:
        chitin_game = CHITIN_GAME_ORIG
        aispeed = AISPEED_ORIG
        assert AISPEED_ORIG == 0x6A   # 0x50568d: mov [esi+0x6a],al
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x10)
    sprite = blk_alloc(0x80)          # vptr at +0, m_AISpeed byte at +0x6A
    vtbl = blk_alloc(0x10)            # slot +4 only
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x3900)

    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x10, [])
    off = ctx['off'][side]
    if side == 'orig':
        assert off['m_targetId'] == 4
        assert off['m_nAISpeed'] == 0xC
    m.set_this(off['m_targetId'], struct.pack('<i', inp['id']))
    m.set_this(off['m_nAISpeed'], struct.pack('<B', inp['speed']))
    m.uc.mem_write(vtbl + 4, struct.pack('<I', addrs['objtype_' + side]))
    m.uc.mem_write(sprite + 0, struct.pack('<I', vtbl))
    m.uc.mem_write(chitin + chitin_game, struct.pack('<I', game))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(sprite + aispeed, b'\xA5')   # poisoned pre-state

    hit = {'writes': [(2, [sprite])], 'ret': 0}
    gs = {'name': 'CGameObjectArray::GetDeny', 'kind': 'code',
          'addr': addrs['getdeny_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16,
          # array `this` masked (ours embeds m_cObjectArray at a different
          # CInfGame offset); flag byte at byte width; slots: (array, idx,
          # flag, &out, timeout), slot 2 = &out
          'arg_masks': [0, None, 0xFF, None, None],
          'default': hit}
    if inp['share']:
        gs['rets'] = list(inp['share'])   # SHARED/DENIED/DELETED scripting
    m.add_stub(gs)
    m.add_stub({'name': 'CGameObjectArray::ReleaseDeny', 'kind': 'code',
                'addr': addrs['releasedeny_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [0, None, 0xFF, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CGameObject::GetObjectType', 'kind': 'code',
                'addr': addrs['objtype_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0,
                'default': {'ret': inp['sprite_type']}})
    return m
