"""CMessageDisplayText::MarshalMessage (exe 0x4FC170) - void thiscall(BYTE** data,
DWORD* size), a virtual: writes a line of the text window for the wire.

  0x4FC1A6  the target is asked for until neither shared nor denied; one that is gone
            is written as player 0, object -1 (0x4FC230), the text goes out anyway
  0x4FC23E  the size: 0x19 and both texts
  0x4FC287  the two network ids, name and text with a word length each, the two
            colours, the marker, "move to top" as a byte

Ours did not have the function (the base class's empty one answered) although it had
the reader, 0x4FC390.

Deliberate deviation: the exe takes the characters through
GetBuffer(GetLength()) (0x4FC2AE/0x4FC2F6), ours through the inlined operator
LPCTSTR of static_cast<LPCTSTR>(m_name) (src/CMessage.cpp:13627).  With
n = GetLength() <= nAllocLength the real GetBuffer never reallocs and just
returns m_pchData, so _quiet_getbuffer models it as the pointer read alone;
lib_model's s_getbuffer would replant the buffer (moving this+0xC/0x10) and
log a kept 'CString store' record per call that has no ours-side twin.
"""
import struct

import lib_model
import msg_model
from msg_model import BAD, DENIED, SHARED, SUCCESS

CASE = msg_model.message(
    0x24, 'CMessageDisplayText::MarshalMessage', 'DisplayText::Marshal', 0x4FC170,
    ('map', '?MarshalMessage@CMessageDisplayText@@UAEXPAPAEPAI@Z'),
    {**lib_model.extra('cstring', 'mem', 'mem_ours'),
     **msg_model.extra('getshare', 'releaseshare', 'assert')})

SETS = {
    'plain': dict(name=b'Everard', text=b'The Temple is safe.'),
    'no-name': dict(name=b'', text=b'text'),
    'no-text': dict(name=b'name', text=b''),
    'long': dict(name=b'n' * 0x90, text=b'0123456789' * 40),
    'top-other-byte': dict(name=b'a', text=b'b', top=0x80),
    'waits': dict(name=b'a', text=b'b', rcs=[SHARED, DENIED, SUCCESS]),
    'gone': dict(name=b'a', text=b'b', rcs=[DENIED, BAD]),
    'no-buffer': dict(name=b'a', text=b'b', null='pData'),
    'no-size': dict(name=b'a', text=b'b', null='dwSize'),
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
    w.p32(this + 4, 0x1234)
    w.p32(this + 0xC, lib.new_chars(inp['name']))
    w.p32(this + 0x10, lib.new_chars(inp['text']))
    for off, v in ((0x14, 0x11223344), (0x18, 0x55667788), (0x1C, -2)):
        w.p32(this + off, v)
    w.p8(this + 0x20, inp.get('top', 1))
    target = w.block('target', 0x80)
    w.p32(target + 0x62, 0x51515151)
    w.p32(target + 0x66, 0x62626262)
    w.array({0x1234: (inp.get('rcs', [SUCCESS]), target)}, share=True)
    w.snapshot()
    return m
