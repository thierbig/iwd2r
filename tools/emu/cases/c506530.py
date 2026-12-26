"""0x506530 CMessageSetDirection::Run emu case.

c5058e0 shape (SetCommandPause::Run); the field store becomes a call:

    do { do { rc = GetDeny(m_targetId, THREAD_ASYNCH, &pSprite, INFINITE); }
    while (rc == SHARED); } while (rc == DENIED);      -- GetDeny 0x599C70
    if (rc == SUCCESS) {
        if (pSprite->GetObjectType() == TYPE_SPRITE)   -- vtable slot +4,
            exe compares '1' = 0x31 (TYPE_SPRITE = 49)
            pSprite->SetDirection(m_face);             -- exe DIRECT call
            0x706B40 (non-virtual), arg = &m_face = this+0xC
            (Ghidra: SetDirection(in_ECX + 3))
        ReleaseDeny(m_targetId, THREAD_ASYNCH, INFINITE);  -- 0x59A010
    }                                                  -- 'void' return.

SetDirection is stubbed BOTH sides (exe 0x706B40; ours
?SetDirection@CGameSprite@@QAEXABVCPoint@@@Z, the const CPoint&
overload, non-virtual direct call in our build too): thiscall nargs 1,
pop 4, ret 3 -- the stub-call arg (this+0xC, unmasked) and the ret
prove the call happened; the face pair itself is seeded per set and
compared as member final state.  Sprite blob is vptr-only (nothing
writes into the sprite; no far fields needed).  game blob 0x100
pointer-only as in c5058e0.

Ours runs CBaldurChitin::GetObjectGame + CInfGame::GetObjectArray for
real (c502570/c509b80/c505660 pattern).

SETS cover:
  success      GetDeny SUCCESS first try, type 0x31: SetDirection runs,
               ReleaseDeny runs.
  not-sprite   type 0x20: NO SetDirection, ReleaseDeny still runs.
  retry        SHARED(4) -> DENIED(5) -> SUCCESS: three GetDeny calls,
               one SetDirection, one ReleaseDeny.
  deny-fail    DELETED(2): no SetDirection, NO ReleaseDeny.
  edges        id -1, zero face pair, hit type.
  face-edges   LONG floor/ceiling face pair (-0x80000000, 0x7FFFFFFF).
"""
import struct
from pathlib import Path

from layout import our_offsets

CHITIN_GAME_ORIG = 0x1C54     # exe [chitin+0x1c54] = CInfGame*
SETDIRECTION_ORIG = 0x706B40  # exe CGameSprite::SetDirection(const CPoint&)

CASE = {
    'name': 'CMessageSetDirection::Run',
    'short': 'SetDirection::Run',
    'exe': 0x506530,
    'ours': 'CMessageSetDirection::Run',
    'convention': 'thiscall',
    'this_class': 'CMessageSetDirection',
    'this_size': 0x14,
    'members': ('m_targetId', 'm_face'),
    'field_mapped': False,   # offsets asserted/read per side below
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
              'objtype_ours': ('map', '?GetObjectType@CGameObject@@UAEEXZ'),
              'setdir_orig': SETDIRECTION_ORIG,
              'setdir_ours': ('map',
                              '?SetDirection@CGameSprite@@QAEXABVCPoint@@@Z')},
    'returns': 'void',
}

SETS = {
    'success': dict(id=0x1234, face=(0x1234, -7), sprite_type=0x31,
                    share=()),
    # type 0x20 != TYPE_SPRITE(0x31): no SetDirection, ReleaseDeny
    'not-sprite': dict(id=0x1234, face=(5, 6), sprite_type=0x20,
                       share=()),
    # SHARED(4) -> DENIED(5) -> default SUCCESS: three GetDeny calls
    'retry': dict(id=0x1234, face=(1, -2), sprite_type=0x31,
                  share=(4, 5)),
    # DELETED(2): epilogue only -- no SetDirection, NO ReleaseDeny
    'deny-fail': dict(id=0x1234, face=(7, 8), sprite_type=0x31,
                      share=(2,)),
    # boundaries: id -1, zero face pair, hit type
    'edges': dict(id=-1, face=(0, 0), sprite_type=0x31, share=()),
    # LONG floor/ceiling face pair
    'face-edges': dict(id=0x42, face=(-0x80000000, 0x7FFFFFFF),
                       sprite_type=0x31, share=()),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    if side == 'ours':
        pdb = Path(pe.path).with_suffix('.pdb')
        chitin_game = our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        o_face = our_offsets(pdb, 'CMessageSetDirection')['m_face'][0]
        o_target = our_offsets(
            pdb, 'CMessageSetDirection')['m_targetId'][0]
    else:
        chitin_game = CHITIN_GAME_ORIG
        o_target, o_face = 0x4, 0xC
        assert (o_target, o_face) == (0x4, 0xC)
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x14)
    sprite = blk_alloc(0x10)          # vptr only: SetDirection stubbed
    vtbl = blk_alloc(0x10)            # slot +4 only
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x100)           # pointer-only: GetDeny/GetObjectType
                                      # stubbed, nothing dereferences in
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x14, [])
    m.set_this(o_target, struct.pack('<i', inp['id']))
    m.set_this(o_face, struct.pack('<ii', *inp['face']))
    m.uc.mem_write(vtbl + 4, struct.pack('<I', addrs['objtype_' + side]))
    m.uc.mem_write(sprite + 0, struct.pack('<I', vtbl))
    m.uc.mem_write(chitin + chitin_game, struct.pack('<I', game))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))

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
    # exe direct call 0x706B40, ours direct call: arg0 = &m_face
    # (this+0xC), unmasked so the pointer proves what was passed
    m.add_stub({'name': 'CGameSprite::SetDirection', 'kind': 'code',
                'addr': addrs['setdir_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'default': {'ret': 3}})
    return m
