"""0x548FD0 CSearchRequest::CSearchRequest(void) -> this -- the default ctor.

Vanilla (0x548FD0-0x549109): zeroes the scalar fields (m_serviceState +0x00,
m_collisionDelay +0x01, m_collisionSearch +0x02, m_nPartyIds +0x07,
m_nTargetIds +0x08, m_nTargetPoints +0x09, m_frontList +0x0E,
m_searchBitmap +0x10, m_pathSmooth +0x24, m_exclusiveTargetPoints +0x28,
m_partyIds +0x38, m_targetIds +0x3C, m_targetPoints +0x40, m_searchRc +0x58,
m_nPath +0x5A, m_pPath +0x5C), stores m_removeSelf +0x0A = 1 and m_bBump
+0x54 = 1, fills m_terrainTable[16] +0x14 with byte [0x84d6a3]
(CPathSearch::COST_IMPASSABLE) replicated x4 via two word-doubling steps
(0x548FE7-0x549003), m_sourceSide +0x06 = byte [0x847c35]
(CAIObjectType::EA_PC), m_sourceId +0x2C = dword [0x851878]
(CGameObjectArray::INVALID_INDEX), m_sourcePt +0x30 = (-1,-1) via
`or eax,-1`, m_maxNodes +0x48 = [0x8ae1dc] and m_maxNodesBack +0x50 =
[0x8ae1e4], and computes m_minNodes +0x44 / m_minNodesBack +0x4C from the
BYTE GetFrameRate() 0x5BB960 on [[g_pBaldurChitin 0x8CF6DC]+0x1C54]: when
al < 10 the frame-rate call is repeated (0x54905E/0x5490B7) and the value is
(al+1)*MINNODES[0x8AE1D8]/10 (imul + 0x66666667 sar-2 magic, signed) else
the global itself; returns eax = this (0x549105).
Ours (src/CSearchBitmap.cpp:20, map ??0CSearchRequest@@QAE@XZ): same field
set with the same values; reads COST_IMPASSABLE [0xC63ADE] x16 per-byte,
INVALID_INDEX [0xC58B64], EA_PC [0xC49B25], MINNODES/MAXNODES/
MINNODESBACK/MAXNODESBACK statics [0xEA9594..0xEA95A0], and reaches the
frame rate through two real calls -- GetObjectGame (thunk 0x40C8C9, the exe
inlined it as the +0x1C54 member read) then GetFrameRate (thunk 0x40836E)
-- repeated for the < 10 arm; MSVC emits the same 0x66666667/10 division.

Fixture: no struct layout is touched; the CSearchRequest block starts
zeroed and every store the ctor makes is compared.  Globals are planted
identically on both sides at their own addresses (exe literals 0x84D6A3 /
0x847C35 / 0x851878 / 0x8AE1D8-0x8AE1E4 / 0x8CF6DC, ours resolved from the
build map by symbol): COST_IMPASSABLE 0x5A, EA_PC 0x02, INVALID_INDEX
0x7F123456, MINNODES/MAXNODES/MINNODESBACK/MAXNODESBACK per set, and
g_pBaldurChitin -> a block cell whose +0x1C54 holds the CInfGame cell the
exe's inlined member read picks up as the GetFrameRate `this`.  Stubs:
CInfGame::GetFrameRate KEPT on both sides (thiscall, no stack args, plain
default ret = the planted frame rate -- records `this` on both sides, so
the exe's double call in the < 10 arm matches ours' GetObjectGame +
GetFrameRate pair record-for-record); ours' CBaldurChitin::GetObjectGame is
a one-sided inline_ok plain stub returning the same CInfGame cell (the exe
has no such call -- its GetObjectGame is inlined at 0x54903E), dropped from
the call lanes so the recorded sequences align.  Ours' frame-rate call
drops m_pObjectGame from the chitin cell rather than reading a planted
offset -- no ours-side offset is pinned as a literal anywhere.
thiscall, returns 'ptr'.
"""

CASE = {
    'name': 'CSearchRequest::CSearchRequest',
    'short': 'SearchRequest::ctor',
    'exe': 0x548FD0,
    'ours': ('map', '??0CSearchRequest@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CSearchRequest',
    'this_size': 0x60,
    'members': (),
    'field_mapped': False,
    'vptr_norm': False,
    'returns': 'ptr',
    'extra': {
        'fr_orig': 0x5BB960,
        'fr_ours': ('map', '?GetFrameRate@CInfGame@@QAEEXZ'),
        'og_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'gchitin_orig': 0x8CF6DC,
        'gchitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'cost_orig': 0x84D6A3,
        'cost_ours': ('map', '?COST_IMPASSABLE@CPathSearch@@2EB'),
        'eapc_orig': 0x847C35,
        'eapc_ours': ('map', '?EA_PC@CAIObjectType@@2EB'),
        'inval_orig': 0x851878,
        'inval_ours': ('map', '?INVALID_INDEX@CGameObjectArray@@2HB'),
        'mn_orig': 0x8AE1D8,
        'mn_ours': ('map', '?MINNODES@CSearchRequest@@2HA'),
        'mx_orig': 0x8AE1DC,
        'mx_ours': ('map', '?MAXNODES@CSearchRequest@@2HA'),
        'mnb_orig': 0x8AE1E0,
        'mnb_ours': ('map', '?MINNODESBACK@CSearchRequest@@2HA'),
        'mxb_orig': 0x8AE1E4,
        'mxb_ours': ('map', '?MAXNODESBACK@CSearchRequest@@2HA'),
    },
}

COST = 0x5A
EAPC = 0x02
INVAL = 0x7F123456


def build(side, inp, pe, addrs, ctx):
    import struct
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    chitin = blk_alloc(0x1C60)
    game = blk_alloc(0x20)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])
    m.uc.mem_write(addrs['gchitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + 0x1C54, struct.pack('<I', game))
    m.uc.mem_write(addrs['cost_' + side], bytes([COST]))
    m.uc.mem_write(addrs['eapc_' + side], bytes([EAPC]))
    m.uc.mem_write(addrs['inval_' + side], struct.pack('<I', INVAL))
    for key, val in (('mn', inp['mn']), ('mx', inp['mx']),
                     ('mnb', inp['mnb']), ('mxb', inp['mxb'])):
        m.uc.mem_write(addrs[key + '_' + side], struct.pack('<i', val))
    m.add_stub({'name': 'CInfGame::GetFrameRate', 'kind': 'code',
                'addr': addrs['fr_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': inp['fr']}})
    if side == 'ours':
        m.add_stub({'name': 'CBaldurChitin::GetObjectGame', 'kind': 'code',
                    'addr': addrs['og_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0,
                    'default': {'ret': game}, 'inline_ok': True})
    return m


SETS = {
    'slow-fr7':  {'fr': 7,  'mn': 400, 'mx': 1600, 'mnb': 100, 'mxb': 400},
    'fast-fr12': {'fr': 12, 'mn': 400, 'mx': 1600, 'mnb': 100, 'mxb': 400},
    'edge-fr9':  {'fr': 9,  'mn': 410, 'mx': 1600, 'mnb': 90,  'mxb': 400},
}
