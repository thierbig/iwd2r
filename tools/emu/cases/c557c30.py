"""0x557C30 CRainStorm::GenerateDrops: 250 drops, each from three rolls in the
order depth, y, x, over the view and its 4:3 slant.

The original keeps the count in front of the array, ours does not: the drops
are read back one by one.
"""
import sequence

FN = sequence.functions(GenerateDrops=(0x557C30, '?GenerateDrops@CRainStorm@@QAEXABVCPoint@@ABVCRect@@@Z'),
                        rand=(0x7E8160, '?iwd2r_rand@@YAHXZ'))
CASE = {'name': 'CRainStorm::GenerateDrops', 'short': 'GenerateDrops', 'exe': 0x557C30,
        'ours': ('map', '?GenerateDrops@CRainStorm@@QAEXABVCPoint@@ABVCRect@@@Z'), 'convention': 'thiscall',
        'this_class': None, 'this_size': 16, 'members': (), 'field_mapped': False, 'returns': 'void', 'extra': FN}


def build(side, inp, pe, addrs, ctx):
    q = sequence.Seq(side, pe, addrs, ctx)
    obj, view, rect = q.block(0x40), q.block(8), q.block(16)
    q.poke(view, *inp['view'])
    q.poke(rect, *inp['rect'])
    state = [inp['seed']]

    def rand(_a):
        state[0] = (state[0] * 0x343FD + 0x269EC3) & 0xFFFFFFFF
        return state[0] >> 16 & 0x7FFF, None
    q.stub('rand', 'cdecl', 0, rand)
    q.iat('SetRect', 0x8474CC, 5, lambda a: (q.poke(a[0], *a[1:]), 1)[1])
    q.call('GenerateDrops', obj, view, rect)
    size = q.size(0x2E, 'CRainDrop')
    pos = q.at(0x12, 'CRainDrop', 'm_pos')
    q.see('view', lambda: [q.i32(obj + 6 + 4 * i) for i in range(4)])
    q.see('drops', lambda: [[q.i32(q.u32(obj) + i * size + pos + 4 * j) for j in range(3)] for i in range(250)])
    return q.done()


SETS = {
    'screen': {'view': (0, 0), 'rect': (0, 0, 800, 433), 'seed': 1},
    'scrolled': {'view': (1234, 2345), 'rect': (0, 0, 640, 480), 'seed': 77},
    'off the origin': {'view': (-100, -7), 'rect': (10, 20, 1034, 769), 'seed': 4711},
    'small': {'view': (5, 4), 'rect': (0, 0, 1, 1), 'seed': 9},
}
