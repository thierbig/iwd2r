"""CBaldurMessage::GetGameSpyQueryRules (exe 0x43CC90) - BOOLEAN thiscall(CString&
response): the "rules" answer to a game browser.

  0x43CD1E  a password or not, the frame rate
  0x43CD8A  the reputation, a tenth of the stored word, as its description, and the
            difficulty as one of five texts by the multiplayer damage (limits -50,
            -25, 0, 50; 0x43CE02), backslashes turned into slashes
  0x43CEA8  bits 1 and 2 of the import settings
  0x43CF13  the default permissions 0..7; number 5 is not reported
  0x43D013  the answer, compared as text
"""
import struct

import lib_model
import msg_model

CASE = msg_model.message(
    0x10, 'CBaldurMessage::GetGameSpyQueryRules', 'GetGameSpyQueryRules', 0x43CC90,
    ('map', '?GetGameSpyQueryRules@CBaldurMessage@@QAEEAAVCString@@@Z'),
    {**lib_model.extra('cstring', 'mem', 'mem_ours'),
     **msg_model.extra('fetchstring', 'reputation', 'permission')}, returns='u8')

SETS = {
    'plain': dict(),
    'password': dict(password=b'x'),
    'reputation-low': dict(reputation=-19),
    'reputation-high': dict(reputation=209),
    'backslashes': dict(text=b'\\a\\'),
    **{f'difficulty {d}': dict(difficulty=d) for d in (
        -100, -51, -50, -49, -26, -25, -24, -1, 0, 1, 49, 50, 51, 100)},
    **{f'import {b:#x}': dict(imports=b) for b in (1, 2, 4, 6, 8, 0xF9)},
    **{f'permission {i}': dict(granted={i: 1}) for i in range(8)},
    'permission-other-byte': dict(granted={0: 2, 3: 0x80}),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    out = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', blk_alloc(0x10), 0x10,
                [('sResponse', out, 4, 'ref')])
    lib = lib_model.Lib(m, side, addrs)
    w = msg_model.World(lib, pe, addrs)
    msg_model.format_any(w)
    w.p32(out, lib.empty)
    w.p32(w.chitin + 0xFD4, lib.new_chars(inp.get('password', b'')))
    w.p16(w.game + 0x387A, inp.get('reputation', 105))
    m.uc.mem_write(w.game + 0x445E, struct.pack('<i', inp.get('difficulty', 0)))
    w.p8(w.game + 0x1C3F, inp.get('imports', 0))

    def fetchstring(a):
        lib.put(a[0], inp.get('text', b'text') + b' %d' % a[1])
        return a[0]

    w.stub('reputation', 0x4444)
    w.stub('fetchstring', fetchstring, lambda a: [hex(a[1])])
    w.stub('permission', lambda a: inp.get('granted', {}).get(a[2], 0))
    m.at_end.append(lambda: ['response', [lib.get(out)]])
    w.snapshot()
    return m
