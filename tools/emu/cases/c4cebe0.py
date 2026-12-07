"""0x4CEBE0 CGameTrigger::IsOver(this, const CPoint* pt).

Shape (exe 0x4CEBE0-0x4CECA5, pefile+capstone this segment; ours
0x61c720, objdump this segment):

    unpickable gate: flags bit8 ([this+0x5D6] exe / [this+0x630] ours,
    `test ah,1` vs `test ...,0x100`) -> BOTH sides exit through an
    xor eax (0x4CEBF0 / 0x61C804): return 0, NO calls.
    trap arm (skipped when m_triggerType != 0, exe word [0x598] /
    ours word [0x5F0]): m_trapActivated ([0x612]/[0x66C]) == 0 -> 0;
    m_trapDetected ([0x614]/[0x66E]) == 0 -> 0; then CInfGame state ==
    2 and icon != 0x24 -> 0.  The exe INLINES the game reads
    (`cmp word [game+0x1B96],2` / `cmp byte [game+0x1B98],0x24` at
    0x4CEC1F/0x4CEC29); ours calls its REAL trivial accessors through
    g_pBaldurChitin -> GetObjectGame (0x40ca18 ILT -> runs unstubbed):
    GetState `mov ax,[ecx+0x1B7C]` (0x63faa0), GetIconIndex
    `mov al,[ecx+0x1B7E]` (0x63d0d0).  State/icon are planted per side
    (exe frozen offsets; ours live pdb via layout.our_offsets(pdb,
    'CInfGame') -- same offsets the compiled accessors read, so the
    pair can never go stale).
    PtInRect(&pt, x, y): exe `call [0x8474F8]` IAT, stdcall 3 args
    (0x4CEC4B, callee pops 12); ours INLINES the four signed compares
    vs m_rBounding (0x61c797-0x61c7b5, jl/jge = Windows-exclusive
    right/bottom, matching the REAL PtInRect the stub models).  Stub
    ORIG side ONLY, inline_ok -> the one-sided record is dropped
    (c52b6b0 precedent).  The stub ret is COMPUTED from the rect
    plants and the pt arg (same values both sides branch on), so any
    set that moves pt across the rect boundary flips both sides.
    IsPartyLeader(): exe `lea ecx,[game+0x3884]; call 0x406250`
    (0x4CEC6C); ours game -> real GetGroup (`lea eax,[ecx+0x383C]`,
    0x63d0b0) -> real IsPartyLeader (ILT 0x4046ab -> 0x471520).
    Receiver drift (exe 0x3884 vs ours game_pad+0x383C) -> arg_masks
    [0]; scripted ret drives the gate.
    m_pPolygon NULL ([0x5DE]/[0x638]) -> BOTH sides return 1 WITHOUT
    the poly test (0x4CEC85 mov eax,1 / 0x61C7FA).
    IsPtInPoly(poly, m_nPolygon, &pt): static cdecl BOTH sides (exe
    0x7C0E40 at 0x4CEC9A `add esp,0xc` caller-cleans; ours ILT
    0x401feb -> 0x8499f0, same shape).  Args clean: poly ptr and &pt
    are the same blk addresses, m_nPolygon word-extended from the
    same planted 3.  Scripted ret, truncated to u8 (`and eax,0xff` /
    `movzx eax,al`).

LAYOUT DRIFT (real finding, reconciled by field_map + per-side
plants -- NOT waived): m_dwFlags 0x5D6 -> 0x630, m_triggerType
0x598 -> 0x5F0, m_trapActivated 0x612 -> 0x66C, m_trapDetected
0x614 -> 0x66E, m_rBounding 0x59A -> 0x5F4 (RECT), m_pPolygon
0x5DE -> 0x638, m_nPolygon 0x5E2 -> 0x63C.  All seven fields are
READ-ONLY here, so they are planted per side at ctx['off'][side]
(pre-run plants never enter the compare); no stores happen in
IsOver, field_map bridges nothing (kept True to pin the drift
table).

Seams: g2.plant_g2 (chitin -> game -> array + per-side timestop;
the array is unused here).  No fake vtables: IsOver makes no
virtual dispatch (exe direct 0x406250/0x7C0E40; ours ILT thunks).
Returns 'u8' -- every exe exit is `and eax,0xff` (or xor/mov 1);
ours' single tail exit 0x61C804 xor-eaxes, poly arm movzx's al.

SETS cover:
  basic          trap, gates pass, in rect, leader, poly NULL -> 1.
  unpickable     flags bit8 alone (0x100) -> 0, no calls.
  flags-low      flags 0xFF (bit8 clear, all low bits) -> 1: only
                 bit8 gates.
  non-trap       triggerType 1 -> trap arm skipped -> 1.
  not-activated  trapActivated 0 -> 0 (first trap gate).
  not-detected   trapDetected 0 -> 0 (second trap gate).
  state          CInfGame state 3 -> 0 (pins the WORD game read and
                 ours' real GetState accessor).
  icon           iconIndex 0x25 -> 0 (pins the BYTE game read and
                 ours' real GetIconIndex accessor).
  rect-out       pt (500,500) far outside -> 0.
  rect-edge      pt on the right/bottom edges (110,220) -> 0:
                 PtInRect and ours' inline both EXCLUDE them.
  no-leader      IsPartyLeader 0 -> 0.
  poly-in        poly set, IsPtInPoly 1 -> 1.
  poly-out       poly set, IsPtInPoly 0 -> 0.
"""

