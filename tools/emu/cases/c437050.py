"""0x437050 CBaldurMessage::OnWeatherBroadcast(nMsgFrom, pData, dwSize)
-> BOOLEAN.

The client-side weather receiver (survey row 36; ours
src/CMessage.cpp:7175, evidence docs/evidence/437050.md) -- the
0x436610 shape again, but side-effect-free apart from one stubbed
call:

    CLIENT gate (same as OnRestAnnounce): [chitin+0x1032] != 0 AND
        [chitin+0x1033] != 1, else FALSE -- both byte reads REAL both
        sides (ours' accessors are the real out-of-line pure
        one-liners, no stubs, c4352a0 rule).
    payload: wWeatherFlags = word [pData + SPEC_MSG_HEADER_LENGTH].
        The exe reads the offset through the image global [0x85E670]
        (0x437068 mov ecx,[0x85e670] / 0x437074 mov dx,[ecx+eax],
        asserted == 3 live off the image so ours' literal 3 is the
        same read); ours uses the literal.  Reads only.
    dispatch: GetObjectGame inlined on the exe ([gbchitin+0x1c54] at
        0x43707d); ours calls its real one-liner (ours-only inline_ok
        stub retting the planted infgame, c436440 pattern).
    call: CWeather::SetCurrentWeather(pGameAreaMaster, wWeatherFlags)
        -- stubbed both sides (exe 0x556190 / ours map), receiver =
        [gbchitin+0x1c88] m_pEngineWorld + 0xF46 (m_weather, exe
        0x43708a/0x437091), args = [pGame+0x3812] m_pGameAreaMaster
        (exe 0x437084) and the payload word.  ALL stub args compared
        FULL (no masks): proves ours reads the same master field, the
        same payload offset, and dispatches at the same subobject
        offset.
    return TRUE (bails FALSE).  nMsgFrom/dwSize never read either
    side; no memory writes either side.

CWeather/CScreenWorld are read/stubbed only (case-side, allowed); no
source fix touches Bart's lane.

No CString, no watched lanes.  Layout asserted against ours' PDB per
side (guards 0x1032/0x1033, m_pObjectGame 0x1C54, m_pEngineWorld
0x1C88, m_pGameAreaMaster 0x3812, m_weather 0xF46); exe constants
frozen from the listing.

Expected verdicts: all five sets EQUAL -- no DIFF/ERROR tolerated.
"""

import struct
from pathlib import Path

# exe side: frozen offsets.  ours side: asserted live in build().
NET_REL = 0x952          # CChitin::cNetwork
GUARD_OPEN = 0x1032      # + CNetwork::m_bConnectionEstablished
GUARD_HOST = 0x1033      # + CNetwork::m_bIsHost
OBJGAME_REL = 0x1C54     # CBaldurChitin::m_pObjectGame
WORLD_REL = 0x1C88       # CBaldurChitin::m_pEngineWorld
MASTER_REL = 0x3812      # CInfGame::m_pGameAreaMaster
WEATHER_REL = 0xF46      # CScreenWorld::m_weather
HDRLEN = 0x85E670        # CNetwork::SPEC_MSG_HEADER_LENGTH (dword == 3)

CASE = {
    'name': 'CBaldurMessage::OnWeatherBroadcast',
    'short': 'OnWeatherBroadcast',
    'exe': 0x437050,
    'ours': ('map', '?OnWeatherBroadcast@CBaldurMessage@@QAEEHPAEI@Z'),
    'convention': 'thiscall',
    'this_class': 'CBaldurMessage',
    'this_size': 0x9C,
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    'image': [],
    'extra': {
        'gchitin': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'gbchitin': 0x8CF6DC,
        'gbchitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'objgame_ours': ('map',
                         '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'setw_ours': ('map',
                      '?SetCurrentWeather@CWeather@@QAEXPAVCGameArea@@G@Z'),
    },
}

