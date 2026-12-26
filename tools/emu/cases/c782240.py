"""0x782240 CDimm::AddToDirectoryList(sDirName, bRescan): appends a folder that
is not listed yet, whatever its case, up to 64; the key table then scans just
that folder when it is up and the caller asks."""
import struct

import gfx_model as gm
import lib_model

# Ours takes a lock around the rescan (a DEVIATION), so the lock is not recorded.
STUBS = {'Add': (0x78D730, '?AddTail@?$CList@VCString@@V1@@@QAEPAU__POSITION@@VCString@@@Z', 'thiscall', 1),
         'Element': (0x786290, '?GetElementInDirectoryList@CDimm@@QAEHHAAVCString@@@Z', 'thiscall', 2),
         'Rescan': (0x78B780, '?RescanDirectoryNumberAndName@CDimmKeyTable@@QAEXHABVCString@@@Z', 'thiscall', 2),
         'Enter': (None, '?EnterCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z', 'cdecl', 1),
         'Leave': (None, '?LeaveCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z', 'cdecl', 1)}
CASE = gm.case(0x782240, '?AddToDirectoryList@CDimm@@QAEHABVCString@@H@Z', 'CDimm::AddToDirectoryList', 'u32', STUBS)
CASE['extra'].update(lib_model.extra('cstring', 'crt', 'alias'))
_B = dict(name=b'mods\\', dirs=(b'override\\', b'temp\\'), rescan=1, ready=1, alias={}, element=1)
SETS = {'new': {}, 'empty-list': dict(dirs=()), 'listed': dict(name=b'temp\\'), 'listed-other-case': dict(name=b'OVERRIDE\\'),
        'aliased': dict(name=b'hd0:x', alias={'hd0:x': 'D:\\x'}), 'aliased-listed': dict(name=b'hd0:x', alias={'hd0:x': 'Temp\\'}),
        'no-rescan': dict(rescan=0), 'no-table': dict(ready=0), 'no-element': dict(element=0), 'element-2': dict(element=2),
        'sixty-three': dict(dirs=[b'd%d' % i for i in range(63)]), 'sixty-four': dict(dirs=[b'd%d' % i for i in range(64)]),
        'sixty-five': dict(dirs=[b'd%d' % i for i in range(65)])}
SETS = {k: dict(_B, **v) for k, v in SETS.items()}


def build(side, inp, pe, addrs, ctx):
    g = gm.Gfx(side, pe, addrs, ctx, stubs=STUBS, crt=False)
    dimm = gm.CHITIN + g.off('CChitin', 'cDimm')
    lst = dimm + g.off('CDimm', 'm_lDirectories')
    nodes = [g.blob(b'', 12) for _ in inp['dirs']]
    g.poke(dimm + g.off('CDimm', 'm_cKeyTable', 'CDimmKeyTable', 'm_bInitialized'), 'I', inp['ready'])
    g.poke(lst + 4, '6I', nodes[0] if nodes else 0, nodes[-1] if nodes else 0, len(nodes), 0, 0, 10)

    def element(this, i, out):
        lib.put(out, b'listed%d' % i)
        return inp['element'], [this == dimm, i]
    # Ours inlines the compat AddTail (compat/mfc_list.h), so the recorded
    # behavior is ours'; the exe stub replays it: same node allocator (ours'
    # malloc stub shares g.alloc), same store order, and the node CString via
    # a 'CString store' call record like ours' out-of-line operator=.  The exe
    # takes the CString by value, so the argument is the m_pchData pointer
    # itself (chars, not a cell).
    def add(this, text):
        node = g.alloc(0xC)
        _, tail, count = g.read(lst + 4, '3I')
        for off in (0, 4):
            m._rec_write(node + off, 4, 0)
            g.write(node + off, 'I', 0)
        m._rec_write(node + 4, 4, tail)
        g.write(node + 4, 'I', tail)
        if tail:
            m._rec_write(tail, 4, node)
            g.write(tail, 'I', node)
        else:
            m._rec_write(lst + 4, 4, node)
            g.write(lst + 4, 'I', node)
        m._rec_write(lst + 0xC, 4, count + 1)
        g.write(lst + 0xC, 'I', count + 1)
        m._rec_write(lst + 8, 4, node)
        g.write(lst + 8, 'I', node)
        lib.put(node + 8, lib.chars(text))
        return node, None
    g.on('Add', add)
    g.on('Element', element)
    g.on('Rescan', lambda this, i, s: (0, [i, lib.get(s)]))
    for k in ('Enter', 'Leave'):
        g.on(k, lambda *_: (0, None))
    m = g.start([g.string(inp['name']), inp['rescan']], this=dimm)
    lib = lib_model.Lib(m, side, addrs, alias=inp['alias'])
    for i, n in enumerate(nodes):
        g.write(n, '3I', nodes[i + 1] if i + 1 < len(nodes) else 0, nodes[i - 1] if i else 0,
                lib.new_chars(inp['dirs'][i]))
    return m
