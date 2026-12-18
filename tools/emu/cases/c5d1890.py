"""0x5D1890 CInfinity::SetDawn(nIntensity) (differential emu), clone of the
SetDusk case c5d1a40 (sibling fade, evidence docs/evidence/5D1890.md).

SetDawn fades the dawn global + rain palette COLORREFs toward the
prime-dawn (nIntensity < 0x80) or day (>= 0x80) extreme with
CInfinity::GetFadedColor and stores m_dayLightIntensity; when the area
type is neither a dawn/dusk area (bit 0x2) nor the dawn-dusk window
(bit 0x40) it walks the multiplayer forward chain instead (session open
-> session hosting -> CInfGame::ExtendedDayNightAreaActive ->
SetDawnMultiHost, which plays the DAWNMOVIE and sets m_bMovieBroadcast).

Arm split (both sides): areaType bit 0x40 exits, bit 0x2 enters the
fade, anything else takes the else arm.  In the fade arm the exe doubles
the byte (`shl`) into the arg1 slot and computes per-channel
(bright-dark)*n>>8 + dark folds; ours calls the real 0x65DE70
GetFadedColor twice.  Unstubbed callee calls execute natively and are
not compared, so the fade sets compare the exe's folded arithmetic
against ours' real function -- any fold divergence in n shows as a
member-write DIFF.  The dayLight store ORDER differs (exe: global,
dayLight, rain at 0x5D19xx/0x5D1A07/0x5D1A26; ours stores dayLight
first), so the fade sets land EQUAL(state), not EQUAL.

Arg1 slot: the exe scribbles nNew = nIntensity*2 (low byte only) back
into the arg1 stack slot before consuming it; the dayLight store reads
the ORIGINAL byte on both sides (exe loads before the scribble, ours
keeps nIntensity in a spill).  The second arg slot (ours'
bPlayDayNightMovie, unused in both bodies) is provided so ours' ret 8
epilogue stays balanced; neither side reads it.

Member offsets reconciled by field_mapped (exe dayLight 0x15C / global
0x1B6 / rain 0x1BA / areaType 0x158 / movB 0x19B).  Ours-side plants
(m_areaType, m_bMovieBroadcast) are read live from the build PDB --
nothing pinned.

Else arm: the exe inlines the three getters as direct byte reads
(chitin+0x1032 session open, +0x1033 hosting) and the movie tail
inline; ours calls GetSessionOpen / GetSessionHosting / GetObjectGame /
ExtendedDayNightAreaActive / SetDawnMultiHost through incremental-link
thunks.  All five are stubbed inline_ok on ours (the exe side stubs
only ExtDNA 0x5AFE60, whose real body derefs the game object), so the
compared call lists stay empty and the compare is the write sequence.

Undrivable: the else arm's movie tail (CResRef ctor "DAWNMOVIE" +
ReadyMovie + m_bMovieBroadcast = 1).  The exe inlines SetDawnMultiHost,
so its m_bMovieBroadcast=1 write happens inside SetDawn itself, while
ours reaches the same write only through the (stubbed) call -- a stub
cannot write members.  Both short-circuits that PRECEDE the tail are
driven instead: the exe's dawn movie fires only when nIntensity >= 0x80
(`jb` below the bound exits) and m_bMovieBroadcast == 1 exits at the
second test -- SetDusk's else arm was the mirror (movie fires at
< 0x80, `jae` at 0x5D1A9B exits at/above the bound).
"""

import struct
from pathlib import Path

# exe-side frozen listing literals (SetDawn 0x5D1890 listing)
EXE_AREA_TYPE = 0x158      # CInfinity m_areaType (WORD)
EXE_MOVB = 0x19B           # CInfinity m_bMovieBroadcast
EXE_CHITIN_OPEN = 0x1032   # session-open byte (exe's inlined getter read)
EXE_CHITIN_HOST = 0x1033   # session-hosting byte
EXE_CHITIN_GAME = 0x1C54   # CBaldurChitin m_pObjectGame
EXE_EXTDNA = 0x5AFE60      # CInfGame::ExtendedDayNightAreaActive


