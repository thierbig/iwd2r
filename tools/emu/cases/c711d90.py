"""0x711D90 CGameObject85BFE8::AIUpdate -- the wall/lingering cloud particle
step, differential against our port (src/CGameChunk.cpp:697).

Fixture: chitin->game seam (time-stop gate), an area block for m_pArea, the
particle/state/grid buffers planted at fixed heap addresses, the embedded
CVidCell's vptr pointed at a fake table whose slot 0 is the FrameAdvance
stub, and this object's vptr at a fake table whose +0x48 slot is the
RemoveFromArea stub (both sides vcall through the same planted slots:
exe 0x711e1d `[eax]` / 0x711dff `[edx+0x48]`; ours 0x53d9fa / 0x53d9d3).
GetLOSCost, rand, operator new and the CGameObject85BF7C spawn ctor are
stubbed; everything else (tick decrement, grid memset, particle movement,
bounce arithmetic, grid counting, state writes) runs REAL on both sides.

Kept divergences documented, none masked beyond value-level arg masks:
- P4-10 guards: the exe indexes its terrain map at x + width*y and the
  grid at nCell with no bound check (UB left/above the area); ours takes
  such squares for walls / counts them as entered.  All sets keep the
  computed square in range, so the guarded arms are never driven.
- The exe memsets the grid inline (rep stos); ours calls CRT memset
  (thunk 0xBC3419 -> jmp *[IAT], stubbed 'fill' inline_ok one-sided,
  c48c310 precedent) -- final bytes match, so plain EQUAL stands.
- Lingering gate: the exe compares m_nFlyingAnimation against a baked-zero
  global (`cmp word[esi+0x7e], word[0x85aa18]`); ours compares != 0.
  Equal for any in-image value.
- Layout drift exe/ours (m_animation 0x8A/0x94, m_colorRangeValues
  0x82/0x8C, m_pArea 0x12, m_sPieceSound 0x20C, m_terrainTable 0x6E/0x78)
  is read live via ctx['off'] + the field map; the drifting pointer ARGS
  (&colors, &sPieceSound, anim receiver, LOS receiver/&terrainTable) are
  masked in the stub logs.
- Spawn allocation: exe operator new 0x7FC95B sizes 0x104, ours sizes
  0x110.  The new stub is plain with an identical scripted rets list on
  both sides (size arg masked); the spawn-ctor receiver is recorded RAW,
  so an equal receiver per call is the allocation-count proof.
- m_nExpandTicks-- is unconditional at entry, so every loop set runs with
  ticks-1 (lingering nLife = (ticks-1)*2+dur; nRange at ticks-1==1 is
  (1+10)*3>>1 = 15; rand rets 0 spawn, rets 7/9 miss).
- ours' expand-arm and tail RemoveFromArea share one call site; the exe
  has two (0x711dff expand / 0x7122a1 tail).  Per set at most one fires;
  call counts compare equal.

Particle count is 4 * (m_nArc1 + m_nArc2) (CGameChunk.cpp:722): sets drive
it with (1,0) -> 4 and (0,0) -> 0.  parts tuples plant (y, x, vy, vx),
the exe Particle field order.
"""

import struct
from pathlib import Path

import layout

# exe call sites (listing-verified in /tmp/task97-nsb9k/exe-711d90.txt)
EXE_EOS = 0x7AE010          # CVidCell::IsEndOfSequence(BOOL)  0x711df2/0x712294
EXE_GETLOS = 0x547A00       # CSearchBitmap::GetLOSCost        0x711f28
EXE_RAND = 0x7E8160         # rand                             0x712096
EXE_NEW = 0x7FC95B          # VC6 allocator                    0x7120ab/0x712185
EXE_SPAWNCTOR = 0x70FD50    # CGameObject85BF7C ctor  0x712147/0x712228
EXE_CHITIN = 0x8CF6DC       # g_pBaldurChitin
EXE_CHITIN_GAME = 0x1C54    # CChitin::m_pObjectGame
EXE_TS = 0x4B40             # CInfGame::m_nTimeStop
EXE_CASTER = 0x4B44         # CInfGame::m_nTimeStopCaster
V_FA = 0x00                 # CVidCell vtable slot 0 = FrameAdvance
V_REMOVE = 0x48             # CGameObject vtable +0x48 = RemoveFromArea

