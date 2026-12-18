"""0x479110 CGameArea::SetTimeOfDay -- differential emu case.

thiscall, 2 stack args (ULONG nTimeOfDay, BOOLEAN bPlayDayNightMovie),
void.  Ambient-volume preamble, then the time-of-day dispatch:

  1. g_pBaldurChitin->m_pEngineWorld->m_weather.GetWind() (exe 0x5564f0,
     ours thunk 0x413da9 -> 0x84d600) -> m_sndAmbientVolume byte
     (this+0x984 BOTH sides).
  2. m_sndAmbientDay.SetVolume(m_sndAmbientDayVolume * wind / 100)
     (CSound::SetVolume thiscall, this+0x8bc) and the same for
     m_sndAmbientNight (this+0x920).  Exe's signed magic-constant /100
     and ours' unsigned magic produce identical quotients for these
     non-negative operands; the stubbed arg records pin the values.
  3. exe 0x479191 test byte [this+0x624],0x40 -- m_cInfinity.m_areaType
     bit 0x40 (extended night) -> SetNight (0x4781b0) and return.  This
     check was MISSING from ours (FIXED in src/CGameArea.cpp; the bit
     precedes the whole time dispatch).
  4. exe reduces tod = nTimeOfDay % [0x84ec10] (108000, 0x4791ae div)
     and inlines the four range tests against baked globals
     (0x84ec1c=27000 TIME_DAWN, 0x84ec24=31500 TIME_DAY,
     0x84ec2c=94500 TIME_DUSK, 0x84ec34=99000 TIME_NIGHT -- exe image
     values verified).  ours calls the CTimerWorld statics
     IsDay/IsDusk/IsNight/IsDawn(ULONG), which reduce internally and
     compare ours' own globals -- left UNSTUBBED: unstubbed calls are
     not recorded, so both call streams carry only the stubbed callees,
     and executing ours' real bodies IS the verification that ours'
     constants match the exe's baked ones.  Blend arithmetic uses the
     RAW argument on both sides (exe add eax,ebp; ours mov edi,[ebp+8]),
     so the 256*(t-X)/Y bytes must agree for wrapped arguments too.

Stubs (kind-func on real callee addresses, full arg records, ret 0
except GetWind = the wind byte): GetWind, CSound::SetVolume (x2 calls,
1 stack arg), CGameArea::SetDay/SetNight (argless), SetDusk/SetDawn
(2 stack args: BYTE blend byte then bMovie).  Ours' jmp thunks are
transparent under kind-func hooking.

Sets cover every dispatch arm: day, dusk (two wind/volume variants incl.
the 94500 edge -> blend byte 255), night high (>=99000), night low
(<27000 wrap), night at the 108000 wrap edge, wrap_day (t=200000 ->
tod 92000 -> SetDay through the modulo), dawn interior + 31499 edge
(blend byte 255), and extnight (t in the DAY range with bit 0x40 set ->
SetNight; this is the set that failed before the src fix).
"""

from struct import pack

CASE = {
    'name': 'CGameArea::SetTimeOfDay',
    'short': 'c479110',
    'exe': 0x479110,
    'ours': '?SetTimeOfDay@CGameArea@@QAEXIE@Z',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x1000,    # covers exe reads through this+0x988; only
                            # documented offsets are written
    'members': [],
    'field_mapped': False,
    'extra': {
        'gpbc_orig': 0x8CF6DC,
        'gpbc_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'getwind_orig': 0x5564F0,
        'getwind_ours': ('map', '?GetWind@CWeather@@QAEEXZ'),
        'setvolume_orig': 0x7AA730,
        'setvolume_ours': ('map', '?SetVolume@CSound@@QAEHH@Z'),
        'setday_orig': 0x477EE0,
        'setday_ours': ('map', '?SetDay@CGameArea@@QAEXXZ'),
        'setnight_orig': 0x4781B0,
        'setnight_ours': ('map', '?SetNight@CGameArea@@QAEXXZ'),
        'setdusk_orig': 0x478AC0,
        'setdusk_ours': ('map', '?SetDusk@CGameArea@@QAEXEE@Z'),
        'setdawn_orig': 0x478490,
        'setdawn_ours': ('map', '?SetDawn@CGameArea@@QAEXEE@Z'),
    },
    'returns': 'void',
    'vptr_norm': False,
}

_OFFS = {}

_EXE_OFFS = {
    'world': 0x1c88,     # CBaldurChitin.m_pEngineWorld (0x479111)
    'weather': 0xf46,    # CScreenWorld.m_weather (0x479116 lea ecx)
    'area_type': 0x624,  # m_cInfinity.m_areaType (0x479191 test byte)
    'vol': 0x984,        # m_sndAmbientVolume byte (0x47917x)
    'dayvol': 0x986,     # m_sndAmbientDayVolume word
    'nightvol': 0x988,   # m_sndAmbientNightVolume word
    'sndday': 0x8bc,     # m_sndAmbientDay this (0x4791.. lea ecx)
    'sndnight': 0x920,   # m_sndAmbientNight this
}