CASE = {
    'name': 'CInfinity::SetDawn',
    'short': 'dawn palette fade + MP forward gates',
    'exe': 0x5D1890,
    'ours': 'CInfinity::SetDawn',
    'convention': 'thiscall',
    'this_class': 'CInfinity',
    'this_size': 0x1D0,
    'members': (),
    'field_mapped': True,   # exe 0x15C/0x1B6/0x1BA -> ours' live offsets
    'returns': 'void',
    'extra': {
        'chitin_orig': 0x8CF6D8,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'chitinb_orig': 0x8CF6DC,
        'chitinb_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'extdna_orig': EXE_EXTDNA,
        'extdna_ours': ('map', '?ExtendedDayNightAreaActive@CInfGame@@QAEEXZ'),
        'sessopen_ours': ('map', '?GetSessionOpen@CNetwork@@QAEEXZ'),
        'sesshost_ours': ('map', '?GetSessionHosting@CNetwork@@QAEEXZ'),
        'getgame_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'sdmh_ours': ('map', '?SetDawnMultiHost@CInfinity@@QAEXE@Z'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    chitin = blk_alloc(0x2000)   # spans exe's inlined flag reads 0x1032/3
    bchitin = blk_alloc(0x2000)  # spans exe's m_pObjectGame deref 0x1C54
    b_n = blk_alloc(4)           # nIntensity (val)
    b_m = blk_alloc(4)           # arg2 slot (unused, keeps ours' ret 8 sane)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('nIntensity', b_n, 4, 'val'), ('arg2', b_m, 4, 'val')])

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        co = layout.our_offsets(pdb, 'CInfinity')
        area_off = co['m_areaType'][0]
        movb_off = co['m_bMovieBroadcast'][0]
    else:
        area_off = EXE_AREA_TYPE
        movb_off = EXE_MOVB

    # chitin/baldur-chitin global slots -> the shared blocks (identical
    # plants both sides; ours' stubbed getters never read them, the
    # exe's inlined getter reads and game deref do)
    m.uc.mem_write(addrs['chitin_' + side], pack('<I', chitin))
    m.uc.mem_write(addrs['chitinb_' + side], pack('<I', bchitin))
    m.uc.mem_write(chitin + EXE_CHITIN_OPEN, bytes([inp.get('open', 0)]))
    m.uc.mem_write(chitin + EXE_CHITIN_HOST, bytes([inp.get('hosting', 0)]))
    m.uc.mem_write(bchitin + EXE_CHITIN_GAME, pack('<I', 0x12340000))

    # per-side areaType + movie-broadcast plants (reads not compared)
    m.uc.mem_write(this + area_off, pack('<H', inp['areaType']))
    m.uc.mem_write(this + movb_off, bytes([inp.get('movieB', 0)]))

    m.uc.mem_write(b_n, pack('<I', inp['nIntensity']))
    m.uc.mem_write(b_m, pack('<I', 0))

    # ---- forward-chain calls: all inline_ok (the exe inlines the
    # getters as flag reads and SetDawnMultiHost into itself, so the
    # compared call lists stay empty on both sides) ----
    if side == 'ours':
        m.add_stub({
            'name': 'CNetwork::GetSessionOpen',
            'kind': 'code', 'addr': addrs['sessopen_ours'],
            'conv': 'thiscall', 'nargs': 0, 'pop': 0,
            'default': {'ret': inp.get('open', 0)}, 'inline_ok': True,
        })
        m.add_stub({
            'name': 'CNetwork::GetSessionHosting',
            'kind': 'code', 'addr': addrs['sesshost_ours'],
            'conv': 'thiscall', 'nargs': 0, 'pop': 0,
            'default': {'ret': inp.get('hosting', 0)}, 'inline_ok': True,
        })
        m.add_stub({
            'name': 'CBaldurChitin::GetObjectGame',
            'kind': 'code', 'addr': addrs['getgame_ours'],
            'conv': 'thiscall', 'nargs': 0, 'pop': 0,
            'default': {'ret': 0}, 'inline_ok': True,
        })
        m.add_stub({
            'name': 'CInfGame::ExtendedDayNightAreaActive',
            'kind': 'code', 'addr': addrs['extdna_ours'],
            'conv': 'thiscall', 'nargs': 0, 'pop': 0,
            'default': {'ret': inp.get('extdna', 0)}, 'inline_ok': True,
        })
        m.add_stub({
            'name': 'CInfinity::SetDawnMultiHost',
            'kind': 'code', 'addr': addrs['sdmh_ours'],
            'conv': 'thiscall', 'nargs': 1, 'pop': 4,
            'default': {'ret': 0}, 'inline_ok': True,
        })
    else:
        m.add_stub({
            'name': 'CInfGame::ExtendedDayNightAreaActive',
            'kind': 'code', 'addr': addrs['extdna_orig'],
            'conv': 'thiscall', 'nargs': 0, 'pop': 0,
            'default': {'ret': inp.get('extdna', 0)}, 'inline_ok': True,
        })

    return m


SETS = {
    # ---- fade arm: exe's inline folds vs ours' real GetFadedColor ----
    # PRIMEDAWN arm (nIntensity < 0x80), two intensities.
    'set1-fade40': {'areaType': 0x2, 'nIntensity': 0x40},
    'set2-fade20': {'areaType': 0x2, 'nIntensity': 0x20},
    # DAY arm (nIntensity >= 0x80), two intensities.
    'set3-fadeC0': {'areaType': 0x2, 'nIntensity': 0xC0},
    'set4-fadeFF': {'areaType': 0x2, 'nIntensity': 0xFF},
    # ---- area-type gate ----
    # dawn-dusk window bit 0x40: straight exit, no writes.
    'set5-gate40': {'areaType': 0x40, 'nIntensity': 0x20},
    # ---- else arm: MP forward chain, gate by gate ----
    'set6-else-closed':  {'areaType': 0x0, 'nIntensity': 0x40,
                          'open': 0, 'hosting': 0, 'extdna': 0},
    'set7-else-nothost': {'areaType': 0x0, 'nIntensity': 0x40,
                          'open': 1, 'hosting': 0, 'extdna': 0},
    'set8-else-extdna0': {'areaType': 0x0, 'nIntensity': 0x40,
                          'open': 1, 'hosting': 1, 'extdna': 0},
    # extDNA true but nIntensity < 0x80: exe's `jb` exits before the
    # movie tail; ours forwards to the (stubbed) SetDawnMultiHost.
    'set9-else-low':     {'areaType': 0x0, 'nIntensity': 0x40,
                          'open': 1, 'hosting': 1, 'extdna': 1},
    # m_bMovieBroadcast already 1: exe's second test exits before the
    # tail (the dawn movie fires only when the byte is 0 and n >= 0x80).
    'set10-else-movied': {'areaType': 0x0, 'nIntensity': 0xC0,
                          'open': 1, 'hosting': 1, 'extdna': 1, 'movieB': 1},
}
