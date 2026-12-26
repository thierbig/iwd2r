"""CMessageSetPath::MarshalMessage (exe 0x508120) - void thiscall(BYTE** data, DWORD*
size), a virtual: writes the path a creature walks for the wire.

  0x508159  the target is asked for until neither shared nor denied; without it the
            size is 0 and nothing is written (0x5081AE)
  0x508207  the size: 0x19, the area name, 4 for each step
  0x508248  the two network ids, the area with a byte length, the position, the number
            of steps, the current one, the destination, and the steps if there are any

Ours did not have the function (the base class's empty one answered) although it had
the reader, 0x508320.  A negative number of steps is not measured: the size then
shrinks below what is written and both assert.

Deliberate deviation: the exe takes the area characters through
GetBuffer(GetLength()) (call to CString::GetBuffer 0x7FCFFE at 0x508265), ours
through the inlined operator LPCTSTR of static_cast<LPCTSTR>(m_sAreaString)
(src/CMessage.cpp:18904).  With n = GetLength() <= nAllocLength the real
GetBuffer never reallocs and just returns m_pchData, so _quiet_getbuffer models
it as the pointer read alone; lib_model's s_getbuffer would replant the buffer
(moving this+0x20) and log a kept 'CString store' record per call that has no
ours-side twin.
"""
import struct

import lib_model
import msg_model
from msg_model import BAD, DENIED, SHARED, SUCCESS

CASE = msg_model.message(
    0x24, 'CMessageSetPath::MarshalMessage', 'SetPath::Marshal', 0x508120,
    ('map', '?MarshalMessage@CMessageSetPath@@UAEXPAPAEPAI@Z'),
    {**lib_model.extra('cstring', 'mem', 'mem_ours'),
     **msg_model.extra('getshare', 'releaseshare', 'assert')})

SETS = {
    'plain': dict(area=b'AR1000', path=[0x101, 0x202, 0x303], step=1),
    'one-step': dict(area=b'AR1000', path=[-5], step=0),
    'no-path': dict(area=b'AR1000', path=[], step=-1),
    'no-area': dict(area=b'', path=[7, 8], step=2),
    'long-area': dict(area=b'x' * 0xFF, path=[1], step=0),
    'area-256': dict(area=b'y' * 0x100, path=[1], step=0),
    'waits': dict(area=b'AR1', path=[1], step=0, rcs=[SHARED, DENIED, SUCCESS]),
    'gone': dict(area=b'AR1', path=[1], step=0, rcs=[DENIED, BAD]),
    'no-buffer': dict(area=b'AR1', path=[1], step=0, null='pData'),
    'no-size': dict(area=b'AR1', path=[1], step=0, null='dwSize'),
}


def _quiet_getbuffer(m, a):
    # See the docstring: GetBuffer(GetLength()) cannot realloc, so the twin
    # is the pointer read alone - no buffer replant, no 'CString store'
    # record (the exe-only call itself is already dropped as inline-ok).
    return m.lib.u32(a[0]), None


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x24)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x24,
                [(n, blk_alloc(4), 4, 'val') for n in ('pData', 'dwSize')])
    lib = lib_model.Lib(m, side, addrs)
    m.lib = lib
    for spec in m.stubs.values():
        if spec.get('name') == 's_getbuffer':
            spec['action'] = _quiet_getbuffer
    w = msg_model.World(lib, pe, addrs)
    wire, cells = w.block('wire', 0x800, fill=77), w.block('results', 8, fill=5)
    w.p32(cells, wire)
    for i, n in enumerate(('pData', 'dwSize')):
        m.set_arg(n, 0, struct.pack('<I', 0 if inp.get('null') == n else cells + 4 * i))
    path = inp['path']
    steps = w.block('path', 0x40)
    m.uc.mem_write(steps, struct.pack(f'<{len(path)}i', *path))
    w.p32(this + 4, 0x1234)
    w.p16(this + 0xC, len(path))
    w.p32(this + 0xE, steps if path else 0)
    w.p16(this + 0x12, inp['step'])
    for off, v in ((0x14, 0x11223344), (0x18, -9), (0x1C, 0x55667788)):
        w.p32(this + off, v)
    w.p32(this + 0x20, lib.new_chars(inp['area']))
    target = w.block('target', 0x80)
    w.p32(target + 0x62, 0x51515151)
    w.p32(target + 0x66, 0x62626262)
    w.array({0x1234: (inp.get('rcs', [SUCCESS]), target)}, share=True)
    w.snapshot()
    return m
