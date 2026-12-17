"""0x557FC0 CSnowStorm::AsynchronousUpdate -- differential emu case.

exe (VC6, 0x557FC0) and ours (MSVC2022, CSnowStorm::AsynchronousUpdate,
src/CWeather.cpp:1123) walk the same path: gate on m_pSnowFlakes, walk
g_pBaldurChitin -> GetObjectGame -> GetVisibleArea -> areaType & 4, build
rNew=(nNewX, nNewY, nNewX+Width, nNewY+Height) and rOld<<10 from the
planted CInfinity viewport, loop 250 flakes calling
CSnowFlake::AsynchronousUpdate(&rOld<<10, &rNew<<10), respawn DEAD==2
flakes at (w43 + 100 + rand()%hdiv)<<10 / (rand()%wdiv + nNewX)<<10 /
100<<10, then store rNew over m_rOldWorldViewPort.

Fixtures (all planted, no I/O):
- exe walks the chain natively: [0x8CF6DC]=chitin, chitin+0x1C54=game,
  game+0x37E0 area index 2, game+0x37E2+8=area, area+0x40 bit 2; the exe
  adds 0x4CC inline and reads the viewport at area+0x50C..0x520.
  ours reaches the same blob through three stubbed inline_ok getters
  (GetObjectGame/GetVisibleArea/GetInfinity -> area+0x4CC); ours reads
  the SAME inf-relative offsets (+0x40/+0x44/+0x48..+0x54), verified in
  its disassembly.
- The CInfinity blob is planted once inside the area block, so both
  sides read identical viewport values.
- CParticle::DEAD is the native 2 on the exe side (pefile-verified byte
  at 0x85eb70); ours' static const byte is planted with the same
  C++-declared value 2 (src/CParticle.cpp:36).  RESOLUTION_INC (exe
  0x85eb66, ours 0xc5ea04) is the native 10 on both sides, no plant.

Layout reconciliation (exe CSnowFlake 54 bytes, ours 60, both m_pos
members exactly +6 apart): with exactly one dead flake at index 7, an
exe-side pad block of 0x30 ahead of the 250*54 array puts the exe array
at ours_array + 0x30, which makes the exe respawn writes
(A + 54*7 + {0x12,0x16,0x1a}) land on the SAME absolute heap addresses
as ours' (A + 60*7 + {0x18,0x1C,0x20}) with identical dword values -- y
then x then z on both sides, verified in both disassemblies.  The heap
lane compares raw addresses, so the three respawns compare one-to-one.
Two dead flakes in one set cannot be aligned this way (the +6/element
skew is linear in the index), so every set has at most one DEAD flake.

Honest compare despite differing shapes:
- CSnowFlake::AsynchronousUpdate is stubbed on both sides (exe body
  0x558590, ours' post-thunk real body via map).  Its recorded args are
  masked to 0 ([this, &rOld, &rNew]): the flake pointers are
  array_base + stride*i with legitimately different bases/strides, and
  the stack CRects live at each side's own frame offsets.  The call
  sequence itself (250 calls, per-call return 1/DEAD=2) is compared
  positionally.  rand is stubbed (exe direct call 0x7E8160, ours
  iwd2r_rand), rets [y-roll, x-roll] -- same roll order both sides.
- The exe's three SetRect calls are one IAT stub (0x8474CC) with
  write_args, inline_ok (exe-only): the first two write shifted rects
  to the dropped 'stack' lane, the third performs the tail assignment
  through this+6.
- Tail: exe = four dword SetRect writes at this+{6,0xA,0xE,0x12}, ours
  = ONE 16-byte SSE store at this+8.  field_mapped folds the exe
  offsets (header /* 0006 */ vs PDB 8) so final state matches; the
  write-lane granularity differs, so these sets land EQUAL(state,layout)
  -- the same acceptance row 3 took.
- The DEAD-arm UTIL_ASSERT (exe line 2125 vs ours 1147) is excluded
  from every set (row-9 standing pattern): unreachable here because
  m_pSnowFlakes is non-NULL whenever a flake reports DEAD.
"""
import struct
from pathlib import Path

CASE = {
    'name': 'CSnowStorm::AsynchronousUpdate',
    'short': 'CSnowStorm::AsynchronousUpdate',
    'exe': 0x557FC0,
    'ours': 'CSnowStorm::AsynchronousUpdate',
    'convention': 'thiscall',
    'this_class': 'CSnowStorm',
    'this_size': 0x40,
    'members': ('m_pSnowFlakes', 'm_rOldWorldViewPort'),
    'field_mapped': True,
    'extra': {
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'flk_ours': ('map', '?AsynchronousUpdate@CSnowFlake@@QAEEABVCRect@@0@Z'),
        'rand_ours': ('map', '?iwd2r_rand@@YAHXZ'),
        'gog_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'gva_ours': ('map', '?GetVisibleArea@CInfGame@@QAEPAVCGameArea@@XZ'),
        'gif_ours': ('map', '?GetInfinity@CGameArea@@QAEPAVCInfinity@@XZ'),
        'dead_ours': ('map', '?DEAD@CParticle@@2EB'),
    },
    'returns': 'void',
}

