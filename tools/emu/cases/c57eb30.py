"""0x57EB30 CProjectileSunray::AIUpdate -- sunray projectile per-tick update.

Sibling of CProjectileShaft::AIUpdate (c534c10) with TWO structural
deltas, both present in ours (src/CProjectileSunray.cpp:39).  Exe
(docs/evidence/57EB30.md, addresses pefile-verified against the vanilla
.exe): the inlined g_pBaldurChitin 0x8CF6DC -> chitin+0x1C54 game chain
gates on game+0x4B40 (m_nTimeStop) != 0 && game+0x4B44
(m_nTimeStopCaster) != this+0x5C (m_id) -> plain return.  Else WORD
this+0x298 (m_nDuration) decrements.

DELTA 1 (vs shaft): duration == 0 does NOT remove the projectile.
It stores DWORD this+0x29A (m_nState) = 2 (STATE_FADING) and FrameSet(0)
0x7ADFF0, then FALLS THROUGH into the normal animation path (shaft
instead removes + deletes + returns immediately).  Ours stores the
STATE_FADING constant through msvc-constant-folded `mov [edi+0x2C0], 2`.

DELTA 2 (vs shaft): in the animation path's animFlag == 0 arm, a true
IsEndOfSequence(0) 0x7AE010 dispatches on m_nState instead of just
FrameSet(0): state 0 (STATE_RISING) -> store 1 and fall into the shared
FrameSet(0) at 0x57EC48; state 1 (STATE_STANDING) -> FrameSet(0);
state 2 (STATE_FADING) -> RemoveFromArea vcall slot 0x48, CGameObjectArray::
Delete(m_id, 0, 0, -1) 0x59A530, byte rc == SUCCESS ([0x85186c] = 0) ->
deleting dtor vcall slot 0 with arg 1, return; any other state -> the
target block.  The exe compares literals with a sub/dec/dec chain; ours
compares the STATE_* static constants (pefile-verified 0 / 1 / 2 at
0xC676EC/F0/F4 in our build) through the same chain, so seeding raw
ints drives both sides identically.

Everything else is the shaft shape: m_bRandomFrame this+0x294 != 0 ->
GetSequenceLength(0, 0) 0x7ADAE0, len & 0xff == 0 -> FrameSet(0), else
FrameSet(_rand() 0x7E8160 % (len & 0xff)); false IsEndOfSequence ->
FrameAdvance VCALL through the vptr at this+0x192 slot 0 (m_animation
is an EMBEDDED CVidCell, not a pointer member).  Tail: m_targetId
this+0x76 != -1 -> GetShare(m_targetId, 0, &pTarget, -1) 0x599A50; rc
!= SUCCESS -> RemoveSelf vcall slot 0x74, return; own m_pArea this+0xEA
!= pTarget+0x12 (CGameObject::m_pArea, read inline) -> RemoveSelf,
ReleaseShare(m_targetId, 0, -1) 0x599E70, return; else ReleaseShare and
fall through.  CSound::SetCoordinates 0x7AA5E0(m_pos.x this+6, m_pos.y
this+0xA, m_posZ this+0xE) with the implicit receiver &m_sound at
this+0xEE.  Ours runs the gates through REAL accessor calls
(CBaldurChitin::GetObjectGame / CInfGame::GetObjectArray -- inlined in
the exe, stubbed inline_ok on ours only) and reads the target's area
through a REAL out-of-line CGameObject::GetArea (the exe never calls
it); the target's m_pArea is planted at exe +0x12 / ours' PDB-derived
CGameObject offset.  Member offsets drifted as in c534c10 (m_id +0x5C
exe / +0x64 ours, m_nState +0x29A / +0x2C0, ...); the field map
reconciles them, so the state-store writes compare despite the drift.

Stub waivers (arg_masks / placement), none hiding a semantic diff:
- GetObjectGame/GetObjectArray ours-only inline_ok: exe inlines the
  chitin->game->array chain (c57e710 rule).
- CVidCell receivers masked (embedded m_animation at drifted offsets
  0x192 / ours): FrameSet/GetSequenceLength/IsEndOfSequence are direct
  calls on both sides, FrameAdvance a vcall through the planted fake
  vtable on BOTH sides (ours' FrameAdvance is virtual too, slot 0), so
  the vtable-plant also attests ours' vtable shape; the frame/length
  args compare in full.
- GetSequenceLength/rand return width: exe reads EAX & 0xff, ours the
  BYTE AL; for stub lengths <= 0xff and positive rand draws the values
  are equal (the negative-remainder shape is unreachable: iwd2r_rand
  never returns negative, c57e710 rule).
- Delete/GetShare/ReleaseShare array receiver masked: exe computes
  game+0x372C inline, ours receives the fixture from the stubbed
  accessor; the id/out-pointer args compare in full, and GetShare
  feeds the fake target THROUGH the &pTarget slot (rets_writes), so the
  subsequent area read is exercised on both sides (c432a10 rule).
- Delete/GetShare flags slot compared at the declared BYTE width
  (arg_masks 0xFF): both callers pass the THREAD_ASYNCH byte; the exe
  zero-extends (Delete 0x57EC05 xor ecx,ecx / GetShare 0x57EC7A xor
  edx,edx before mov d?l, byte [0x851873]) while ours pushes mov cl,
  byte [asynch] (0x6E86B0 / 0x6E871F) with stale pointer upper bits in
  ECX -- the ABI leaves those unspecified and both callees read only
  the byte (exe cmp bl,3 0x599A7A; ours mov al, byte [ebp+0xC]
  0x5A0154).  The ReleaseShare arms are clean movzx on both sides
  (exe 0x57ECC1/0x57ECEB; ours 0x6E877E/0x6E87A9) -> no mask there.
  Same class as c432a10's SHORT-width APR count mask.
- CSound::SetCoordinates receiver masked (embedded m_sound, drifted
  0xEE / ours); x/y/z compare in full (both sides push the same seeded
  member values).
- The deleting dtor is a NORMAL stub: the arg-1 flag compares and both
  sides continue to their shared epilogue (c57e710 rule).
- Fake projectile vtable planted at this+0: slot 0 dtor (exe side =
  vtable 0x8512BC slot 0 = 0x57EAB0, pefile-read), 0x48 RemoveFromArea,
  0x74 RemoveSelf -- run success proves ours' vtable slot placement
  matches the exe's.

NEEDS-STATE group: planted fake objects -- this/vt/avt/chitin/game/
array/target/area/other_area in the same blk_alloc order on both sides
so every recorded pointer compares; both sides' g_pBaldurChitin global
-> the same chitin blk; [chitin+0x1C54] = game (exe listing literal ==
ours PDB m_pObjectGame, asserted); timestop/caster planted at EACH
side's own CInfGame offset (exe 0x4B40/0x4B44, ours PDB-derived --
ours' CInfGame members really drifted, c432a10 measured the
same-direction game WORD drift 0x3878 -> 0x3830, so no equality assert
on those two); array planted exe-only (ours never computes it, the
accessor stub returns it).
"""

