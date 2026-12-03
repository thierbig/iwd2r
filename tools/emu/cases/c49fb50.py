"""0x49FB50 IcewindCGameEffectVitriolicSphere::ctor(effect, source, sourceID,
target).

The sibling-pinned decode-ctor shape (docs/evidence/49FB50.md): vanilla is
`push esi; shuffle the 4 params; push 1 (usesDice literal); push the
params; mov ecx,this; call 0x48C310 CGameEffect::CGameEffect(5 args);
mov [esi],0x84bac0; mov eax,esi; pop esi; ret 0x14` -- i.e. the whole
body is one tail-arg shuffle into the base ctor plus the derived vtable
store; our port (src/IcewindCGameEffects.cpp:2631) is the empty
`: CGameEffect(effect, source, sourceID, target, TRUE) {}` delegate.

The base ctor is stubbed on both sides (exe literal 0x48C310, ours the
map's ??0CGameEffect@@QAE@PAUItem_effect_st@@ABVCPoint@@HV2@H@Z) and is
NOT inline_ok: the recorded call -- (this, effect, &source, sourceID,
target.x, target.y, flag) -- is the observable, with VitriolicSphere's
flag literal 1 (its six siblings in this survey pass 0).  Everything
else: vptr_norm zaps the per-image vtable store at this+0 (the case
asserts "a vptr was stored", not the value) and 'ptr' compares the
`this` both sides return in EAX.

Vanilla arg shuffle verified on the listing at 0x49FB50: [esp+4]=effect
[esp+8]=&source [esp+C]=sourceID [esp+10]=target.x [esp+14]=target.y,
pushed flag,target.y,target.x,sourceID,&source,effect -- so the stub's
stack-arg order is (effect, &source, sourceID, target.x, target.y, 1),
nargs 6 / pop 0x18 (thiscall: the callee pops its six stack dwords).
`ret 0x14` = the 5 incoming stack dwords of the DERIVED ctor (no
usesDice param on it; the flag is the ctor's own constant).
"""

import struct

BASE_MANGLED = '??0CGameEffect@@QAE@PAUItem_effect_st@@ABVCPoint@@HV2@H@Z'

CASE = {
    'name': 'IcewindCGameEffectVitriolicSphere::IcewindCGameEffectVitriolicSphere',
    'short': 'VitriolicSphere::ctor',
    'exe': 0x49FB50,
    'ours': 'IcewindCGameEffectVitriolicSphere::IcewindCGameEffectVitriolicSphere',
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
    # zero everything: the flag literal must survive as 1 regardless
    'set2-zero': dict(effect=0, source=0, sourceID=0, x=0, y=0),
    # negative / sign-extended dwords on every slot
    'set3-negative': dict(effect=-1, source=-2147483648,
                          sourceID=-2, x=-32768, y=-32768),
    # coordinate extremes a CPoint can hold
    'set4-edges': dict(effect=0x1200000, source=0x1200004, sourceID=-1,
                       x=32767, y=32767),
    # target.x == target.y and sourceID == effect: arg-order guard --
    # a swapped shuffle records the same multiset here, caught by set1
    'set5-swap-guard': dict(effect=0xAAA0001, source=0xBBB0002,
                            sourceID=0xCCC0003, x=7, y=9),
}
