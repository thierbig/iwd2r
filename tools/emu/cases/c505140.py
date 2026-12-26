"""0x505140 CMessageScreenShake::Run() -- void, no args.

    if (g_pBaldurChitin->GetObjectGame()->GetOptions()->m_bAllScreenShake) {
        if (m_bOverride
            || !(g_pBaldurChitin->GetObjectGame()->GetVisibleArea()
                 ->GetInfinity()->m_bScreenShake)) {
            ...GetVisibleArea()->GetInfinity()->SetScreenShake(
                TRUE, m_duration, CPoint(m_magnitudeX, m_magnitudeY));
        }
    }

FINDING (fixed in this row): the rebuild's inner gate was
`m_bOverride || GetInfinity()->m_bScreenShake` -- inverted polarity.
The exe reads the shake state at 0x505170 (`mov edx,[eax+0x758]`,
= area+0x4CC embedded CInfinity + m_bScreenShake 0x28C) and at
0x505176/0x505178 (`test edx,edx`; `jne 0x5051B6` -> epilogue) SKIPS
the SetScreenShake call when it is already nonzero -- "already
shaking, don't restart" -- while m_bOverride forces the call at
0x50515F.  Ours called only when the state was nonzero, so a shake
could never start from idle.  Corrected ours to
`!...->m_bScreenShake`; set2-shaking pins the flip (pre-fix it was
the DIFF: ours 1 call vs exe 0).

Everything is inlined in the exe: options dword [game+0x44BC]
(m_cOptions 0x43EA + m_bAllScreenShake 0xD2), index byte
[game+0x37E0] (m_visibleArea), area ptr [game+0x37E2+i*4]
(m_gameAreas[i]), shake dword [area+0x758], and the call setup
0x50517A-0x5051AB (receiver area+0x4CC, TRUE, duration, &CPoint).
The only real call on either side is CInfinity::SetScreenShake
(BOOL, WORD, const CPoint&) at 0x5D1040 / ours map
(?SetScreenShake@CInfinity@@QAEXHGABVCPoint@@@Z); ours'
GetObjectGame/GetOptions/GetVisibleArea/GetInfinity are out of line
(cross-TU) and get one-sided inline_ok stubs returning the planted
addresses.

NOT COMPARED: the CPoint content.  Both sides construct
CPoint(m_magnitudeX, m_magnitudeY) in their own frame and push its
address (exe 0x505194 `lea edx,[esp+4]`; stack data is dropped by
the verdict), so the stub sees a normalized 'STACK*' token.
m_duration carries the compared call argument: exe 0x505182
`mov cx,word ptr [ecx+0xC]` + 0x5051A1 `push ecx` leaves a dead high
word (Task 165 pattern), so that arg is masked at its declared WORD
width (0xFFFF).  Sets still vary m_magnitudeX/Y so a future
content-compare picks them up.

The gate chain is reads only -- no runtime stores anywhere, so plain
arena blocks suffice and nothing lands in a tracked region:
chitin global -> [chitin+0x1C54] game -> [game+0x37E0] index ->
[game+0x37E2+4] area -> [area+0x758] gate.  Ours-side offsets are
asserted live against the exe constants in build() (m_cOptions
0x43EA, m_bAllScreenShake 0xD2, m_visibleArea 0x37E0, m_gameAreas
0x37E2, m_cInfinity 0x4CC, m_bScreenShake 0x28C).

Sets: a 4-cell truth table over (m_bAllScreenShake, m_bOverride,
m_bScreenShake) -- fire / already-shaking(skip) / override-forces /
options-off(skip) -- plus an extremes set on the firing path
(duration 0x7FFF, magnitudes at CHAR bounds).  Visible with
--verbose as the call count flip 1/1 vs 0/0 and the masked duration.
"""

import struct
from pathlib import Path

# exe side: frozen-binary offsets (ours build() asserts the live ones).
CHITIN_GAME_EXE = 0x1C54    # CBaldurChitin::m_pObjectGame
OPT_SHAKE_EXE = 0x44BC      # m_cOptions 0x43EA + CGameOptions::m_bAllScreenShake 0xD2
VISAREA_IDX_EXE = 0x37E0    # CInfGame::m_visibleArea (byte index)
GAME_AREAS_EXE = 0x37E2     # CInfGame::m_gameAreas[i]
AREA_INF_EXE = 0x4CC        # CGameArea::m_cInfinity (embedded)
INF_SHAKE_EXE = 0x28C       # CInfinity::m_bScreenShake

