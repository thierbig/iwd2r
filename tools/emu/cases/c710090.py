"""Differential emu case: CGameObject85BF7C::AIUpdate (orig 0x710090).

Projectile piece tick (the visual-projectile walk/bounce chunk): time-stop
gate, life-- byte with RemoveFromArea at 0 (or IsEndOfSequence -> remove),
exact-space move (ptExact += velocity, pos = ptExact >> 10), square-change
detection with GetLOSCost (cost from AL at the 0xFF sentinel, the WORD
out-param is never read), wall arms (wallMode 1 -> remove, 0 -> bounce,
else visible = 0) and the visible arm (cost != 0xFF -> visible = 1),
bounce per changed axis (ptExact -= 2*vel, vel negated) followed by
GetDirection + ChangeDirection, IncrementFrame, and the movement sound
when rand() % 200 == 0.

Kept divergences / fixture notes (all verified against the exe listing and
src/CGameChunk.cpp:271):
- ours has no inline UtilAssert null-checks ([this+0x82] / GetDirection
  result); the pointer is planted exe-side and the direction is scripted,
  so the assert arms never fire on either side.
- move write order matches (ptExact.y, ptExact.x, pos.y, pos.x) and the
  bounce order matches (x axis then y axis) -> no layout waiver expected.
- ours-only negative-index guard (ours computes sqx + cx * sqy before the
  GetLOSCost call; the exe has no such check) -- unreachable here: the
  fixture area is zeroed so cx == 0 and every fixture square is positive.
- GetDirection is the STATIC CGameSprite::GetDirection(const CPoint&,
  const CPoint&) (cdecl, caller pops 8, 0x706dd0) -- not the thiscall
  member overloads.
- IncrementFrame / IsEndOfSequence / ChangeDirection: exe dispatches
  through the embedded animation's vtable ([this+0x82] -> [[x]] + 0x88 /
  + 0x84 / + 0xC, receiver = a scratch animation object) and null-checks
  [this+0x82] first; ours calls its real methods directly with receiver =
  this + m_animation.  Receiver masked (arg_masks[0] = 0); the exe-only
  plants [this+0x82] / [this+0x690] exist only on the exe side (ours' 0x82
  is inside its m_terrainTable).
- RemoveFromArea: both sides dispatch through the fake vtable at slot
  +0x48 (receiver = this, unmasked).
- GetLOSCost receiver (area + m_search) drifts (exe 0x76C vs ours) --
  arg_masks[0] = 0; cost is consumed from AL only (exe 0x84d6a3 sentinel
  compare), so the stub's WORD out-param write is callee fidelity that
  lands in the dropped stack lane on both sides.
- Per-side .data constants need no planting: exe [0x84D6A3] = 0xFF (the
  cost sentinel), ours reads its own .rdata.
- Time-stop offsets: exe m_nTimeStop/m_nTimeStopCaster 0x4B40/0x4B44,
  ours' live build from the PDB (caster == ts + 4 asserted).
- ours' game seam: exe reads [chitin+0x1C54] directly; ours calls its real
  CBaldurChitin::GetObjectGame getter (unstubbed, unrecorded -- no call
  asymmetry) over [chitin + m_pObjectGame] = game.

Fixture: fake vtable at this+0x600 with the RemoveFromArea stub at slot
+0x48 (both sides); the exe's animation object lives at scratch this+0x690
whose vtable slots +0x84 / +0x88 / +0xC are the exe IsEndOfSequence /
IncrementFrame / ChangeDirection page stubs.  GetLOSCost returns the
scripted cost; GetDirection (static, cdecl) returns the scripted
direction; rand returns the scripted roll; IsSoundPlaying returns the
suppress flag; Play's four args (x, y, z, replay) stay raw -- the
value-level proof of which pos the sound uses (post-move pos on both
sides).
"""

import struct
from pathlib import Path

