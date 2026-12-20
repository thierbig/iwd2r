"""0x7670D0 CMarker::SetType -- recticle counter inc/dec + type flip.

exe 0x7670D0-0x76712E (`ret 4`, BYTE return in AL):
  eax = arg & 0xff (0x7670d4; BYTE param, caller pushes a dword) -> 0/1
  dispatch, else default: UtilAssert(FALSE, ObjItem.cpp, 0x2ad) at
  0x7670f5 which FALLS THROUGH to the return (exe keeps running; ours'
  UTIL_ASSERT is noreturn, so the default arm must never fire on either
  side -- the established UtilAssert waiver, c4f9590/c50c260 -- the sets
  below only pass 0/1 and 0x100 which truncates to 0).
    0 (RECTICLE): inc word [this+2] (0x767121), byte [this] = 0
                  (0x767125).  The inc wraps a 0xffff counter to 0.
    1 (ELLIPSE):  ax = word [this+2]; test/jle skips when the SHORT
                  counter is <= 0 (0x767109-0x76710c); else dec, and
                  only when it hits 0: byte [this] = 1 (0x767118).
  return AL = byte [this] AFTER the update (0x767128).

ours: the same switch, BYTE param reads the same low byte
(src/CMarker.cpp).  CMarker is #pragma pack(2): m_type +0,
m_nRecticleCounter +2, sizeof 0x24 (src/CMarker.h static_asserts).

Fixture: one raw 0x24 this blob pre-seeded with a stale type + counter
+ filler (m_rgbColor and the recticle desc are untouched by both
sides), no globals.  'returns' 'u8' compares AL.
"""
import struct

CASE = {
    'name': 'CMarker::SetType',
    'short': 'CMarker::SetType',
    'exe': 0x7670D0,
    'ours': 'CMarker::SetType',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x24,
    'members': (),
    'field_mapped': False,
    'returns': 'u8',
    'extra': {},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO

    this = blk_alloc(CASE['this_size'])
    a1 = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('nType', a1, 4, 'val')])
    # exe masks with and eax,0xff; ours reads the BYTE param's low byte
    m.set_arg('nType', 0, struct.pack('<I', inp['arg'] & 0xFFFFFFFF))

    # pre-state: stale type at +0, stale counter word at +2, filler over
    # m_rgbColor and the recticle desc -- SetType only writes +0/+2.
    m.set_this(0, struct.pack('<BxH20x', inp['type'], inp['count']))
    return m


SETS = {
    # recticle on a stale ellipse marker: type -> 0, counter 3 -> 4
    'set1-recticle': dict(arg=0, type=1, count=3),
    # counter word-wrap: 0xffff + 1 -> 0
    'set2-recticle-wrap': dict(arg=0, type=0, count=0xFFFF),
    # ellipse while counting: dec only, type stays RECTICLE
    'set3-ellipse-dec': dict(arg=1, type=0, count=2),
    # dec hits zero -> flip to ELLIPSE, returns 1
    'set4-ellipse-zero': dict(arg=1, type=0, count=1),
    # counter already 0 -> jle skips both dec and flip
    'set5-ellipse-idle': dict(arg=1, type=0, count=0),
    # byte truncation: 0x100 reads as 0 on both sides -> recticle arm
    'set6-trunc': dict(arg=0x100, type=1, count=7),
}
