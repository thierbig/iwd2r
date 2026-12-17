"""Differential emu case: CProjectileArea::AIUpdate (orig 0x56FAF0).

Area projectile tick (the travelling explosion/sparkle area effect): the
time-stop gate (caster vs m_id), the travelling arm (m_bTravels: copy
targetPos on arrival, otherwise FrameAdvance + UpdateBasedOnTargetPoint
+ the arrive/move test (dy^2*16/9 + dx^2) > (speed+1)^2, sparkle spawn
through operator new + the CGameObject84D624(colour, type, puffs) ctor
+ AddToArea, and CSound::SetCoordinates on the embedded m_sound), the
exploded tail (embedded animation FrameAdvance, trigger countdown with
GetTargets/ApplyToTargets + the inline list teardown, the looping-sound
gate CString empty() + IsSoundPlaying + Play, and the m_nDuration--
with RemoveSelf at 0).

Kept divergences / fixture notes (all verified against the exe listing
0x56FAF0 and ours' AIUpdate listing):
- One shared fake vtable at this+FAKE_VT serves every virtual dispatch
  on both sides: slot +0x00 FrameAdvance (travel scratch AND the
  embedded anim1/anim2 objects all share it -- the FrameAdvance receiver
  drifts, arg_masks[0] = 0), +0x08 AddToArea (receiver = the fresh
  sparkle, same blk address both sides, unmasked), +0x70 OnArrival,
  +0x74 RemoveSelf, +0x84 UpdateBasedOnTargetPoint, +0x90 GetTargets,
  +0x94 ApplyToTargets (receivers = this on both sides, unmasked).
- [this+0] = [scratch] = [fresh] = [this+m_animation1] =
  [this+m_animation2] = this+FAKE_VT.  m_animation points at scratch.
- operator new size arg masked (exe allocates 0xCA bytes, ours 0xD8 --
  layout growth, kept divergence).  The new-failure arm is unreachable:
  the exe would crash dereferencing the null (xor eax,eax -> mov
  (%eax),%edx at 0x56fc48), ours guards it.
- Sparkle ctor args are ALL RAW on both sides: the exe zero-extends its
  16-bit .data loads before every push (no masks), and the constants
  agree at value level through each side's live image -- exe
  [0x84D5F0]=25 / [0x84D600]=1 / [0x84C50C]=0, ours [0xC52618]=25 /
  [0xC5261C]=1 / [0xC52488]=0 (PUFFS / TYPE / listType-front).
- AddToArea's &m_pos arg masked (exe this+0x6 vs ours this+0x8);
  pArea and the fresh receiver are identical blk addresses (unmasked);
  posZ and listType raw (listType 0 from the live .data above).
- The looping-sound gate: BOTH sides test TString::m_nLen as a bare
  4-byte compare -- exe `cmp %ebx,0x558(%esi)` at 0x56fd5b (ebx = 0;
  m_pData at +0x554 is never read), ours `cmp dword [ebx+0x558],0` in
  the live AIUpdate.  m_explosion3.m_sound is a 16-byte TString since
  the task-107 relayout (src/CProjectileArea.h static_asserts; m_nLen
  at +8), not the pre-task-107 std::string the case used to plant a
  3-dword SSO shape for -- each side now plants ONE dword (m_nLen) at
  its own LIVE m_explosion3.m_sound.m_nLen, resolved via
  nested_offset('CProjectileArea', ('m_explosion3', 'm_sound',
  'm_nLen')).  PORT SLIP fixed here: the pre-fix
  port gated on m_explosion2.m_sound -- the exe reads m_explosion3
  (0x56fd5b -> [esi+0x558]; OnArrival's 0x56f6d7 block, +0x554, same
  member) -- src/CProjectileArea.cpp fixed and pinned by unit tests in
  tests/test_area_projectile.cpp (commit 1fc2cdd3d).
- GetTargets/ApplyToTargets: the sret buffer is a stack arg on BOTH
  sides, and BOTH sides' GetTargets callee-cleans it (pop 4): the exe
  re-derives the SAME buffer at 0x56fce9 (`lea eax,[esp+0x14]` equals
  the 0x56fcda lea) only once GetTargets' ret 4 has popped the sret
  arg, the epilogue then balances, and 0x56fd04 reads the list head
  from [esp+0x18] = buffer+4 (VC6 std::list sret = {+0 pad, +4 head,
  +8 size}); ours' modern-MSVC list sret = {+0 head, +4 size} and its
  callee pops the sret arg too (pop 4).  ApplyToTargets pops its one
  arg on both sides.  Per-side rets_writes fill the buffer from the
  same head/sentinel and size inputs -- the differing shape is what
  drives each side's inline teardown over the same node/sentinel
  deletes; the sret pointer arg itself is masked (per-side stack
  lane).
- The list teardown after ApplyToTargets: the exe inlines the
  std::list<LONG> dtor (unlink each node via its next/prev links, one
  1-arg operator delete 0x7fc984 per node, then the sentinel); ours
  calls its real std::list dtor helper (ILT-dispatched), which zeroes
  the last node's _Next, walks the same links and deletes through its
  sized ??3.  The differing unlink writes ([sentinel] = 0 ours vs =
  sentinel exe) land in the blk region, classified 'other' and dropped
  from the state comparison; the delete CALL LOG matches exactly:
  size 0 -> delete(sentinel) on both sides, size 1 -> delete(node),
  delete(sentinel) on both sides.
- ours' delete is the sized ??3@YAXPAXI@Z called as (ptr, 12): the stub
  observes only the pointer (nargs 1, the caller's `add $0x8,%esp`
  cleans the size word) -- the 12 is an MSVC2022 STL artifact, kept
  divergence.  Both sides register under the name 'operator delete'
  with action 'free' so the call log compares.
- SetCoordinates / IsSoundPlaying / Play receivers drift (exe
  m_sound 0xEE / m_loopingSound 0x5EA vs ours 0x10C / 0x63C) -- masked.
  Play's four args raw: exe pushes ebx=0 twice, ours eax=0 twice, and
  the x/y both sides read from the post-UpdateBasedOnTargetPoint m_pos
  -- the value-level proof of which position the sound uses.
- The travel path returns right after SetCoordinates (exe ret at
  0x56fc94, ours at 0x6d3d78) and never reaches the exploded tail; the
  tail is reached only through the m_bExploded gate (exe 0x56fb3a jne,
  ours 0x6d3c4d jne).
- Arrive/move condition: move iff (dy^2*16/9 + dx^2) > (speed+1)^2
  (magic divisor 0x38e38e39); all fixtures use dx = 0, so the dx-term
  register juggling is fixture-neutral.  dy=9 with speed 40 arrives
  (144 <= 1681); dy=1008 moves (1806336 > 1681).
- UpdateBasedOnTargetPoint(x, y): both sides push y then x, so the
  args arrive (x, y) by value -- raw.
- Time-stop offsets: exe CInfGame m_nTimeStop/m_nTimeStopCaster
  0x4B40/0x4B44 (listing literals), ours from the live build PDB
  (caster == ts + 4 asserted).  The gate compares the caster against
  this->m_id: mismatch -> silent exit with zero writes and no calls.
- ours' game seam: exe reads [g_pBaldurChitin+0x1C54] directly; ours
  reads its own global and calls its real CBaldurChitin::GetObjectGame
  getter (unstubbed, unrecorded -- no call asymmetry) over
  [chitin + m_pObjectGame] = game.
- ours-only SEH bookkeeping (unwind funclets) is handled by machine.py
  (c710090 precedent).

Fixture: this_size 0x800 with the fake vtable at this+0x700 (asserted
against ours' live extent); blks in identical alloc order both sides:
this, chitin 0x1C60, game 0x4B50, area 0x10, scratch 0x20 (the travel
animation object), fresh 0xE0 (the sparkle), sentinel 0xC, node 0xC.
"""

