"""0x4534C0 CMessageScreenShake::CMessageScreenShake(duration, magX, magY,
bOverride, caller, target).

Pure field-store ctor, no calls (exe 0x4534C0, evidence 4534C0.md):
    [eax+8]    = caller    (m_sourceId, inlined CMessage base ctor)
    [eax+4]    = target    (m_targetId)
    [eax+0xC]w = duration  (m_duration)
    [eax+0xE]b = magX      (m_magnitudeX)
    [eax+0xF]b = magY      (m_magnitudeY)
    [eax+0x10]b= bOverride (m_bOverride)
    [eax]      = vtable 0x8488A8 (vptr_norm: per-image value)
Ours is CMessage(caller, target) plus the four member stores
(src/CMessage.cpp:16606).  MSVC may fuse the adjacent byte stores, so the
verdict rides on final state.  Clone of the c453490 CMessageSaveGame-ctor
shape.
"""

import struct

CASE = {
    'name': 'CMessageScreenShake::CMessageScreenShake',
    'short': 'CMessageScreenShake-ctor',
    'exe': 0x4534C0,
    'ours': 'CMessageScreenShake::CMessageScreenShake',
    'convention': 'thiscall',
    'this_class': 'CMessageScreenShake',
    'this_size': 0x14,
    'members': ('m_duration', 'm_magnitudeX', 'm_magnitudeY', 'm_bOverride'),
    'field_mapped': False,
    'vptr_norm': True,
    'returns': 'ptr',
    'extra': {},
}

ARG_NAMES = ('duration', 'magX', 'magY', 'bOverride', 'caller', 'target')


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    args = {k: blk_alloc(4) for k in ARG_NAMES}
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [(k, args[k], 4, 'val') for k in ARG_NAMES])
    for k in ARG_NAMES:
        m.set_arg(k, 0, struct.pack('<I', inp[k] & 0xFFFFFFFF))
    return m


SETS = {
    # ordinary in-game values: 0.5s shake, magnitude (3,-3), forced
    'set1-normal': dict(duration=500, magX=3, magY=-3, bOverride=1,
                        caller=1001, target=1002),
    # all zero
    'set2-zero': dict(duration=0, magX=0, magY=0, bOverride=0,
                      caller=0, target=0),
    # byte edges: word 0xFFFF, chars at -128/127, override not 0/1
    'set3-byte-edges': dict(duration=0xFFFF, magX=-128, magY=127,
                            bOverride=2, caller=-1, target=-1),
    # extremes
    'set4-extremes': dict(duration=0xABCD, magX=0x7F, magY=0x80,
                          bOverride=0xFF, caller=0x7FFFFFFF,
                          target=0x80000000),
}
