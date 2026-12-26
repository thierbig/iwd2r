"""0x787D30 CDimm::RemoveFromDirectoryList(sDirName, bRescan): takes the first
folder of that name, without regard to case (_mbsicmp at 0x787DAF), off the
list; the key table is rescanned when it is up and the caller asks."""
import struct

import gfx_model as gm
import lib_model

# Ours holds the lock over the removal too (a DEVIATION), so the lock is not recorded.
STUBS = {'Rescan': (0x78B940, '?RescanEverything@CDimmKeyTable@@QAEHXZ', 'thiscall', 0),
         'Chain': (0x7FB7C8, None, 'thiscall', 0),
         'Enter': (None, '?EnterCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z', 'cdecl', 1),
         'Leave': (None, '?LeaveCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z', 'cdecl', 1)}
CASE = gm.case(0x787D30, '?RemoveFromDirectoryList@CDimm@@QAEHABVCString@@H@Z', 'CDimm::RemoveFromDirectoryList',
               'u32', STUBS)
CASE['extra'].update(lib_model.extra('cstring', 'crt', 'alias', 'mem'))
_B = dict(name=b'mods\\', dirs=(b'override\\', b'mods\\', b'temp\\'), rescan=1, ready=1, alias={})
SETS = {'middle': {}, 'first': dict(name=b'override\\'), 'last': dict(name=b'temp\\'), 'other-case': dict(name=b'MODS\\'),
        'list-other-case': dict(dirs=(b'Override\\', b'MoDs\\')), 'only-one': dict(dirs=(b'mods\\',)),
        'twice': dict(dirs=(b'mods\\', b'x', b'MODS\\')), 'missing': dict(name=b'mod'), 'empty-list': dict(dirs=()),
        'aliased': dict(name=b'hd0:x', alias={'hd0:x': 'Temp\\'}), 'no-rescan': dict(rescan=0), 'no-table': dict(ready=0)}
SETS = {k: dict(_B, **v) for k, v in SETS.items()}


def build(side, inp, pe, addrs, ctx):
    g = gm.Gfx(side, pe, addrs, ctx, stubs=STUBS, crt=False)
    dimm = gm.CHITIN + g.off('CChitin', 'cDimm')
    lst = dimm + g.off('CDimm', 'm_lDirectories')
    nodes = [g.blob(b'', 12) for _ in inp['dirs']]
    g.poke(dimm + g.off('CDimm', 'm_cKeyTable', 'CDimmKeyTable', 'm_bInitialized'), 'I', inp['ready'])
    g.poke(lst + 4, '6I', nodes[0] if nodes else 0, nodes[-1] if nodes else 0, len(nodes), 0, 0, 10)
    g.on('Rescan', lambda this: (1, ['rescan']))
    for k in ('Chain', 'Enter', 'Leave'):
        g.on(k, lambda *_: (0, None))
    m = g.start([g.string(inp['name']), inp['rescan']], this=dimm)
    lib = lib_model.Lib(m, side, addrs, alias=inp['alias'])
    lib.quiet.update(nodes)
    for i, n in enumerate(nodes):
        g.write(n, '3I', nodes[i + 1] if i + 1 < len(nodes) else 0, nodes[i - 1] if i else 0,
                lib.new_chars(inp['dirs'][i]))

    def left():
        head, tail, count = g.read(lst + 4, '3I')
        out, last = [], 0
        while head and len(out) < 9:
            last, (head, _p, text) = head, g.read(head, '3I')
            out.append(lib.chars(text))
        return ['folders', count, out, tail == last]
    m.at_end.append(left)
    keep = [(n, 12) for n in nodes] + [(lst, 0x1C)]        # the free list is the exe's own
    m.heap_map = lambda off: gm.SCRATCH - gm.HEAP if any(a <= off + gm.HEAP < a + k for a, k in keep) else off
    return m
