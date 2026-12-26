"""0x5062C0 CMessageSetDialogWait::Run -- emulator case.

Shape (exe 0x5062C0, evidence 5062C0.md; ours CMessageSetDialogWait::Run
src/CMessage.cpp): the c505660 Run shape with two dword stores.

    do { do { rc = GetDeny(m_targetId, 0, &pSprite, INFINITE); }
    while (rc == SHARED); } while (rc == DENIED);   -- 0 = THREAD_ASYNCH
    if (rc == SUCCESS) {
        if (pSprite->GetObjectType() == TYPE_SPRITE)   -- vtable +4, '1'
            pSprite->m_dialogWait = m_wait;            -- LONG  +0x7122
            pSprite->m_dialogWaitTarget = m_waitTarget; -- LONG +0x7126
        ReleaseDeny(m_targetId, 0, INFINITE);
    }

The decompiler writes `*(int *)((int)local_4 + 0x7122)` -- explicit int
cast, unscaled BYTE offsets; src/CGameSprite.h 1172-1173 confirm
/* 7122 */ LONG m_dialogWait, /* 7126 */ LONG m_dialogWaitTarget.

Far-field fixture (c505b60 technique): the sprite blob is its vptr span
only; the stores at +0x7122/+0x7126 land in mapped scratch above the
machine.py 0x8000 bump cursor -- a full 0x7130 blob together with the
chitin blob would blow the 0x8000 block-area assert.  Both sides poison
the same addresses, so the verdict still compares the real stores via
ours' live CGameSprite layout offsets (never pinned).

Ours runs CBaldurChitin::GetObjectGame + CInfGame::GetObjectArray for
real; game blob pointer-only (c5058e0 precedent).

SETS cover:
  success      GetDeny SUCCESS first try, type 0x31: both LONGs written,
               ReleaseDeny runs.
  not-sprite   type 0x20: poison preserved, ReleaseDeny still runs.
  retry        SHARED(4) -> DENIED(5) -> SUCCESS: the --verbose flip set.
  deny-fail    DELETED(2): no writes, NO ReleaseDeny.
  zeros        both fields 0 boundary.
  fullwidth    id -1, wait -2, target -3 (0xFFFFFFFE/0xFFFFFFFD stores).
"""
import struct
from pathlib import Path

CHITIN_GAME_ORIG = 0x1C54     # exe [chitin+0x1c54] = CInfGame*
DLGWAIT_ORIG = 0x7122         # exe CGameSprite m_dialogWait (evidence asm)
DLGTGT_ORIG = 0x7126          # exe CGameSprite m_dialogWaitTarget

CASE = {
    'name': 'CMessageSetDialogWait::Run',
    'short': 'SetDialogWait::Run',
    'exe': 0x5062C0,
    'ours': 'CMessageSetDialogWait::Run',
    'convention': 'thiscall',
    'this_class': 'CMessageSetDialogWait',
    'this_size': 0x14,
    'members': ('m_targetId', 'm_wait', 'm_waitTarget'),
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

W = dict(id=0x1234, sprite_type=0x31, share=(),
         wait=7, target=0x99)

SETS = {
    'success': dict(W),
    # type 0x20 != TYPE_SPRITE(0x31): both fields keep their poison
    'not-sprite': dict(W, sprite_type=0x20),
    # SHARED(4) -> DENIED(5) -> default SUCCESS: three GetDeny calls
    'retry': dict(W, share=(4, 5)),
    # DELETED(2): epilogue only -- no writes, NO ReleaseDeny
    'deny-fail': dict(W, share=(2,)),
    # boundary: zero values still stored
    'zeros': dict(W, wait=0, target=0),
    # negative id and negative LONG stores
    'fullwidth': dict(W, id=-1, wait=-2, target=-3),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        chitin_game = layout.our_offsets(
            pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        offs = layout.our_offsets(pdb, 'CGameSprite')
        dlgwait = offs['m_dialogWait'][0]
        dlgtgt = offs['m_dialogWaitTarget'][0]
    else:
        chitin_game = CHITIN_GAME_ORIG
        dlgwait = DLGWAIT_ORIG
        dlgtgt = DLGTGT_ORIG
        assert DLGWAIT_ORIG == 0x7122
        assert DLGTGT_ORIG == 0x7126
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x14)
    sprite = blk_alloc(0x10)          # vptr span only -- far-field fixture
    vtbl = blk_alloc(0x10)            # slot +4 only
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x100)   # pointer-only: GetDeny/GetObjectType stubbed,
                              # nothing dereferences into the CInfGame blob
    for far in (sprite + dlgwait, sprite + dlgtgt):
        # the two LONG stores land above the bump cursor, inside the
        # mapped 0x10000 scratch window (c505b60 pattern)
        assert BLK_PTR[0] <= far < BLK_LO + 0x10000

    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x14, [])
    off = ctx['off'][side]
    if side == 'orig':
        assert off['m_targetId'] == 4
        assert off['m_wait'] == 0xC
        assert off['m_waitTarget'] == 0x10
    m.set_this(off['m_targetId'], struct.pack('<i', inp['id']))
    m.set_this(off['m_wait'], struct.pack('<i', inp['wait']))
    m.set_this(off['m_waitTarget'], struct.pack('<i', inp['target']))
    m.uc.mem_write(vtbl + 4, struct.pack('<I', addrs['objtype_' + side]))
    m.uc.mem_write(sprite + 0, struct.pack('<I', vtbl))
    m.uc.mem_write(chitin + chitin_game, struct.pack('<I', game))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(sprite + dlgwait, b'\x99\x99\x99\x99')
    m.uc.mem_write(sprite + dlgtgt, b'\x66\x66\x66\x66')   # poisoned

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
