"""0x4A0880 IcewindCGameEffectProtectionFromEvil::ctor(effect, source,
sourceID, target).

Sibling-pinned decode-ctor fixture (docs/evidence/4A0880.md), the shared
shape of batch 7 (see c49fb50 for the full walkthrough): vanilla is one
arg shuffle into the base ctor plus the derived vtable store --
    push esi; shuffle (effect, &source, sourceID, tx, ty); push 0x0;
    call 0x48C310 CGameEffect::CGameEffect(5 args);
    mov [esi],0x84bcf0; mov eax,esi; pop esi; ret 0x14   (0x4A08A0)
our port (src/IcewindCGameEffects.cpp:3304) is the empty
`: CGameEffect(effect, source, sourceID, target, FALSE) {}` delegate.

Base ctor stubbed on both sides (exe 0x48C310, ours the map's
??0CGameEffect@@QAE@PAUItem_effect_st@@ABVCPoint@@HV2@H@Z), NOT
inline_ok: the recorded call (this, effect, &source, sourceID, tx, ty,
flag=0 for this sibling) is the observable; vptr_norm zaps the
per-image vtable store; 'ptr' compares the returned `this`.
"""

import struct

BASE_MANGLED = '??0CGameEffect@@QAE@PAUItem_effect_st@@ABVCPoint@@HV2@H@Z'

CASE = {
    'name': 'IcewindCGameEffectProtectionFromEvil::IcewindCGameEffectProtectionFromEvil',
    'short': 'ProtectionFromEvil::ctor',
    'exe': 0x4A0880,
    'ours': 'IcewindCGameEffectProtectionFromEvil::IcewindCGameEffectProtectionFromEvil',
    'convention': 'thiscall',
    'this_class': None,
    'this_size': 0x40,
    'members': (),
    'field_mapped': False,
    'extra': {'base_orig': 0x48C310, 'base_ours': ('map', BASE_MANGLED)},
    'vptr_norm': True,
    'returns': 'ptr',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    blocks = [blk_alloc(4) for _ in range(5)]     # one dword per push: CPoint
    names = ('effect', 'source', 'sourceID', 'x', 'y')   # by value = 2 pushes
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [(n, b, 4, 'val') for n, b in zip(names, blocks)])
    for n in names:
        m.set_arg(n, 0, struct.pack('<i', inp[n]))   # '<i': negative dwords OK
    m.add_stub({'name': 'CGameEffect::CGameEffect',
                'kind': 'code', 'addr': addrs['base_' + side],
                'conv': 'thiscall', 'nargs': 6, 'pop': 0x18,
                'action': 'plain', 'ret': 0})
    return m


SETS = {
    # decode-shaped inputs: plausible pointers, a normal CPoint
    'set1-decode': dict(effect=0x1200040, source=0x1200080,
                        sourceID=0x1234, x=100, y=50),
    # zero everything: the flag literal must survive as 0 regardless
    'set2-zero': dict(effect=0, source=0, sourceID=0, x=0, y=0),
    # negative / sign-extended dwords on every slot
    'set3-negative': dict(effect=-1, source=-2147483648,
                          sourceID=-2, x=-32768, y=-32768),
    # coordinate extremes a CPoint can hold
    'set4-edges': dict(effect=0x1200000, source=0x1200004, sourceID=-1,
                       x=32767, y=32767),
    # distinct dwords everywhere: arg-order guard for the shuffle
    'set5-swap-guard': dict(effect=0xAAA0001, source=0xBBB0002,
                            sourceID=0xCCC0003, x=7, y=9),
}
