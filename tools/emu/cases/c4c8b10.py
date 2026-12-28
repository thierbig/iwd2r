"""0x4C8B10 CGameSound::CGameSound, in a made-up world (tools/emu/world.py).

23 sets, search-found plus deeper hand-made sets; they reach 66 of the 72
basic blocks of the original.  What is not reached, and why (measured):

0x4c8b8d and 0x4c8bd6 are the tails behind the two UTIL_ASSERTs - the
assert reporter 0x780c00 ends the machine when it fires ('x-null-pArea'
and 'x-null-pSoundObject' fire the line-107 assert at 0x4c8b7b, each
through its own compare at 0x4c8b70 / 0x4c8b79; 'x-num0' fires the
line-117 assert at 0x4c8bc4).  0x4c8cf5/0x4c8cfd, the CRes::CancelRequest
arm of the inlined CResHelper::SetResRef, is dead BY CONSTRUCTION:
CSound::CSound 0x7A8BB0 stores cResRef = "" and pRes = NULL (0x7a8bed)
into this+0x142, so `cmp [ebp+0x14a],0; je 0x4c8d08` at 0x4c8cdd always
jumps.  For the same reason the empty arm at 0x4c8d1a (inside a reached
block) can never run: the member is "" when the ctor starts, so an empty
m_soundObject[0] takes the equal early-out at 0x4c8cd7 first.  0x4c8e28 is
dead code (2*pv+1 is odd, the jne always jumps); 0x4c8e34 is a block edge
the coverage hook cannot see (fall-through entry after a conditional jmp).

The inlined SetResRef body (0x4c8cac..0x4c8d8c) runs its CResRef callees
FOR REAL on both sides (world.py does not stub CResRef::*): the ctor
0x78A9D0 copies the 8 planted bytes of m_soundObject[0], the dword
compares at 0x4c8cc6/0x4c8cd4, operator!= / operator== (0x78AB40 /
0x78ABB0) and the copies (0x78AC30 / 0x78AD40) read and write real names,
compared as changed-member writes.  One set per lane: the equal early-out
('x-same-res' with an empty name, 'x-gate-eq' after the gate), the clear
arm 0x4c8d4f ('x-gate-notfound', 'x-notfound-named', 'x-gate-named'),
the found arm 0x4c8d68 ('x-found-drawn' and 'x-differ-nores' with drawn
names, 'x-found-named' with AMB_CITY: stores pRes, bLoading = 1, calls
CRes::Request, then copies all 8 bytes), and the 0x10 gate:
GetMemoryAmount() != 1 goes on ('x-gate-eq', 'x-gate-named'), == 1 skips
the whole body ('x-gate-skip': no GetResObject call, no write).
The name of m_soundObject[0] is pinned as its two dwords (a RESREF array
element is not a CResRef leaf for world.py: 'AMB_' 0x5F424D41, 'CITY'
0x59544943).  In the loop lane 'x-pv-clamp' runs the unsigned clamp
(`jbe 0x4c8e12` falls through: pv 0x80000000 becomes period 100 >> 1) and
'x-pv-special' the special period 0xFFFFFFFE with pv 0x7FFFFFFF (rand
divides by 2*pv+1 = 0xFFFFFFFF there, by 101 in 'x-pv-clamp').  The asserts: 'x-null-pArea' and 'x-null-pSoundObject'
(line 107), 'x-num0' (line 117).
Still stubbed on both sides and compared as calls: CDimm::GetMemoryAmount
0x786390, CDimm::GetResObject 0x786DF0 (ours keeps its lock), CRes::Request
0x77E610.  NOT TESTED here: what GetResObject does with the name - that is
0x786DF0's own case - and CRes::CancelRequest (dead, above).

'x-add-fail' runs the ctor's delete lane (Add#0.ret 1, CGameObjectArray::SUCCESS == 0 per
src/CGameObjectArray.cpp:11): both sides `delete this` through the real
virtual deleting dtor at 0x4c8e9a (call [edx], vtable 0x84c540 slot 0 =
0x4c8ff0).  That thunk's real body reaches ~CSound 0x7A8E20, whose first
deref reads the never-constructed static CSound::m_pSoundMixer 0x9060EC
(= g_pChitin->cSoundMixer in a live game) and faults at 0x7a8e53 - no
plant exists for it (world.py data_labels only names 0x84xxxx addresses).
build() therefore stubs the deleting dtor on both sides ('~CGameSound',
c4313e0 rule): both machines stop at the same thunk with the same delete
flag and compare the call; the tail 0x4c8e9c and the epilogue are then
covered on both sides.  The stub is only applied on the sweep path
(tools/emu/run.py calls build()); world.py's own search path does not,
so there that set stops with a NULL fault in ~CSound.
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
    # 0x10-bit test fail, GetMemoryAmount#0.ret 2 != 1 goes on), then the
    # equal early-out: seed 6's drawn m_soundObject[0] is empty like the
    # "" CSound::CSound stored, so the compares at 0x4c8cc6/0x4c8cd4 hold
    # and the join 0x4c8d8c is taken through leader 0x4c8cd0 with no
    # SetResRef write (volume 200 runs the > 100 clamp too)
    'x-gate-eq': {'seed': 6, 'set': {'arg0': '&arg0:CGameArea',
                                     'arg1.m_soundObjectNum': 1, 'arg1.m_dwFlags': 0x12,
                                     'arg1.m_volume': 200,
                                     'GetMemoryAmount#0.ret': 2,
                                     'Add#0.ret': 0}},
    # the 0x10 gate rescues the loop, GetMemoryAmount() == 1 takes the je
    # at 0x4c8ca6: the whole SetResRef body is skipped even for a named
    # resref - no GetResObject call, no write to this+0x14a
    'x-gate-skip': {'seed': 14, 'set': {'arg0': '&arg0:CGameArea',
                                        'arg1.m_soundObjectNum': 1, 'arg1.m_dwFlags': 0x12,
                                        'arg1.m_soundObject[0].0x0': 0x5F424D41, 'arg1.m_soundObject[0].0x4': 0x59544943,
                                        'GetMemoryAmount#0.ret': 1,
                                        'Add#0.ret': 0}},
    # the same, GetMemoryAmount() == 2 goes on and the name is not found:
    # the clear arm 0x4c8d4f after a passed gate
    'x-gate-named': {'seed': 14, 'set': {'arg0': '&arg0:CGameArea',
                                         'arg1.m_soundObjectNum': 1, 'arg1.m_dwFlags': 0x12,
                                         'arg1.m_soundObject[0].0x0': 0x5F424D41, 'arg1.m_soundObject[0].0x4': 0x59544943,
                                         'GetMemoryAmount#0.ret': 2,
                                         'GetResObject#0.ret': 0,
                                         'Add#0.ret': 0}},
    # the found arm with a drawn name (1,0): GetResObject#0.ret (drawn,
    # nonzero) takes 0x4c8d68 - stores pRes, bLoading = 1, Request()s and
    # copies the resref through operator=(const CResRef&) 0x78AC30
    'x-differ-nores': {'seed': 12, 'set': {'arg0': '&arg0:CGameArea',
                                           'arg1.m_soundObjectNum': 1, 'arg1.m_dwFlags': 0x2,
                                           'Add#0.ret': 0}},
    # a drawn name (ff ff ff ff 01 ..), GetResObject finds nothing: the
    # clear arm 0x4c8d4f (pRes = NULL, cResRef = "" over the name)
    'x-gate-notfound': {'seed': 7, 'set': {'arg0': '&arg0:CGameArea',
                                           'arg1.m_soundObjectNum': 1, 'arg1.m_dwFlags': 0x2,
                                           'GetResObject#0.ret': 0,
                                           'Add#0.ret': 0}},
    # the found arm with a drawn name (3,0)
    'x-found-drawn': {'seed': 14, 'set': {'arg0': '&arg0:CGameArea',
                                          'arg1.m_soundObjectNum': 1, 'arg1.m_dwFlags': 0x2,
                                          'GetResObject#0.ret': 0x20010000,
                                          'Add#0.ret': 0}},
    # all 8 bytes of the name set, no zero byte: the two dword compares
    # 0x4c8cc6/0x4c8cd4 differ on both halves and the found arm copies
    # 'AMB_' to this+0x14e and 'CITY' to this+0x152
    'x-found-named': {'seed': 14, 'set': {'arg0': '&arg0:CGameArea',
                                          'arg1.m_soundObjectNum': 1, 'arg1.m_dwFlags': 0x2,
                                          'arg1.m_soundObject[0].0x0': 0x5F424D41, 'arg1.m_soundObject[0].0x4': 0x59544943,
                                          'GetResObject#0.ret': 0x20010000,
                                          'Add#0.ret': 0}},
    # the same name, GetResObject finds nothing: the clear arm writes
    # pRes = NULL and "" over the empty member
    'x-notfound-named': {'seed': 14, 'set': {'arg0': '&arg0:CGameArea',
                                             'arg1.m_soundObjectNum': 1, 'arg1.m_dwFlags': 0x2,
                                             'arg1.m_soundObject[0].0x0': 0x5F424D41, 'arg1.m_soundObject[0].0x4': 0x59544943,
                                             'GetResObject#0.ret': 0,
                                             'Add#0.ret': 0}},
    # the equal early-out: seed 1717's drawn m_soundObject[0] is empty,
    # both inline compares at 0x4c8cc6/0x4c8cd4 hold against the "" the
    # CSound ctor stored and the join 0x4c8d8c is taken through leader
    # 0x4c8cd0 with no SetResRef write at all
    'x-same-res': {'seed': 1717, 'set': {'arg0': '&arg0:CGameArea',
                                         'arg1.m_soundObjectNum': 1, 'arg1.m_dwFlags': 0x2,
                                         'Add#0.ret': 0}},
    # null pSoundObject trips the line-107 assert at 0x4c8b7b through the
    # second compare (0x4c8b72)
    'x-null-pSoundObject': {'seed': 3, 'set': {'arg0': '&arg0:CGameArea', 'arg1': 0}},
    # m_soundObjectNum 0: the unsigned `ja 0x4c8bd9` at 0x4c8bc2 falls
    # through into the line-117 assert at 0x4c8bc4
    'x-num0': {'seed': 3, 'set': {'arg0': '&arg0:CGameArea', 'arg1.m_soundObjectNum': 0}},
    # the variance clamp is unsigned: pv 0x80000000 > period 100 >> 1
    # (jbe 0x4c8e12 falls through), pv becomes 50 and the divisor 101;
    # num 0x141 keeps the loop gate shut and lands as byte 0x41 in
    # m_currentSound
    'x-pv-clamp': {'seed': 8, 'set': {'arg0': '&arg0:CGameArea',
                                      'arg1.m_soundObjectNum': 0x141,
                                      'arg1.m_period': 100,
                                      'arg1.m_periodVariance': 0x80000000,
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