import struct
from pathlib import Path

EXE_NEW = 0x7FC95B               # operator new (orig)
EXE_DELETE = 0x7FC984            # operator delete (orig)
EXE_CTOR = 0x51AE40              # CGameObject84D624(colour, type, puffs)
EXE_SETCOORD = 0x7AA5E0          # CSound::SetCoordinates (orig)
EXE_ISP = 0x7A9AE0               # CSound::IsSoundPlaying (orig)
EXE_PLAY = 0x7A9DB0              # CSound::Play (orig)
EXE_CHITIN = 0x8CF6DC            # g_pBaldurChitin (orig)
EXE_CHITIN_GAME = 0x1C54         # exe CBaldurChitin::m_pObjectGame
EXE_TS = 0x4B40                  # exe CInfGame::m_nTimeStop
EXE_CASTER = 0x4B44              # exe CInfGame::m_nTimeStopCaster
EXE_GATE = 0x558                 # exe m_explosion3.m_sound CString m_nLen (listing 0x56fd5b)
V_FA = 0x100                     # fake vtable +0x00 FrameAdvance (page stub)
V_AA = 0x120                     # fake vtable +0x08 AddToArea (page stub)
V_OA = 0x140                     # fake vtable +0x70 OnArrival (page stub)
V_RS = 0x160                     # fake vtable +0x74 RemoveSelf (page stub)
V_UB = 0x180                     # fake vtable +0x84 UpdateBasedOnTargetPoint
V_GT = 0x1A0                     # fake vtable +0x90 GetTargets (page stub)
V_AT = 0x1C0                     # fake vtable +0x94 ApplyToTargets (page stub)
FAKE_VT = 0x700                  # fake vtable at this+0x700
CHITIN_SZ = 0x1C60
GAME_SZ = 0x4B50                 # covers game+0x4B44
AREA_SZ = 0x10
SCRATCH_SZ = 0x20                # travel animation object
FRESH_SZ = 0xE0                  # the spawned sparkle (>= exe 0xCA / ours 0xD8)
NODE_SZ = 0xC                    # std::list<LONG> node / sentinel


