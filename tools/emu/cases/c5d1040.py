"""0x5D1040 CInfinity::SetScreenShake -- differential emu case.

exe: thiscall, ret 0xC, (BOOL bScreenShake, WORD duration,
const CPoint& screenShakeDelta).
Listing /tmp/task113/5D1040.asm; ours src/CInfinity.cpp `// 0x5D1040`.
Shape:

  0x5D1043 eax = [this+0x1C2] m_pArea, +0x1FC -> crit;
  0x5D1050 call [0x8472CC] EnterCriticalSection (IAT);
  0x5D1056 ecx = bScreenShake -> [this+0x28C] m_bScreenShake;
  0x5D1064 mov cl, byte [0x85BB74]; 0x5D106C shl edx, cl on pt.x ->
  [this+0x290] m_screenShakeDelta.x; same for pt.y 0x5D1074-0x5D1083
  -> [this+0x294]; per axis: original pt == 0 -> decrease 0
  (0x5D1089->0x5D10AB, 0x5D10B5->0x5D10D1), else abs(shifted)/
  (duration & 0xFFFF) via neg/cdq/idiv -> [this+0x298]/[this+0x29C];
  0x5D10E3-0x5D10F0 LeaveCriticalSection via [0x8472C8].

byte [0x85BB74] is CGameSprite::EXACT_SCALE (= 0x0A in the loaded
image; planted here to pin it) -- the exe uses it as a SHIFT COUNT
(x << 10), while ours multiplied by the scale VALUE (*10).  Sets B-E
pin the mismatch (FIXED: ours now multiplies by 1 << EXACT_SCALE per
the CGameArea.cpp/CGameObject84F0DC.cpp idiom); A pins the zero-delta
all-zero path (scales agree at 0), F/G pin the WORD duration
truncation feeding idiv.

Fixture: CInfinity this (m_pArea/m_bScreenShake/m_screenShakeDelta/
m_screenShakeDecrease: exe literals 0x1C2/0x28C/0x290/0x294/0x298/
0x29C orig, LIVE ours via layout.our_offsets), fake CGameArea block
with the crit at +0x1FC (stub-masked, never dereferenced), ref block
for screenShakeDelta, val cells for bScreenShake/duration.  Stubs
EnterCriticalSection/LeaveCriticalSection per c5d0e90 (exe IAT slots
kind 'iat' conv 'stdcall' pop 4; ours map symbols kind 'code' conv
'cdecl' pop 0; arg_masks [0] -- the two sides' CRITICAL_SECTION
layouts differ).

Returns 'void': stores only, all in the write lane.
"""

CASE = {
    'name': 'CInfinity::SetScreenShake',
    'short': 'SetScreenShake scale shift + decrease idiv',
    'exe': 0x5D1040,
    'ours': 'CInfinity::SetScreenShake',
    'convention': 'thiscall',
    'this_class': 'CInfinity',
    'this_size': 0x2B0,
    'members': ('m_pArea', 'm_bScreenShake', 'm_screenShakeDelta',
                'm_screenShakeDecrease'),
    'field_mapped': True,
    'returns': 'void',
    'extra': {
        'entercrit_orig': 0x8472CC,   # IAT slot: EnterCriticalSection
        'leavecrit_orig': 0x8472C8,   # IAT slot: LeaveCriticalSection
        'scale_orig': 0x85BB74,       # byte: CGameSprite::EXACT_SCALE
        'entercrit_ours': ('map',
                           '?EnterCriticalSection@@YAXPAUCRITICAL_SECTION'
                           '@@@Z'),
        'leavecrit_ours': ('map',
                           '?LeaveCriticalSection@@YAXPAUCRITICAL_SECTION'
                           '@@@Z'),
    },
}


