"""0x78BBB0 CProgressBar::AddActionTarget(this, LONG nUnits).

Rescale shape: exe caches oldTarget=[esi+0x10]/oldProgress=[esi+0xc],
unsigned-guard assert oldActionTarget>0 (0x78bbbe-0x78bbc0, assert arm
falls through at 0x78bbd8), then unsigned compares (0x78bbdf
`cmp ebx,edi / jae 0x78bc55`, 0x78bbe6 `cmp ebx,ecx / jae 0x78bc55`
with ecx=oldTarget+nUnits).  Float path (0x78bbea-0x78bc4e):
fild QWORD zero-extends oldTarget and oldProgress (u64 pair on the
stack), fild DWORD reads nUnits SIGNED; v1 = target_f - prog_f and
v2 = (units_f + v1) / v1 are each rounded to float32 in memory
(fstp dword), the two products target_f*v2 / prog_f*v2 stay in x87
80-bit and are truncated by __ftol (0x7e812c); stores m_nActionTarget
(0x78bc4b) then m_nActionProgress = ftol (0x78bc5a).  Else path
(0x78bc55 `add eax,edi`): eax = oldTarget + nUnits stored to BOTH
+0x10 (0x78bc57) and +0xc (0x78bc5a).  ours (src/CProgressBar.cpp)
expresses exactly this with named float32 locals.  Final unsigned
result re-checked SIGNED (`test eax,eax / jg 0x78bc80`, assert arm
falls through) -- every set below ends with m_nActionTarget in
[1, 0x7fffffff] so neither assert fires (ours' UtilAssert is
__declspec(noreturn); c46a2e0/c4022e0 precedent).

`inexact`/`trunc` pin the float32 rounding and ftol truncation;
`u64-high` drives oldTarget >= 2^31 through the zero-extended fild
path with an exact-in-float32 v2 (0.5) so only the u64 conversion
-- not rounding -- can cause a DIFF.
"""

CASE = {
    'name': 'CProgressBar::AddActionTarget',
    'short': 'ProgressBar::AddActionTarget',
    'exe': 0x78BBB0,
    'ours': 'CProgressBar::AddActionTarget',
    'convention': 'thiscall',
    'this_class': 'CProgressBar',
    'this_size': 0x6C,
    'members': ('m_nActionProgress', 'm_nActionTarget'),
    'field_mapped': False,
    'extra': {},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    off = ctx['off'][side]
    this = blk_alloc(0x6C)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x6C,
                [('nUnits', blk_alloc(4), 4, 'val')])
    m.set_arg('nUnits', 0, (inp['u'] & 0xFFFFFFFF).to_bytes(4, 'little'))
    m.uc.mem_write(this + off['m_nActionTarget'],
                   (inp['t'] & 0xFFFFFFFF).to_bytes(4, 'little'))
    m.uc.mem_write(this + off['m_nActionProgress'],
                   (inp['p'] & 0xFFFFFFFF).to_bytes(4, 'little'))
    assert off['m_nActionTarget'] == 0x10, off
    assert off['m_nActionProgress'] == 0x0C, off
    return m


SETS = {
    # Float path, all values exact in float32: v1=50, v2=2.0 -> 200/100.
    'midway': dict(t=100, p=50, u=50),
    # ftol truncation of a non-integer product: v1=4, v2=1.5,
    # 7*1.5=10.5 -> 10, 3*1.5=4.5 -> 4.
    'trunc': dict(t=7, p=3, u=2),
    # Inexact float32 v2 (77/67): pins the round-each-step chain.
    'inexact': dict(t=100, p=33, u=10),
    # Smallest sensible rescale: v1=1, v2=2 -> 4/2.
    'tiny': dict(t=2, p=1, u=1),
    # oldTarget >= 2^31 through the zero-extended fild qword; v1 rounds
    # to 2^31, v2 = 0.5 exact -> m_nActionTarget = 0x40000000 (positive
    # signed, final assert clear).  A signed (not unsigned) u32->float
    # conversion on the ours side would DIFF here -- that is the finding.
    'u64-high': dict(t=0x80000010, p=0x10, u=-0x40000000),
    # Else path, progress == target: both members = 150 via the shared
    # eax store.
    'else-eq': dict(t=100, p=100, u=50),
    # Else path, progress >= target + nUnits (negative nUnits): both
    # members = 40.
    'else-lt': dict(t=100, p=50, u=-60),
}
