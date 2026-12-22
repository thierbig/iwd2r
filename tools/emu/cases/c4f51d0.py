"""0x4f51d0 CMessageAnimationChange::CMessageAnimationChange(animationId,
caller, target) -- ctor.

Evidence docs/evidence/4F51D0.md: thiscall ret 0xc; stack is
[animationId dword (only the low WORD is the parameter, high word dead
garbage), caller, target]; body places vptr 0x84c468 (vptr_norm), base
CMessage(caller, target) at +4/+8, and the WORD m_animationId at +0xC
(word store, param_1's low half).  Ours (src/CMessage.cpp) is the same
placement; class extent 0x10 (word + 2 pad).  The dead high word is
pushed zero on both sides, so the word lanes agree.  Sets: plain, zero,
extreme (0xFFFF animation id -- the WORD boundary: a stored 0xFFFF must
read back 0xFFFF, not be folded to a sign-extended dword).
"""

CASE = {
    'name': 'CMessageAnimationChange::CMessageAnimationChange',
    'short': 'AnimationChange ctor: vptr + base + WORD animationId +0xC',
    'exe': 0x4f51d0,
    'ours': 'CMessageAnimationChange::CMessageAnimationChange',
    'convention': 'thiscall',
    'this_class': 'CMessageAnimationChange',
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    import struct
    ab = blk_alloc(4)
    cb = blk_alloc(4)
    tb = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('anim', ab, 4, 'val'), ('caller', cb, 4, 'val'),
                 ('target', tb, 4, 'val')])
    # sub-dword param: zero-extended into the dword slot, both sides alike
    m.uc.mem_write(ab, struct.pack('<I', inp['anim'] & 0xFFFF))
    m.uc.mem_write(cb, struct.pack('<I', inp['caller']))
    m.uc.mem_write(tb, struct.pack('<I', inp['target']))
    return m


SETS = {
    'set1-plain': dict(anim=0x1400, caller=0x11223344, target=0x55667788),
    'set2-zero': dict(anim=0, caller=0, target=0),
    'set3-extreme': dict(anim=0xFFFF, caller=0xFFFFFFFF, target=0x80000000),
}
