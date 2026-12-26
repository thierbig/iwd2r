"""0x4533D0 CMessageAddEffect::CMessageAddEffect(effect, caller, target) -- ctor.

Evidence docs/evidence/4533D0.md: `mov edx,[esp+0xc]; mov eax,ecx;
mov ecx,[esp+8]; mov [eax+8],ecx; mov ecx,[esp+4]; mov [eax+4],edx;
mov [eax],0x8487cc; mov [eax+0xc],ecx; ret 0xc` -- no base-ctor call:
VC6 inlines CMessage(caller, target) to its stores (caller at +8,
target at +4, vptr 0x8487CC), then stores the effect pointer at
+0xC.  ours (CMessage.cpp:11217) calls the real out-of-line
??0CMessage@@QAE@HH@Z (runs unstubbed, no call record -- the exe
inlines it) and adds m_effect = effect; same final state, write
order differs -> EQUAL(state).  Args are plain scalars here (the
effect pointer is only stored, never dereferenced), so all three go
through 4-byte 'val' blocks.
"""

import struct

CASE = {
    'name': 'CMessageAddEffect::CMessageAddEffect',
    'short': 'CMessageAddEffect ctor',
    'exe': 0x4533D0,
    'ours': '??0CMessageAddEffect@@QAE@PAVCGameEffect@@HH@Z',
    'convention': 'thiscall',
    'this_class': 'CMessageAddEffect',
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'extra': {},
    'returns': 'void',
    'vptr_norm': True,
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    blocks = [(n, blk_alloc(4), 4, 'val') for n in ('effect', 'caller', 'target')]
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], blocks)
    m.set_this(0, b'\xAA' * CASE['this_size'])
    for n, _a, _s, _mode in blocks:
        m.set_arg(n, 0, struct.pack('<I', inp[n] & 0xFFFFFFFF))
    return m


SETS = {
    'default': dict(effect=0x12345678, caller=1, target=2),
    'zero': dict(effect=0, caller=0, target=0),
    'wide': dict(effect=0x7FEE007F, caller=-1, target=-2),
}