def build(side, inp, pe, addrs, ctx):
    import struct
    from pathlib import Path
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    p = struct.pack
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    area = blk_alloc(0x200)
    bs = blk_alloc(4)
    dur = blk_alloc(4)
    dlt = blk_alloc(8)          # const CPoint& screenShakeDelta

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('bScreenShake', bs, 4, 'val'),
                 ('duration', dur, 4, 'val'),
                 ('screenShakeDelta', dlt, 8, 'ref')])
    m.set_arg('bScreenShake', 0, p('<I', inp['on']))
    m.set_arg('duration', 0, p('<I', inp['dur']))

    # per-side offsets: exe literals vs ours' LIVE PDB layout
    if side == 'orig':
        off_area, off_flag = 0x1C2, 0x28C
        off_dx, off_dy = 0x290, 0x294
        off_decx, off_decy = 0x298, 0x29C
        off_crit = 0x1FC
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        ci = layout.our_offsets(pdb, 'CInfinity')
        off_area = ci['m_pArea'][0]
        off_flag = ci['m_bScreenShake'][0]
        off_dx = ci['m_screenShakeDelta'][0]
        off_dy = off_dx + 4
        off_decx = ci['m_screenShakeDecrease'][0]
        off_decy = off_decx + 4
        ga = layout.our_offsets(pdb, 'CGameArea')
        off_crit = ga['field_1FC'][0]

    dx, dy = inp['dlt']
    m.uc.mem_write(this + off_area, p('<I', area))
    m.uc.mem_write(this + off_flag, p('<I', 0))
    m.uc.mem_write(this + off_dx, p('<i', 0x7ABCDEF))
    m.uc.mem_write(this + off_dy, p('<i', 0x7ABCDEF))
    m.uc.mem_write(this + off_decx, p('<i', 0x7ABCDEF))
    m.uc.mem_write(this + off_decy, p('<i', 0x7ABCDEF))
    m.uc.mem_write(area + off_crit, p('<I', 0x7ABCDEF))
    m.uc.mem_write(dlt, p('<2i', dx, dy))
    if side == 'orig':
        # pin the scale byte (0x0A in the real image) so the case
        # documents the shift-count semantics explicitly
        m.uc.mem_write(addrs['scale_orig'], p('<B', 10))

    if side == 'orig':
        m.add_stub({'name': 'entercrit', 'kind': 'iat',
                    'addr': addrs['entercrit_orig'], 'conv': 'stdcall',
                    'nargs': 1, 'pop': 4, 'arg_masks': [0], 'ret': 0})
        m.add_stub({'name': 'leavecrit', 'kind': 'iat',
                    'addr': addrs['leavecrit_orig'], 'conv': 'stdcall',
                    'nargs': 1, 'pop': 4, 'arg_masks': [0], 'ret': 0})
    else:
        m.add_stub({'name': 'entercrit', 'kind': 'code',
                    'addr': addrs['entercrit_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'arg_masks': [0], 'ret': 0})
        m.add_stub({'name': 'leavecrit', 'kind': 'code',
                    'addr': addrs['leavecrit_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'arg_masks': [0], 'ret': 0})
    return m


SETS = {
    # delta (0,0): every store 0 on both sides -- 0*10 == 0<<10
    'A-off-zero-delta': dict(on=0, dur=7, dlt=(0, 0)),
    # basic: exe (3<<10, 5<<10) = (3072, 5120), dec (438, 731);
    # ours *10 -> (30, 50), dec (4, 7)  [pre-fix DIFF -> finding]
    'B-on-basic': dict(on=1, dur=7, dlt=(3, 5)),
    # negative deltas: abs(shifted)/duration via neg+cdq+idiv
    # exe (-4096, -9216), dec (1365, 3072); ours (-40, -90), dec (13, 30)
    'C-on-negative': dict(on=1, dur=3, dlt=(-4, -9)),
    # x == 0 arm only: decrease.x forced 0 (0x5D10AB), y still scaled
    'D-on-xzero': dict(on=1, dur=5, dlt=(0, 2)),
    # y == 0 arm only: decrease.y forced 0 (0x5D10D1), x still scaled
    'E-on-yzero': dict(on=1, dur=5, dlt=(2, 0)),
    # WORD duration truncation: idiv operand is duration & 0xFFFF
    'F-on-word-duration': dict(on=1, dur=0x10005, dlt=(1, 1)),
    # duration where the pre-fix quotient hits 0 either way
    'G-on-big-duration': dict(on=1, dur=60000, dlt=(2, 1)),
}
