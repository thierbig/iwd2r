"""0x4C8B10 CGameSound::CGameSound, in a made-up world (tools/emu/world.py).

16 sets, search-found plus deeper hand-made sets; they reach 66 of the 72
basic blocks of the original.  The six misses are all dead or harness-
blocked, and every reason below is live-measured:

0x4c8e28 is dead code (2*pv+1 is odd, the je can never fall through);
0x4c8e34 is a block-edge the coverage hook cannot see (fall-through entry
after a conditional jmp); 0x4c8b8d and 0x4c8bd6 are the tails behind the two
UTIL_ASSERTs - the assert reporter 0x780c00 ends the machine when it fires
(only the false branches' entry blocks 0x4c8b7b/0x4c8bc4 are reachable, via
'x-null-pArea' and a drawn soundObjectNum of 0).  'x-add-fail' runs the
ctor's delete lane (Add#0.ret 1, CGameObjectArray::SUCCESS == 0 per
src/CGameObjectArray.cpp:11): both sides `delete this` through the real
virtual deleting dtor at 0x4c8e9a (call [edx], vtable 0x84c540 slot 0 =
0x4c8ff0).  That thunk's real body reaches ~CSound 0x7A8E20, whose first
deref reads the never-constructed static CSound::m_pSoundMixer 0x9060EC
(= g_pChitin->cSoundMixer in a live game) and faults at 0x7a8e53 - no
plant exists for it (world.py data_labels only names 0x84xxxx addresses).
build() therefore stubs the deleting dtor on both sides ('~CGameSound',
c4313e0 rule): both machines stop at the same thunk with the same delete
flag and compare the call; the tail 0x4c8e9c and the epilogue are then
covered on both sides.

The inlined CSound::SetResRef body (0x4c8cac..0x4c8d8c) is compared almost
entirely through stub lanes: every callee it calls is named in our sources
(CResRef ctor 0x78A9D0, operator!= 0x78AB40, operator== 0x78ABB0,
operator= 0x78AC30/0x78AD40, CRes::CancelRequest 0x77E370, CRes::Request
0x77E610, CDimm::GetResObject 0x786DF0 - stubbed on both sides, ours keeps
its lock).  The stubbed ctor never fills its 8-byte CResRef temp above esp,
so the inline compares at 0x4c8cc6/0x4c8cd4 read stack leavings: measured
(0,0) whenever the volume clamp at 0x4c8c35 is skipped and nothing else
wrote there.  'x-same-res' picks seed 1717, whose drawn m_looping.cResRef
is likewise zero ((draw(seed,'this',0x150/0x154)&0x303) == 0, verified
live), so both compares hold and the join 0x4c8d8c is taken through the
leader 0x4c8cd0 - the equal early-out.

0x4c8cf5/0x4c8cfd (the CRes::CancelRequest arm) cannot fire on drawn
content: exe operator!=(const char*) compares C strings, and the first byte
of m_looping.cResRef (this+0x14e) is byte 2 of the prefill dword at +0x14c,
which the 0x303 mask always zeroes - the resref is always the empty string,
so operator!= against the empty literal 0x8c5cf8 always returns FALSE.
There is no leaf under m_looping.cResRef to plant instead (CSound's flat
region starts at +0x14); ours runs the same comparison over the same bytes
and answers identically, so this is a harness limit, not a divergence.
"""
import world

CASE = world.case(0x4C8B10, 1239, 'CGameSound', 'CGameSound::CGameSound')
# the fail arm's virtual deleting dtor (vtable 0x84C540 slot 0): the exe's
# ??_ECGameSound thunk 0x4C8FF0 (capstone-verified: push esi; mov esi,ecx;
# call +0x18), ours its real mapped twin.
CASE['extra']['dtor_orig'] = 0x4C8FF0
CASE['extra']['dtor_ours'] = ('map', '??_ECGameSound@@UAEPAXI@Z')

