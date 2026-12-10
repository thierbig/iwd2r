"""0x556970 CWeather::SetWind -- the three-level wind mixer (evidence
docs/evidence/556970.md).  Entry stores the FULL DWORD nLevelPercentage into
m_nWindVolumeLevel (exe 0x556abd `mov dword [esi+0x15E], edx` -- a 32-bit
member, ours m_nWindVolumeLevel is DWORD too) BEFORE the area gate
(`test byte [area+0x40], 4` / ours m_header.m_areaType & 4) and the switch on
(SHORT)nWindLevel.  Level 0 = the OFF arm: if m_bWindOn, Stop() the sound,
run the SetResRef dance against an empty CResRef temp (op==(member, temp)
early-out, else pRes guard -> op!=(member, "") -> bLoading guard ->
CancelRequest, then the temp=="" empty arm: pRes=0 + operator=(char* temp)),
clear m_bWindOn, and on bResetAmbients re-derive the visible area and
ApplyWindToAmbients(100).  Levels 16/32/48: same dance against the exe's
SOUND_WIND global 0x8E1C40 (0x10/0x20 arms inline the compare; 0x30 arm calls
the out-of-line SetResRef helper 0x4EBF40(this=this+0xF8, &wind, 1, 1)),
SetChannel(1, 0), Play(TRUE), m_bWindOn=1, then the per-level volume mix:
level*20|50|100/T with the 0x10 arm splitting on the SIGNED compare
level > T/5 (0x66666667 magic at 0x556dec) -- below: SetVolume(0) +
ApplyWindToAmbients(100 - BYTE(level*500/T)); above: SetVolume((20*level -
20*(T/5))/(T - T/5)).  Every arm stores the level into m_nWindLevel
(word 0x18); the gate-closed and unknown-level paths store only
m_nWindVolumeLevel.

Ours' SetWind (src/CWeather.cpp) matches arm-for-arm; the exe's second gate
test at 0x556e8a-je 0x556e8a (0x10 arm) shares one store target and is dead
code -- no divergence vs ours' single gate.  The off-arm GetResObject arm
(0x556a1d) is dead on both sides: the dance temp is always built from the
exe's "" literal 0x8C5CF8 (and ours' newref is an empty CResRef), so the
empty arm is always taken.  No CResRef leaf op is stubbed anywhere: the
branch decisions run on real seeded bytes on both sides.

Stub waivers, none hiding a semantic diff:
- CSound::Stop/SetChannel/Play/SetVolume stubbed BOTH sides (audio-owned
  bodies; their interiors are CSound's row).  Receivers masked: the CSound
  subobject sits at exe this+0xF4 / ours this+0xFC (drifted pointer values);
  their ARGUMENTS compare in full (channel 1 + area 0, replay TRUE, and every
  SetVolume result -- the volume arithmetic is the semantic check here).
- CGameArea::ApplyWindToAmbients stubbed BOTH sides, receiver AND byte arg
  compare in full (receiver = the shared area block; the 100/60/84-style
  argument is the second semantic check).
- CDimm::GetResObject stubbed BOTH sides, masks [0, 0, None, None]: receiver
  is g_pChitin+0x542 garbage on both sides (the emu never seeds g_pChitin;
  the stub never derefs it), the CResRef& is a per-side stack temp / global
  address; the constants 4 and 1 compare IN FULL.  default ret = the shared
  fakeres block (nonzero -> the success arm on both sides; set getres-fail
  overrides it to 0 to drive the fail arm).
- CRes::Request / CRes::CancelRequest stubbed BOTH sides, receiver compares
  (fakeres / the seeded pRes -- same block addresses both sides).
- ours-only @__security_check_cookie@4 inline_ok (our /GS; absent in VC6) and
  ours-only memcpy IAT stub (action 'copy', inline_ok) in case our CResRef
  helpers copy through the CRT; the exe's VC6 CRT is statically linked.

Global seeds (both sides' images hold ZEROS here -- every one of these is
runtime-initialized, the exe by static init 0x555370/0x555390, ours by
??__E initializers -- so the fixture plants the derived values):
- SOUND_WIND = "AMB_E02B" (8 bytes, no terminator): both sides upper-case
  "Amb_E02b" through the real CResRef ctor at load; the case seeds the equal
  result.  exe 0x8E1C40, ours ?SOUND_WIND@CWeather@@2VCResRef@@B.
- transition time = 150: both sides compute WEATHER_TRANSITION_TIME as
  10 * CTimerWorld::TIMESCALE_MSEC_PER_SEC (15, src/CTimerWorld.cpp) -- exe
  word 0x8E1C50 (read `mov ecx, [0x8e1c50]; and ecx, 0xffff` at 0x556b49),
  ours BYTE ?WEATHER_TRANSITION_TIME@CWeather@@2GB.
- VOLUME_LIGHT/MEDIUM/HEAVY = 20/50/100 (src/CWeather.h constants): seeded
  ours-side only -- the exe folds them as immediates; ours reads its globals.

Layout: exe members end 0x168 (m_nWindVolumeLevel DWORD 0x15E,
m_nRainVolumeLevel 0x162, m_bReInitialize 0x166); ours m_sndWind 0xFC /
m_bWindOn 0x160 / tail ends 0x174 -- every member write lands at a drifted
offset, so the verdicts are EQUAL(layout); the calls, arguments and branch
decisions compare in full.  All seeds come from ctx['off'][side] (exe frozen
header comments, ours live PDB) plus the chain offsets read at run time --
exe listing literals (0x1C54 game ptr at 0x556ac8, 0x37E0/0x37E2 visible
index + gameAreas at 0x556ad0/d6, areaType 0x40 at 0x556add), ours via
layout.our_offsets / nested_offset.

MEASURED (oracle emu --build, 2026-12-09): 15 sets, all EQUAL -- 7
EQUAL(layout) (sets whose writes stay inside the drifted members) and 8
EQUAL(state,layout); see the sets below for the arm each one pins.
"""

