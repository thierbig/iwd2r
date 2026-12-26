"""0x515950 CMessage107::MarshalMessage(this, BYTE** pData, DWORD* dwSize)
-- __thiscall ret 8.

Evidence docs/evidence/515950.md; read from the vanilla disassembly
(0x515950-0x515A80).

Shape (c514d40's GetShare family, minus the sub-message walk):
GetShare(m_targetId [+4]) through g_pBaldurChitin -> m_pObjectGame ->
m_cObjectArray (0x599A50), retrying SHARED/DENIED; anything but SUCCESS
stores *dwSize = 0 and returns with no wire and no release.  On a hit:
remote PLAYER_ID (+0x62) and object id (+0x66) off the shared object,
ReleaseShare 0x599E70, then *dwSize = 9 (OVERWRITE -- the e3eaa558e fix;
ours carried CMessage120's 13-byte sum), the STATICBUFFERSIZE gate
(UtilAssert 0x780C00, never fires -- 9 sits under the 0x4000 image
constant), and the wire: [0..3] remotePlayerID, [4..7] remoteObjectID,
BYTE [8] field_C (this+0xC).  The final *dwSize != 9 assert (0x515A46)
is dead both sides.

The exe reads the shared object's fields straight off +0x62/+0x66
(inlined accessors); ours resolves m_remotePlayerID/m_remoteObjectID
live from the build's PDB in build().  Ours-only stub: the imported
memcpy (vanilla writes the 9 wire bytes with inline movs) -- inline_ok,
codegen.

Fixture: the chitin seam of c4f8470/c514d40 (chitin pointer parked just
inside the game block, GetShare/ReleaseShare mask their receiver, each
side's own array address), one pobj blob with both remote ids, *dwSize
seeded 0xEEEEEEEE so the final value must be proven by a store, this
seeded 0x66s.  The GetShare-stack-slot quirk (out-param aliases the
caller's first stack arg slot) is modeled by the stub's slot-2 write,
both sides.

MEASURED (build e3eaa558e, 2026-12-22): 3/3 EQUAL(layout).
"""

import struct
from pathlib import Path

# exe side: frozen binary constants (c4f8470 seam).
CHITIN_GAME_ORIG = 0x1C54   # -> CInfGame*
GAME_ARRAY_ORIG = 0x372C    # embedded CGameObjectArray (exe constant)
POBJ_PLAYER_ORIG = 0x62     # CGameObject::m_remotePlayerID (exe)
POBJ_OBJECT_ORIG = 0x66     # CGameObject::m_remoteObjectID (exe)
WIRE_SIZE = 9

CASE = {
    'name': 'CMessage107::MarshalMessage',
    'short': 'CMessage107::Marshal',
    'exe': 0x515950,
    'ours': 'CMessage107::MarshalMessage',
    'convention': 'thiscall',
    'this_class': 'CMessage107',
    'this_size': 0x10,
    'members': ('m_targetId', 'm_sourceId', 'field_C'),
    'field_mapped': True,
    'extra': {'chitin_orig': 0x8CF6DC,
              'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'getshare_orig': 0x599A50,
              'getshare_ours': ('map',
                                '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
              'releaseshare_orig': 0x599E70,
              'releaseshare_ours': ('map',
                                    '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
              'memcpyiat_ours': ('import', 'memcpy'),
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
        pobj_player = layout.our_offsets(
            pdb, 'CGameObject')['m_remotePlayerID'][0]
        pobj_object = layout.our_offsets(
            pdb, 'CGameObject')['m_remoteObjectID'][0]
    else:
        chitin_game = CHITIN_GAME_ORIG
        game_array = GAME_ARRAY_ORIG
        game_shift = 0
        pobj_player, pobj_object = POBJ_PLAYER_ORIG, POBJ_OBJECT_ORIG
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x10)
    ppdata = blk_alloc(8 + WIRE_SIZE)
    dwsize = blk_alloc(4)
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x3900)                # one base, carved per side
    pobj = blk_alloc(0x78)
    game_side = game + game_shift
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x10,
                [('ppData', ppdata, 8 + WIRE_SIZE, 'ref'),
                 ('dwSize', dwsize, 4, 'ref')])
    m.set_this(0, b'\x66' * 0x10)
    m.set_this(ctx['off'][side]['m_targetId'],
               struct.pack('<i', inp['targetId']))
    m.set_this(ctx['off'][side]['m_sourceId'],
               struct.pack('<I', inp['sourceId']))
    m.set_this(ctx['off'][side]['field_C'], struct.pack('<B', inp['flag']))
    m.uc.mem_write(ppdata, struct.pack('<I', ppdata + 8))
    m.uc.mem_write(dwsize, struct.pack('<I', 0xEEEEEEEE))
    m.uc.mem_write(chitin + chitin_game, struct.pack('<I', game_side))
    m.uc.mem_write(pobj + pobj_player, struct.pack('<I', inp['remotePlayer']))
    m.uc.mem_write(pobj + pobj_object, struct.pack('<i', inp['remoteObject']))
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
    if side == 'ours':
        # vanilla writes the 9 wire bytes with inline movs; ours memcpy IAT
        m.add_stub({'name': 'memcpy', 'kind': 'iat',
                    'addr': addrs['memcpyiat_ours'],
                    'conv': 'cdecl', 'nargs': 3, 'pop': 0,
                    'action': 'copy', 'inline_ok': True})
    return m


SETS = {
    # hit first try: full wire, *dwSize = 9
    's1-hit': dict(targetId=0x1234, sourceId=0xAAAA, flag=1,
                   remotePlayer=0x5555, remoteObject=0x3333,
                   hit=True, retry=False),
    # DENIED once at GetShare then through
    's2-hit-retry': dict(targetId=-2, sourceId=0x7FFFFFFF, flag=0,
                         remotePlayer=1, remoteObject=-1,
                         hit=True, retry=True),
    # GetShare miss: *dwSize = 0 early-out, no wire, no release
    's3-miss': dict(targetId=0x99, sourceId=0xBEEF, flag=0xEE,
                    remotePlayer=0x5555, remoteObject=0x3333,
                    hit=False, retry=False),
}
