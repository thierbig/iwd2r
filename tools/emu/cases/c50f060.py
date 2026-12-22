"""0x50F060 CMessageStartFollow::Run().

    do {
        rc = GetDeny(m_targetId, THREAD_ASYNCH, &pSprite, INFINITE);
    } while (rc == SHARED || rc == DENIED);
    if (rc == SUCCESS) {
        if (pSprite->GetObjectType() == 0x31) {   // TYPE_SPRITE, vtable byte 4
            pSprite->m_followStart = 1;           // exe: local_4[0x1532] = 1
        }
        ReleaseDeny(m_targetId, THREAD_ASYNCH, INFINITE);
    }

Evidence 50F060.md.  Chassis is c50b3a0 (CMessageSpriteDeath::Run,
committed EQUAL): fake vtable blob for the denied object, GetDeny
rets-scripted through the SHARED/DENIED arms, live .data enum probes
both sides (SUCCESS=0, SHARED=4, DENIED=5, THREAD_ASYNCH=0) plus
ours' TYPE_SPRITE static (probed == 0x31; the exe compares the
immediate 0x31), inline_ok chitin walk stubs on ours.

The Death Run's effect/CSound construction is gone -- the whole body
is the deny walk, the type gate, the m_followStart store, ReleaseDeny.
The m_followStart store lands IN the fake pobj blob, so it IS
observable in the kept-writes/final-state compare: the exe writes its
0x1532th int (0x1532*4 = 0x54C8), ours writes its own m_followStart
(header comment 0x54C8, src/CGameSprite.h:1078) -- equal offsets are
what the case proves, no ours-side literal is pinned; an ours-side
live layout assert only checks the blob covers the member.  Blob
0x54D0 bytes (exe constant 0x54C8 + 8), seeded via preseed_heap: the
32KB blk arena is too small for it next to the chitin/game blobs, and
heap writes ARE recorded ('heap', off, size, val) and compared
(machine.py _rec_write / keep()); the seed content is just the fake
vtable pointer, zeros elsewhere, and preseed runs before heap_init is
snapshotted so only the Run-time store shows up in the compare.

this is 0xC (CMessage head only -- CMessageStartFollow adds no
members, src/CMessage.h).  Returns 'void'.
"""

import struct
from pathlib import Path

GAME_ARRAY_ORIG = 0x372C   # embedded CGameObjectArray (exe constant)
TYPE_SPRITE = 0x31
THIS_SIZE = 0xC
POBJ_SIZE = 0x54D0         # exe m_followStart 0x54C8 + 8

