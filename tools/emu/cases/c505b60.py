"""0x505B60 CMessageSetCurrentActionId::Run -- emulator case.

c5058E0 shape (SetCommandPause::Run) with the far field: GetDeny dance
(0x599C70, retry 4/5), TYPE_SPRITE vtable gate ('1' = 0x31; ours hooks
its real GetObjectType, exe anchor 0x599A50 mapped-but-never-run --
c509b80 pattern), then

    pSprite->m_currentActionId = m_actionId;   -- SHORT at sprite +0x7296

(exe 0x505B60 listing: `*(short*)((int)local_4 + 0x7296)` -- the int
cast makes 0x7296 a BYTE offset, unlike SetCommandPause's scaled
`local_4 + 0x155e`; src/CGameSprite.h: `/* 7296 */ SHORT
m_currentActionId`), then ReleaseDeny (0x59A010) on SUCCESS only.

The 0x7296 field offset would make the sprite blob 0x7298 bytes and
blow the 0x8000 blk_alloc bump assert together with the chitin blob.
The block region is mapped 0x10000 wide and the SENT names are labels,
not reservations, so the sprite blob stays small (vptr span) and the
field lands in mapped scratch above the bump -- asserted in build().
identical bump order both sides keeps the addresses comparable.

Ours runs CBaldurChitin::GetObjectGame + CInfGame::GetObjectArray for
real: chitin global <- chitin blob, [chitin+m_pObjectGame] <- game blob
(exe +0x1C54, ours live); game pointer-only (GetDeny/GetObjectType
stubbed, nothing dereferences into it).

Sets: success, not-sprite (no write), retry (4->5->default SUCCESS),
deny-fail (rc=2: no write, NO ReleaseDeny), edges (id -1, action 0),
action-neg (SHORT 0xFFFE store).
"""
import struct
from pathlib import Path

CHITIN_GAME_ORIG = 0x1C54      # exe [chitin+0x1c54] = CInfGame*
CURACTION_ORIG = 0x7296        # exe 0x505b60: (int)local_4 + 0x7296, BYTEs

CASE = {
    'name': 'CMessageSetCurrentActionId::Run',
    'short': 'SetCurrentActionId::Run',
    'exe': 0x505B60,
    'ours': 'CMessageSetCurrentActionId::Run',
    'convention': 'thiscall',
    'this_class': 'CMessageSetCurrentActionId',
    'this_size': 0x10,
    'members': ('m_targetId', 'm_actionId'),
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

W = dict(id=0x1234, action=7, sprite_type=0x31, share=())

SETS = {
    'success': dict(W),
    # type 0x20 != TYPE_SPRITE(0x31): no m_currentActionId write, ReleaseDeny
    'not-sprite': dict(W, sprite_type=0x20),
    # SHARED(4) -> DENIED(5) -> default SUCCESS: three GetDeny calls
    'retry': dict(W, share=(4, 5)),
    # DELETED(2): epilogue only -- no write, NO ReleaseDeny
    'deny-fail': dict(W, share=(2,)),
    # boundaries: id -1, actionId 0, hit type
    'edges': dict(W, id=-1, action=0),
    # negative SHORT store 0xFFFE
    'action-neg': dict(W, action=-2),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        chitin_game = layout.our_offsets(
            pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        curaction = layout.our_offsets(
            pdb, 'CGameSprite')['m_currentActionId'][0]
    else:
        chitin_game = CHITIN_GAME_ORIG
        curaction = CURACTION_ORIG
        assert CURACTION_ORIG == 0x7296
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x10)
    # sprite blob spans the vptr only; the +0x7296 field lands in mapped
    # scratch above the bump (see module docstring).
    sprite = blk_alloc(0x10)
    vtbl = blk_alloc(0x10)            # slot +4 only
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x100)           # pointer-only
    field = sprite + curaction
    assert BLK_PTR[0] <= field < BLK_LO + 0x10000, hex(field)

    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x10, [])
    off = ctx['off'][side]
    if side == 'orig':
        assert off['m_targetId'] == 4
        assert off['m_actionId'] == 0xC
    m.set_this(off['m_targetId'], struct.pack('<i', inp['id']))
    m.set_this(off['m_actionId'], struct.pack('<h', inp['action']))
    m.uc.mem_write(vtbl + 4, struct.pack('<I', addrs['objtype_' + side]))
    m.uc.mem_write(sprite + 0, struct.pack('<I', vtbl))
    m.uc.mem_write(chitin + chitin_game, struct.pack('<I', game))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(field, b'\xA5\x5A')               # poisoned pre-state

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
