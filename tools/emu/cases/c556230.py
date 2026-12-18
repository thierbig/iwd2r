"""0x556230 CWeather::SetCurrentWeather(CGameArea*, UINT nTime, UCHAR nType).

Differential emu case: session gates, cancel gate, options gate,
rain/snow switch arms, duration + endtime arithmetic, overcast color
composition, optional broadcast, CInfinity::SetCurrentWeather tail.

Waivers (exe vs ours, all compared through state/args unless noted):
1. Session gates: exe inlines BYTE tests of [g_pBaldurChitin+0x1032]
   (open, 0x55623d/0x556365/0x55648c) and [+0x1033] (hosting, 0x556248/
   0x556373/0x556496); ours reaches the SAME planted bytes through real
   GetSessionOpen (mov al,[ecx+0x6e0]) / GetSessionHosting (mov al,
   [ecx+0x6e1]) on CNetwork at CChitin+0x952 (cNetwork rel live-asserted).
2. g_pBaldurChitin: exe static slot 0x8CF6DC, ours map
   ?g_pBaldurChitin@@3PAVCBaldurChitin@@A - both planted with the same
   deterministic chitin block address; blobs are per-image.
3. CInfGame: exe derefs [gbc+0x1c54] inline (0x55627b); ours via real
   GetObjectGame (0x48d750 mov eax,[ecx+0x1c54]; ret, verified) - the
   same chitin slot feeds both, one plant.
4. Options gate: exe tests DWORD [pgame+0x446a] (0x556281); ours
   GetOptions + m_bWeatherEnabled, rel live-asserted from ours' PDB
   (m_cOptions 0x43ea + m_bWeatherEnabled 0x80 = 0x446a, matching the
   exe total). Same flag offset both sides, same planted value.
5. Area seam: exe pinf = pArea+0x4cc inline (0x5562ae add ebp,0x4cc);
   ours via real GetInfinity -> &m_cInfinity, live-asserted: post-task-107
   the ours embed sits at the same exe offset 0x4cc (old ours drift
   0x4d0/0x4d8 is gone). Rain level planted at pArea+0x48 on both sides
   (m_header.m_lightningProbability; pinf+0x48 was the old mistaken plant).
6. Duration statics are RUNTIME-INITIALIZED and ZERO in both raw images
   (emu never runs dynamic initializers; r3 watches showed 0000==0000 and
   the exe's idiv MAX-MIN hit #DE at 0x556324/0x55644b). Planted per side
   with the values the exe's initializers compute (0x555310 durmin =
   BYTE[0x84ec0d=60]*BYTE[0x84ec0c=15] + DWORD[0x84ec14=4500] = 5400;
   0x555330 durmax = 4500+2*60*15 = 6300; 0x555360 durmp = durmin;
   0x555370 transition = 10*BYTE[0x84ec0c] = 150) - transcription matches
   ours' source (CWeather.cpp MIN/MAX/MULTIPLAYER/TRANSITION from
   CTimerWorld 15/60/4500). Exe loads transition DWORD 0x8e1c50 & 0xffff
   (0x5562e1/0x55640d), durmp/durmin/durmax via movsx WORD 0x8e2068/
   0x8e2074/0x8e2066, NO_TINT BYTE 0x85e857 (0x55634c, compile-time 0xff);
   ours loads its own map-resolved statics (?WEATHER_TRANSITION_TIME@@2GB
   etc). All five watched as image lanes - transcription drift is loud.
   The transition watch compares exe's LOW WORD, the only part used.
7. Marshal: exe inlines the WORD composition (neg/sbb/and 0x100, or
   [esi+0x159-flag],[esi+6],[esi+2],[esi+4] - snow order 0x556391/95,
   rain 0x5564b0/b4, commutative; weather OR shared 0x5564b8); ours
   calls REAL Marshal (?Marshal@CWeather@@QAEGXZ, pure or-chain over
   [this+0x161],[this+6],[this+4],[this+2], unstubbed) - the pushed
   WORD arg to WeatherBroadcast is the compared observable.
8. Storm static stru (exe 0x8e79b8 / ours ?stru_8E79B8@CInfinity@@2VCRect@@A):
   passed by address to the STUBBED GenerateFlakes/GenerateDrops with the
   arg masked - never dereferenced, not watched (runtime-initialized
   static, nothing observable depends on it).
9. Stubbed callees COMPARED: CancelCurrentWeather (this/pArea/nTime all
   compared; return unused, default 0), GetViewPosition (this + both
   stack ptrs masked: pinf seam + per-side stack addresses; occurrence
   compared), GenerateFlakes / GenerateDrops (all masked; WHICH of the
   two is called is the arm observable), WeatherBroadcast (this masked -
   gbc+0x4888 vs chitin+0x48d4, never dereferenced; the marshal WORD is
   compared), rand (cdecl, per-set rets), CInfinity::SetCurrentWeather
   (this masked - exe passes pArea+0x4cc inline via ebp (0x5562ae/
   0x5563d8, 0x5564dc mov ecx,ebp) vs ours GetInfinity pArea+0x4d0, the
   waiver-5 area seam; rgb/weather/level/force compared - observable 2).
10. ret 0xc: exe pops 12 bytes (CGameArea*, UINT nTime, UCHAR nType
    padded); harness pushes three dword args, same pop both sides.
11. Weather/level stores: exe two WORD stores [esi+4]/[esi+6] (0x5562ce/
    d4 snow, rain 0x5563fd/0x556407); ours ONE DWORD store [ebx+4] - the
    write SEQUENCES differ in order/granularity, so the verdict down-
    grades to EQUAL(state,layout) rather than EQUAL: final_state replays
    each side's kept writes byte-wise onto this-block snapshots and exe's
    two words (01 00 / 00 00) converge with ours' one dword (01 00 00 00)
    to identical bytes. State, not seq, is the compared observable.
12. Duplicated arms: exe duplicates the duration/endtime/color/broadcast
    blocks per arm (snow 0x5562e1..0x556399, rain tail 0x556400..0x5564c3);
    ours shares one shape - same stores/values, compared through state.
13. ours reuses the nType home slot [ebp+0x10] as GetViewPosition's x
    local AFTER the switch consumed the byte - stack writes, dropped.
14. ours' real accessors (GetSessionOpen/GetSessionHosting/GetOptions/
    GetInfinity/GetBaldurMessage/GetObjectGame/Marshal) run unstubbed -
    all pure (lea/mov/cmp-or bodies verified); real calls are never
    recorded into calls_eq.
15. field_mapped: CWeather drift exe 0x1a/0x1e/0x22/0x58/0x159 (stale
    src/CWeather.h comments) vs ours' compiled 0x1c/0x20/0x24/0x5c/0x161
    bridged by field_map; both sides' extents live-asserted. Storm
    members get no writes (nested passthrough harmless).
16. Plants/seeds (chitin gate bytes, [gbc+0x1c54], options flags, area
    rain level, this seeds weather0/lightning) happen after Machine
    construction - runtime-visible only, not in the state baseline;
    symmetric on both sides.
"""
from pathlib import Path
import struct