NFLAKES = 250
FLK_EXE = 54                # exe CSnowFlake stride (cmp 0x34bc = 250*54)
FLK_OURS = 60               # ours CSnowFlake stride (PDB sizeof, cmp 0x3a98)
DEAD_IDX = 7                # the one dead flake; pad 6*7+6 = 0x30
G_OURS = ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A')

# exe-side member offsets (header comments); ours' m_rOldWorldViewPort
# comes from the PDB (8 vs exe 6 -- field_map folds the tail store).
EXE_RECT = 6
INF_BASE = 0x4CC            # exe adds this inline; ours' GetInfinity stubs it
INF = {'nNewX': 300, 'nNewY': 200, 'left': 280, 'top': 180,
       'right': 920, 'bottom': 620}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    this = blk_alloc(0x40)
    chitin = blk_alloc(0x2000)
    game = blk_alloc(0x400)
    area = blk_alloc(0x600)             # inf blob lives at area+0x4CC
    if side == 'orig':
        blk_alloc(0x30)                 # dead-at-7 alignment pad
    arr = blk_alloc(NFLAKES * (FLK_EXE if side == 'orig' else FLK_OURS))
    inf = area + INF_BASE

    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x40, [])

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        rect = layout.our_offsets(pdb, 'CSnowStorm')['m_rOldWorldViewPort'][0]
        assert rect == EXE_RECT, hex(rect)   # #322 packed CWeather: ours = exe
        # ours' inlined chain is three calls; stub each to the shared blob
        m.add_stub({'name': 'CBaldurChitin::GetObjectGame', 'kind': 'code',
                    'addr': addrs['gog_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': game}})
        m.add_stub({'name': 'CInfGame::GetVisibleArea', 'kind': 'code',
                    'addr': addrs['gva_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': area}})
        m.add_stub({'name': 'CGameArea::GetInfinity', 'kind': 'code',
                    'addr': addrs['gif_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': inf}})
        m.uc.mem_write(addrs['chitin_ours'], struct.pack('<I', chitin))
        # ours' static const CParticle::DEAD -- plant the C++ value
        m.uc.mem_write(addrs['dead_ours'], bytes([2]))
    else:
        rect = EXE_RECT
        # exe walks the chain natively; plant it (area index 2)
        m.uc.mem_write(0x8CF6DC, struct.pack('<I', chitin))
        m.uc.mem_write(chitin + 0x1C54, struct.pack('<I', game))
        m.uc.mem_write(game + 0x37E0, bytes([2]))
        m.uc.mem_write(game + 0x37E2 + 2 * 4, struct.pack('<I', area))

    # area type byte: bit 2 (infrastructure) gates the body
    m.uc.mem_write(area + 0x40, bytes([0 if inp['gate'] is False else 4]))
    # the one CInfinity blob, read through the same offsets on both sides
    for i, name in enumerate(('nNewX', 'nNewY', 'left', 'top', 'right',
                              'bottom')):
        m.uc.mem_write(inf + 0x40 + 4 * i, struct.pack('<i', INF[name]))

    m.uc.mem_write(this, struct.pack('<I', 0 if inp['noflakes'] else arr))
    # m_rOldWorldViewPort (10,20,30,40); exe SetRect args / ours' SSE
    # pslld RESOLUTION_INC=10 shifts derive the same shifted stack rects
    for j in (10, 20, 30, 40):
        m.uc.mem_write(this + rect + 4 * (j // 10 - 1), struct.pack('<i', j))

    # per-flake update stub, compared positionally (args masked: see
    # docstring); DEAD = 2 at the chosen index
    rets = [1] * NFLAKES
    if inp['dead'] is not None:
        rets[inp['dead']] = 2
    flk = 0x558590 if side == 'orig' else addrs['flk_ours']
    m.add_stub({'name': 'CSnowFlake::AsynchronousUpdate', 'kind': 'code',
                'addr': flk, 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'arg_masks': [0, 0, 0],
                'rets': rets})

    rand_addr = 0x7E8160 if side == 'orig' else addrs['rand_ours']
    rand = {'name': 'rand', 'kind': 'code', 'addr': rand_addr,
            'conv': 'cdecl', 'nargs': 0, 'pop': 0, 'default': {'ret': 0}}
    if inp['dead'] is not None:
        rand['rets'] = [inp['ry'], inp['rx']]     # y-roll first, then x
    m.add_stub(rand)

    if side == 'orig':
        # one IAT slot serves all three SetRect calls; write_args stores
        # args[1:5] through args[0] (stack dests drop, this dest stays)
        m.add_stub({'name': 'SetRect', 'kind': 'iat', 'addr': 0x8474CC,
                    'conv': 'stdcall', 'nargs': 5, 'pop': 20,
                    'inline_ok': True, 'action': 'write_args',
                    'default': {'ret': 1}})

    return m


W = dict(dead=None, gate=True, noflakes=False, ry=0, rx=0)

SETS = {
    'no-flakes': dict(W, noflakes=True),
    'gate-off': dict(W, gate=False),
    'none-dead': dict(W),
    'dead-7': dict(W, dead=DEAD_IDX, ry=1234, rx=57),
    'dead-7-max-rem': dict(W, dead=DEAD_IDX, ry=559, rx=619),
}
