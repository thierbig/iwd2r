"""0x588FF0 CInfButtonArray::ResetState: back to the state below the current
one on the stack; an empty stack changes nothing.

The original's stack is a VC6 deque with the newest state in front, ours a
CList; both are laid out here and read back by content.  SetState is a
stand-in.
"""
import sequence

FN = sequence.functions(ResetState=(0x588FF0, '?ResetState@CInfButtonArray@@QAEHXZ'),
                        SetState=(0x589110, '?SetState@CInfButtonArray@@QAEHHE@Z'))
CASE = {'name': 'CInfButtonArray::ResetState', 'short': 'ResetState', 'exe': 0x588FF0,
        'ours': ('map', '?ResetState@CInfButtonArray@@QAEHXZ'), 'convention': 'thiscall', 'this_class': None,
        'this_size': 16, 'members': (), 'field_mapped': False, 'returns': 'void', 'extra': FN}
BLOCK = 0x1000 // 4                                  # states in one block of the deque


def build(side, inp, pe, addrs, ctx):
    q = sequence.Seq(side, pe, addrs, ctx)
    obj = q.block(0x1A00)
    states, skip = inp['states'], inp.get('at', 7)   # `at`: where in its block the front is
    count = obj + q.at(0x19B2, 'CInfButtonArray', 'field_19B2')
    q.poke(count, len(states))
    if side == 'orig':
        blocks = [q.block(0x1000), q.block(0x1000)]
        table = q.block(8)
        q.poke(table, *blocks)
        cell = [blocks[(skip + i) // BLOCK] + 4 * ((skip + i) % BLOCK) for i in range(len(states) + 1)]
        for at, v in zip(cell, states):
            q.poke(at, v)
        if states:
            last = (skip + len(states)) // BLOCK
            q.poke(obj + 0x198A, blocks[0], blocks[0] + 0x1000, cell[0], table,
                   blocks[last], blocks[last] + 0x1000, cell[-1], table + 4 * last, table, 2)

        def left():
            first, end, at, node = (q.u32(obj + 0x198A + 4 * i) for i in range(4))
            out = []
            for _ in range(q.i32(count)):
                out.append(q.i32(at))
                at += 4
                if at == end:
                    node += 4
                    at = first = q.u32(node)
                    end = first + 0x1000
            return out
    else:
        at = obj + q.at(0, 'CInfButtonArray', 'm_stateStack')
        head, tail, size = (at + q.at(0, 'CList<int,int>', n) for n in ('m_pNodeHead', 'm_pNodeTail', 'm_nCount'))
        nodes = [q.block(12) for _ in states]
        for i, (n, v) in enumerate(zip(nodes, states)):
            q.poke(n, nodes[i + 1] if i + 1 < len(nodes) else 0, nodes[i - 1] if i else 0, v)
        q.poke(size, len(states))
        if nodes:
            q.poke(head, nodes[0])
            q.poke(tail, nodes[-1])

        def left():
            out, n = [], q.u32(head)
            while n:
                out.append(q.i32(n + 8))
                n = q.u32(n)
            assert len(out) == q.i32(size)
            return out
    q.stub('SetState', 'thiscall', 2, lambda a: (1, [q.name(a[0]), a[1], a[2] & 0xFF, q.i32(count)]))
    q.named[obj] = 'this'
    for _ in range(inp.get('times', 1)):
        q.call('ResetState', obj, ret=lambda v: v)
    q.see('left', lambda: [q.i32(count), left()])
    return q.done()


SETS = {
    'empty': {'states': []},
    'one': {'states': [101]},
    'three': {'states': [5, 104, 7], 'times': 4},
    'over a block': {'states': [1, 2, 3, 4], 'at': BLOCK - 2, 'times': 3},
    'last of a block': {'states': [9, 8], 'at': BLOCK - 1},
}
