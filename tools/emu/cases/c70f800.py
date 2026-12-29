"""0x70F800 CGameChunk::AIUpdate() -- the falling-gib tick.  Flow, verified
instruction-by-instruction against both listings
(/tmp/task97-nsb9f/exe-70f800.txt and ours-70f800.txt): time-stop gate
(g_pBaldurChitin -> game; ts != 0 requires m_id == m_nTimeStopCaster,
mismatch exits silently), still path (moving == 0: marker = 0, life--
byte, exit -- or the RemoveFromArea vcall at fade-out when life hits 0),
the ground-hit path (old square = pos / (16, 12) from .rdata divisors;
newz = z - zspeed; zspeed--; fall when newz < 0 skips z = 0, the
GetLOSCost probe and the bounce arm entirely; z = 0, cost1 =
CSearchBitmap::GetLOSCost(area->m_search, &oldSq, terrainTable, cost&,
flag 0), cost1 == 12 -> RemoveFromArea; bounces == 0 -> m_bMoving = 0,
else marker = 1 and rand(): zspeed = (rand % 3 + 1) * bounces, bounces--),
the move (h1 = CGameArea::GetHeightOffset(&pos, 1); pos += velocity;
h2 = GetHeightOffset(&pos, 1); new square; same square -> animation only;
out of bounds (sqx >= width or sqy >= height from the area's search
bitmap) -> wall bounce; cost2 = GetLOSCost(&newSq, ..., flag 0),
cost2 == 0xFF -> wall bounce; wall bounce per axis, skipped when old and
new square agree on that axis: pos -= 2 * velocity, velocity = -velocity;
otherwise z += (short)h2 - (short)h1), the fade animation tick
(IncrementFrame through the animation's vtable -- the exe null-checks
[animation+4] first, ours calls directly), and the movement sound when
the marker is set (IsSoundPlaying(&m_sound) or Play(pos.x, pos.y, 0, 0)).

Kept divergences, kept out of the compared lanes or proven unreachable:
- Live layout drift, exe CGameChunk vs ours (MSVC2022): m_terrainTable
  exe 0x6E / ours 0x78, m_animation exe 0x7E / ours 0x88 (ours'
  CGameAnimation is 2 bytes wider), m_bMoving exe 0x88 / ours 0x94, m_sound
  exe 0x9C / ours 0xA8.  Everything in the compared this-lane is written
  through field_map (field_mapped: True); per-side plants use each side's
  live offsets (exe listing literals, ours via layout.our_offsets --
  never ours-side literals).
- m_search drift: exe CGameArea::m_search 0x76C, ours 0x774, so the
  GetLOSCost receiver (area + m_search) differs -- arg_masks[0] = 0.  The
  width/height words live at exe area+0x852/0x856 vs ours
  area+m_search+m_GridSquareDimensions -- planted per side at each side's
  real offsets, same values.
- ours-only negative-index guard (ours 0x53d51e-23 computes
  sqx + width * sqy and js to the wall arm; the exe has no such check) --
  unreachable for every fixture (index stays positive).
- newz / zspeed write order: exe stores zspeed-1 (0x70f88b) BEFORE newz
  (0x70f895); ours stores newz then zspeed-1.  Same final state, order
  differs -> EQUAL(state,layout) for every set that reaches the ground-hit
  block.  Same for the rand arm: exe stores zspeed (0x70f90a) then
  bounces (0x70f910), ours the reverse.
- IncrementFrame: exe dispatches through the embedded animation's vtable
  ([this+0x82] -> [[x]] + 0x88, receiver = a scratch animation object)
  and null-checks [this+0x82] first (the UtilAssert arm never fires, the
  pointer is planted); ours calls its real IncrementFrame directly with
  receiver = this + m_animation.  Receiver masked (arg_masks[0] = 0);
  the exe-only plants [this+0x82]/[this+0x690]/[this+0x688] exist only on
  the exe side (ours' 0x82 is inside its m_terrainTable).
- Wall-bounce marker: exe sets marker = 1 at the wall-arm join (0x70fa26)
  and re-checks it; ours stores no marker and falls straight into the
  sound check.  All marker state is per-frame stack locals, dropped by
  machine.py keep() on both sides -- the recorded call streams are
  identical (IsSoundPlaying + Play fire the same way).
- Per-side .data constants need no planting: exe [0x84C50D] = 1 and ours
  [0xC52489] = 1 (the GetHeightOffset list flag byte -- 0x70f923/0x70f951
  pass it to both GetHeightOffset calls; both GetLOSCost calls pass a
  literal 0: ebx = 0 pushed at 0x70f89e, 0x0 pushed at 0x70f9aa, and
  0x547a00 never reads the byte), exe [0x84D6A3] = 0xFF
  and ours [0xC5D74E] = 0xFF (the cost2 sentinel compare), the square
  divisors exe [0x84D6A0]=16/[0x84D6A1]=12 and ours' from its own .rdata.
- Stack frames: exe locals are ESP-based (marker 0x14(%esp), cost&
  0x12(%esp) -- 0x16/0x18(%esp) at the compare site, with the flag
  pushed -- point& 0x28(%esp)), ours EBP-based (marker -0xC(%ebp), cost&
  -0x8(%ebp), point& -0x24(%ebp)).  The recorded out-param writes sit in
  the dropped stack lane on both sides, but the exe's neighbours are
  not dropped from EXECUTION: the exe's cost& sits 2 bytes below the
  bounce-marker dword, so the stub writes the out-param as a WORD
  ((value, 2) sized write, machine.py's sub-dword stub store) -- the
  real callee's mov WORD PTR.  A DWORD store there zeroes the marker's
  low two bytes on call-2, which lands after the rand arm set marker =
  1, and silently suppresses the exe's sound arm; ours' EBP frame keeps
  marker and cost& 4 bytes apart, so only the exe side was affected.
- Time-stop offsets: exe m_nTimeStop/m_nTimeStopCaster 0x4B40/0x4B44
  (listing), ours' LIVE build 0x4B00/0x4B04 (listing; the comments in
  src/CInfGame.h carry the exe offsets) -- planted per side at each
  side's live offsets, caster == ts + 4 asserted.
- ours' game seam: exe reads [chitin+0x1C54] directly; ours calls its real
  CBaldurChitin::GetObjectGame getter (unstubbed, unrecorded -- no call
  asymmetry) over [chitin + m_pObjectGame] = game.

Fixture: fake vtable at this+0x600 with the RemoveFromArea stub at slot
+0x48 (the fade-out vcall, both sides); the exe's animation object lives
at scratch this+0x690 whose vtable slot +0x88 is the exe IncrementFrame
page stub.  GetLOSCost returns cost1 (delivered BOTH through the WORD
out-param -- the exe re-reads it at 0x12(%esp) -- and AL) then cost2
(read from AL at the 0xFF sentinel compare); GetHeightOffset returns
h1 then h2; rand returns the scripted roll; IsSoundPlaying returns the
suppress flag; Play's four args (x, y, z, replay) stay raw -- the
value-level proof of which pos the sound uses.
"""

