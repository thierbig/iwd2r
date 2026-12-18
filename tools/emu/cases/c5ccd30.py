"""0x5CCD30 CInfinity::CacheTiles.

Differential checks for the tile-precache pass:
  * network gate: session open with a real provider => zero Demand calls
  * day/night dual-tile pick: exe picks duals only OUTSIDE
    [TIME_DAWN+nDelta, TIME_DUSK+nDelta) (tod = m_gameTime % 108000,
    nDelta = (TIME_DAY - TIME_DAWN)/2), and only when m_areaType & 0x40
    (0x5ccd81 div, 0x5ccd8c add, 0x5ccd8e/0x5ccd99 compares, 0x5ccd9d test)
  * rain flag: m_areaType & 0x4 and nCurrentRainLevel != 0 => |= 4
  * per-tile loop: tile % 10 < (m_nTilesPrecachePercent + 5) / 10,
    dual iff (dwFlags & 6) != 0 and CResInfTile::m_pDualTileRes != NULL,
    Demand() != NULL => Release()

exe callees stubbed: CRes::Demand 0x780790, CRes::Release 0x7807D0
(ours: ?Demand@CResTile@@QAEPAXXZ / ?Release@CResTile@@QAEHXZ, reached via
ILT thunks from 0x65d174/0x65d17f).  Getters are plain member reads on both
sides, seeded from the fixture.  exe time constants live in the BSS tail
(zero in the file) and are seeded orig-side only; ours' RelWithDebInfo image
carries the same values in .rdata.
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CInfinity::CacheTiles',
    'short': 'tile precache: network gate, day/night dual pick, per-tile threshold',
    'exe': 0x5CCD30,
    'ours': 'CInfinity::CacheTiles',
    'convention': 'thiscall',
    'this_class': 'CInfinity',
    'this_size': 0x1D0,
    'members': ('pTileSets', 'm_areaType', 'nCurrentRainLevel'),
    'field_mapped': True,
    'extra': {
        'gchitin_orig': 0x8CF6D8,    # exe ?g_pChitin@@3PAVCChitin@@A
        'gbaldur_orig': 0x8CF6DC,    # exe ?g_pBaldurChitin@@3PAVCBaldurChitin@@A
        'demand_orig': 0x780790,     # exe CRes::Demand
        'release_orig': 0x7807D0,    # exe CRes::Release
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'gbaldur_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'demand_ours': ('map', '?Demand@CResTile@@QAEPAXXZ'),
        'release_ours': ('map', '?Release@CResTile@@QAEHXZ'),
    },
    'returns': 'void',
}

# fixture keys: sess (CNetwork::m_bConnectionEstablished), prov
# (CNetwork::m_nServiceProvider), gtime (CTimerWorld::m_gameTime), atype
# (CInfinity::m_areaType), rain (CInfinity::nCurrentRainLevel), pct
# (CGameOptions::m_nTilesPrecachePercent).
SETS = {
    's1_wrap_dusk_outdoor':   dict(sess=0, prov=0, gtime=1080000, atype=0x40, rain=0, pct=55),
    's2_dawn_inwindow':       dict(sess=0, prov=0, gtime=50000,    atype=0x40, rain=0, pct=55),
    's3_night_multi_ts':      dict(sess=0, prov=0, gtime=105000,   atype=0x40, rain=0, pct=100),
    's4_inwindow_rain':       dict(sess=0, prov=0, gtime=50000,    atype=0x4,  rain=7, pct=55),
    's5_session_live':        dict(sess=1, prov=2, gtime=50000,    atype=0x40, rain=0, pct=55),
    's6_sess_null_wrap_zero': dict(sess=1, prov=0, gtime=0,        atype=0x44, rain=3, pct=25),
}

JUNK = {}


def build(side, inp, pe, addrs, ctx):
    import layout
    from machine import BLK_LO, BLK_PTR, HEAP_LO, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    # Identical allocation order both sides => identical this-pointers.
    # Block lane ends at SENT['anim'] (0x8000): only the four big global
    # objects fit there.  The small tileset/res fixture blocks live in a
    # carve-out of the 1MB heap lane at +0x80000, written AFTER Machine()
    # init (so outside heap_init; the verdict replays runtime writes onto
    # pristine snapshots, and CacheTiles itself never writes to the heap).
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    inf = blk_alloc(size)
    chit = blk_alloc(0x1034)          # exe reads chit+0x1032 (session byte)
    baldur = blk_alloc(0x1C58)        # exe reads baldur+0x1C54 (m_pObjectGame)
    objgame = blk_alloc(0x44AC)       # exe reads objgame+0x44AA (precache %)

    fixt = HEAP_LO + 0x80000
    tsA, tsB, tsC = fixt, fixt + 0xC0, fixt + 0x180
    rtsA, rtsC = fixt + 0x240, fixt + 0x270
    resA = [fixt + 0x290 + 0x70 * i for i in range(12)]
    resC = [fixt + 0x7D0 + 0x70 * i for i in range(5)]
    # dual tile pointers sit inside the owning res block (+0x40): only ever
    # NULL-tested and handed to the Demand stub, never dereferenced.
    dual = [resA[2 * k] + 0x40 for k in range(6)]

    off = ctx['off'][side]

    if side == 'ours':
        pdb = Path(pe.path).with_suffix('.pdb')
        oo = layout.our_offsets
        cn = oo(pdb, 'CChitin')['cNetwork'][0]
        sess_c = cn + oo(pdb, 'CNetwork')['m_bConnectionEstablished'][0]
        prov_c = cn + oo(pdb, 'CNetwork')['m_nServiceProvider'][0]
        bobj = oo(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        ogi = oo(pdb, 'CInfGame')
        wbase = ogi['m_worldTime'][0]
        obase = ogi['m_cOptions'][0]
        mgt = oo(pdb, 'CTimerWorld')['m_gameTime'][0]
        pct = oo(pdb, 'CGameOptions')['m_nTilesPrecachePercent'][0]
        tsO = oo(pdb, 'CInfTileSet')
        rts_off, nts_off = tsO['m_pResTiles'][0], tsO['m_nTiles'][0]
        dualres = oo(pdb, 'CResInfTile')['m_pDualTileRes'][0]
        # ours' image already carries TIMESCALE_MSEC_PER_DAY / TIME_* /
        # SERV_PROV_NULL in .rdata; no seeding.
    else:
        # exe CChitin: cNetwork at +0x952, m_nServiceProvider +0x1C,
        # m_bConnectionEstablished +0x6E0 (listing reads chit+0x96E/0x1032).
        sess_c, prov_c = 0x1032, 0x96E
        bobj = 0x1C54                     # CBaldurChitin::m_pObjectGame
        wbase, mgt = 0x1B78, 0x0          # CInfGame::m_worldTime.m_gameTime
        obase, pct = 0x43EA, 0xC0         # CGameOptions::m_nTilesPrecachePercent
        rts_off, nts_off = 0xB4, 0xB8     # CInfTileSet
        dualres = 0x6C                    # CResInfTile::m_pDualTileRes

    m = Machine(side, pe, addrs[side], 'thiscall', inf, size, [])

    m.uc.mem_write(chit + sess_c, bytes([inp['sess'] & 0xFF]))
    m.uc.mem_write(chit + prov_c, pack('<i', inp['prov']))
    m.uc.mem_write(baldur + bobj, pack('<I', objgame))
    m.uc.mem_write(objgame + wbase + mgt, pack('<I', inp['gtime']))
    m.uc.mem_write(objgame + obase + pct, bytes([inp['pct'] & 0xFF]))
    m.uc.mem_write(inf + off['m_areaType'], pack('<H', inp['atype']))
    m.uc.mem_write(inf + off['nCurrentRainLevel'], pack('<i', inp['rain']))

    # pTileSets: tsA(12 tiles, duals on even idx), NULL, tsB(m_pResTiles NULL),
    # tsC(5 tiles, no duals), NULL.
    m.uc.mem_write(inf + off['pTileSets'], pack('<5I', tsA, 0, tsB, tsC, 0))
    m.uc.mem_write(tsA + rts_off, pack('<I', rtsA))
    m.uc.mem_write(tsA + nts_off, pack('<i', 12))
    m.uc.mem_write(tsB + rts_off, pack('<I', 0))
    m.uc.mem_write(tsB + nts_off, pack('<i', 7))
    m.uc.mem_write(tsC + rts_off, pack('<I', rtsC))
    m.uc.mem_write(tsC + nts_off, pack('<i', 5))
    m.uc.mem_write(rtsA, pack('<12I', *resA))
    m.uc.mem_write(rtsC, pack('<5I', *resC))
    for k, i in enumerate(range(0, 12, 2)):
        m.uc.mem_write(resA[i] + dualres, pack('<I', dual[k]))

    m.uc.mem_write(addrs['gchitin_' + side], pack('<I', chit))
    m.uc.mem_write(addrs['gbaldur_' + side], pack('<I', baldur))

    if side == 'orig':
        # exe BSS-tail time statics + SERV_PROV_NULL (zeros in the file).
        for va, v in ((0x84EC10, 108000),   # TIMESCALE_MSEC_PER_DAY
                      (0x84EC1C, 27000),    # TIME_DAWN
                      (0x84EC24, 31500),    # TIME_DAY
                      (0x84EC2C, 94500)):   # TIME_DUSK
            m.uc.mem_write(va, pack('<I', v))
        m.uc.mem_write(0x85E65C, pack('<i', 0))  # CNetwork::SERV_PROV_NULL

    # Demand/Release: stubbed both sides, same name+args, ret 1 / ret 1.
    m.add_stub({'name': 'demand', 'kind': 'code',
                'addr': addrs['demand_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 1}})
    m.add_stub({'name': 'release', 'kind': 'code',
                'addr': addrs['release_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 1}})
    return m
