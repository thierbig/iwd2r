"""0x4F67E0 CMessageVisualEffect::CMessageVisualEffect(type, prop, caller, target).

Vanilla 0x4F67E0 is fully inline (evidence "Callees: None"): third stack
arg -> +8, fourth -> +4, vtable 0x84C370 -> +0, then the two bytes -> +0xC
(`mov [eax+0xd],dl` at 0x4F6801) and +0xD.  Ours
(src/CMessage.cpp:1290) runs the real CMessage ctor 0x45DEA0 first
(m_sourceId=caller at +8, m_targetId=target at +4) then stores the same
two bytes; ours' extra base-vtable store and call are codegen shape, not
semantics -- vptr_norm zeroes the vtable words and the base call is left
unstubbed and unwatched (recorded nowhere, matching vanilla's none), so
the case pins the final object state.

Returns 'ptr' -- both ctors hand `this` back in EAX.
"""

CASE = {
    'name': 'CMessageVisualEffect::CMessageVisualEffect',
    'short': 'MsgVisualEffect::ctor',
    'exe': 0x4F67E0,
    'ours': 'CMessageVisualEffect::CMessageVisualEffect',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'ptr',
    'vptr_norm': True,
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    import struct
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x10)
    blocks = []
    for name in ('nEffectType', 'nEffectProperty', 'caller', 'target'):
        blocks.append((name, blk_alloc(4), 4, 'val'))
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x10, blocks)
    for name in ('nEffectType', 'nEffectProperty', 'caller', 'target'):
        m.set_arg(name, 0, struct.pack('<I', inp[name] & 0xFFFFFFFF))
    return m


SETS = {
    # the mirror-image/stoneskin shape (the message this ctor carries)
    'set1-basic': dict(nEffectType=0x15, nEffectProperty=7,
                       caller=0x1234, target=0x5678),
    # everything zero
    'set2-zero': dict(nEffectType=0, nEffectProperty=0, caller=0, target=0),
    # byte edges 0xFF/0x80 + negative ids
    'set3-byte-edges': dict(nEffectType=0xFF, nEffectProperty=0x80,
                            caller=-1, target=-2147483648),
    # INT_MAX ids, high-bit type byte
    'set4-max': dict(nEffectType=0x80, nEffectProperty=0xFF,
                     caller=2147483647, target=2147483647),
    # caller/target distinct small values: a source/target swap cannot hide
    'set5-swap-guard': dict(nEffectType=1, nEffectProperty=2,
                            caller=111, target=222),
}
