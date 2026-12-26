"""Differential case for CWarp::~CWarp (exe 0x7B5480;
evidence docs/evidence/7B5480.md).

  7b5480  push 0xffffffff
  7b5482  push 0x845a13
  7b5487  mov eax,fs:0x0
  7b548d  push eax
  7b548e  mov DWORD PTR fs:0x0,esp
  7b5495  push ecx
  7b5496  push esi
  7b5497  mov DWORD PTR [esp+0x4],ecx
  7b549b  mov DWORD PTR [ecx],0x85e710
  7b54a1  lea esi,[ecx+0xc]
  7b54a4  mov DWORD PTR [esp+0x10],0x1
  7b54ac  mov ecx,esi
  7b54ae  call 0x7fb278
  7b54b3  mov ecx,esi
  7b54b5  mov BYTE PTR [esp+0x10],0x0
  7b54ba  call 0x7fbe0c
  7b54bf  mov ecx,DWORD PTR [esp+0x8]
  7b54c3  pop esi
  7b54c4  mov DWORD PTR fs:0x0,ecx
  7b54cb  add esp,0x10
  7b54ce  ret

Empties lTimers without deleting the timers in it.  Both list teardowns run for
real; the exe keeps its nodes in one block and ours frees them one by one, so
the frees are only checked for what they must not contain: a timer.
"""

CASE = {
    'name': 'CWarp::~CWarp',
    'short': 'CWarp::~CWarp',
    'exe': 0x7B5480,
    'ours': ('map', '??1CWarp@@UAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CWarp',
    'this_size': 0x28,
    'members': ('lTimers',),
    'field_mapped': False,
    'extra': {
        'del_orig': 0x7FC984,
        'del_ours': ('map', '??3@YAXPAXI@Z'),
    },
    'vptr_norm': True,
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    import accessor_noise as accessor
    import layout
    from machine import blk_alloc
    m = accessor.machine(side, pe, addrs, accessor.size_of(CASE, ctx))
    fields = layout.our_offsets(ctx['pdb'], 'CObList')
    head, tail, count, free, blocks = (
        (4, 8, 0xC, 0x10, 0x14) if side == 'orig' else
        [fields[n][0] for n in ('m_pNodeHead', 'm_pNodeTail', 'm_nCount', 'm_pNodeFree', 'm_pBlocks')])
    base = ctx['off'][side]['lTimers']
    timers = [accessor.SENTINEL + 0x20 * i for i in range(inp['timers'])]
    block = blk_alloc(4 + 12 * 10)         # the exe's node block: link, then nodes
    nodes = [block + 4 + 12 * i for i in range(len(timers))]
    for i, timer in enumerate(timers):
        link = [nodes[i + 1] if i + 1 < len(nodes) else 0, nodes[i - 1] if i else 0, timer]
        accessor.poke(m, nodes[i], b''.join(v.to_bytes(4, 'little') for v in link))
    accessor.plant(m, 0, 0)
    accessor.plant(m, base, 0)
    accessor.plant(m, base + head, nodes[0] if nodes else 0)
    accessor.plant(m, base + tail, nodes[-1] if nodes else 0)
    accessor.plant(m, base + count, len(nodes))
    accessor.plant(m, base + free, 0)
    accessor.plant(m, base + blocks, block if nodes and side == 'orig' else 0)
    freed = []

    def delete(_m, a):
        freed.append(a[0])
        return 0, None
    accessor.stub(m, 'operator delete', addrs['del_' + side], conv='cdecl',
                  nargs=1 if side == 'orig' else 2, action=delete)
    m.at_end.append(lambda: ('timers freed', [len(set(freed) & set(timers))]))
    m.at_end.append(lambda: ('nodes left', [len(nodes) - (
        len(nodes) if side == 'orig' and block in freed else len(set(freed) & set(nodes)))]))
    return m


SETS = {
    'no-timers': {'timers': 0},
    'one-timer': {'timers': 1},
    'three-timers': {'timers': 3},
}
