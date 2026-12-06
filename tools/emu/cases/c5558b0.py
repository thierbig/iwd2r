"""0x5558B0 CWeather::AdvanceWeatherLevel(nCurrentTime) [thiscall].

CompressTime's weather advance (caller 0x5559D0 at 0x555A0D): with W =
WEATHER_TRANSITION_TIME (exe dword 0x8E1C50 loaded at 0x5558b1 and
masked to 16 bits at 0x5558c2; ours' WORD symbol read with movzwl at
0x84CD83), nTime = nCurrentTime + 6*W + m_nWeatherDuration -
m_nWeatherEndTime (exe 0x5558c8-0x5558d7, ours 0x84CD8E-0x84CD9E),
then the unsigned band ladder:

    < W              -> level 0,  upgrading 1   (exe 0x5558d9 / ours 0x84CDA1)
    < 2*W            -> level 4,  upgrading 1   (exe 0x5558f1 / ours 0x84CDB9)
    < 3*W            -> level 8,  upgrading 1   (exe 0x555912 / ours 0x84CDD7)
    < dur + 3*W      -> level 12, upgrading 1   (exe 0x555933 / ours 0x84CDF5)
    < dur + 4*W      -> level 8,  upgrading 0   (exe 0x555952 / ours 0x84CE12)
    < dur + 5*W      -> level 4,  upgrading 0   (exe 0x55596d / ours 0x84CE30)
    < dur + 6*W      -> level 0,  upgrading 0   (exe 0x55598a / ours 0x84CE50)
    else             -> CancelCurrentWeather(   (exe 0x5559a3 / ours 0x84CE6A)
        g_pBaldurChitin->GetObjectGame()->m_pGameAreaMaster, time)

The exe forms the 2x/3x thresholds as 16-bit TRUNCATED products of the
raw dword (`lea ebp,[ebx+ebx*1]; and ebp,0xffff` 0x5558f1-0x5558f4,
`lea ebx,[ebx+ebx*2]; and ebx,0xffff` 0x555912-0x555915); ours' WORD
storage makes the products inherently 16-bit-clean.  W is a compile-
time constant (src/CWeather.cpp:35, 10*15 = 150) pinned here at its
only value -- 2*150 = 300 and 3*150 = 450 fit 16 bits, so the exe's
truncated products and ours' full products agree; per the controller
ruling W is NOT varied and ours carries no masks.  Bands 4-7 and the
6*W term add the masked W at full width on both sides.

Both W storages and g_pBaldurChitin are runtime-initialized (dynamic
initializers never run in the emu; the exe's .data raw ends at VA
0x8C6000 so 0x8E1C50/0x8CF6DC are loader-zeroed, ours has the ??__E
initializer for ?WEATHER_TRANSITION_TIME@CWeather@@2GB), so the case
pokes them per side: exe WTT dword 0x8E1C50, ours WORD 0x102D724; exe
chitin 0x8CF6DC, ours g_pBaldurChitin (map, 0xEC715C).  The game/master
chain: exe chitin+0x1C54 -> game, game+0x3812 -> master (frozen listing
literals 0x5559ae/0x5559b4, call 0x5559bb); ours' two offsets are
resolved live in build() from the build PDB -- ours really calls
GetObjectGame at 0x84CE73 (real, unstubbed) which reads
[chitin + m_pObjectGame], then reads [game + m_pGameAreaMaster] at
0x84CE7A and calls the CancelCurrentWeather ILT 0x413A02, stubbed both
sides.  Both ours offsets drifted from their landing literals 0x17EC/
0x37D8 with the layout move (m_pObjectGame now 0x1C54, matching the
exe; the stale chitin seed read back NULL through the real accessor and
faulted the cancel arm at 0x84f3ba).

field_mapped: m_nWeatherLevel WORD this+6 (both), m_nWeatherEndTime
this+8 (both), m_nWeatherDuration this+0x10 (both), m_bUpgrading BYTE
this+0x159 exe / this+0x189 ours; level/upgrading preseeded with
garbage so a missing write is visible.  Write ORDER differs on bands
1-6 (exe stores the level word first, ours the upgrading byte -- MSVC
schedules the constant store first; 0x84CDA7 before 0x84CDAF vs exe
0x5558e0/0x5558e6): disjoint fields, same final state, so those sets
land EQUAL(state,layout).  Band 7 and the cancel arm match exe order
(ours 0x84CE5A/0x84CE5E).

Returns 'void' -- the level/upgrading writes and the CancelCurrentWeather
record (callee-this = the master block pointer, arg = nCurrentTime)
carry the verdict.
"""