import struct
from pathlib import Path

THIS_SIZE = 0x680             # reads through ours m_nPolygon 0x63C+2; the
                              # harness only ever ENLARGES the this block to
                              # our_end, the exe-derived this_size stands
PT_SIZE = 8                   # LONG x, LONG y
POLY_SIZE = 0x20              # m_pPolygon target (stub reads nothing)

RECT = (10, 20, 110, 220)     # m_rBounding, planted BOTH sides


def _ptin_rect(px, py):
    # Windows PtInRect: left/top INCLUSIVE, right/bottom EXCLUSIVE --
    # what ours' inlined jl/jge chain implements too.
    l, t, r, b = RECT
    return 1 if (l <= px < r and t <= py < b) else 0


CASE = {
    'name': 'CGameTrigger::IsOver',
    'short': 'Trigger::IsOver',
    'exe': 0x4CEBE0,
    'ours': 'CGameTrigger::IsOver',
    'convention': 'thiscall',
    'this_class': 'CGameTrigger',
    'this_size': THIS_SIZE,
    'members': ('m_dwFlags', 'm_triggerType', 'm_trapActivated',
                'm_trapDetected', 'm_rBounding', 'm_pPolygon',
                'm_nPolygon'),
    'field_mapped': True,
    'extra': {
        'chitin_orig': 0x8CF6DC,   # g_pBaldurChitin (state/icon/group)
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        # exe IAT slot for USER32 PtInRect (call site 0x4CEC4B); ours
        # INLINES the compares -- the ours slot is resolved for the
        # drift record only and never stubbed.
        'ptinrect_orig': 0x8474F8,
        'ptinrect_ours': ('import', 'PtInRect'),
        'leader_orig': 0x406250,   # CAIGroup::IsPartyLeader
        'leader_ours': ('map', '?IsPartyLeader@CAIGroup@@QAEHXZ'),
        'ispoly_orig': 0x7C0E40,   # CVidPoly::IsPtInPoly (static)
        'ispoly_ours': ('map', '?IsPtInPoly@CVidPoly@@SAEPBVCPoint@@FABV2@@Z'),
    },
    'returns': 'u8',
}

W = dict(flags=0, ttype=0, activated=1, detected=1, state=2, icon=0x24,
         leader=1, px=50, py=100, poly=False, polyhit=0,
         tstop=0, tcast=0)