import struct
from pathlib import Path

# exe side: frozen listing literals.  ours side: resolved live in build().
EXE_GCHITIN = 0x8CF6DC        # g_pBaldurChitin
EXE_G_GAME_MEMBER = 0x1C54    # CBaldurChitin -> CInfGame*
EXE_TIMESTOP = 0x4B40         # CInfGame::m_nTimeStop
EXE_TIMESTOP_CASTER = 0x4B44  # CInfGame::m_nTimeStopCaster
EXE_ARRAY_IN_GAME = 0x372C    # CInfGame -> CGameObjectArray
EXE_TARGET_PAREA = 0x12       # CGameObject::m_pArea
EXE_SUNRAY_VTABLE = 0x8512BC  # slot 0 = deleting dtor 0x57EAB0

CASE = {
    'name': 'CProjectileSunray::AIUpdate',
    'short': 'ProjSunray::AIUpdate',
    'exe': 0x57EB30,
    'ours': 'CProjectileSunray::AIUpdate',
    'convention': 'thiscall',
    'this_class': 'CProjectileSunray',
    'this_size': 0x300,
    'members': ('m_pos', 'm_posZ', 'm_id', 'm_targetId', 'm_pArea',
                'm_animation', 'm_bRandomFrame', 'm_nDuration', 'm_nState'),
    'field_mapped': True,
    'extra': {'fa_orig': 0x7ADFE0,
              'fa_ours': ('map', '?FrameAdvance@CVidCell@@UAEHXZ'),
              'fs_orig': 0x7ADFF0,
              'fs_ours': ('map', '?FrameSet@CVidCell@@QAEHF@Z'),
              'gsl_orig': 0x7ADAE0,
              'gsl_ours': ('map', '?GetSequenceLength@CVidCell@@QAEEGE@Z'),
              'ieos_orig': 0x7AE010,
              'ieos_ours': ('map', '?IsEndOfSequence@CVidCell@@QAEHE@Z'),
              'rand_orig': 0x7E8160,
              'rand_ours': ('map', '?iwd2r_rand@@YAHXZ'),
              'del_orig': 0x59A530,
              'del_ours': ('map', '?Delete@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
              'gs_orig': 0x599A50,
              'gs_ours': ('map', '?GetShare@CGameObjectArray@@QAEEHEPAPAVCGameObject@@I@Z'),
              'rel_orig': 0x599E70,
              'rel_ours': ('map', '?ReleaseShare@CGameObjectArray@@QAEEHEI@Z'),
              'sc_orig': 0x7AA5E0,
              'sc_ours': ('map', '?SetCoordinates@CSound@@QAEXHHH@Z'),
              'rfa_orig': 0x4C7F60,
              'rfa_ours': ('map', '?RemoveFromArea@CGameObject@@UAEXXZ'),
              'rself_orig': 0x5551B0,
              'rself_ours': ('map', '?RemoveSelf@CProjectile@@UAEXXZ'),
              'dtor_orig': 0x57EAB0,
              'dtor_ours': ('map', '??_ECProjectileSunray@@UAEPAXI@Z'),
              'gchitin_orig': EXE_GCHITIN,
              'gchitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
              'gog_ours': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
              'goa_ours': ('map', '?GetObjectArray@CInfGame@@QAEPAVCGameObjectArray@@XZ')},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    # identical alloc order on both sides -> identical blk addresses
    this = blk_alloc(0x300)
    vt = blk_alloc(4 * 32)      # fake CProjectileSunray vtable
    avt = blk_alloc(4 * 8)      # fake CVidCell vtable (m_animation.vptr)
    chitin = blk_alloc(0x2000)  # covers game member 0x1C54
    game = blk_alloc(0x4000)    # covers array 0x372C, timestop 0x4B44
    array = blk_alloc(0x10)
    target = blk_alloc(0x40)    # the shared target CGameObject
    area = blk_alloc(0x10)      # CGameArea* VALUEs (only compared as pointers)
    other_area = blk_alloc(0x10)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x300, [])

    if side == 'orig':
        off_game = EXE_G_GAME_MEMBER
        off_ts, off_tsc = EXE_TIMESTOP, EXE_TIMESTOP_CASTER
        off_tparea = EXE_TARGET_PAREA
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        off_game = layout.our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        inf = layout.our_offsets(pdb, 'CInfGame')
        off_ts = inf['m_nTimeStop'][0]
        off_tsc = inf['m_nTimeStopCaster'][0]
        off_tparea = layout.our_offsets(pdb, 'CGameObject')['m_pArea'][0]
        assert off_game == EXE_G_GAME_MEMBER, \
            f'ours m_pObjectGame drifted: {off_game:#x}'
        # NOTE: ours' CInfGame member offsets REALLY drifted vs the exe
        # (m_nTimeStop 0x4B00 vs exe 0x4B40, same direction as the game
        # WORD drift c432a10 measured, 0x3878 -> 0x3830) -- both sides
        # read through their own offset, so no equality assert here.

    def O(name):
        v = ctx['off'][side][name]
        return v[0] if isinstance(v, tuple) else v

    def seed(name, fmt, *vals):
        m.set_this(O(name), struct.pack(fmt, *vals))

    # members seeded with the SAME values at the drifted offsets
    seed('m_pos', '<ii', inp.get('px', 300), inp.get('py', 400))
    seed('m_posZ', '<i', inp.get('pz', 50))
    seed('m_id', '<i', 0x1234)
    seed('m_targetId', '<i', inp.get('tgt', -1))
    seed('m_pArea', '<I', area)   # read against the target's, never written
    seed('m_bRandomFrame', '<I', inp.get('rand', 0))
    seed('m_nDuration', '<H', inp.get('dur', 5))
    # the STATE_RISING/STANDING/FADING dispatch value; the exe compares
    # literals 0/1/2, ours the pefile-equal STATE_* constants
    seed('m_nState', '<I', inp.get('state', 1) & 0xFFFFFFFF)
    # m_animation's embedded vptr -> the fake CVidCell vtable (FrameAdvance
    # is slot 0 on both sides)
    seed('m_animation', '<I', avt)
    m.uc.mem_write(avt, struct.pack('<I', addrs['fa_' + side]))

    # fake projectile vtable: slot 0 deleting dtor (exe = vtable 0x8512BC
    # slot 0), 0x48 RemoveFromArea, 0x74 RemoveSelf (all three are real
    # mapped function starts on the exe side; the stubs never execute the
    # bytes there)
    m.uc.mem_write(vt + 0x00, struct.pack('<I', addrs['dtor_' + side]))
    m.uc.mem_write(vt + 0x48, struct.pack('<I', addrs['rfa_' + side]))
    m.uc.mem_write(vt + 0x74, struct.pack('<I', addrs['rself_' + side]))
    m.set_this(0, struct.pack('<I', vt))

    # g_pBaldurChitin -> chitin -> game chain (exe reads it inline; ours
    # through the real accessors, but keep both sides planted)
    m.uc.mem_write(addrs['gchitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(chitin + off_game, struct.pack('<I', game))
    m.uc.mem_write(game + off_ts, struct.pack('<I', inp.get('ts', 0)))
    m.uc.mem_write(game + off_tsc, struct.pack('<I', inp.get('caster', 0)))
    if side == 'orig':
        # exe computes game+0x372C inline; ours gets the fixture from the
        # stubbed GetObjectArray accessor and never reads this cell
        m.uc.mem_write(game + EXE_ARRAY_IN_GAME, struct.pack('<I', array))
    # the target's m_pArea: read inline at +0x12 (exe) / via the REAL
    # CGameObject::GetArea (ours)
    t_area = area if inp.get('tarea', 'AREA') == 'AREA' else other_area
    m.uc.mem_write(target + off_tparea, struct.pack('<I', t_area))

    # deleting dtor: NORMAL stub, arg 1 compared, both sides continue to
    # their shared epilogue (c57e710 rule)
    m.add_stub({'name': 'CProjectileSunray::~CProjectileSunray',
                'kind': 'code', 'addr': addrs['dtor_' + side],
                'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                'default': {'ret': 0}})
    m.add_stub({'name': 'CGameObject::RemoveFromArea', 'kind': 'code',
                'addr': addrs['rfa_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CProjectile::RemoveSelf', 'kind': 'code',
                'addr': addrs['rself_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    # CVidCell animation calls: the receiver is the EMBEDDED m_animation
    # (this + drifted offset) -> mask the this; frame/length args compare
    m.add_stub({'name': 'CVidCell::FrameAdvance', 'kind': 'code',
                'addr': addrs['fa_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CVidCell::FrameSet', 'kind': 'code',
                'addr': addrs['fs_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CVidCell::GetSequenceLength', 'kind': 'code',
                'addr': addrs['gsl_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'arg_masks': [0, None, None],
                'default': {'ret': inp.get('len', 0)}})
    m.add_stub({'name': 'CVidCell::IsEndOfSequence', 'kind': 'code',
                'addr': addrs['ieos_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
                'default': {'ret': inp.get('ieos', 0)}})
    rrets = inp.get('rrets')
    m.add_stub({'name': 'iwd2r_rand', 'kind': 'code',
                'addr': addrs['rand_' + side], 'conv': 'cdecl',
                'nargs': 0, 'pop': 0,
                'default': {'ret': rrets[-1] if rrets else 0},
                **({'rets': list(rrets)} if rrets else {})})
    # CGameObjectArray::Delete/GetShare/ReleaseShare: the array receiver
    # is masked (exe computes game+0x372C inline, ours gets the fixture
    # from the stubbed accessor).  The flags slot is compared at its
    # declared BYTE width only: both callers pass the THREAD_ASYNCH byte,
    # but the exe zero-extends it (Delete 0x57EC05 xor ecx,ecx /
    # GetShare 0x57EC7A xor edx,edx before mov d?l, byte [0x851873])
    # while ours' mov cl, byte [asynch] (0x6E86B0 / 0x6E871F) leaves the
    # stale game-pointer upper bits of ECX in the pushed dword -- the
    # ABI leaves those bits unspecified and both callees read only the
    # byte (exe GetShare cmp bl,3 0x599A7A; ours mov al, byte
    # [ebp+0xC] 0x5A0154).  The ReleaseShare arms are clean movzx on
    # both sides (exe 0x57ECC1/0x57ECEB; ours 0x6E877E/0x6E87A9), so no
    # mask there.  GetShare's &out is a per-side stack local -> full
    # mask; ids and the INFINITE thread slot compare in full.
    m.add_stub({'name': 'CGameObjectArray::Delete', 'kind': 'code',
                'addr': addrs['del_' + side], 'conv': 'thiscall',
                'nargs': 4, 'pop': 16,
                'arg_masks': [0, None, 0xFF, None, None],
                'default': {'ret': inp.get('delrc', 0)}})
    # SUCCESS == 0 (exe byte compare); on success feed the fake target
    # THROUGH the &pTarget slot so the later area read is exercised
    gsok = bool(inp.get('gsok', 0))
    gs = {'name': 'CGameObjectArray::GetShare', 'kind': 'code',
          'addr': addrs['gs_' + side], 'conv': 'thiscall',
          'nargs': 4, 'pop': 16,
          'arg_masks': [0, None, 0xFF, 0, None],
          'rets': [0 if gsok else 1]}
    if gsok:
        gs['rets_writes'] = [[(2, [target])]]
    m.add_stub(gs)
    m.add_stub({'name': 'CGameObjectArray::ReleaseShare', 'kind': 'code',
                'addr': addrs['rel_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [0, None, None, None],
                'default': {'ret': 0}})
    # CSound::SetCoordinates: the receiver is the EMBEDDED m_sound
    # (drifted 0xEE / ours) -> mask the this; x/y/z compare in full
    m.add_stub({'name': 'CSound::SetCoordinates', 'kind': 'code',
                'addr': addrs['sc_' + side], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12,
                'arg_masks': [0, None, None, None],
                'default': {'ret': 0}})
    if side == 'ours':
        # exe inlines the chitin->game->array chain; ours calls the real
        # accessors (inline_ok: recorded, excluded from the comparison)
        m.add_stub({'name': 'CBaldurChitin::GetObjectGame', 'kind': 'code',
                    'addr': addrs['gog_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': game}})
        m.add_stub({'name': 'CInfGame::GetObjectArray', 'kind': 'code',
                    'addr': addrs['goa_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': array}})
    return m


SETS = {
    # timestop active, another caster -> zero calls, immediate return
    'timestop-other': dict(ts=1, caster=0x999, dur=3),
    # timestop active but THIS projectile is the caster -> full path
    'timestop-self': dict(ts=1, caster=0x1234, dur=3, ieos=0),
    # no timestop, not end of sequence -> FrameAdvance (vcall)
    'anim-advance': dict(ts=0, dur=3, ieos=0),
    # no timestop, end of sequence, STATE_STANDING -> FrameSet(0) only
    'anim-eos': dict(ts=0, dur=3, ieos=1),
    # STATE_RISING -> m_nState stored 1, then the shared FrameSet(0)
    'state-rising': dict(ts=0, dur=3, ieos=1, state=0),
    # STATE_FADING -> RemoveFromArea + Delete + deleting dtor(arg 1)
    'state-fading': dict(ts=0, dur=3, ieos=1, state=2, delrc=0),
    # STATE_FADING but Delete fails -> RemoveFromArea only, no dtor
    'state-fading-fail': dict(ts=0, dur=3, ieos=1, state=2, delrc=1),
    # an out-of-range state skips the dispatch entirely -> target block
    'state-other': dict(ts=0, dur=3, ieos=1, state=3),
    # negative state hits the same not-in-{0,1,2} arm (dec chain underflow)
    'state-neg': dict(ts=0, dur=3, ieos=1, state=0xFFFFFFFF),  # (int)-1 bit pattern
    # random frame, length 6, rand 13 -> FrameSet(13 % 6 = 1)
    'random-len': dict(ts=0, dur=3, rand=1, len=6, rrets=[13]),
    # random frame but an empty sequence -> FrameSet(0), rand never called
    'random-len0': dict(ts=0, dur=3, rand=1, len=0),
    # DELTA 1 pin: duration hits 0 -> m_nState = 2 + FrameSet(0), then the
    # run FALLS THROUGH into the random path (FrameSet(13 % 6)) and the
    # target block -- no early return, unlike the shaft
    'expire-fading-rand': dict(ts=0, dur=1, rand=1, len=6, rrets=[13]),
    # DELTA 1+2 pin: expiry stores STATE_FADING and falls through into the
    # eos dispatch, which sees state 2 in the SAME call -> full removal
    # chain (RemoveFromArea + Delete + dtor)
    'expire-fading-eos': dict(ts=0, dur=1, ieos=1, state=1, delrc=0),
    # target gone: GetShare fails -> RemoveSelf, no sound
    'target-share-fail': dict(ts=0, dur=3, ieos=0, tgt=0x4321, gsok=0),
    # target in another area -> RemoveSelf + ReleaseShare, no sound
    'target-area-mismatch': dict(ts=0, dur=3, ieos=0, tgt=0x4321, gsok=1,
                                 tarea='OTHER'),
    # target in the same area -> ReleaseShare + SetCoordinates
    'target-area-match': dict(ts=0, dur=3, ieos=0, tgt=0x4321, gsok=1,
                              tarea='AREA'),
    # no target (-1) -> straight to SetCoordinates
    'no-target': dict(ts=0, dur=3, ieos=0),
    # duration wraps 0 -> 0xFFFF -> the animation path continues
    'duration-wrap': dict(ts=0, dur=0, ieos=1),
    # negative sound coordinates through the tail call
    'neg-pos-sound': dict(ts=0, dur=2, ieos=1, px=-5, py=-300, pz=-1),
}