_BASE = {
    't': 50000,          # nTimeOfDay
    'movie': 1,          # bPlayDayNightMovie
    'wind': 100,         # GetWind stub ret (m_sndAmbientVolume value)
    'dayvol': 250,       # m_sndAmbientDayVolume word
    'nightvol': 333,     # m_sndAmbientNightVolume word
    'atype': 0x1,        # m_cInfinity.m_areaType (outdoor, no 0x40)
}

SETS = {
    'day':        {**_BASE},
    'dusk':       {**_BASE, 't': 96000, 'wind': 50},
    'dusk_edge':  {**_BASE, 't': 94500, 'wind': 137, 'dayvol': 1234,
                   'nightvol': 777, 'movie': 0},
    'night_hi':   {**_BASE, 't': 100000, 'movie': 0},
    'night_lo':   {**_BASE, 't': 10000},
    'night_wrap': {**_BASE, 't': 108000},
    'wrap_day':   {**_BASE, 't': 200000},
    'dawn':       {**_BASE, 't': 28000, 'movie': 0},
    'dawn_edge':  {**_BASE, 't': 31499},
    'extnight':   {**_BASE, 'atype': 0x41},
}


def _build_offsets(side, pe):
    if side in _OFFS:
        return _OFFS[side]
    if side == 'ours':
        import layout
        from pathlib import Path
        pdb = Path(pe.path).with_suffix('.pdb')
        ga = layout.our_offsets(pdb, 'CGameArea')
        off = {
            'world': layout.nested_offset(pdb, 'CBaldurChitin',
                                          ('m_pEngineWorld',)),
            'weather': layout.nested_offset(pdb, 'CScreenWorld',
                                            ('m_weather',)),
            'area_type': layout.nested_offset(pdb, 'CGameArea',
                                              ('m_cInfinity', 'm_areaType')),
            'vol': ga['m_sndAmbientVolume'][0],
            'dayvol': ga['m_sndAmbientDayVolume'][0],
            'nightvol': ga['m_sndAmbientNightVolume'][0],
            'sndday': ga['m_sndAmbientDay'][0],
            'sndnight': ga['m_sndAmbientNight'][0],
        }
    else:
        off = dict(_EXE_OFFS)
    _OFFS[side] = off
    return off


def build(side, inp, pe, addrs, ctx):
    from machine import (BLK_LO, BLK_PTR, Machine, blk_alloc)
    BLK_PTR[0] = BLK_LO

    off = _build_offsets(side, pe)

    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [])

    # g_pBaldurChitin -> one shared world block.  Ours' layout matches the
    # exe offsets exactly (0x1c88 / 0xf46 -- asserted by construction via
    # layout), so GetWind's recorded this (world+0xf46) is identical.
    world = blk_alloc(0x1000)
    m.uc.mem_write(addrs['gpbc_' + side], pack('<I', world))

    # this (CGameArea): area type word, ambient volumes.  The CSound
    # members are only ever the stubbed SetVolume this pointers.
    m.uc.mem_write(this + off['area_type'], pack('<H', inp['atype']))
    m.uc.mem_write(this + off['dayvol'], pack('<H', inp['dayvol']))
    m.uc.mem_write(this + off['nightvol'], pack('<H', inp['nightvol']))

    # Stack args (start() pushes reversed -> arg0, arg1).
    t = blk_alloc(4)
    m.uc.mem_write(t, pack('<I', inp['t']))
    movie = blk_alloc(4)
    m.uc.mem_write(movie, pack('<I', inp['movie']))
    m.arg_blocks = [
        ('nTimeOfDay', t, 4, 'val'),
        ('bPlayDayNightMovie', movie, 4, 'val'),
    ]

    # Dispatch callees: full arg records (the blend bytes and volume
    # values ARE the test).  Ours' Is* statics stay unstubbed on purpose.
    m.add_stub({
        'name': 'CWeather::GetWind', 'kind': 'func',
        'addr': addrs['getwind_' + side], 'conv': 'thiscall',
        'nargs': 0, 'pop': 0,
        'default': {'ret': inp['wind']},
    })
    m.add_stub({
        'name': 'CSound::SetVolume', 'kind': 'func',
        'addr': addrs['setvolume_' + side], 'conv': 'thiscall',
        'nargs': 1, 'pop': 4,
        'default': {'ret': 0},
    })
    m.add_stub({
        'name': 'CGameArea::SetDay', 'kind': 'func',
        'addr': addrs['setday_' + side], 'conv': 'thiscall',
        'nargs': 0, 'pop': 0,
        'default': {'ret': 0},
    })
    m.add_stub({
        'name': 'CGameArea::SetNight', 'kind': 'func',
        'addr': addrs['setnight_' + side], 'conv': 'thiscall',
        'nargs': 0, 'pop': 0,
        'default': {'ret': 0},
    })
    m.add_stub({
        'name': 'CGameArea::SetDusk', 'kind': 'func',
        'addr': addrs['setdusk_' + side], 'conv': 'thiscall',
        'nargs': 2, 'pop': 8,
        'default': {'ret': 0},
    })
    m.add_stub({
        'name': 'CGameArea::SetDawn', 'kind': 'func',
        'addr': addrs['setdawn_' + side], 'conv': 'thiscall',
        'nargs': 2, 'pop': 8,
        'default': {'ret': 0},
    })
    return m