CASE = {
    'name': 'CMessageStartFollow::Run',
    'short': 'CMessageStartFollow::Run',
    'exe': 0x50F060,
    'ours': 'CMessageStartFollow::Run',
    'convention': 'thiscall',
    'this_class': 'CMessageStartFollow',
    'this_size': THIS_SIZE,
    'members': ('m_targetId',),
    'field_mapped': True,
    'extra': {'chitin_orig': 0x8CF6DC,
              'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'getdeny_orig': 0x599C70,
              'getdeny_ours': ('map',
                               '?GetDeny@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
              'releasedeny_orig': 0x59A010,
              'releasedeny_ours': ('map',
                                   '?ReleaseDeny@CGameObjectArray@@QAEEHEI@Z'),
              'success_orig': 0x85186C,
              'success_ours': ('map', '?SUCCESS@CGameObjectArray@@2EB'),
              'shared_orig': 0x851870,
              'shared_ours': ('map', '?SHARED@CGameObjectArray@@2EB'),
              'denied_orig': 0x851871,
              'denied_ours': ('map', '?DENIED@CGameObjectArray@@2EB'),
              'asynch_orig': 0x851873,
              'asynch_ours': ('map', '?THREAD_ASYNCH@CGameObjectArray@@2EB'),
              'typesprite_ours': ('map', '?TYPE_SPRITE@CGameObject@@2EB'),
              'getobj_ours': ('map',
                              '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
              'getarr_ours': ('map',
                              '?GetObjectArray@CInfGame@@QAEPAVCGameObjectArray@@XZ')},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        chitin_game = layout.our_offsets(
            pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        game_array = layout.our_offsets(
            pdb, 'CInfGame')['m_cObjectArray'][0]
        game_side = GAME_ARRAY_ORIG - game_array
    else:
        chitin_game, game_array = 0x1C54, GAME_ARRAY_ORIG
        game_side = 0
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(THIS_SIZE)
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x3730)
    vt = blk_alloc(0x80)                    # fake vtable
    vt_gotype = blk_alloc(0x10)             # GetObjectType slot body
    game_side += game
    m = Machine(side, pe, addrs[side], 'thiscall', this, THIS_SIZE, [])
    pobj = m.preseed_heap(POBJ_SIZE, struct.pack('<I', vt), 0)
    m.set_this(off(ctx, side, 'm_targetId'),
               struct.pack('<I', inp['targetId'] & 0xFFFFFFFF))
    m.uc.mem_write(chitin + chitin_game, struct.pack('<I', game_side))
    m.uc.mem_write(game_side + GAME_ARRAY_ORIG, struct.pack('<I', 0))
    m.uc.mem_write(vt + 4, struct.pack('<I', vt_gotype))   # slot 1: vtbl+4
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))

    gd = {'name': 'CGameObjectArray::GetDeny', 'kind': 'code',
          'addr': addrs['getdeny_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16,
          'default': {'writes': [(2, [pobj])], 'ret': 0},
          # masks per c42dcf0: threadNum / ppObject -- exe &stack-local vs
          # ours arg-home garbage
          'arg_masks': [None, None, 0, 0, None]}
    if inp.get('deny'):
        gd['rets'] = list(inp['deny'])     # scripted: SHARED/DENIED arms
    m.add_stub(gd)
    m.add_stub({'name': 'CGameObjectArray::ReleaseDeny', 'kind': 'code',
                'addr': addrs['releasedeny_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0},
                'arg_masks': [None] * 4})
    m.add_stub({'name': 'CGameObject::GetObjectType', 'kind': 'code',
                'addr': vt_gotype, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': inp['otype']}})
    if side == 'ours':
        m.add_stub({'name': 'CBaldurChitin::GetObjectGame', 'kind': 'code',
                    'addr': addrs['getobj_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': game_side}})
        m.add_stub({'name': 'CInfGame::GetObjectArray', 'kind': 'code',
                    'addr': addrs['getarr_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': game_side + game_array}})
        # blob-coverage check only (no ours-side literal in the fixture):
        # the store offset itself is whatever ours' PDB says, and the
        # kept-writes compare is what proves it matches the exe's 0x54C8.
        fs_off = layout.our_offsets(pdb, 'CGameSprite')['m_followStart'][0]
        assert fs_off + 4 <= POBJ_SIZE, ('ours', 'm_followStart', hex(fs_off))
    # live asserts: enum constants read from each side's own .data; ours
    # compares TYPE_SPRITE against its static byte, the exe against the
    # immediate 0x31
    for nm, want in (('success', 0), ('shared', 4), ('denied', 5),
                     ('asynch', 0)):
        got = bytes(m.uc.mem_read(addrs[nm + '_' + side], 1))
        assert got == bytes([want]), (side, nm, got.hex())
    if side == 'ours':
        got = bytes(m.uc.mem_read(addrs['typesprite_ours'], 1))
        assert got == bytes([TYPE_SPRITE]), ('ours', 'typesprite', got.hex())
    return m


def off(ctx, side, name):
    return ctx['off'][side][name]


SETS = {
    # hit + TYPE_SPRITE: m_followStart := 1, ReleaseDeny once
    'set1-hit-sprite': dict(targetId=0x1234, otype=TYPE_SPRITE, deny=[]),
    # hit + wrong type (not TYPE_SPRITE): no store, ReleaseDeny still runs
    'set2-wrong-type': dict(targetId=0x1234, otype=0x20, deny=[]),
    # DENIED arm then hit
    'set3-retry-denied': dict(targetId=-2, otype=TYPE_SPRITE, deny=[5, 0]),
    # SHARED then DENIED then hit
    'set4-retry-both': dict(targetId=0x55, otype=TYPE_SPRITE, deny=[4, 5, 0]),
    # miss (rc 2): no GetObjectType, no store, no ReleaseDeny
    'set5-miss': dict(targetId=0, otype=TYPE_SPRITE, deny=[2]),
    # hit, zero target id on the deny args
    'set6-zero-id': dict(targetId=0x99, otype=TYPE_SPRITE, deny=[]),
}