CASE = {
    'name': 'CMessageScreenShake::Run',
    'short': 'MsgScreenShake::Run',
    'exe': 0x505140,
    'ours': ('map', '?Run@CMessageScreenShake@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CMessageScreenShake',
    'this_size': 0x14,        # 0xC CMessage head + WORD + 2 CHAR + BOOLEAN
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'extra': {'chitin_orig': 0x8CF6DC,
              'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'setscreen_orig': 0x5D1040,
              'setscreen_ours': ('map', '?SetScreenShake@CInfinity@@'
                                       'QAEXHGABVCPoint@@@Z'),
              'getgame_ours': ('map', '?GetObjectGame@CBaldurChitin@@'
                                      'QAEPAVCInfGame@@XZ'),
              'getopt_ours': ('map', '?GetOptions@CInfGame@@'
                                     'QAEPAVCGameOptions@@XZ'),
              'getvisarea_ours': ('map', '?GetVisibleArea@CInfGame@@'
                                         'QAEPAVCGameArea@@XZ'),
              'getinf_ours': ('map', '?GetInfinity@CGameArea@@'
                                     'QAEPAVCInfinity@@XZ')},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_PTR, BLK_LO, Machine, blk_alloc
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        inf = layout.our_offsets(pdb, 'CInfGame')
        opt = layout.our_offsets(pdb, 'CGameOptions')
        cga = layout.our_offsets(pdb, 'CGameArea')
        ci = layout.our_offsets(pdb, 'CInfinity')
        msg = layout.our_offsets(pdb, 'CMessageScreenShake')
        assert inf['m_cOptions'][0] == 0x43EA, 'm_cOptions moved'
        assert opt['m_bAllScreenShake'][0] == 0xD2, 'm_bAllScreenShake moved'
        assert inf['m_visibleArea'][0] == VISAREA_IDX_EXE, 'm_visibleArea moved'
        assert inf['m_gameAreas'][0] == GAME_AREAS_EXE, 'm_gameAreas moved'
        assert cga['m_cInfinity'][0] == AREA_INF_EXE, 'm_cInfinity moved'
        assert ci['m_bScreenShake'][0] == INF_SHAKE_EXE, 'm_bScreenShake moved'
        assert msg['m_duration'][0] == 0xC, 'm_duration moved'
        assert msg['m_magnitudeX'][0] == 0xE, 'm_magnitudeX moved'
        assert msg['m_magnitudeY'][0] == 0xF, 'm_magnitudeY moved'
        assert msg['m_bOverride'][0] == 0x10, 'm_bOverride moved'
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x14)
    chitin = blk_alloc(0x2000)
    game = blk_alloc(0x4500)
    area = blk_alloc(0x800)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x14, [])
    m.uc.mem_write(this + 0, struct.pack('<I', 0))    # keep this snapshot 0
    m.uc.mem_write(this + 0xC, struct.pack('<H', inp['dur']))   # m_duration
    m.uc.mem_write(this + 0xE, struct.pack('<b', inp['mx']))    # m_magnitudeX
    m.uc.mem_write(this + 0xF, struct.pack('<b', inp['my']))    # m_magnitudeY
    m.uc.mem_write(this + 0x10, struct.pack('<B', inp['ovr']))  # m_bOverride
    idx = 1    # fixed visible-area index for every set
    m.uc.mem_write(chitin + CHITIN_GAME_EXE, struct.pack('<I', game))
    m.uc.mem_write(game + OPT_SHAKE_EXE, struct.pack('<I', inp['opt']))
    m.uc.mem_write(game + VISAREA_IDX_EXE, struct.pack('<B', idx))
    m.uc.mem_write(game + GAME_AREAS_EXE + idx * 4, struct.pack('<I', area))
    m.uc.mem_write(area + AREA_INF_EXE + INF_SHAKE_EXE,
                   struct.pack('<I', inp['shake']))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    if side == 'ours':
        # exe inlined all four accessors; ours calls them out of line.
        # inline_ok: executed for their return value, dropped from the
        # compared call list (the exe has no counterpart calls).
        m.add_stub({'name': 'CBaldurChitin::GetObjectGame',
                    'kind': 'code', 'addr': addrs['getgame_ours'],
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'inline_ok': True, 'default': {'ret': game}})
        m.add_stub({'name': 'CInfGame::GetOptions',
                    'kind': 'code', 'addr': addrs['getopt_ours'],
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'inline_ok': True,
                    'default': {'ret': game + 0x43EA}})
        m.add_stub({'name': 'CInfGame::GetVisibleArea',
                    'kind': 'code', 'addr': addrs['getvisarea_ours'],
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'inline_ok': True, 'default': {'ret': area}})
        m.add_stub({'name': 'CGameArea::GetInfinity',
                    'kind': 'code', 'addr': addrs['getinf_ours'],
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'inline_ok': True,
                    'default': {'ret': area + AREA_INF_EXE}})
    m.add_stub({'name': 'CInfinity::SetScreenShake', 'kind': 'code',
                'addr': addrs['setscreen_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'default': {'ret': 0},
                'arg_masks': [None, None, 0xFFFF, None]})
    return m


SETS = {
    'set1-fire':     dict(opt=1, ovr=0, shake=0, dur=0x0123, mx=7, my=-9),
    'set2-shaking':  dict(opt=1, ovr=0, shake=1, dur=0x0123, mx=7, my=-9),
    'set3-override': dict(opt=1, ovr=1, shake=1, dur=0x0045, mx=-3, my=2),
    'set4-nooption': dict(opt=0, ovr=0, shake=0, dur=0x0123, mx=7, my=-9),
    'set5-extremes': dict(opt=1, ovr=0, shake=0, dur=0x7FFF, mx=-128, my=127),
}
