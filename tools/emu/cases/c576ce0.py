"""0x576CE0 CProjectileDBFireball::OnArrival -- the delayed-blast
fireball's landing flag (vtable 0x85099C slot 0x70/28; evidence
docs/evidence/576CE0.md; src/CProjectile.cpp:9259-region, body right
after AIUpdate 0x576BA0).

Exe 0x576CE0 (thiscall, plain ret) is two instructions:
mov DWORD PTR [ecx+0x2b6],0x1 ; ret -- m_bExploded = TRUE.  Ours is the
same single store (BOOL).  The case seeds m_bExploded per set through
ctx['off'][side] (field_mapped; exe DWORD 0x2B6, ours live offset from
the build PDB) and proves the store lands on the same member with the
same 4-byte value 1: seed 0 (clear->set), 1 (already set), 0xDEADBEEF
(garbage -> overwritten with exactly 1).  Leaf: no calls, no stubs, no
strings.  returns 'void' (exe leaves eax untouched; ours is void).
"""


CASE = {
    'name': 'CProjectileDBFireball::OnArrival',
    'short': 'CProjectileDBFireball::OnArrival',
    'exe': 0x576CE0,
    'ours': ('map', '?OnArrival@CProjectileDBFireball@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CProjectileDBFireball',
    'this_size': 0x700,          # exe extent 0x663; our_end enlarges live
    'members': ('m_bExploded',),
    'field_mapped': True,
    'vptr_norm': True,
    'extra': {},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    import struct
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(max(CASE['this_size'], ctx.get('our_end') or 0))
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])
    off = ctx['off'][side]
    m.uc.mem_write(this + off['m_bExploded'],
                   struct.pack('<I', inp['mbe']))
    return m


SETS = {
    'set1-clear': dict(mbe=0),
    'set2-already': dict(mbe=1),
    'set3-garbage': dict(mbe=0xDEADBEEF),
}
