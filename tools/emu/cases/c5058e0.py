"""0x5058E0 CMessageSetCommandPause::Run -- emulator case.

Shape (exe 0x5058E0..0x50593B, evidence 5058E0.md; ours
CMessageSetCommandPause::Run in src/CMessage.cpp): exact c505660 shape,
only the field and width differ.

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
            pSprite->m_nCommandPause = m_commandPause; -- SHORT at +0x5578
                (exe 0x5058e0 listing: mov [esi+0x155e*4],ax -- the
                Ghidra int* scaled form of byte 0x5578; ours writes its
                live CGameSprite::m_nCommandPause offset -- compared).
        ReleaseDeny(m_targetId, THREAD_ASYNCH, INFINITE);  -- 0x59A010,
            arg_masks[0]=0: ours embeds m_cObjectArray at a different
            CInfGame offset, raw array `this` can never match.
    }                                                  -- 'void' return.

Ours runs CBaldurChitin::GetObjectGame + CInfGame::GetObjectArray for
real: the chitin global <- chitin blob, [chitin+m_pObjectGame] <- game
blob (exe +0x1C54, ours live).  c502570/c509b80/c505660 pattern.

SETS cover:
  success      GetDeny SUCCESS first try, type 0x31: m_nCommandPause
               written, ReleaseDeny runs.
  not-sprite   type 0x20 != TYPE_SPRITE: NO write, ReleaseDeny still runs.
  retry        SHARED(4) -> DENIED(5) -> SUCCESS: three GetDeny calls,
               one write, one ReleaseDeny.
  deny-fail    DELETED(2): no write, NO ReleaseDeny.
  edges        id -1, pause 0 boundary, type 0x31.
  pause-neg    pause -2 -> 0xFFFE SHORT store, type 0x31.
"""
import struct
from pathlib import Path

CHITIN_GAME_ORIG = 0x1C54     # exe [chitin+0x1c54] = CInfGame*
CMDPAUSE_ORIG = 0x5578        # exe 0x5058e0 listing: [esi+0x155e*4] = 0x5578

CASE = {
    'name': 'CMessageSetCommandPause::Run',
    'short': 'SetCommandPause::Run',
    'exe': 0x5058E0,
    'ours': 'CMessageSetCommandPause::Run',
    'convention': 'thiscall',
    'this_class': 'CMessageSetCommandPause',
    'this_size': 0x10,
    'members': ('m_targetId', 'm_commandPause'),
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

W = dict(id=0x1234, pause=7, sprite_type=0x31, share=())

SETS = {
    'success': dict(W),
    # type 0x20 != TYPE_SPRITE(0x31): no m_nCommandPause write, ReleaseDeny
    'not-sprite': dict(W, sprite_type=0x20),
    # SHARED(4) -> DENIED(5) -> default SUCCESS: three GetDeny calls
    'retry': dict(W, share=(4, 5)),
    # DELETED(2): epilogue only -- no write, NO ReleaseDeny
    'deny-fail': dict(W, share=(2,)),
    # boundaries: id -1, pause 0, hit type
    'edges': dict(W, id=-1, pause=0),
    # negative SHORT store 0xFFFE
    'pause-neg': dict(W, pause=-2),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        chitin_game = layout.our_offsets(
            pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        cmdpause = layout.our_offsets(pdb, 'CGameSprite')['m_nCommandPause'][0]
    else:
        chitin_game = CHITIN_GAME_ORIG
        cmdpause = CMDPAUSE_ORIG
        assert CMDPAUSE_ORIG == 0x5578
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x10)
    sprite = blk_alloc(0x5580)        # vptr at +0, m_nCommandPause +0x5578
    vtbl = blk_alloc(0x10)            # slot +4 only
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x100)   # pointer-only: GetDeny/GetObjectType stubbed,
                              # nothing dereferences into the CInfGame blob
                              # (0x3900 here would blow the 0x8000 bump area
                              # together with the 0x5580 sprite)

    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x10, [])
    off = ctx['off'][side]
    if side == 'orig':
        assert off['m_targetId'] == 4
        assert off['m_commandPause'] == 0xC
    m.set_this(off['m_targetId'], struct.pack('<i', inp['id']))
    m.set_this(off['m_commandPause'], struct.pack('<h', inp['pause']))
    m.uc.mem_write(vtbl + 4, struct.pack('<I', addrs['objtype_' + side]))
    m.uc.mem_write(sprite + 0, struct.pack('<I', vtbl))
    m.uc.mem_write(chitin + chitin_game, struct.pack('<I', game))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(sprite + cmdpause, b'\xA5\x5A')   # poisoned pre-state

    hit = {'writes': [(2, [sprite])], 'ret': 0}
    gs = {'name': 'CGameObjectArray::GetDeny', 'kind': 'code',
          'addr': addrs['getdeny_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16,
          'arg_masks': [0, None, 0xFF, None, None],
          'default': hit}
    if inp['share']:
        gs['rets'] = list(inp['share'])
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