EXE_LOS = 0x547A00               # CSearchBitmap::GetLOSCost (orig)
EXE_GETDIR = 0x706DD0            # CGameSprite::GetDirection static (orig)
EXE_RAND = 0x7E8160              # _rand (orig)
EXE_ISP = 0x7A9AE0               # CSound::IsSoundPlaying (orig)
EXE_PLAY = 0x7A9DB0              # CSound::Play (orig)
EXE_CHITIN_GAME = 0x1C54         # exe CBaldurChitin::m_pObjectGame
EXE_TS = 0x4B40                  # exe CInfGame::m_nTimeStop (0x7100b3 block)
EXE_CASTER = 0x4B44              # exe CInfGame::m_nTimeStopCaster
EXE_LIST_BACK = 0x84C50D         # exe flag byte 1 (no planting)
V_INCF = 0x100                   # exe animation vtable slot (page stub)
V_REMOVE = 0x120                 # fake vtable +0x48 RemoveFromArea (page stub)
V_EOS = 0x140                    # exe animation vtable slot (page stub)
V_CHDIR = 0x160                  # exe animation vtable slot (page stub)
FAKE_VT = 0x600                  # fake vtable at this+0x600
ANIM_OBJ = 0x690                 # exe-only animation object (this+0x690)
CHITIN_SZ = 0x1C60
GAME_SZ = 0x4B50                 # covers game+0x4B44
AREA_SZ = 0x870                  # covers ours m_search + guard word