CASE['extra']['setw'] = 0x556190    # CWeather::SetCurrentWeather(CGameArea*, WORD)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    pdb = Path(pe.path).with_suffix('.pdb')

    if side == 'ours':
        import layout
        net = layout.our_offsets(pdb, 'CNetwork')
        ch = layout.our_offsets(pdb, 'CChitin')
        bc = layout.our_offsets(pdb, 'CBaldurChitin')
        ig = layout.our_offsets(pdb, 'CInfGame')
        sw = layout.our_offsets(pdb, 'CScreenWorld')
        net_rel = ch['cNetwork'][0]
        assert net_rel == NET_REL
        assert net_rel + net['m_bConnectionEstablished'][0] == GUARD_OPEN
        assert net_rel + net['m_bIsHost'][0] == GUARD_HOST
        assert bc['m_pObjectGame'][0] == OBJGAME_REL
        assert bc['m_pEngineWorld'][0] == WORLD_REL
        assert ig['m_pGameAreaMaster'][0] == MASTER_REL
        assert sw['m_weather'][0] == WEATHER_REL

    BLK_PTR[0] = BLK_LO
    # ONE chitin blob for BOTH globals (CBaldurChitin IS-A CChitin,
    # c436b60/c436ef0 pattern); infgame for the inlined GetObjectGame
    # target and the m_pGameAreaMaster field; world covers m_weather's
    # 0x168-byte span; body spans the payload word at +3
    infgame = blk_alloc(0x4400)
    chitin = blk_alloc(0x1C90)
    world = blk_alloc(0x1100)
    area = blk_alloc(0x100)
    body = blk_alloc(0x10)
    msgblk = blk_alloc(4)
    idblk = blk_alloc(4)
    dszblk = blk_alloc(4)
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    m = Machine(side, pe, addrs['orig' if side == 'orig' else 'ours'],
                CASE['convention'], this, size,
                [('nMsgFrom', idblk, 4, 'val'),
                 ('pData', msgblk, 4, 'val'),
                 ('dwSize', dszblk, 4, 'val')])

    # -- plants -------------------------------------------------------------
    m.set_arg('nMsgFrom', 0, struct.pack('<i', inp['nmsgfrom']))
    m.set_arg('pData', 0, struct.pack('<I', body))
    m.set_arg('dwSize', 0, struct.pack('<I', inp['dwsize']))
    m.uc.mem_write(body + 3, struct.pack('<H', inp['weather']))
    m.uc.mem_write(a('gchitin'), struct.pack('<I', chitin))
    m.uc.mem_write(a('gbchitin'), struct.pack('<I', chitin))
    m.uc.mem_write(chitin + GUARD_OPEN, struct.pack('<B', inp['open']))
    m.uc.mem_write(chitin + GUARD_HOST, struct.pack('<B', inp['host']))
    m.uc.mem_write(chitin + OBJGAME_REL, struct.pack('<I', infgame))
    m.uc.mem_write(chitin + WORLD_REL, struct.pack('<I', world))
    m.uc.mem_write(infgame + MASTER_REL, struct.pack('<I', area))
    # context: the exe derives the payload offset from this image global
    # (0x437068); ours hardcodes the same value -- assert the mapped image
    # really holds 3 (c4361d0/c436b60 rule)
    if side == 'orig':
        assert m.uc.mem_read(HDRLEN, 4) == struct.pack('<I', 3)

    # -- stubs --------------------------------------------------------------
    # ours-only: the exe inlines the m_pObjectGame slot read (0x43707d),
    # ours calls its real one-liner -- ret the planted infgame so EVERY
    # call lands there ('default', not 'rets': no CSE across the real call)
    if side == 'ours':
        m.add_stub({'name': 'CBaldurChitin::GetObjectGame', 'kind': 'code',
                    'addr': a('objgame'), 'conv': 'thiscall', 'nargs': 0,
                    'pop': 0, 'arg_masks': [0],
                    'default': {'ret': infgame}, 'inline_ok': True})
    # SetCurrentWeather(pGameAreaMaster, wWeatherFlags): all stub args
    # compared FULL -- proves ours reads master from the same field and
    # the word from the same payload offset
    m.add_stub({'name': 'CWeather::SetCurrentWeather', 'kind': 'code',
                'addr': a('setw'), 'conv': 'thiscall', 'nargs': 2,
                'pop': 8, 'arg_masks': [None, None, None],
                'default': {'ret': 0}})
    return m


W = dict(open=1, host=0, nmsgfrom=1, dwsize=5, weather=0x1234)

SETS = {
    # session closed -> FALSE, no call
    'closed': dict(W, open=0),
    # hosting -> FALSE (client-side receiver)
    'not-host': dict(W, host=1),
    # plain flags word
    'w-1234': dict(W),
    # high bit set
    'w-8000': dict(W, weather=0x8000),
    # low-byte-only flags: catches a swapped/subword payload read
    'w-00ff': dict(W, weather=0x00FF),
}
