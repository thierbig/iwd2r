"""0x57AEB0 IcewindCProjectileScorcher::IcewindCProjectileScorcher: the wave of
flame.  Every member is compared; the set of struck creatures by content.

The base constructor, the frame table and the frame size are stand-ins.

Second read (2026-12-30): the whole constructor listed again
(0x57AEB0-0x57B07C) against ours (0x6F54D0..0x6F5668) and the source
(src/CProjectile.cpp:5130): the same stores in the same order -- tick 0,
strike period 3, clear period 60, deltaZ 0, glow FALSE, strike target 0,
InitializeOffsets, FrameSet(0), field_1C2 0 / field_1D4 0 / field_1D8 16,
"TRA_M04", GetFrameSize(0, 0, size, FALSE), m_speed = cy * 3 as a DWORD
/ 4 cut to a WORD (lea, cdq, and 3, add, sar 2 in both), callback -1,
visual effect "", field_182 -1, life span 110 and m_nSegments 0 (one
word store in ours), height flag TRUE, field_1C2 1.  The -1 is a
read-only global in the original (0x851878 = 0xFFFFFFFF; 837 reads in
the image, no write).

The container at +0x2B6 is the original's VC6 tree -- a shared static
nil node (0x8E28C8, refcount 0x8E28C4) and two _Lockit calls -- against
ours' tree, so the four members behind it sit 8 bytes lower in ours
(compared member by member by name); not a port to check.

Sets: 'first-tree' leaves the nil node unplanted, so this construction
is the first tree of the program and takes 0x57AF33 / 0x57AF70 (were
never reached: 15 of 17 blocks, now 17 of 17); 'wrap' (cy 0x60000001:
the product wraps to 0x20000003, 0x08000000 cut to a WORD is 0) and
'minus1' (cy -1: -3 / 4 truncates to 0) drive the arithmetic at its
edges.  Not compared: what the container takes from the heap, the two
_Lockit calls, the bytes of the comparator (the original stores two
bytes of a stack slot it never wrote there); the bodies of the base
constructor, InitializeOffsets, FrameSet, GetFrameSize and the CResRef
and CString assignments.
"""
import sequence

FN = sequence.functions(
    ctor=(0x57AEB0, '??0IcewindCProjectileScorcher@@QAE@XZ'),
    base=(0x578110, '??0CProjectileSingleTarget@@QAE@VCResRef@@@Z'),
    InitializeOffsets=(0x57BBC0, '?InitializeOffsets@IcewindCProjectileScorcher@@SAXXZ'),
    FrameSet=(0x7ADFF0, '?FrameSet@CVidCell@@QAEHF@Z'),
    GetFrameSize=(0x7ADD80, '?GetFrameSize@CVidCell@@QAEHFFAAVCSize@@E@Z'),
    assign=(0x7FCD57, '??4CString@@QAEAAV0@PBD@Z'))
C = 'IcewindCProjectileScorcher'
CASE = {'name': C + '::' + C, 'short': 'Scorcher', 'exe': 0x57AEB0, 'ours': ('map', '??0IcewindCProjectileScorcher@@QAE@XZ'),
        'convention': 'thiscall', 'this_class': None, 'this_size': 16, 'members': (), 'field_mapped': False,
        'returns': 'void', 'extra': FN}


def build(side, inp, pe, addrs, ctx):
    # 'first': the original's shared nil node (static 0x8E28C8) is not planted, so
    # this construction is the first tree of the program and adopts the node it
    # allocates (0x57AF33, 0x57AF70); its refcount static 0x8E28C4 starts at 0.
    first = inp.get('first', False)
    q = sequence.Seq(side, pe, addrs, ctx, nils=() if first else (0x8E28C8,), refs=() if first else (0x8E28C4,))
    obj = q.object(C, leave=((0x2B6, 0x2C6), (0x192, 0x196), (0x17E, 0x182)))
    cell = q.block(0x100)
    q.named.update({obj: 'this', cell: 'm_animation', obj + q.at(0x17E, C, 'm_sVisualEffect'): 'm_sVisualEffect'})

    def base(a):
        q.poke(obj + q.at(0x192, C, 'm_animation'), cell)
        return a[0], [q.name(a[0]), q.m.uc.mem_read(q.m.uc.reg_read(sequence.ESP) + 4, 8).decode()]

    def size(a):
        q.poke(a[3], 0x111, inp['height'])
        return 1, [q.name(a[0]), a[1] & 0xFFFF, a[2] & 0xFFFF, a[4] & 0xFF]
    q.stub('base', 'thiscall', 2, base)
    q.stub('InitializeOffsets', 'cdecl', 0, lambda a: (0, []))
    q.stub('FrameSet', 'thiscall', 1, lambda a: (1, [q.name(a[0]), a[1] & 0xFFFF]))
    q.stub('GetFrameSize', 'thiscall', 4, size)
    q.stub('assign', 'thiscall', 1, lambda a: (a[0], [q.name(a[0]), bytes(q.m.uc.mem_read(a[1], 1)).hex()]))
    q.call('ctor', obj, ret=q.name)

    def struck():
        if first and side == 'orig':       # the nil node is the one this call adopted
            q.nils = {q.u32(0x8E28C8)}
        return q.tree(obj + q.at(0x2B6, C, 'm_struckTargets'))
    q.see('struck', struck)
    return q.done()


SETS = {
    'low': {'height': 10},
    'rounded': {'height': 47},
    'tall': {'height': 30000},
    'negative': {'height': -9},
    # cy * 3 wraps as a DWORD before the signed divide: 0x60000001 * 3 = 0x20000003.
    'wrap': {'height': 0x60000001},
    # cy = -1: -3 / 4 truncates to 0.
    'minus1': {'height': -1},
    # the first tree of the program (nil node not planted).
    'first-tree': {'height': 10, 'first': True},
}