CASE = {
    'name': 'CGameObject85BF7C::AIUpdate',
    'short': 'visual-projectile piece tick: time-stop gate, life-- byte '
             'with RemoveFromArea at 0 or on IsEndOfSequence, exact-space '
             'move (ptExact += velocity, pos = ptExact >> 10), '
             'square-change GetLOSCost (cost from AL), wall arms '
             '(wallMode 1 remove / 0 bounce / else invisible) and visible '
             'arm, per-axis bounce + GetDirection + ChangeDirection, '
             'IncrementFrame, rand % 200 movement sound',
    'exe': 0x710090,
    'ours': ('map', '?AIUpdate@CGameObject85BF7C@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CGameObject85BF7C',
    'this_size': 0x700,
    'members': ('m_pos', 'm_pArea', 'm_id', 'm_terrainTable', 'm_animation',
                'm_bVisible', 'm_ptExact', 'm_velocity', 'm_nLife',
                'm_nWallMode', 'm_sound'),
    'field_mapped': True,
    'returns': 'void',
    'extra': {
        'los_orig': EXE_LOS,
        'los_ours': ('map', '?GetLOSCost@CSearchBitmap@@QAEEABVCPoint@@'
                     'PBEAAFE@Z'),
        'getdir_orig': EXE_GETDIR,
        'getdir_ours': ('map', '?GetDirection@CGameSprite@@SAFABVCPoint@@'
                        '0@Z'),
        'rand_orig': EXE_RAND,
        'rand_ours': ('map', '?iwd2r_rand@@YAHXZ'),
        'incf_ours': ('map', '?IncrementFrame@CGameAnimation@@QAEXXZ'),
        'eos_ours': ('map', '?IsEndOfSequence@CGameAnimation@@QAEHXZ'),
        'chdir_ours': ('map', '?ChangeDirection@CGameAnimation@@QAEXF@Z'),
        'isp_orig': EXE_ISP,
        'isp_ours': ('map', '?IsSoundPlaying@CSound@@QAEHXZ'),
        'play_orig': EXE_PLAY,
        'play_ours': ('map', '?Play@CSound@@QAEHHHHH@Z'),
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
}

# W: pos (104,60) -> old square (6,5); ptExact = pos << 10; vel (8192,
# 12288) -> new ptExact (114688,73728) -> new pos (112,72) -> new square
# (7,6); cost 5 -> visible = 1; life 5 -> 4; rand 4 -> % 200 != 0, no
# sound check
W = dict(pos=(104, 60), exact=(106496, 61440), vel=(8192, 12288),
         life=5, wall=0, cost=5, eos=0, dir=4, visible=0, isound=0,
         rand=4, ts=0, caster=0x1234, mid=0x1234)

SETS = {
    # time stop: caster mismatch -> silent exit, no writes at all
    'time-stop-mismatch': dict(W, ts=1, caster=0x9999),
    # time stop with the owner: full walk tick
    'time-stop-owner-walk': dict(W, ts=1),
    # life 0 + IsEndOfSequence -> RemoveFromArea, nothing else
    'life-eos-remove': dict(W, life=0, eos=1),
    # life 0 + sequence continues -> falls into the walk tick
    'life-eos-continue': dict(W, life=0, eos=0),
    # life 1 -> 0 -> RemoveFromArea (no walk, no rand)
    'life-dec-remove': dict(W, life=1),
    # vel (1024,1024): new pos (105,61) -> same square -> no LOS, anim only
    'move-same-square': dict(W, vel=(1024, 1024)),
    'walk-visible': dict(W),                    # cost 5 -> visible = 1
    # cost 0xFF + wallMode 2 -> visible = 0, still anim + rand
    'walk-invisible': dict(W, cost=0xFF, wall=2),
    # cost 0xFF + wallMode 1 -> RemoveFromArea (no anim, no rand)
    'wall-mode1-remove': dict(W, cost=0xFF, wall=1),
    # cost 0xFF + wallMode 0: both axes bounce + GetDirection/ChangeDirection
    'wall-bounce-xy': dict(W, cost=0xFF),
    # vel (0,12288): new sqx == old sqx -> x-axis bounce skipped (je guard)
    'wall-bounce-y-only': dict(W, vel=(0, 12288), cost=0xFF),
    'sound-suppressed': dict(W, rand=200, isound=1),   # no Play
    'sound-play': dict(W, rand=200, isound=0),   # Play(post-move pos)
}


def build(side, inp, pe, addrs, ctx):
    from machine import (BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc)
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    # deterministic blobs, identical addresses both sides
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    chitin = blk_alloc(CHITIN_SZ)
    game = blk_alloc(GAME_SZ)
    area = blk_alloc(AREA_SZ)

    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])

    # per-side offsets: exe from the listings, ours from the live build
    # PDB (never literals)
    off = ctx['off'][side]
    if side == 'orig':
        ch = EXE_CHITIN_GAME
        ts = EXE_TS
        caster = EXE_CASTER
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        ch = layout.our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        inf = layout.our_offsets(pdb, 'CInfGame')
        ts = inf['m_nTimeStop'][0]
        caster = inf['m_nTimeStopCaster'][0]
        assert caster == ts + 4
        assert ch + 4 <= CHITIN_SZ
    assert max(ts, caster) + 4 <= GAME_SZ
    assert off['m_pArea'] + 4 <= size

    # chitin -> game seam: the exe dereferences [chitin+0x1C54] itself,
    # ours runs its real GetObjectGame getter over the same plant
    m.uc.mem_write(addrs['chitin_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + ch, pack('<I', game))

    # time-stop gate fields, at each side's live offsets
    m.uc.mem_write(game + ts, pack('<I', inp['ts']))
    m.uc.mem_write(game + caster, pack('<I', inp['caster']))

    # piece state, planted at each side's live member offsets
    m.set_this(off['m_pos'], pack('<ii', *inp['pos']))
    m.set_this(off['m_pArea'], pack('<I', area))
    m.set_this(off['m_id'], pack('<I', inp['mid']))
    m.set_this(off['m_terrainTable'], b'\x00' * 16)
    m.set_this(off['m_bVisible'], pack('<I', inp['visible']))
    m.set_this(off['m_ptExact'], pack('<ii', *inp['exact']))
    m.set_this(off['m_velocity'], pack('<ii', *inp['vel']))
    m.set_this(off['m_nLife'], pack('<H', inp['life']))
    m.set_this(off['m_nWallMode'], pack('<B', inp['wall']))

    # fake vtable at this+0x600: slot +0x48 = RemoveFromArea (the
    # removal vcall, same shape both sides -- receiver = this, unmasked)
    m.set_this(0, pack('<I', this + FAKE_VT))
    m.set_this(FAKE_VT + 0x48, pack('<I', STUB_PAGE + V_REMOVE))
    if side == 'orig':
        # exe-only animation object: [this+0x82] = obj, [obj] = vtable,
        # slots +0x84 / +0x88 / +0xC = the exe IsEndOfSequence /
        # IncrementFrame / ChangeDirection page stubs (ours calls its
        # real methods directly; ours' 0x82 is inside its m_terrainTable,
        # so these plants must stay exe-side)
        m.set_this(0x82, pack('<I', this + ANIM_OBJ))
        m.set_this(ANIM_OBJ, pack('<I', this + FAKE_VT))
        m.set_this(FAKE_VT + 0x84, pack('<I', STUB_PAGE + V_EOS))
        m.set_this(FAKE_VT + 0x88, pack('<I', STUB_PAGE + V_INCF))
        m.set_this(FAKE_VT + 0x0C, pack('<I', STUB_PAGE + V_CHDIR))

    # CSearchBitmap::GetLOSCost(receiver area+m_search, &point, terrain,
    # &cost, flag): receiver masked (m_search drift), &point and terrain
    # masked (per-side stack / this-lane addresses), cost& unmasked
    # (stack lane, _norm 'STACK*'), flag raw.  The cost is consumed from
    # AL at the 0xFF sentinel compare only -- the exe never re-reads the
    # out-param, but the stub writes it as a WORD anyway (the real
    # callee's mov WORD PTR; lands in the dropped stack lane).
    m.add_stub({'name': 'CSearchBitmap::GetLOSCost', 'kind': 'code',
                'addr': addrs['los_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [0, None, 0, None, None],
                'rets': [inp['cost']],
                'rets_writes': [[(2, [(inp['cost'], 2)])]],
                'default': {'ret': inp['cost']}})

    # CGameSprite::GetDirection(&ptStart, &ptTarget) -- the STATIC cdecl
    # overload (exe 0x706dd0, OUR-side mangled ?SAFABVCPoint@@0@Z).  The
    # caller cleans the stack (exe 0x710278 `add $0x8,%esp` after the
    # call), so the stub pops only the return address (pop = 0 --
    # machine.py adds 'pop' to ESP on top of it; a literal 8 here
    # double-pops and corrupts the epilogue, fixture bug found during
    # bring-up).  &ptOld is a per-side stack address (unmasked, _norm
    # 'STACK*'), &m_ptExact is a per-side this-lane address (masked);
    # the scripted direction is the value-level proof both sides read
    # the post-update exact points.
    m.add_stub({'name': 'CGameSprite::GetDirection', 'kind': 'code',
                'addr': addrs['getdir_' + side], 'conv': 'cdecl',
                'nargs': 2, 'pop': 0, 'arg_masks': [None, 0],
                'rets': [inp['dir']], 'default': {'ret': inp['dir']}})

    # rand(): cdecl, at most one call per tick
    m.add_stub({'name': 'rand', 'kind': 'code',
                'addr': addrs['rand_' + side], 'conv': 'cdecl',
                'nargs': 0, 'pop': 0, 'rets': [inp['rand']],
                'default': {'ret': inp['rand']}})

    # IsEndOfSequence: exe through the animation's fake vtable slot
    # +0x84 (receiver = scratch this+0x690), ours a direct call (receiver
    # = this + m_animation) -- receiver masked
    m.add_stub({'name': 'CGameAnimation::IsEndOfSequence', 'kind': 'code',
                'addr': STUB_PAGE + V_EOS if side == 'orig'
                else addrs['eos_ours'], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'rets': [inp['eos']], 'default': {'ret': inp['eos']}})

    # ChangeDirection(dir): exe through the animation's fake vtable slot
    # +0xC, ours a direct call -- receiver masked, the SHORT direction
    # arg raw (both sides read the GetDirection result; the scripted
    # value is small and positive so the SHORT sign-extension agrees)
    m.add_stub({'name': 'CGameAnimation::ChangeDirection', 'kind': 'code',
                'addr': STUB_PAGE + V_CHDIR if side == 'orig'
                else addrs['chdir_ours'], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
                'default': {'ret': 0}})

    # IncrementFrame: exe through the animation's fake vtable slot
    # +0x88, ours a direct call -- receiver masked
    m.add_stub({'name': 'CGameAnimation::IncrementFrame', 'kind': 'code',
                'addr': STUB_PAGE + V_INCF if side == 'orig'
                else addrs['incf_ours'], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': 0}})

    # RemoveFromArea through the fake vtable: receiver = this (same
    # address both sides, unmasked)
    m.add_stub({'name': 'CGameObject85BF7C::RemoveFromArea', 'kind': 'code',
                'addr': STUB_PAGE + V_REMOVE, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [None],
                'default': {'ret': 0}})

    # CSound::IsSoundPlaying(&m_sound): receiver masked (exe this+0xA0 vs
    # ours this + m_sound)
    m.add_stub({'name': 'CSound::IsSoundPlaying', 'kind': 'code',
                'addr': addrs['isp_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'rets': [inp['isound']], 'default': {'ret': inp['isound']}})

    # CSound::Play(x, y, z, replay): receiver masked; the four args raw
    # -- the value-level proof of which pos the movement sound uses
    m.add_stub({'name': 'CSound::Play', 'kind': 'code',
                'addr': addrs['play_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [0, None, None, None, None],
                'default': {'ret': 0}})

    return m