SETS = {
    'draw-0': {'seed': 6},
    'draw-1': {'seed': 23},
    'draw-2': {'seed': 1},
    'draw-3': {'seed': 2},
    'draw-4': {'seed': 30},
    'draw-5': {'seed': 11},
    # null pArea trips the line-107 assert at 0x4c8b7b
    'x-null-pArea': {'seed': 3, 'set': {'arg0': 0}},
    # the active-hours field through CUtil::RotateFieldRight(.., 24, 1)
    # (0x4c8bf5: ((v >> 23) & 1) | (v << 1)) lands on each remap arm; the
    # rotate is a named stub, so its result is planted per arm:
    # 0x3FFC0 hits the 0x4c8c0a rewrite (active = 0x3FFF80), ~0x3FFC0 the
    # 0x4c8c1d rewrite (active = 0xffc0007f).  flags bit1 clear keeps the
    # period else-branch, Add#0.ret 0 the success tail.
    'x-tod-a': {'seed': 4, 'set': {'arg0': '&arg0:CGameArea',
                                   'arg1.m_timeOfDayActive': 0x1FFE0,
                                   'RotateFieldRight#0.ret': 0x3FFC0,
                                   'arg1.m_soundObjectNum': 1, 'arg1.m_dwFlags': 0,
                                   'Add#0.ret': 0}},
    'x-tod-b': {'seed': 4, 'set': {'arg0': '&arg0:CGameArea',
                                   'arg1.m_timeOfDayActive': 0xFFFE001F,
                                   'RotateFieldRight#0.ret': 0xFFFC003F,
                                   'arg1.m_soundObjectNum': 1, 'arg1.m_dwFlags': 0,
                                   'Add#0.ret': 0}},
    # the gate at 0x4c8c90 with both clauses live (flags 0x12 makes the
    # 0x10-bit test fail, GetMemoryAmount#0.ret 2 != 1 rescues it), then
    # the SetResRef compares: the stubbed ctor leaves the temp (0,0) while
    # seed 6's drawn cResRef is 0x03000000/0x01030000, so the compares
    # differ and the empty-resref arm at 0x4c8d1a is taken through
    # operator==(&temp, "") (the temp string is empty)
    'x-gate-eq': {'seed': 6, 'set': {'arg0': '&arg0:CGameArea',
                                     'arg1.m_soundObjectNum': 1, 'arg1.m_dwFlags': 0x12,
                                     'arg1.m_volume': 200,
                                     'GetMemoryAmount#0.ret': 2,
                                     'Add#0.ret': 0}},
    # differs, pRes == 0, resref empty: the empty arm at 0x4c8d1a stores
    # pRes = NULL and assigns the empty resref - real lane writes on both
    # sides
    'x-differ-nores': {'seed': 12, 'set': {'arg0': '&arg0:CGameArea',
                                           'arg1.m_soundObjectNum': 1, 'arg1.m_dwFlags': 0x2,
                                           'Add#0.ret': 0}},
    # a nonempty temp resref but GetResObject finds nothing: seed 7's stack
    # leavings (0xffffffff,1) make operator==(&temp, "") FALSE, and the
    # clear arm at 0x4c8d4f runs with real planted lanes on both sides
    'x-gate-notfound': {'seed': 7, 'set': {'arg0': '&arg0:CGameArea',
                                           'arg1.m_soundObjectNum': 1, 'arg1.m_dwFlags': 0x2,
                                           'GetResObject#0.ret': 0,
                                           'Add#0.ret': 0}},
    # the found arm: seed 14's temp (3,0) makes operator== FALSE, the drawn
    # m_pRes is nonzero, and GetResObject#0.ret 0x20010000 takes 0x4c8d68:
    # stores pRes, sets bLoading, Request()s and copies the resref through
    # operator=(const CResRef&) 0x78AC30.  (The CancelRequest arm
    # 0x4c8cf5/0x4c8cfd is unreachable in this world - see the docstring.)
    'x-cancel': {'seed': 14, 'set': {'arg0': '&arg0:CGameArea',
                                     'arg1.m_soundObjectNum': 1, 'arg1.m_dwFlags': 0x2,
                                     'GetResObject#0.ret': 0x20010000,
                                     'Add#0.ret': 0}},
    # the equal early-out: seed 1717's drawn m_looping.cResRef is zero and
    # the compare operands (stack leavings above the stubbed ctor's empty
    # temp) are measured (0,0), so both inline compares at 0x4c8cc6/
    # 0x4c8cd4 hold and the join 0x4c8d8c is taken through leader 0x4c8cd0
    # with no SetResRef writes at all
    'x-same-res': {'seed': 1717, 'set': {'arg0': '&arg0:CGameArea',
                                         'arg1.m_soundObjectNum': 1, 'arg1.m_dwFlags': 0x2,
                                         'Add#0.ret': 0}},
    # period variance clamped to period>>1: 2*pv+1 is odd, never zero, so the
    # rand at 0x4c8e2c runs and m_period = (period - pv + jitter) * 15
    # (the zero arm 0x4c8e28 is unreachable: 2*pv+1 cannot wrap to 0)
    'x-pv-special': {'seed': 8, 'set': {'arg0': '&arg0:CGameArea',
                                        'arg1.m_soundObjectNum': 2,
                                        'arg1.m_period': 0xFFFFFFFE,
                                        'arg1.m_periodVariance': 0x7FFFFFFF,
                                        'arg1.m_volume': 50,
                                        'Add#0.ret': 0}},
    # the object array refuses the Add: the constructor deletes itself
    'x-add-fail': {'seed': 9, 'set': {'arg0': '&arg0:CGameArea',
                                      'arg1.m_soundObjectNum': 2,
                                      'arg1.m_volume': 50,
                                      'Add#0.ret': 1}},
}


def build(side, inp, pe, addrs, ctx):
    m = world.build(CASE, side, inp, pe, addrs, ctx)
    # 'x-add-fail' runs the ctor's delete lane: after Add#0.ret 1 both
    # sides `delete this` through the virtual deleting dtor at
    # 0x4c8e9a (call [edx], vtable slot 0).  Its real body reaches
    # ~CSound 0x7A8E20, whose first deref reads the never-constructed
    # static CSound::m_pSoundMixer 0x9060EC and faults at 0x7a8e53 --
    # stop both sides at the thunk and compare the call instead
    # (c4313e0 rule; only this set ever reaches it).
    m.add_stub({'name': '~CGameSound', 'kind': 'code',
                'addr': addrs['dtor_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'default': {'ret': 0}})
    return m
