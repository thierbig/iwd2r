"""0x57AEB0 IcewindCProjectileScorcher::IcewindCProjectileScorcher: the wave of
flame.  Every member is compared; the set of struck creatures by content.

The base constructor, the frame table and the frame size are stand-ins.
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
    q = sequence.Seq(side, pe, addrs, ctx, nils=(0x8E28C8,), refs=(0x8E28C4,))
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
    q.see('struck', lambda: q.tree(obj + q.at(0x2B6, C, 'm_struckTargets')))
    return q.done()


SETS = {
    'low': {'height': 10},
    'rounded': {'height': 47},
    'tall': {'height': 30000},
    'negative': {'height': -9},
}