import struct
from pathlib import Path

EXE_LOS = 0x547A00               # CSearchBitmap::GetLOSCost (orig)
EXE_GHO = 0x470D80               # CGameArea::GetHeightOffset (orig)
EXE_RAND = 0x7E8160              # _rand (orig)
EXE_ISP = 0x7A9AE0               # CSound::IsSoundPlaying (orig)
EXE_PLAY = 0x7A9DB0              # CSound::Play (orig)
EXE_CHITIN_GAME = 0x1C54         # exe CBaldurChitin::m_pObjectGame
EXE_TS = 0x4B40                  # exe CInfGame::m_nTimeStop (0x70f822)
EXE_CASTER = 0x4B44              # exe CInfGame::m_nTimeStopCaster (0x70f827)
EXE_AREA_WH = 0x852              # exe search-bitmap width/height (0x70f99a)
EXE_LIST_BACK = 0x84C50D         # exe flag byte 1 (0x84c50d, no planting)
V_INCF = 0x100                   # exe animation vtable slot (page stub)
V_REMOVE = 0x120                 # fake vtable +0x48 RemoveFromArea (page stub)
FAKE_VT = 0x600                  # fake vtable at this+0x600
ANIM_OBJ = 0x690                 # exe-only animation object (this+0x690)
CHITIN_SZ = 0x1C60
GAME_SZ = 0x4B50                 # covers game+0x4B44
AREA_SZ = 0x870                  # covers exe 0x85A and ours 0x774+0xE4+8


