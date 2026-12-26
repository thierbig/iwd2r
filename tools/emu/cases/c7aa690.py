"""Case 0x7AA690 -- CSound::SetLoopingFlag(int nNewLooping).

Exe disasm 0x7AA690: arg must be 0 or 1; then m_bFireForget [+0x5C] must
be 0; on that path store m_nLooping [+0x48] = arg and return 1, else
return 0 with no store. Ours src/CSound.cpp:866 matches. Whole this is
0x5A-poisoned and m_nLooping is preset to 0x55 so rejected arms prove
the absence of the store; returns 'u32' pins BOOL EAX.
"""
import struct

CASE = {
    'name': 'CSound::SetLoopingFlag',
    'short': 'CSound::SetLoopingFlag',
    'exe': 0x7AA690,
    'ours': '?SetLoopingFlag@CSound@@QAEHH@Z',
    'convention': 'thiscall',
    'this_class': 'CSound',
    'this_size': 0x64,
    'members': ('m_nLooping', 'm_bFireForget'),
    'field_mapped': False,
    'extra': {},
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    arg = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('nNewLooping', arg, 4, 'val')])
    m.uc.mem_write(this, b'\x5A' * size)
    m.set_this(off['m_nLooping'], struct.pack('<I', 0x55))
    m.set_this(off['m_bFireForget'],
               struct.pack('<I', inp['fire'] & 0xFFFFFFFF))
    m.set_arg('nNewLooping', 0, struct.pack('<I', inp['n'] & 0xFFFFFFFF))
    m.this_init = bytes(m.uc.mem_read(this, size))
    return m


SETS = {
    'zero': dict(n=0, fire=0),
    'one': dict(n=1, fire=0),
    'two-reject': dict(n=2, fire=0),
    'minus-one-reject': dict(n=-1, fire=0),
    'zero-fireforget': dict(n=0, fire=1),
    'one-fireforget': dict(n=1, fire=1),
    'one-fireforget-2': dict(n=1, fire=2),
    'one-fireforget-neg': dict(n=1, fire=-1),
}
