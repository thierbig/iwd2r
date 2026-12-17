"""0x516910 CMessage117::MarshalMessage(this, BYTE** pData,
DWORD* dwSize) -- __thiscall ret 8, vtable slot +0x10.

Evidence docs/evidence/516910.md; read from the vanilla disassembly
(0x516910-0x516A80).

Shape: null asserts (UtilAssert 0x780C00), then GetShare(m_targetId
[+4]) through g_pBaldurChitin -> m_pObjectGame -> m_cObjectArray
(0x599A50), retrying SHARED/DENIED; anything but SUCCESS stores
*dwSize = 0 and returns.  On a hit the shared object's remote PLAYER_ID
(+0x62) and object id (+0x66) are read, ReleaseShare 0x599E70,
*dwSize = 0x24 (the exe re-asserts a STATICBUFFERSIZE gate ds:0x8ABE0C
>= 0x24 which the real image passes and VC7 eliminated on our side --
dead both ways), then the 36-byte wire with inline mov stores on BOTH
sides (no memcpy): remotePlayerID, remoteObjectID, GetResRef of
m_sourceRes [+0xC] -> [+8]/[+0xC], GetResRef of m_spellRes [+0x14] ->
[+0x10]/[+0x14], level [+0x1C], m_target.x/.y [+0x20]/[+0x24], and a
final assert *dwSize == 0x24.

GetShare/ReleaseShare are stubbed at their REAL addresses on both
sides (the chitin seam of c5154e0); GetResRef (exe 0x78AA20, ours'
ILT-thunked 0x6EE0A0) and ours' GetObjectGame/GetObjectArray accessors
run REAL -- all leaves, invisible to both call lists, so the exe's
inlined accessor chain and ours' call chain need no reconciliation.
The message members are planted through ctx['off'] per side (exe
offsets parsed from src/CMessage.h, ours from the build PDB).

Fixture: this 0x28 with m_targetId + the two 8-byte resref names
planted, [pData] -> the wire buffer, *dwSize sentinel 0xEEEEEEEE,
chitin global -> +0x1C54 -> one game base carved per side on the
cObjectArray offset (exe +0x372C, ours' CInfGame tail sits 0x30 lower
-- receivers masked), and the shared object block (+0x62/+0x66).

MEASURED (oracle emu, 2026-12-17, fresh x86 RelWithDebInfo link of
this tree): 4/4 EQUAL(layout) -- identical store sequences on the hit,
retry, extreme and miss sets; the inline mov wire stores really do
match granularity on both sides.
"""

import struct
from pathlib import Path

# exe side: frozen binary constants (c5154e0 seam).
CHITIN_GAME_ORIG = 0x1C54   # -> CInfGame*
GAME_ARRAY_ORIG = 0x372C    # embedded CGameObjectArray (exe constant)
POBJ_PLAYER = {'orig': 0x62, 'ours': 0x62}
POBJ_OBJECT = {'orig': 0x66, 'ours': 0x66}
WIRE_SIZE = 0x24

CASE = {
    'name': 'CMessage117::MarshalMessage',
    'short': 'msg117 marshal',
    'exe': 0x516910,
    'ours': ('map', '?MarshalMessage@CMessage117@@UAEXPAPAEPAI@Z'),
    'convention': 'thiscall',
    'this_class': 'CMessage117',
    'this_size': 0x28,
    'members': ('m_targetId', 'm_sourceRes', 'm_spellRes', 'm_level',
                'm_target'),
    'field_mapped': True,
    'extra': {'chitin_orig': 0x8CF6DC,
              'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'getshare_orig': 0x599A50,
              'getshare_ours': ('map',
                                '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
              'releaseshare_orig': 0x599E70,
              'releaseshare_ours': ('map',
                                    '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
              'assert_orig': 0x780C00,
              'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z')},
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
        game_shift = GAME_ARRAY_ORIG - game_array
    else:
        chitin_game = CHITIN_GAME_ORIG
        game_shift = 0
    off = ctx['off'][side]
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    ppdata = blk_alloc(8 + WIRE_SIZE)
    dwsize = blk_alloc(4)
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x3900)                # one base, carved per side
    pobj = blk_alloc(0x78)
    game_side = game + game_shift
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('ppData', ppdata, 8 + WIRE_SIZE, 'ref'),
                 ('dwSize', dwsize, 4, 'ref')])
    m.set_this(0, b'\x00' * size)
    m.set_this(off['m_targetId'], struct.pack('<i', inp['targetId']))
    m.set_this(off['m_sourceRes'], inp['sourceRes'])
    m.set_this(off['m_spellRes'], inp['spellRes'])
    m.set_this(off['m_level'],
               struct.pack('<I', inp['level'] & 0xFFFFFFFF))
    m.set_this(off['m_target'],
               struct.pack('<ii', inp['x'], inp['y']))
    m.uc.mem_write(ppdata, struct.pack('<I', ppdata + 8))
    m.uc.mem_write(dwsize, struct.pack('<I', 0xEEEEEEEE))
    m.uc.mem_write(chitin + chitin_game, struct.pack('<I', game_side))
    m.uc.mem_write(pobj + POBJ_PLAYER[side],
                   struct.pack('<I', inp['playerId'] & 0xFFFFFFFF))
    m.uc.mem_write(pobj + POBJ_OBJECT[side],
                   struct.pack('<I', inp['objectId'] & 0xFFFFFFFF))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))

    gs = {'name': 'CGameObjectArray::GetShare', 'kind': 'code',
          'addr': addrs['getshare_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16,
          'default': ({'writes': [(2, [pobj])], 'ret': 0}
                      if inp['hit'] else {'ret': 2}),
          'arg_masks': [None, None, 0xFF, None, None]}   # BYTE flag (arg 1)
    if inp.get('retry'):
        gs['rets'] = [5]                      # DENIED once, then the default
    m.add_stub(gs)
    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['releaseshare_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0},
                'arg_masks': [None, None, 0xFF, None]})   # BYTE flag (arg 1)
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True,
                'arg_masks': [0, 0, 0, 0]})
    return m


SETS = {
    # straight hit: wire written, *dwSize = 0x24, ReleaseShare runs
    's1-hit': dict(targetId=0x1234, playerId=0xAAAA0001, objectId=0x3333,
                   hit=True, retry=False,
                   sourceRes=b'blunord1', spellRes=b'melfspl1',
                   level=5, x=100, y=200),
    # DENIED once at GetShare, then through
    's2-retry': dict(targetId=-2, playerId=0x7FFFFFFF, objectId=-1,
                     hit=True, retry=True,
                     sourceRes=b'blunord1', spellRes=b'melfspl1',
                     level=9, x=-5, y=-10),
    # dword extremes on every wire scalar
    's3-extreme': dict(targetId=0x7FFFFFFF, playerId=-0x80000000,
                       objectId=-700, hit=True, retry=False,
                       sourceRes=b'blunord1', spellRes=b'melfspl1',
                       level=0xFFFFFFFF, x=-0x80000000, y=0x7FFFFFFF),
    # GetShare miss: *dwSize = 0 early-out, no wire, no release
    's4-miss': dict(targetId=0x99, playerId=0xBEEF, objectId=0x11,
                    hit=False, retry=False,
                    sourceRes=b'blunord1', spellRes=b'melfspl1',
                    level=1, x=2, y=3),
}