CASE = {
    'name': 'CGameChunk::AIUpdate',
    'short': 'falling-gib tick: time-stop gate, still fade-out (life-- '
             'byte, RemoveFromArea at 0), ground hit via GetLOSCost with '
             'z=0 and cost-12 removal, bounce arm (rand: zspeed = '
             '(rand%3+1)*bounces, bounces--), move via GetHeightOffset '
             'with pos += velocity, out-of-bounds / cost-0xFF wall '
             'bounce per axis (pos -= 2*vel, vel negated), z += h2-h1, '
             'IncrementFrame, and the movement sound when the bounce '
             'marker is set',
    'exe': 0x70F800,
    'ours': ('map', '?AIUpdate@CGameChunk@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CGameChunk',
    'this_size': 0x700,
    'members': ('m_pos', 'm_posZ', 'm_pArea', 'm_id', 'm_terrainTable',
                'm_bMoving', 'm_velocity', 'm_posZDelta', 'm_nBounces',
                'm_nLife', 'm_sound', 'm_animation'),
    'field_mapped': True,
    'returns': 'void',
    'extra': {
        'los_orig': EXE_LOS,
        'los_ours': ('map', '?GetLOSCost@CSearchBitmap@@QAEEABVCPoint@@'
                     'PBEAAFE@Z'),
        'gho_orig': EXE_GHO,
        'gho_ours': ('map', '?GetHeightOffset@CGameArea@@QAEHABVCPoint@@'
                     'E@Z'),
        'rand_orig': EXE_RAND,
        'rand_ours': ('map', '?iwd2r_rand@@YAHXZ'),
        'incf_ours': ('map', '?IncrementFrame@CGameAnimation@@QAEXXZ'),
        'isp_orig': EXE_ISP,
        'isp_ours': ('map', '?IsSoundPlaying@CSound@@QAEHXZ'),
        'play_orig': EXE_PLAY,
        'play_ours': ('map', '?Play@CSound@@QAEHHHHH@Z'),
        'chitin_orig': 0x8CF6DC,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
}

# W: pos (104,60) -> old square (6,5); vel (16,12) -> new pos (120,72) ->
# new square (7,6); z 8, zspeed 4 -> newz 4 (ground hit); bounces 2,
# rand 4 -> zspeed = (4%3+1)*2 = 4, bounces 1; h1 -3, h2 2 -> z += 5;
# cost1 5, cost2 0; width/height 100; marker -> IsSoundPlaying 0 -> Play
W = dict(pos=(104, 60), vel=(16, 12), z=8, zspeed=4, bounces=2, rand=4,
         h1=-3, h2=2, cost1=5, cost2=0, width=100, height=100, isound=0,
         ts=0, caster=0x1234, mid=0x1234, moving=1, life=5)

SETS = {
    # time stop: caster mismatch -> silent exit, no writes at all
    'time-stop-mismatch': dict(W, ts=1, caster=0x9999),
    # time stop with the owner: still path only (life 5 -> 4)
    'time-stop-owner-still': dict(W, ts=1, moving=0),
    'still-life-dec': dict(W, moving=0),                # life 5 -> 4
    'still-life-remove': dict(W, moving=0, life=1),     # life 0 -> RemoveFromArea
    'ground-hit-bounce': dict(W),             # full bounce tick + sound
    'ground-hit-cost12-remove': dict(W, cost1=12),      # cost 12 -> RemoveFromArea
    'ground-hit-no-bounces': dict(W, bounces=0),        # moving = 0, no rand
    # newz = 2-10 < 0: fall skips z=0, GetLOSCost and the bounce arm
    'fall-skip-ground-hit': dict(W, z=2, zspeed=10),
    # vel (2,3): new square (6,5) == old -> animation only (no cost2, no z+=)
    'move-same-square': dict(W, vel=(2, 3), bounces=0),
    'los-wall-bounce-xy': dict(W, cost2=0xFF),          # both axes bounce
    # vel (0,12): new sqx == old sqx -> x-axis bounce skipped (je guard)
    'los-wall-bounce-y-only': dict(W, vel=(0, 12), cost2=0xFF),
    # sqx 106 >= width 100: wall before cost2, both axes bounce
    'out-of-bounds-x': dict(W, vel=(1600, 12)),
    # sqy 105 >= height 100: wall before cost2, both axes bounce
    'out-of-bounds-y': dict(W, vel=(16, 1200)),
    'sound-suppressed': dict(W, isound=1),    # IsSoundPlaying 1 -> no Play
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
        wh = EXE_AREA_WH
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        ch = layout.our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        inf = layout.our_offsets(pdb, 'CInfGame')
        ts = inf['m_nTimeStop'][0]
        caster = inf['m_nTimeStopCaster'][0]
        assert caster == ts + 4
        ms = layout.our_offsets(pdb, 'CGameArea')['m_search'][0]
        gsd = layout.nested_offset(pdb, 'CSearchBitmap',
                                   ('m_GridSquareDimensions',))
        wh = ms + gsd[0] if isinstance(gsd, tuple) else ms + gsd
        assert ch + 4 <= CHITIN_SZ
    assert max(ts, caster) + 4 <= GAME_SZ
    assert wh + 8 <= AREA_SZ
    assert off['m_pArea'] + 4 <= size

    # chitin -> game seam: the exe dereferences [chitin+0x1C54] itself,
    # ours runs its real GetObjectGame getter over the same plant
    m.uc.mem_write(addrs['chitin_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + ch, pack('<I', game))

    # time-stop gate fields, at each side's live offsets
    m.uc.mem_write(game + ts, pack('<I', inp['ts']))
    m.uc.mem_write(game + caster, pack('<I', inp['caster']))

    # search-bitmap width/height words, at each side's live offsets
    m.uc.mem_write(area + wh, pack('<ii', inp['width'], inp['height']))

    # chunk state, planted at each side's live member offsets
    m.set_this(off['m_pos'], pack('<ii', *inp['pos']))
    m.set_this(off['m_posZ'], pack('<i', inp['z']))
    m.set_this(off['m_pArea'], pack('<I', area))
    m.set_this(off['m_id'], pack('<I', inp['mid']))
    m.set_this(off['m_terrainTable'], b'\x00' * 16)
    m.set_this(off['m_bMoving'], pack('<I', inp['moving']))
    m.set_this(off['m_velocity'], pack('<ii', *inp['vel']))
    m.set_this(off['m_posZDelta'], pack('<i', inp['zspeed']))
    m.set_this(off['m_nBounces'], pack('<B', inp['bounces']))
    m.set_this(off['m_nLife'], pack('<B', inp['life']))

    # fake vtable at this+0x600: slot +0x48 = RemoveFromArea (the
    # fade-out vcall, same shape both sides -- receiver = this, unmasked)
    m.set_this(0, pack('<I', this + FAKE_VT))
    m.set_this(FAKE_VT + 0x48, pack('<I', STUB_PAGE + V_REMOVE))
    if side == 'orig':
        # exe-only animation object: [this+0x82] = obj, [obj] = vtable,
        # vtable slot +0x88 = the exe IncrementFrame page stub (ours
        # calls its real IncrementFrame directly; ours' 0x82 is inside
        # its m_terrainTable, so these plants must stay exe-side)
        m.set_this(0x82, pack('<I', this + ANIM_OBJ))
        m.set_this(ANIM_OBJ, pack('<I', this + FAKE_VT))
        m.set_this(FAKE_VT + 0x88, pack('<I', STUB_PAGE + V_INCF))

    # CSearchBitmap::GetLOSCost(receiver area+m_search, &point, terrain,
    # &cost, flag): receiver masked (m_search drift), &point and terrain
    # masked (per-side stack / this-lane addresses), cost& unmasked
    # (stack lane, _norm 'STACK*'), flag raw.  cost1 is delivered through
    # the WORD out-param (the exe re-reads it at 0x12(%esp)) AND AL;
    # cost2 is consumed from AL at the 0xFF sentinel compare only.  The
    # out-param MUST be written as a WORD ((v, 2) sized write, the real
    # callee's mov WORD PTR): in the exe's ESP-relative frame cost& sits
    # 2 bytes below the bounce-marker dword, and call-2's out-param store
    # lands AFTER the rand arm has set marker = 1 -- a DWORD store there
    # zeroes the marker's low two bytes and suppresses the exe's sound
    # arm (fixture bug found during bring-up; ours' EBP frame keeps
    # marker and cost& 4 bytes apart, so only the exe side broke).
    m.add_stub({'name': 'CSearchBitmap::GetLOSCost', 'kind': 'code',
                'addr': addrs['los_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [0, None, 0, None, None],
                'rets': [inp['cost1'], inp['cost2']],
                'rets_writes': [[(2, [(inp['cost1'], 2)])],
                                [(2, [(inp['cost2'], 2)])]],
                'default': {'ret': inp['cost1']}})

    # CGameArea::GetHeightOffset(area, &pos, flag): receiver = the area
    # blob (same address both sides, unmasked), &pos masked (exe
    # this+0x6 vs ours this+0x8), flag = 1 raw.  h1/h2 returned in eax
    # (exe keeps the low word of h1 in bx; sign-extension agrees).
    m.add_stub({'name': 'CGameArea::GetHeightOffset', 'kind': 'code',
                'addr': addrs['gho_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'arg_masks': [None, 0, None],
                'rets': [inp['h1'], inp['h2']],
                'default': {'ret': inp['h1']}})

    # rand(): cdecl, at most one call per tick (only sets that reach the
    # bounce arm)
    m.add_stub({'name': 'rand', 'kind': 'code',
                'addr': addrs['rand_' + side], 'conv': 'cdecl',
                'nargs': 0, 'pop': 0, 'rets': [inp['rand']],
                'default': {'ret': inp['rand']}})

    # IncrementFrame: exe through the animation's fake vtable (receiver
    # = scratch this+0x690), ours a direct call (receiver = this + 0x88)
    # -- receiver masked
    m.add_stub({'name': 'CGameAnimation::IncrementFrame', 'kind': 'code',
                'addr': STUB_PAGE + V_INCF if side == 'orig'
                else addrs['incf_ours'], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': 0}})

    # RemoveFromArea through the fake vtable: receiver = this (same
    # address both sides, unmasked)
    m.add_stub({'name': 'CGameChunk::RemoveFromArea', 'kind': 'code',
                'addr': STUB_PAGE + V_REMOVE, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [None],
                'default': {'ret': 0}})

    # CSound::IsSoundPlaying(&m_sound): receiver masked (exe this+0x9C vs
    # ours this+0xA8)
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