CHITIN_SZ = 0x1C60
GAME_SZ = 0x4B50
AREA_SZ = 0x1000            # covers ours' m_search subobject
PARTS_P = 0x11080000        # fixed heap buffers, above bump reach
GRID_P = 0x11081000
STATES_P = 0x11082000
FAKE_FA = 0x600             # anim vtable pocket inside this, past our_end
FAKE_VT = 0x700             # this vtable pocket

# identical scripted allocations on both sides (heap-normalized equal),
# far above the bump allocator's reach for this fixture
NEW_RETS = [0x1100F000 + 0x200 * k for k in range(1, 9)]

CASE = {
    'name': 'CGameObject85BFE8::AIUpdate',
    'short': 'AIUpdate',
    'exe': 0x711D90,
    'ours': ('map', '?AIUpdate@CGameObject85BFE8@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CGameObject85BFE8',
    'this_size': 0x800,
    'field_mapped': True,
    'returns': 'void',
    'members': ('m_pos', 'm_pArea', 'm_terrainTable', 'm_nFlyingAnimation',
                'm_nLingeringAnimation', 'm_colorRangeValues', 'm_animation',
                'm_sPieceSound', 'm_nDuration', 'm_nExpandTicks', 'm_nWallMode',
                'm_nGridX', 'm_nGridY', 'm_pGrid', 'm_nArc1', 'm_nArc2',
                'm_pParticles', 'm_pStates'),
    'extra': {
        'memset_ours': ('import', 'memset'),
        'eos_ours': ('map', '?IsEndOfSequence@CVidCell@@QAEHE@Z'),
        'gl_ours': ('map', '?GetLOSCost@CSearchBitmap@@QAEEABVCPoint@@PBEAAFE@Z'),
        'rand_ours': ('map', '?iwd2r_rand@@YAHXZ'),
        'new_ours': ('map', '??2@YAPAXI@Z'),
        'ctor_ours': ('map',
                      '??0CGameObject85BF7C@@QAE@GPAEABVCString@@PAVCGameArea@@'
                      'ABVCPoint@@H3GEE@Z'),
        'chitin_orig': EXE_CHITIN,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
}

# base world: ticks=2 runs the loop with ticks-1==1; los=0 passable;
# rand rets 0 -> rand()%15==0 -> lingering spawns on every particle
W = dict(ts=0, caster=0x1234, ticks=2, eos=0, wall=0, fly=1, ling=2, dur=3,
         arcs=(1, 0), los=0, rand=(0, 0, 0, 0), pos=(0, 0),
         parts=((0, 0, 0, 0),) * 4, states=(0, 0, 0, 0), gx=2, gy=2)

SETS = {
    # time-stop gate (reads m_nTimeStop / m_nTimeStopCaster, m_id zeroed)
    'timestop-mismatch': dict(W, ts=1, caster=0x9999),
    'timestop-owner': dict(W, ts=1, caster=0),
    # expanded arm: ticks-1 == 0 -> EOS decides remove vs advance+restore
    'expand-eos-remove': dict(W, ticks=1, eos=1),
    'expand-eos-advance': dict(W, ticks=1, eos=0),
    # no particles (4*(0+0)): memset 5*5 grid bytes, then the tail decides
    'empty-eos-remove': dict(W, arcs=(0, 0), ticks=3, eos=1),
    'empty-advance': dict(W, arcs=(0, 0), ticks=3, eos=0),
    # 4 particles all spawning lingering pieces (rand 0) + one flying piece
    'base-run': dict(W),
    # flying animation 0: no lingering arm at all (no rand), flying piece
    # still throws once with animation 0
    'nofly': dict(W, fly=0, rand=(9, 9, 9, 9)),
    # rand 7 misses 7%15: 4 rand calls consumed, zero lingering spawns
    'lingering-miss': dict(W, rand=(7, 7, 7, 7)),
    # state 2 particles skip before touching anything
    'state2-skip': dict(W, states=(2, 2, 2, 2), rand=(9, 9, 9, 9)),
    # only particles 1..3 run; particle 1 throws flying, 2..3 re-enter
    'state-mixed': dict(W, states=(2, 0, 0, 0)),
    # blocked wall, wallMode 1: every particle -> state 2, tail removes
    'blocked-wall1-remove': dict(W, los=0xFF, wall=1, eos=1, rand=(9, 9, 9, 9)),
    'blocked-wall1-advance': dict(W, los=0xFF, wall=1, rand=(9, 9, 9, 9)),
    # blocked wall, wallMode 2: no state change, bDone FALSE -> advance
    'blocked-wall2-bdone': dict(W, los=0xFF, wall=2, rand=(9, 9, 9, 9)),
    # blocked wall, wallMode 2, states already 1: quiet skip, tail advance
    'blocked-wall2-state1': dict(W, los=0xFF, wall=2, states=(1, 1, 1, 1),
                                 eos=0, rand=(9, 9, 9, 9)),
    # wallMode 0 bounce: x 16000+8000 crosses a square -> x=8000, vx=-8000
    'bounce-x': dict(W, los=0xFF, parts=((0, 16000, 0, 8000),) * 4),
    # same on y through the (y*3)/4 projection: y=8000, vy=-8000
    'bounce-y': dict(W, los=0xFF, parts=((16000, 0, 8000, 0),) * 4),
}


def build(side, inp, pe, addrs, ctx):
    from machine import (BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc)
    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    chitin = blk_alloc(CHITIN_SZ)
    game = blk_alloc(GAME_SZ)
    area = blk_alloc(AREA_SZ)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])

    off = ctx['off'][side]
    if side == 'orig':
        ch, ts, caster = EXE_CHITIN_GAME, EXE_TS, EXE_CASTER
    else:
        pdb = Path(pe.path).with_suffix('.pdb')
        ch = layout.our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        ts = layout.our_offsets(pdb, 'CInfGame')['m_nTimeStop'][0]
        caster = layout.our_offsets(pdb, 'CInfGame')['m_nTimeStopCaster'][0]
        assert caster == ts + 4
        ms = layout.nested_offset(pdb, 'CGameArea', ('m_search',))
        assert ms + 0x20 <= AREA_SZ
    assert ch + 4 <= CHITIN_SZ
    assert ts + 4 <= GAME_SZ and caster + 4 <= GAME_SZ

    m.uc.mem_write(addrs['chitin_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + ch, pack('<I', game))
    m.uc.mem_write(game + ts, pack('<I', inp['ts']))
    m.uc.mem_write(game + caster, pack('<I', inp['caster']))

    m.set_this(off['m_pos'], pack('<ii', *inp['pos']))
    m.set_this(off['m_pArea'], pack('<I', area))
    m.set_this(off['m_nFlyingAnimation'], pack('<H', inp['fly']))
    m.set_this(off['m_nLingeringAnimation'], pack('<H', inp['ling']))
    m.set_this(off['m_nDuration'], pack('<H', inp['dur']))
    m.set_this(off['m_nExpandTicks'], bytes([inp['ticks']]))
    m.set_this(off['m_nWallMode'], bytes([inp['wall']]))
    m.set_this(off['m_nGridX'], pack('<i', inp['gx']))
    m.set_this(off['m_nGridY'], pack('<i', inp['gy']))
    m.set_this(off['m_nArc1'], pack('<i', inp['arcs'][0]))
    m.set_this(off['m_nArc2'], pack('<i', inp['arcs'][1]))
    m.set_this(off['m_pGrid'], pack('<I', GRID_P))
    m.set_this(off['m_pParticles'], pack('<I', PARTS_P))
    m.set_this(off['m_pStates'], pack('<I', STATES_P))

    # particle/state buffers live at fixed heap addresses; the grid starts
    # zeroed (memset is exercised for real).  parts plant order (y, x, vy, vx).
    for i, (py, px, pvy, pvx) in enumerate(inp['parts']):
        m.uc.mem_write(PARTS_P + 16 * i, pack('<iiii', py, px, pvy, pvx))
    for i, st in enumerate(inp['states']):
        m.uc.mem_write(STATES_P + i, bytes([st]))

    # vtable pockets: the embedded CVidCell's vptr -> FAKE_FA (slot 0 =
    # FrameAdvance), this object's vptr -> FAKE_VT (slot +0x48 =
    # RemoveFromArea).  Both sides vcall through the same planted slots.
    assert (ctx.get('our_end') or 0) < FAKE_FA
    assert off['m_animation'] + 4 <= FAKE_FA
    assert FAKE_VT + V_REMOVE + 4 <= size
    m.set_this(off['m_animation'], pack('<I', this + FAKE_FA))
    m.set_this(FAKE_FA, pack('<I', STUB_PAGE + V_FA))
    m.set_this(0, pack('<I', this + FAKE_VT))
    m.set_this(FAKE_VT + V_REMOVE, pack('<I', STUB_PAGE + V_REMOVE))

    # receiver drift (embedded anim at 0x8A/0x94) masked; the BOOL arg raw
    m.add_stub({'name': 'CVidCell::IsEndOfSequence', 'kind': 'code',
                'addr': EXE_EOS if side == 'orig' else addrs['eos_ours'],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'arg_masks': [0, None], 'rets': [inp['eos']] * 8})
    # called through the planted slot on BOTH sides; receiver masked
    m.add_stub({'name': 'CVidCell::FrameAdvance', 'kind': 'code',
                'addr': STUB_PAGE + V_FA, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CGameObject84F14C::RemoveFromArea', 'kind': 'code',
                'addr': STUB_PAGE + V_REMOVE, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [None],
                'default': {'ret': 0}})
    # receiver = &m_pArea->m_search (drifts), args &pt / &outIndex STACK*,
    # &terrainTable drifts: mask receiver and the terrain table pointer
    m.add_stub({'name': 'CSearchBitmap::GetLOSCost', 'kind': 'code',
                'addr': EXE_GETLOS if side == 'orig' else addrs['gl_ours'],
                'conv': 'thiscall', 'nargs': 4, 'pop': 16,
                'arg_masks': [0, None, 0, None, None],
                'rets': [inp['los']] * 8})
    # plain, identical scripted rets on both sides: no heap writes, the
    # masked size arg hides the 0x104/0x110 stride difference, and the
    # ctor's raw receiver proves the allocation count
    m.add_stub({'name': 'operator new', 'kind': 'code',
                'addr': EXE_NEW if side == 'orig' else addrs['new_ours'],
                'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                'arg_masks': [0], 'rets': NEW_RETS})
    # spawn ctor: receiver raw (the new'd literal, equal both sides);
    # &colors / &sPieceSound drift -> masked; CPoint temps normalize STACK*
    m.add_stub({'name': 'CGameObject85BF7C::CGameObject85BF7C', 'kind': 'code',
                'addr': EXE_SPAWNCTOR if side == 'orig' else addrs['ctor_ours'],
                'conv': 'thiscall', 'nargs': 10, 'pop': 40,
                'arg_masks': [None, None, 0, 0, None, None, None,
                              None, None, None, None],
                'ret': 'ecx'})
    m.add_stub({'name': 'rand', 'kind': 'code',
                'addr': EXE_RAND if side == 'orig' else addrs['rand_ours'],
                'conv': 'cdecl', 'nargs': 0, 'pop': 0,
                'rets': list(inp['rand'])})
    # ours-only: the grid zero-fill goes through the CRT memset import
    # (thunk 0xBC3419 -> jmp *[IAT]); the exe inlines rep stos.  'fill'
    # performs the real byte fill and records it -- no state is hidden
    # (c48c310 precedent).
    if side == 'ours':
        m.add_stub({'name': 'memset', 'kind': 'iat',
                    'addr': addrs['memset_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'fill',
                    'inline_ok': True})
    return m