SETS = {
    'basic':         dict(W),                    # poly NULL -> 1
    'unpickable':    dict(W, flags=0x100),       # bit8 alone -> 0
    'flags-low':     dict(W, flags=0xFF),        # low bits don't gate
    'non-trap':      dict(W, ttype=1),           # trap arm skipped -> 1
    'not-activated': dict(W, activated=0),       # first trap gate -> 0
    'not-detected':  dict(W, detected=0),        # second trap gate -> 0
    'state':         dict(W, state=3),           # word game read -> 0
    'icon':          dict(W, icon=0x25),         # byte game read -> 0
    'rect-out':      dict(W, px=500, py=500),    # outside -> 0
    'rect-edge':     dict(W, px=110, py=220),    # right/bottom excluded
    'no-leader':     dict(W, leader=0),          # party-leader gate -> 0
    'poly-in':       dict(W, poly=True, polyhit=1),
    'poly-out':      dict(W, poly=True, polyhit=0),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    import g2

    g2.AUX_PTR[0] = g2.AUX_LO
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        g2offs = g2.ours_g2_offsets(pdb)
        cinf = layout.our_offsets(pdb, 'CInfGame')
    else:
        g2offs = None
        cinf = None

    BLK_PTR[0] = BLK_LO
    # same order both sides -> same absolute addresses -> pointers compare
    this = blk_alloc(THIS_SIZE)
    pt = blk_alloc(PT_SIZE)
    poly = blk_alloc(POLY_SIZE)

    m = Machine(side, pe, addrs[side], 'thiscall', this, THIS_SIZE,
                [('pt', pt, PT_SIZE, 'ref')])

    m.uc.mem_map(g2.AUX_LO, g2.AUX_SZ)     # g2 seam region ('other')
    chitin = g2.aux_alloc(g2.CHITIN_SZ)
    game = g2.aux_alloc(g2.GAME_SZ)

    off = ctx['off'][side]
    if side == 'orig':
        # frozen exe offsets (capstone 0x4CEBE3/0x4CEBF6/0x4CEC00/0x4CEC0A/
        # 0x4CEC44/0x4CEC7A/0x4CEC90)
        assert off['m_dwFlags'] == 0x5D6
        assert off['m_triggerType'] == 0x598
        assert off['m_trapActivated'] == 0x612
        assert off['m_trapDetected'] == 0x614
        assert off['m_rBounding'] == 0x59A
        assert off['m_pPolygon'] == 0x5DE
        assert off['m_nPolygon'] == 0x5E2
    else:
        # live pdb offsets; field_map bridges all seven (real drift)
        assert off['m_dwFlags'] == 0x630
        assert off['m_triggerType'] == 0x5F0
        assert off['m_trapActivated'] == 0x66C
        assert off['m_trapDetected'] == 0x66E
        assert off['m_rBounding'] == 0x5F4
        assert off['m_pPolygon'] == 0x638
        assert off['m_nPolygon'] == 0x63C

    # chitin -> CInfGame -> array + per-side timestop dwords (array and
    # timestop unused by IsOver, planted by the seam anyway)
    game_pad, _arrobj = g2.plant_g2(m, side, addrs, game, chitin, inp,
                                    offs=g2offs)

    # CGameTrigger fields: all READ-ONLY -> planted per side (pre-run
    # plants never enter the compare)
    m.set_this(off['m_dwFlags'], struct.pack('<I', inp['flags']))
    m.set_this(off['m_triggerType'], struct.pack('<H', inp['ttype']))
    m.set_this(off['m_trapActivated'], struct.pack('<H', inp['activated']))
    m.set_this(off['m_trapDetected'], struct.pack('<H', inp['detected']))
    m.set_this(off['m_rBounding'], struct.pack('<iiii', *RECT))
    m.set_this(off['m_pPolygon'],
               struct.pack('<I', poly if inp['poly'] else 0))
    m.set_this(off['m_nPolygon'], struct.pack('<H', 3))

    # CInfGame state/icon: exe INLINES the reads (game+0x1B96 word,
    # game+0x1B98 byte); ours runs its REAL accessors, which read the
    # live pdb offsets -- plant per side so both gates see the same
    # values.
    m.set_arg('pt', 0, struct.pack('<ii', inp['px'], inp['py']))
    if side == 'orig':
        m.uc.mem_write(game + 0x1B96, struct.pack('<H', inp['state']))
        m.uc.mem_write(game + 0x1B98, bytes([inp['icon']]))
    else:
        m.uc.mem_write(game + game_pad + cinf['m_nState'][0],
                       struct.pack('<H', inp['state']))
        m.uc.mem_write(game + game_pad + cinf['m_iconIndex'][0],
                       bytes([inp['icon']]))

    # PtInRect: IAT stub on BOTH sides, stdcall 3 args (callee pops 12):
    # ours calls the user32 import too (compat/win_types.h dllimport on
    # MSVC).  ret computed from the same rect/pt values both sides branch
    # on.
    m.add_stub({'name': 'USER32 PtInRect', 'kind': 'iat',
                'addr': addrs['ptinrect_' + side], 'conv': 'stdcall',
                'nargs': 3, 'pop': 12, 'inline_ok': True,
                'default': {'ret': _ptin_rect(inp['px'], inp['py'])}})
    # IsPartyLeader(): receiver drifted (exe lea game+0x3884 / ours
    # real GetGroup -> game_pad+0x383C) -> mask raw index 0; no stack
    # args.  Scripted ret drives the gate.
    m.add_stub({'name': 'CAIGroup::IsPartyLeader', 'kind': 'code',
                'addr': addrs['leader_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': inp['leader']}})
    # IsPtInPoly(poly, count, pt): static cdecl BOTH sides, caller
    # cleans (add esp,0xc / add esp,0xc); args clean (same blk
    # addresses, word-extended count from the same planted 3).
    m.add_stub({'name': 'CVidPoly::IsPtInPoly', 'kind': 'code',
                'addr': addrs['ispoly_' + side], 'conv': 'cdecl',
                'nargs': 3, 'pop': 0, 'default': {'ret': inp['polyhit']}})
    return m