from pathlib import Path
import struct

# exe-side listing literals (listing-verified: 0x556ac8 / 0x556ad0 /
# 0x556ad6 / 0x556add)
EXE_GAME_OFF = 0x1C54     # CBaldurChitin::m_pObjectGame
EXE_VIS_OFF = 0x37E0      # CInfGame visible-area index (byte)
EXE_AREAS_OFF = 0x37E2    # CInfGame m_gameAreas base (stride 4)
EXE_AREATYPE_OFF = 0x40   # CGameArea m_header.m_areaType
CHITIN_SZ = 0x1C58
GAME_SZ = 0x3814
AREA_SZ = 0x50

CASE = {
    'name': 'CWeather::SetWind',
    'short': 'Weather::SetWind',
    'exe': 0x556970,
    'ours': 'CWeather::SetWind',
    'convention': 'thiscall',
    'this_class': 'CWeather',
    'this_size': 0x174,     # exe members end 0x168; ours tail ends 0x174
    'members': ('m_sndWind', 'm_bWindOn'),
    'field_mapped': True,
    'extra': {
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'windres_orig': 0x8E1C40,
        'windres_ours': ('map', '?SOUND_WIND@CWeather@@2VCResRef@@B'),
        'trans_orig': 0x8E1C50,
        'trans_ours': ('map', '?WEATHER_TRANSITION_TIME@CWeather@@2GB'),
        'voll_ours': ('map', '?VOLUME_LIGHT@CWeather@@2GB'),
        'volm_ours': ('map', '?VOLUME_MEDIUM@CWeather@@2GB'),
        'volh_ours': ('map', '?VOLUME_HEAVY@CWeather@@2GB'),
        'stop_orig': 0x7AA910,
        'stop_ours': ('map', '?Stop@CSound@@QAEHXZ'),
        'chan_orig': 0x7AA4B0,
        'chan_ours': ('map', '?SetChannel@CSound@@QAEHHI@Z'),
        'play1_orig': 0x7A9B10,
        'play1_ours': ('map', '?Play@CSound@@QAEHH@Z'),
        'setv_orig': 0x7AA730,
        'setv_ours': ('map', '?SetVolume@CSound@@QAEHH@Z'),
        'apply_orig': 0x46A7B0,
        'apply_ours': ('map', '?ApplyWindToAmbients@CGameArea@@QAEXE@Z'),
        'getres_orig': 0x786DF0,
        'getres_ours': ('map',
                        '?GetResObject@CDimm@@QAEPAVCRes@@ABVCResRef@@GH@Z'),
        'req_orig': 0x77E610,
        'req_ours': ('map', '?Request@CRes@@QAEHXZ'),
        'cancel_orig': 0x77E370,
        'cancel_ours': ('map', '?CancelRequest@CRes@@QAEHXZ'),
        # ours-only /GS cookie check + CRT copy path (inline_ok)
        'secchk_ours': ('map', '@__security_check_cookie@4'),
        'memcpy_ours': ('import', 'memcpy'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO                    # same block addresses both sides
    pack = struct.pack
    this = blk_alloc(max(CASE['this_size'], ctx.get('our_end') or 0))
    chitin = blk_alloc(CHITIN_SZ)
    game = blk_alloc(GAME_SZ)
    area = blk_alloc(AREA_SZ)
    fakeres = blk_alloc(0x10)              # GetResObject's success return

    m = Machine(side, pe, addrs[side], 'thiscall', this,
                max(CASE['this_size'], ctx.get('our_end') or 0),
                [('nWindLevel', blk_alloc(4), 4, 'val'),
                 ('nLevelPercentage', blk_alloc(4), 4, 'val'),
                 ('bResetAmbients', blk_alloc(4), 4, 'val')])
    for i, nm in enumerate(('nWindLevel', 'nLevelPercentage',
                            'bResetAmbients')):
        m.set_arg(nm, 0, pack('<I', inp['args'][i]))

    # per-side offsets: exe from the listings, ours from the live build
    # PDB (never literals)
    off = ctx['off'][side]
    if side == 'orig':
        ch = EXE_GAME_OFF
        vis, areas = EXE_VIS_OFF, EXE_AREAS_OFF
        at = EXE_AREATYPE_OFF
        snd = off['m_sndWind']
        bl, pr, cr = snd + 4, snd + 8, snd + 0xC
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        ch = layout.our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        inf = layout.our_offsets(pdb, 'CInfGame')
        vis = inf['m_visibleArea'][0]
        areas = inf['m_gameAreas'][0]
        nt = layout.nested_offset(pdb, 'CGameArea',
                                  ('m_header', 'm_areaType'))
        at = nt[0] if isinstance(nt, tuple) else nt
        snd = off['m_sndWind']
        cs = layout.our_offsets(pdb, 'CSound')
        bl = snd + cs['bLoading'][0]
        pr = snd + cs['pRes'][0]
        cr = snd + cs['cResRef'][0]
        # ours' runtime-initialized CWeather statics (image holds zeros)
        m.uc.mem_write(addrs['windres_ours'], b'AMB_E02B')
        m.uc.mem_write(addrs['trans_ours'], pack('<B', 150))
        m.uc.mem_write(addrs['voll_ours'], pack('<B', 20))
        m.uc.mem_write(addrs['volm_ours'], pack('<B', 50))
        m.uc.mem_write(addrs['volh_ours'], pack('<B', 100))
    assert ch + 4 <= CHITIN_SZ
    assert areas + inp['vis'] * 4 + 4 <= GAME_SZ
    assert at + 1 <= AREA_SZ
    assert cr + 8 <= max(CASE['this_size'], ctx.get('our_end') or 0)

    # exe-side runtime-initialized globals (static init 0x555370/0x555390)
    if side == 'orig':
        m.uc.mem_write(addrs['windres_orig'], b'AMB_E02B')
        m.uc.mem_write(addrs['trans_orig'], pack('<H', 150))

    # chitin -> game -> area chain, planted at per-side live offsets;
    # ours runs its real GetObjectGame/GetVisibleArea getters over the plant
    m.uc.mem_write(addrs['chitin_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + ch, pack('<I', game))
    m.uc.mem_write(game + vis, pack('<B', inp['vis']))
    m.uc.mem_write(game + areas + inp['vis'] * 4, pack('<I', area))
    m.uc.mem_write(area + at, pack('<B', inp['areatype']))

    # weather state at each side's live member offsets
    m.set_this(off['m_bWindOn'], pack('<B', inp['windon']))
    m.set_this(bl, pack('<I', inp.get('bloading', 0)))
    pres = fakeres if inp.get('pres') == 'fakeres' else inp.get('pres', 0)
    m.set_this(pr, pack('<I', pres))
    m.set_this(cr, inp['member'].ljust(8, b'\0'))

    def stub(name, addr, conv, nargs, pop, masks=None, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        if masks is not None:
            d['arg_masks'] = masks
        d.update(kw)
        m.add_stub(d)

    stub('CSound::Stop', addrs['stop_' + side], 'thiscall', 0, 0,
         [0], ret=0)                       # drifted CSound subobject this
    stub('CSound::SetChannel', addrs['chan_' + side], 'thiscall', 2, 8,
         [0, None, None], ret=0)           # 1 and 0 compare
    stub('CSound::Play', addrs['play1_' + side], 'thiscall', 1, 4,
         [0, None], ret=0)                 # TRUE compares
    stub('CSound::SetVolume', addrs['setv_' + side], 'thiscall', 1, 4,
         [0, None], ret=0)                 # the volume result compares
    stub('CGameArea::ApplyWindToAmbients', addrs['apply_' + side],
         'thiscall', 1, 4,
         [None, None], ret=0)              # area and the byte compare
    stub('CDimm::GetResObject', addrs['getres_' + side], 'thiscall', 3, 12,
         [0, 0, None, None],               # garbage this + per-side resref&
         default={'ret': inp.get('getres', fakeres)})
    stub('CRes::Request', addrs['req_' + side], 'thiscall', 0, 0,
         [None], ret=0)                    # receiver fakeres compares
    stub('CRes::CancelRequest', addrs['cancel_' + side], 'thiscall', 0, 0,
         [None], ret=0)                    # receiver seeded pRes compares
    if side == 'ours':
        stub('@__security_check_cookie@4', addrs['secchk_ours'], 'cdecl',
             0, 0, ret=0, inline_ok=True)
        m.add_stub({'name': 'memcpy', 'kind': 'iat',
                    'addr': addrs['memcpy_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'copy',
                    'inline_ok': True})
    # every CResRef leaf op stays REAL on both sides (exe's inlined dance /
    # out-of-line helper 0x4EBF40 vs ours' SetResRef COMDAT -- standing
    # parity waiver docs/evidence/52F760.md); branch decisions run on the
    # real seeded member/global bytes on both sides.
    return m


SETS = {
    # level 0 OFF arms
    # member already "" -> op== early-out, Stop only, no ambients reset
    'off-on': dict(args=(0, 0, 0), windon=1, member=b'', pres=0, vis=2,
                   areatype=4),
    # member "AMB_E02B" + live request -> CancelRequest + empty assign +
    # bResetAmbients -> ApplyWindToAmbients(100)
    'off-amb': dict(args=(0, 0, 1), windon=1, member=b'AMB_E02B',
                    pres='fakeres', bloading=1, vis=2, areatype=4),
    # nonzero levels: entry dword store, then...
    # area without the bit-4 areaType -> m_nWindVolumeLevel store only
    'gate-closed': dict(args=(16, 12, 0), windon=0, member=b'', pres=0,
                        vis=2, areatype=0xFB),
    # unknown level 8 -> switch miss, store only
    'unknown-level': dict(args=(8, 77, 0), windon=0, member=b'', pres=0,
                          vis=2, areatype=4),
    # level 16 (VOLUME_LIGHT arm): fresh sound, below-fifth volume +
    # ambients
    'l16-on-new': dict(args=(16, 12, 0), windon=0, member=b'', pres=0,
                       vis=2, areatype=4),
    # level 16 above-fifth: SetVolume only, no ambients
    'l16-on-new-above': dict(args=(16, 90, 0), windon=0, member=b'',
                             pres=0, vis=2, areatype=4),
    # level 16 with pct 0x80000000: pins the SIGNED level>T/5 compare
    # (negative -> below arm) and the 32-bit level*500 wrap
    'l16-signed': dict(args=(16, 0x80000000, 0), windon=0, member=b'',
                       pres=0, vis=2, areatype=4),
    # GetResObject fail arm: pRes=0 + empty assign, still channel/play/mix
    'getres-fail': dict(args=(16, 12, 0), windon=0, member=b'', pres=0,
                        vis=2, areatype=4, getres=0),
    # level 16 volume-only (dance skipped: member == SOUND_WIND)
    'l16-on-vol': dict(args=(16, 5, 0), windon=1, member=b'AMB_E02B',
                       pres='fakeres', bloading=1, vis=2, areatype=4),
    'l16-on-vol-above': dict(args=(16, 50, 0), windon=1,
                             member=b'AMB_E02B', pres='fakeres', bloading=1,
                             vis=2, areatype=4),
    # level 32 (VOLUME_MEDIUM arm): fresh + volume-only
    'l32-on-new': dict(args=(32, 10, 0), windon=0, member=b'', pres=0,
                       vis=2, areatype=4),
    'l32-on-vol': dict(args=(32, 10, 0), windon=1, member=b'AMB_E02B',
                       pres='fakeres', bloading=1, vis=2, areatype=4),
    # level 48 (VOLUME_HEAVY arm through the out-of-line SetResRef helper
    # 0x4EBF40): fresh + volume-only
    'l48-on-new': dict(args=(48, 10, 0), windon=0, member=b'', pres=0,
                       vis=2, areatype=4),
    'l48-on-vol': dict(args=(48, 10, 0), windon=1, member=b'AMB_E02B',
                       pres='fakeres', bloading=1, vis=2, areatype=4),
    # different visible-area index than the other sets (chain, not
    # slot-0-only)
    'l16-vis5': dict(args=(16, 12, 0), windon=0, member=b'', pres=0,
                     vis=5, areatype=4),
}