CASE = {
    'name': 'CProjectileArea::AIUpdate',
    'short': 'area projectile tick: time-stop gate (caster vs m_id), '
             'travel arm (targetPos copy + OnArrival, or FrameAdvance + '
             'UpdateBasedOnTargetPoint + the (dy^2*16/9+dx^2) > '
             '(speed+1)^2 arrive/move test with sparkle spawn and '
             'SetCoordinates), exploded tail (embedded animation '
             'FrameAdvance, trigger countdown with GetTargets/'
             'ApplyToTargets + inline list teardown, looping-sound gate '
             'with Play, m_nDuration-- with RemoveSelf at 0)',
    'exe': 0x56FAF0,
    'ours': ('map', '?AIUpdate@CProjectileArea@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CProjectileArea',
    'this_size': 0x800,
    'members': ('m_pos', 'm_posZ', 'm_id', 'm_targetPos', 'm_speed',
                'm_bSparkle', 'm_nSparkleColour', 'm_pArea', 'm_sound',
                'm_animation', 'm_bExploded', 'm_bAnimation1',
                'm_animation1', 'm_bAnimation2', 'm_animation2',
                'm_nDuration', 'm_nTriggerInterval', 'm_nTriggerCountdown',
                'm_bTravels'),
    'field_mapped': True,
    'returns': 'void',
    'extra': {
        'aa_ours': ('map', '?AddToArea@CGameObject84D624@@UAEXPAVCGameArea@'
                    '@ABVCPoint@@HE@Z'),
        'oa_ours': ('map', '?OnArrival@CProjectileArea@@UAEXXZ'),
        'rs_ours': ('map', '?RemoveSelf@CProjectile@@UAEXXZ'),
        'ub_ours': ('map', '?UpdateBasedOnTargetPoint@CProjectileSingleTarg'
                    'et@@UAEXHH@Z'),
        'gt_ours': ('map', '?GetTargets@CProjectileArea@@UAE?AV?$list@HV?$a'
                    'llocator@H@std@@@std@@XZ'),
        'at_ours': ('map', '?ApplyToTargets@CProjectileArea@@UAEXAAV?$list@'
                    'HV?$allocator@H@std@@@std@@@Z'),
        'fa_ours': ('map', '?FrameAdvance@CVidCell@@UAEHXZ'),
        'ctor_ours': ('map', '??0CGameObject84D624@@QAE@GGG@Z'),
        'new_ours': ('map', '??2@YAPAXI@Z'),
        'del_ours': ('map', '??3@YAXPAXI@Z'),
        'setcoord_ours': ('map', '?SetCoordinates@CSound@@QAEXHHH@Z'),
        'isp_ours': ('map', '?IsSoundPlaying@CSound@@QAEHXZ'),
        'play_ours': ('map', '?Play@CSound@@QAEHHHHH@Z'),
        'chitin_orig': EXE_CHITIN,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
}

# W: pos (104,60), targetPos (104,69) -> dy 9 arrives at speed 40;
# posZ 5; countdown 5 (no fire), interval 7, duration 10 (no expire);
# CString gate empty (no sound check); no time stop
W = dict(pos=(104, 60), tpos=(104, 69), posz=5, speed=40, colour=7,
         sparkle=0, bex=1, travels=1, anim1=0, anim2=0, countdown=5,
         interval=7, duration=10, cstring=0, isound=0, ts=0,
         caster=0x1234, mid=0x1234, size=0)

SETS = {
    # time stop with a foreign caster -> silent exit, zero writes
    'time-stop-mismatch': dict(W, ts=1, caster=0x9999),
    # time stop with the owner: travelling arm, dy 1008 -> move
    'time-stop-owner-walk': dict(W, ts=1, bex=0, tpos=(104, 1068)),
    # not exploded, m_bTravels 0 -> pos = targetPos copy + OnArrival
    'nontravel-onarrival': dict(W, bex=0, travels=0),
    # travelling, dy 9: 144 <= 1681 -> arrival branch, no UBTP
    'travel-arrive': dict(W, bex=0),
    # travelling, dy 1008: 1806336 > 1681 -> move, no sparkle
    'travel-move-nosparkle': dict(W, bex=0, tpos=(104, 1068)),
    # move + m_bSparkle -> new + ctor(7, 1, 25) + AddToArea
    'travel-move-sparkle': dict(W, bex=0, tpos=(104, 1068), sparkle=1),
    # exploded, no embedded animation: countdown 5->4, duration 10->9
    'exploded-anim-none': dict(W),
    'exploded-anim1': dict(W, anim1=1),          # FrameAdvance on anim1
    'exploded-anim2': dict(W, anim2=1),          # FrameAdvance on anim2
    'exploded-anim-both': dict(W, anim1=1, anim2=1),
    # countdown 1 -> 0: GetTargets + ApplyToTargets + interval reload +
    # empty-list teardown (delete(sentinel) on both sides)
    'trigger-fire': dict(W, countdown=1),
    # one target node: delete(node), delete(sentinel) on both sides
    'trigger-fire-list1': dict(W, countdown=1, size=1),
    # non-empty gate string + silent loop sound -> Play(104, 60, 0, 0)
    'sound-play': dict(W, cstring=0x2A2A2A2A, isound=0),
    # loop sound already playing -> no Play
    'sound-playing': dict(W, cstring=0x2A2A2A2A, isound=1),
    # duration 1 -> 0 -> RemoveSelf
    'duration-expire': dict(W, duration=1),
    # duration 10 -> 9, no RemoveSelf
    'duration-continue': dict(W, duration=10),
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
    scratch = blk_alloc(SCRATCH_SZ)
    fresh = blk_alloc(FRESH_SZ)
    sent = blk_alloc(NODE_SZ)
    node = blk_alloc(NODE_SZ)

    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])

    # per-side offsets: members from the shared class layout (the exe
    # half matches the 0x56FAF0 listing member for member), the gate /
    # time-stop / chitin seam fields per side as noted
    off = ctx['off'][side]
    if side == 'orig':
        ch = EXE_CHITIN_GAME
        ts = EXE_TS
        caster = EXE_CASTER
        gate = EXE_GATE
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        ch = layout.our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        inf = layout.our_offsets(pdb, 'CInfGame')
        ts = inf['m_nTimeStop'][0]
        caster = inf['m_nTimeStopCaster'][0]
        assert caster == ts + 4
        gate = layout.nested_offset(pdb, 'CProjectileArea',
                                    ('m_explosion3', 'm_sound'))
        assert ch + 4 <= CHITIN_SZ
        assert gate + 0x18 <= FAKE_VT
    assert max(ts, caster) + 4 <= GAME_SZ
    assert off['m_pArea'] + 4 <= size
    assert (ctx.get('our_end') or 0) <= FAKE_VT
    assert off['m_loopingSound'] + 0xA8 <= FAKE_VT
    assert FAKE_VT + 0x98 <= size

    # chitin -> game seam: the exe dereferences [chitin+0x1C54] itself,
    # ours runs its real GetObjectGame getter over the same plant
    m.uc.mem_write(addrs['chitin_' + side], pack('<I', chitin))
    m.uc.mem_write(chitin + ch, pack('<I', game))

    # time-stop gate fields, at each side's live offsets
    m.uc.mem_write(game + ts, pack('<I', inp['ts']))
    m.uc.mem_write(game + caster, pack('<I', inp['caster']))

    # projectile state, planted at each side's live member offsets
    m.set_this(off['m_pos'], pack('<ii', *inp['pos']))
    m.set_this(off['m_posZ'], pack('<i', inp['posz']))
    m.set_this(off['m_id'], pack('<I', inp['mid']))
    m.set_this(off['m_targetPos'], pack('<ii', *inp['tpos']))
    m.set_this(off['m_speed'], pack('<h', inp['speed']))
    m.set_this(off['m_bSparkle'], pack('<I', inp['sparkle']))
    m.set_this(off['m_nSparkleColour'], pack('<H', inp['colour']))
    m.set_this(off['m_pArea'], pack('<I', area))
    m.set_this(off['m_bExploded'], pack('<I', inp['bex']))
    m.set_this(off['m_bAnimation1'], pack('<I', inp['anim1']))
    m.set_this(off['m_bAnimation2'], pack('<I', inp['anim2']))
    m.set_this(off['m_nDuration'], pack('<i', inp['duration']))
    m.set_this(off['m_nTriggerInterval'], pack('<i', inp['interval']))
    m.set_this(off['m_nTriggerCountdown'], pack('<i', inp['countdown']))
    m.set_this(off['m_bTravels'], pack('<B', inp['travels']))
    if side == 'orig':
        # exe CString: the gate is a bare m_nLen dword at +0x558
        # (0x56fd5b); m_pData at +0x554 is never read by this path
        m.set_this(gate, pack('<I', inp['cstring']))
    else:
        # ours TString (task-107 relayout; static_asserts in
        # src/CProjectileArea.h): empty() is m_nLen == 0 inlined, same
        # shape as the exe -- the gate is the bare dword at gate+8.
        # Resolved LIVE one member deeper than the old std::string
        # plant (whose _Mysize-at-+0x10 shape no longer exists);
        # m_pData at +4 is never read by this path, both sides.
        gate_len = layout.nested_offset(pdb, 'CProjectileArea',
                                        ('m_explosion3', 'm_sound',
                                         'm_nLen'))
        assert gate_len == gate + 8
        m.set_this(gate_len, pack('<I', inp['cstring']))

    # shared fake vtable: [this] / [scratch] / [fresh] / embedded
    # anim1 / anim2 all point at it; slots per side (exe page stubs,
    # ours' real function addresses)
    if side == 'orig':
        fa = STUB_PAGE + V_FA
        aa = STUB_PAGE + V_AA
        oa = STUB_PAGE + V_OA
        rs = STUB_PAGE + V_RS
        ub = STUB_PAGE + V_UB
        gt = STUB_PAGE + V_GT
        at = STUB_PAGE + V_AT
    else:
        fa = addrs['fa_ours']
        aa = addrs['aa_ours']
        oa = addrs['oa_ours']
        rs = addrs['rs_ours']
        ub = addrs['ub_ours']
        gt = addrs['gt_ours']
        at = addrs['at_ours']
    m.set_this(0, pack('<I', this + FAKE_VT))
    m.set_this(FAKE_VT + 0x00, pack('<I', fa))
    m.set_this(FAKE_VT + 0x08, pack('<I', aa))
    m.set_this(FAKE_VT + 0x70, pack('<I', oa))
    m.set_this(FAKE_VT + 0x74, pack('<I', rs))
    m.set_this(FAKE_VT + 0x84, pack('<I', ub))
    m.set_this(FAKE_VT + 0x90, pack('<I', gt))
    m.set_this(FAKE_VT + 0x94, pack('<I', at))
    m.set_this(off['m_animation'], pack('<I', scratch))
    m.uc.mem_write(scratch, pack('<I', this + FAKE_VT))
    m.set_this(off['m_animation1'], pack('<I', this + FAKE_VT))
    m.set_this(off['m_animation2'], pack('<I', this + FAKE_VT))
    m.uc.mem_write(fresh, pack('<I', this + FAKE_VT))

    # std::list<LONG> links for the trigger-fire walk: size >= 1 ->
    # sentinel <-> node circle with val 0x31337; empty -> self-circle
    if inp['size'] >= 1:
        m.uc.mem_write(sent, pack('<III', node, node, 0x31337))
        m.uc.mem_write(node, pack('<II', sent, sent))
    else:
        m.uc.mem_write(sent, pack('<II', sent, sent))

    # FrameAdvance: exe through the shared fake vtable slot +0x00
    # (receiver = travel scratch or the embedded anim1/anim2 objects),
    # ours the same slots but its real CVidCell::FrameAdvance -- the
    # receiver drifts (same scratch both sides, but the embedded
    # objects sit at per-side offsets), masked
    m.add_stub({'name': 'CVidCell::FrameAdvance', 'kind': 'code',
                'addr': STUB_PAGE + V_FA if side == 'orig'
                else addrs['fa_ours'], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': 0}})

    # AddToArea(pArea, &pos, posZ, listType): receiver = the fresh
    # sparkle (same blk address, unmasked); pArea unmasked; &m_pos
    # masked (exe this+0x6 vs ours this+0x8); posZ and listType raw --
    # listType comes from each side's live .data (both 0)
    m.add_stub({'name': 'CGameObject84D624::AddToArea', 'kind': 'code',
                'addr': STUB_PAGE + V_AA if side == 'orig'
                else addrs['aa_ours'], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [None, None, 0, None, None],
                'default': {'ret': 0}})

    # OnArrival / RemoveSelf through the fake vtable: receiver = this
    # (same address both sides, unmasked)
    m.add_stub({'name': 'CProjectileArea::OnArrival', 'kind': 'code',
                'addr': STUB_PAGE + V_OA if side == 'orig'
                else addrs['oa_ours'], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CProjectile::RemoveSelf', 'kind': 'code',
                'addr': STUB_PAGE + V_RS if side == 'orig'
                else addrs['rs_ours'], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [None],
                'default': {'ret': 0}})

    # UpdateBasedOnTargetPoint(x, y): receiver = this, both args raw
    # (both sides push y then x -> args arrive (x, y) by value)
    m.add_stub({'name': 'CProjectileSingleTarget::UpdateBasedOnTargetPoint',
                'kind': 'code',
                'addr': STUB_PAGE + V_UB if side == 'orig'
                else addrs['ub_ours'], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8,
                'arg_masks': [None, None, None],
                'default': {'ret': 0}})

    # GetTargets() -> std::list<LONG> via the sret stack arg (both
    # sides push the buffer pointer; buffer {head, size} on both sides).
    # The sret pointer is masked (per-side stack lane); the stub fills
    # the buffer from the same head/sentinel and size inputs via
    # per-side rets_writes.  Both sides callee-clean the sret arg
    # (pop = 4): the exe re-derives the SAME buffer at 0x56fce9
    # (lea eax,[esp+0x14] equals the 0x56fcda lea) only once GetTargets
    # popped the sret arg, its epilogue then balances, and 0x56fd04
    # reads head from [esp+0x18] = buffer+4.  The sret SHAPES differ:
    # VC6 std::list = {+0 pad, +4 head, +8 size}, ours' modern-MSVC
    # list = {+0 head, +4 size} -- the differing rets_writes drive each
    # side's inline teardown over the same node/sentinel deletes.
    if side == 'orig':
        gt_writes = [[(0, [(0, 4), (sent, 4), (inp['size'], 4)])]]
    else:
        gt_writes = [[(0, [(sent, 4), (inp['size'], 4)])]]
    m.add_stub({'name': 'CProjectileArea::GetTargets', 'kind': 'code',
                'addr': STUB_PAGE + V_GT if side == 'orig'
                else addrs['gt_ours'], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'arg_masks': [None, 0],
                'rets': [0],
                'rets_writes': gt_writes,
                'default': {'ret': 0}})

    # ApplyToTargets(targets&): receiver = this, the list-reference arg
    # is the per-side stack buffer (masked)
    m.add_stub({'name': 'CProjectileArea::ApplyToTargets', 'kind': 'code',
                'addr': STUB_PAGE + V_AT if side == 'orig'
                else addrs['at_ours'], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [None, 0],
                'default': {'ret': 0}})

    # operator new(size): the size arg masked (exe 0xCA vs ours 0xD8,
    # layout growth); the fresh address is scripted so [fresh] can be
    # planted identically on both sides
    m.add_stub({'name': 'operator new', 'kind': 'code',
                'addr': EXE_NEW if side == 'orig' else addrs['new_ours'],
                'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                # cdecl: slot 0 IS the size arg (exe 0xCA vs ours 0xD8,
                # layout growth) -- masked
                'arg_masks': [0],
                'rets': [fresh], 'default': {'ret': fresh}})

    # CGameObject84D624(colour, type, puffs): all args RAW -- the exe
    # zero-extends its 16-bit .data loads and the constants agree at
    # value level through the live images (25 / 1 both sides); the
    # receiver is the fresh sparkle (same blk address, unmasked)
    m.add_stub({'name': 'CGameObject84D624::CGameObject84D624',
                'kind': 'code',
                'addr': EXE_CTOR if side == 'orig' else addrs['ctor_ours'],
                'conv': 'thiscall', 'nargs': 3, 'pop': 12,
                'arg_masks': [None, None, None, None],
                # ctor returns the receiver (ecx): the exe derefs it
                # immediately (mov edx,[eax] at 0x56fc48 after the call)
                'ret': 'ecx',
                'default': {'ret': 0}})

    # CSound::SetCoordinates(x, y, z): receiver = the embedded m_sound
    # (exe this+0xEE vs ours this+0x10C, masked); x/y/z raw -- both
    # sides read the planted m_pos
    m.add_stub({'name': 'CSound::SetCoordinates', 'kind': 'code',
                'addr': EXE_SETCOORD if side == 'orig'
                else addrs['setcoord_ours'], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [0, None, None, None],
                'default': {'ret': 0}})

    # CSound::IsSoundPlaying: receiver = the embedded m_loopingSound
    # (exe this+0x5EA vs ours this+0x63C, masked)
    m.add_stub({'name': 'CSound::IsSoundPlaying', 'kind': 'code',
                'addr': EXE_ISP if side == 'orig' else addrs['isp_ours'],
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0],
                'rets': [inp['isound']], 'default': {'ret': inp['isound']}})

    # CSound::Play(x, y, z, replay): receiver masked; the four args raw
    # (exe pushes ebx = 0 twice, ours eax = 0 twice; x/y read from the
    # post-UpdateBasedOnTargetPoint m_pos on both sides)
    m.add_stub({'name': 'CSound::Play', 'kind': 'code',
                'addr': EXE_PLAY if side == 'orig' else addrs['play_ours'],
                'conv': 'thiscall', 'nargs': 4, 'pop': 16,
                'arg_masks': [0, None, None, None, None],
                'default': {'ret': 0}})

    # operator delete(ptr): one shared name + action 'free' so the call
    # log compares (identical blk addresses).  exe 1-arg delete; ours'
    # sized ??3@YAXPAXI@Z is called as (ptr, 12) -- nargs 1 observes
    # only the pointer, the caller cleans the size word.  No arg_masks:
    # the freed pointer is the compared value (c4051f0 precedent).
    m.add_stub({'name': 'operator delete', 'kind': 'code',
                'addr': EXE_DELETE if side == 'orig' else addrs['del_ours'],
                'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                'action': 'free'})

    return m