CASE = {
    'name': 'CWeather::AdvanceWeatherLevel',
    'short': 'Weather::AdvanceWeatherLevel',
    'exe': 0x5558B0,
    'ours': 'CWeather::AdvanceWeatherLevel',
    'convention': 'thiscall',
    'this_class': 'CWeather',
    'this_size': 0x1A0,
    'members': ('m_nWeatherLevel', 'm_nWeatherEndTime',
                'm_nWeatherDuration', 'm_bUpgrading'),
    'field_mapped': True,
    'extra': {'wtt_orig': 0x8E1C50,
              'wtt_ours': ('map', '?WEATHER_TRANSITION_TIME@CWeather@@2GB'),
              'gchitin_orig': 0x8CF6DC,
              'gchitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'cancel_orig': 0x555640,
              'cancel_ours':
                  ('map', '?CancelCurrentWeather@CWeather@@QAEXPAVCGameArea@@I@Z')},
    'returns': 'void',
}

# exe seams, frozen listing literals (exe cancel arm 0x5559ae -> 0x5559bb):
# the chitin member holding CInfGame* and the CInfGame member carrying
# CancelCurrentWeather's master-area pointer.  ours' two offsets are
# resolved live in build() from the build PDB -- ours' GetObjectGame is
# REAL here (unstubbed), so these are fixture seed offsets, not stub pads;
# the landing literals 0x17EC/0x37D8 drifted with the layout move (ours
# m_pObjectGame now reads 0x1C54, matching the exe).
_CHITIN_GAME = {'orig': 0x1C54}
_GAME_MASTER = {'orig': 0x3812}
_WTT = 150  # compile-time constant, src/CWeather.cpp:35


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x1A0)
    chitin = blk_alloc(0x1C58)
    game = blk_alloc(0x3900)
    master = blk_alloc(0x40)
    t = blk_alloc(4)
    off = ctx['off'][side]
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x1A0,
                [('nCurrentTime', t, 4, 'val')])
    # preseed garbage: every band set must overwrite both fields
    m.set_this(off['m_nWeatherLevel'], struct.pack('<H', 0x5555))
    m.set_this(off['m_bUpgrading'], struct.pack('<B', 0x55))
    # ULONG fields; extremes exceed INT_MAX, so pack unsigned
    m.set_this(off['m_nWeatherEndTime'], struct.pack('<I', inp['end'] & 0xFFFFFFFF))
    m.set_this(off['m_nWeatherDuration'], struct.pack('<I', inp['dur'] & 0xFFFFFFFF))
    m.set_arg('nCurrentTime', 0, struct.pack('<I', inp['t'] & 0xFFFFFFFF))
    # runtime-initialized globals are zero in both loaded images -- poke
    # them (exe reads a dword and masks 16 bits at every use, ours a WORD)
    if side == 'orig':
        m.uc.mem_write(addrs['wtt_orig'], struct.pack('<I', _WTT))
        m.uc.mem_write(addrs['gchitin_orig'], struct.pack('<I', chitin))
        m.uc.mem_write(chitin + _CHITIN_GAME[side], struct.pack('<I', game))
        m.uc.mem_write(game + _GAME_MASTER[side], struct.pack('<I', master))
    else:
        m.uc.mem_write(addrs['wtt_ours'], struct.pack('<H', _WTT))
        m.uc.mem_write(addrs['gchitin_ours'], struct.pack('<I', chitin))
        # ours' GetObjectGame is real, so the fixture seeds OUR memory:
        # [chitin + m_pObjectGame] = game and [game + m_pGameAreaMaster]
        # = master, both offsets resolved live from the build PDB
        # (task-76b layout rule -- no ours-side member offset hard-coded;
        # c4f8fa0 precedent)
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        gog = layout.our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        gmst = layout.our_offsets(pdb, 'CInfGame')['m_pGameAreaMaster'][0]
        m.uc.mem_write(chitin + gog, struct.pack('<I', game))
        m.uc.mem_write(game + gmst, struct.pack('<I', master))
    m.add_stub({'name': 'CWeather::CancelCurrentWeather', 'kind': 'code',
                'addr': addrs['cancel_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'default': {'ret': 0}})
    return m


import struct
from pathlib import Path


def _s(**kw):
    base = dict(dur=1000, end=0, t=0)
    base.update(kw)
    return base


def _n(**kw):
    """Band set by desired nTime: end = t + 6*W + dur - n (mod 2^32)."""
    kw['end'] = (kw.get('t', 0) + 6 * _WTT + kw.get('dur', 1000)
                 - kw.pop('n')) & 0xFFFFFFFF
    return _s(**kw)


SETS = {
    # one set per band (W=150, dur=1000) plus the ladder top
    'band1-l0-up': _n(n=100),
    'band2-l4-up': _n(n=200),
    'band3-l8-up': _n(n=400),
    'band4-l12-up': _n(n=1000),
    'band5-l8-down': _n(n=1500),
    'band6-l4-down': _n(n=1650),
    'band7-l0-down': _n(n=1800),
    'band7-top': _n(n=1899),
    # the cancel arm: records CancelCurrentWeather(master, 0)
    'cancel-arm': _n(n=1900),
    # every band boundary, both sides of each edge
    'b1b2-149': _n(n=149),
    'b1b2-150': _n(n=150),
    'b2b3-299': _n(n=299),
    'b2b3-300': _n(n=300),
    'b3b4-449': _n(n=449),
    'b3b4-450': _n(n=450),
    'b4b5-1449': _n(n=1449),
    'b4b5-1450': _n(n=1450),
    'b5b6-1599': _n(n=1599),
    'b5b6-1600': _n(n=1600),
    'b6b7-1749': _n(n=1749),
    'b6b7-1750': _n(n=1750),
    # duration feeds bands 4-7: negative duration shifts the ladder down
    'neg-duration-band3': _s(dur=-500),          # n=400  -> band 3
    'neg-duration-band1': _s(dur=-860),          # n=40   -> band 1
    'neg-duration-cancel': _s(dur=-450),         # n=450  >= every edge
    # dur + 900 boundary driven from the duration side
    'dur-top-band7': _n(dur=549, n=1448),        # n = dur+900-1
    'dur-top-cancel': _n(dur=550, n=1450),       # n = dur+900
    # negative end time pushes nTime past the whole ladder -> cancel
    'neg-endtime-cancel': _s(end=-1000),         # n=2900
    # the 32-bit wrap of nTime (t + 6*W + dur - end mod 2^32)
    'time-wrap-band1': _s(t=0xFFFFF8F8),         # wraps to 100 -> band 1
    'time-max-band4': _n(t=0x7FFFFFFF, n=1000),  # end wraps past INT_MAX
    'time-max-cancel': _s(t=0x7FFFFFFF),         # n=0x8000076C, arg max
    'time-ffffffff-band7': _s(t=0xFFFFFFFF),     # wraps to 1899 -> band 7
    # duration extremes: 0, INT_MAX, top-bit set (unsigned ladder paths)
    'dur-0-band5': _s(dur=0, end=400),           # n=500  -> band 5
    'dur-0-cancel': _s(dur=0),                   # n=900  >= dur+900
    'dur-max-band4': _n(dur=0x7FFFFFFF, n=1000),
    'dur-max-cancel': _s(dur=0x7FFFFFFF),        # n=0x80000383 >= dur+900
    'dur-min-band4': _n(dur=0x80000000, n=1048),
    'dur-min-band7': _n(dur=0x80000000, n=0x80000300),  # past the wrapped
    #                                                 b4 edge, inside b7
    'dur-min-cancel': _s(dur=0x80000000),        # n=0x80000384 = dur+900
    # end-time extreme: everything below wraps above the ladder
    'end-max-cancel': _s(end=0x7FFFFFFF),
}