CASE = {
    'name': 'CWeather::SetCurrentWeather',
    'short': 'SetCurrentWeather',
    'exe': 0x556230,
    'ours': ('map', '?SetCurrentWeather@CWeather@@QAEXPAVCGameArea@@IE@Z'),
    'convention': 'thiscall',
    'this_class': 'CWeather',
    'this_size': 0x168,
    'members': (
        'm_nLightningFreq', 'm_nCurrentWeather', 'm_nWeatherLevel',
        'm_nWeatherEndTime', 'm_nWeatherStageEndTime', 'm_nWeatherDuration',
        'm_nLastTimeChecked', 'm_rgbCurrentOverCastColor',
        'm_nDurationCounter', 'm_snowStorm', 'm_rainStorm', 'm_bUpgrading',
    ),
    'field_mapped': True,
    'returns': 'void',
    'image': [
        {'name': 'transition', 'orig': 0x8E1C50,
         'ours': ('map', '?WEATHER_TRANSITION_TIME@CWeather@@2GB'), 'size': 2},
        {'name': 'durmin', 'orig': 0x8E2074,
         'ours': ('map', '?WEATHER_DURATION_MIN@CWeather@@2FB'), 'size': 2},
        {'name': 'durmax', 'orig': 0x8E2066,
         'ours': ('map', '?WEATHER_DURATION_MAX@CWeather@@2FB'), 'size': 2},
        {'name': 'durmp', 'orig': 0x8E2068,
         'ours': ('map', '?WEATHER_DURATION_MULTIPLAYER@CWeather@@2FB'), 'size': 2},
        {'name': 'notint', 'orig': 0x85E857,
         'ours': ('map', '?NO_TINT@CVidPalette@@2EB'), 'size': 1},
    ],
    'extra': {
        'gbc': 0x8CF6DC,
        'gbc_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'cancel': 0x555640,
        'cancel_ours': ('map', '?CancelCurrentWeather@CWeather@@QAEXPAVCGameArea@@I@Z'),
        'gvp': 0x5CECB0,
        'gvp_ours': ('map', '?GetViewPosition@CInfinity@@QAEXAAH0@Z'),
        'gf': 0x5581B0,
        'gf_ours': ('map', '?GenerateFlakes@CSnowStorm@@QAEXABVCPoint@@ABVCRect@@@Z'),
        'gd': 0x557C30,
        'gd_ours': ('map', '?GenerateDrops@CRainStorm@@QAEXABVCPoint@@ABVCRect@@@Z'),
        'wb': 0x436F50,
        'wb_ours': ('map', '?WeatherBroadcast@CBaldurMessage@@QAEEG@Z'),
        'rand': 0x7E8160,
        'rand_ours': ('map', '?iwd2r_rand@@YAHXZ'),
        'scw': 0x5D1750,
        'scw_ours': ('map', '?SetCurrentWeather@CInfinity@@QAEXIFHH@Z'),
        'trans': 0x8E1C50,
        'trans_ours': ('map', '?WEATHER_TRANSITION_TIME@CWeather@@2GB'),
        'durmin': 0x8E2074,
        'durmin_ours': ('map', '?WEATHER_DURATION_MIN@CWeather@@2FB'),
        'durmax': 0x8E2066,
        'durmax_ours': ('map', '?WEATHER_DURATION_MAX@CWeather@@2FB'),
        'durmp': 0x8E2068,
        'durmp_ours': ('map', '?WEATHER_DURATION_MULTIPLAYER@CWeather@@2FB'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    import layout

    BLK_PTR[0] = BLK_LO
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    chitin = blk_alloc(0x2000)
    pgame = blk_alloc(0x4470)
    parea = blk_alloc(0x520)
    t_blk = blk_alloc(4)
    ty_blk = blk_alloc(4)

    # exe-annotated (stale header) extents - pins the drift the field_map bridges
    wo = ctx['off']['orig']
    assert wo['m_snowStorm'] == 0x22
    assert wo['m_rainStorm'] == 0x58
    assert wo['m_rgbCurrentOverCastColor'] == 0x1a
    assert wo['m_nDurationCounter'] == 0x1e
    assert wo['m_bUpgrading'] == 0x159

    opts_rel = oinf_rel = None
    if side == 'ours':
        pdb = Path(pe.path).with_suffix('.pdb')
        assert layout.our_offsets(pdb, 'CChitin')['cNetwork'][0] == 0x952
        net = layout.our_offsets(pdb, 'CNetwork')
        assert net['m_bConnectionEstablished'][0] == 0x6E0
        assert net['m_bIsHost'][0] == 0x6E1
        oinf_rel = layout.our_offsets(pdb, 'CInfGame')['m_cOptions'][0]
        opts_rel = layout.our_offsets(pdb, 'CGameOptions')['m_bWeatherEnabled'][0]
        assert oinf_rel == 0x43ea, hex(oinf_rel)
        assert opts_rel == 0x80, hex(opts_rel)
        ainfd = layout.our_offsets(pdb, 'CGameArea')['m_cInfinity'][0]
        # post-task-107 header: ours' m_cInfinity embed sits at the exe
        # offset 0x4cc (0x5562ae add ebp,0x4cc) - drift gone
        assert ainfd == 0x4CC, hex(ainfd)
        wu = layout.our_offsets(pdb, 'CWeather')
        assert wu['m_snowStorm'][0] == 0x22
        assert wu['m_rainStorm'][0] == 0x58
        assert wu['m_rgbCurrentOverCastColor'][0] == 0x1a
        assert wu['m_nDurationCounter'][0] == 0x1e
        assert wu['m_bUpgrading'][0] == 0x159

    m = Machine(side, pe, addrs[side], CASE['convention'], this, size, [
        ('pArea', parea, 0x520, 'ref'),
        ('nTime', t_blk, 4, 'val'),
        ('nType', ty_blk, 4, 'val'),
    ])
    m.set_arg('nTime', 0, struct.pack('<I', inp['time']))
    m.set_arg('nType', 0, struct.pack('<I', inp['type']))

    mo = ctx['off'][side]
    m.set_this(mo['m_nCurrentWeather'], struct.pack('<H', inp['weather0']))
    m.set_this(mo['m_nLightningFreq'], struct.pack('<H', inp['lightning']))

    # image slot: both sides' static g_pBaldurChitin -> same chitin block
    m.uc.mem_write(a('gbc'), struct.pack('<I', chitin))
    # session gate bytes (exe reads [gbc+0x1032/33]; ours via net@chitin+0x952 + 0x6E0/0x6E1)
    m.uc.mem_write(chitin + 0x1032, struct.pack('<B', inp['open']))
    m.uc.mem_write(chitin + 0x1033, struct.pack('<B', inp['hosting']))
    # CInfGame pointer: exe derefs [gbc+0x1c54] inline; ours via real GetObjectGame
    m.uc.mem_write(chitin + 0x1c54, struct.pack('<I', pgame))
    # options flag: exe pgame+0x446a; ours m_cOptions(0x43ea) + m_bWeatherEnabled(0x80) = same total
    flag = 0x446a if side == 'orig' else (oinf_rel + opts_rel)
    m.uc.mem_write(pgame + flag, struct.pack('<I', inp['wxenabled']))
    # lightning probability: CGameArea::m_header.m_lightningProbability is
    # at pArea+0x48 on both sides (pinf+0x48 was the old mistaken plant).
    m.uc.mem_write(parea + 0x48, struct.pack('<H', inp['rain']))
    # duration statics (waiver 6): runtime-initialized, zero in both raw
    # images - plant the exe initializer values on both sides
    for name, val in (('trans', 150), ('durmin', 5400),
                      ('durmax', 6300), ('durmp', 5400)):
        m.uc.mem_write(a(name), struct.pack('<H', val))

    m.add_stub({'name': 'CancelCurrentWeather', 'kind': 'code', 'addr': a('cancel'),
                'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'arg_masks': [None, None, None], 'default': {'ret': 0}})
    m.add_stub({'name': 'GetViewPosition', 'kind': 'code', 'addr': a('gvp'),
                'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'arg_masks': [0, 0, 0], 'default': {'ret': 0}})
    m.add_stub({'name': 'GenerateFlakes', 'kind': 'code', 'addr': a('gf'),
                'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'arg_masks': [0, 0, 0], 'default': {'ret': 0}})
    m.add_stub({'name': 'GenerateDrops', 'kind': 'code', 'addr': a('gd'),
                'conv': 'thiscall', 'nargs': 2, 'pop': 8,
                'arg_masks': [0, 0, 0], 'default': {'ret': 0}})
    m.add_stub({'name': 'WeatherBroadcast', 'kind': 'code', 'addr': a('wb'),
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0, None], 'default': {'ret': 0}})
    m.add_stub({'name': 'rand', 'kind': 'code', 'addr': a('rand'),
                'conv': 'cdecl', 'nargs': 0, 'pop': 0, 'rets': list(inp['rand'])})
    m.add_stub({'name': 'CInfinity::SetCurrentWeather', 'kind': 'code', 'addr': a('scw'),
                'conv': 'thiscall', 'nargs': 4, 'pop': 16,
                'arg_masks': [0, None, None, None, None], 'default': {'ret': 0}})
    return m


W = dict(open=0, hosting=0, weather0=0, type=2, time=0x1000, wxenabled=1,
         rain=0, lightning=0x40, rand=[12345])

SETS = {
    'sp-snow': W,
    'mp-snow': dict(W, open=1, hosting=1),
    'client': dict(W, open=1, hosting=0),
    'disabled': dict(W, wxenabled=0),
    'cancel-weather': dict(W, weather0=2, type=3),
    'cancel-type0': dict(W, type=0),
    'type-3': dict(W, type=3),
    'rain-0': dict(W, type=1, rain=0),
    'rain-1': dict(W, type=1, rain=0x20),
    'rain-2': dict(W, type=1, rain=0x41),
    'rain-3': dict(W, type=1, rain=0xc8),
    'rain-mp': dict(W, type=1, rain=0x41, open=1, hosting=1),
    'rand-zero': dict(W, rand=[0]),
}
