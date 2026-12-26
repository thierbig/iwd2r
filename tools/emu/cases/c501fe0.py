"""CMessageInsertResponse::UnmarshalMessage (exe 0x501FE0) - BOOL thiscall(BYTE*
data, DWORD size), a virtual: reads the response that 0x5017E0 wrote.

  0x5020F4  no data: an assert
  0x502144  the target's two network ids give the local id; an unknown target
            returns 0 with nothing stored
  0x502150  the three flags, the response's four words, the number of actions
  0x5021BE  per action: its id, three object types (0x502284: an instance that is
            unknown returns 0, unless its ids are 0 and -1), three longs, two
            strings and the point; the finished action is added to the response
            (0x5023A0) one at a time, so the ones before a bad one stay
  0x5023B7  the size must have been used up, an assert

The object types and strings run for real; each added action is compared by
content.
"""
import struct

import lib_model
import msg_model
from msg_model import NONE

CASE = msg_model.message(
    0x40, 'CMessageInsertResponse::UnmarshalMessage', 'InsertResponse::Unmarshal', 0x501FE0,
    ('map', '?UnmarshalMessage@CMessageInsertResponse@@UAEHPAEI@Z'),
    {**lib_model.extra('cstring', 'mem', 'mem_ours'), 'm_new_ours': ('map', '??2@YAPAXI@Z'),
     **msg_model.extra('find', 'assert', 'addaction', 'ctorlen')}, returns='u32')


def otype(name=b'', sel=bytes(9), mask=0, ids=(0, NONE), special=bytes(5)):
    return (struct.pack('<h', len(name)) + name + bytes(sel) + struct.pack('<III', mask, *ids)
            + bytes(special))


def action(aid, types, longs=(0, 0, 0), strings=(b'', b''), dest=(0, 0)):
    return (struct.pack('<h', aid) + b''.join(types) + struct.pack('<3i', *longs)
            + b''.join(struct.pack('<h', len(s)) + s for s in strings) + struct.pack('<2i', *dest))


PLAIN = action(0x1E, [otype()] * 3)
FULL = action(-0x7EDD, [
    otype(b'NPC001', range(1, 10), 0x10, (0x71, 0x82), range(1, 6)),
    otype(b'', (0xFF, 2, 0xFF, 0xFF, 5, 0xFF, 1, 0, 0xFF), 0, (0x91, 0xA2), range(5, 10)),
    otype(b'LONGER_NAME', (0, 0, 0, 1, 0xFF, 0, 0, 0x80, 0), NONE, (0, NONE), (255, 0, 128, 0, 1))],
    (-1, 0x7FFFFFFF, 0x01020304), (b'REF1', b'second string'), (-0x80000000, 1234))
CLASSES = [action(c, [otype(b'c', (0, 0, 0, 0, c + i, 0, 0, 0, 0)) for i in range(3)])
           for c in (0, 3, 6, 9, 12)]
LOST = action(9, [otype(), otype(ids=(0x55, 0x66)), otype()])
SETS = {
    'no-actions': dict(actions=[]),
    'plain': dict(actions=[PLAIN]),
    'full': dict(actions=[FULL]),
    'three': dict(actions=[FULL, PLAIN, FULL]),
    'classes': dict(actions=CLASSES),
    'unknown-target': dict(actions=[FULL], target=(1, 2)),
    'unknown-instance': dict(actions=[FULL, LOST, PLAIN]),
    'player-0-only': dict(actions=[action(9, [otype(ids=(0, 5)), otype(), otype()])]),
    'object-none-only': dict(actions=[action(9, [otype(ids=(5, NONE)), otype(), otype()])]),
    'no-data': dict(actions=[PLAIN], null=True),
    'size-wrong': dict(actions=[PLAIN], extra=1),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this, pdata, psize = blk_alloc(0x40), blk_alloc(4), blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x40,
                [('pData', pdata, 4, 'val'), ('dwSize', psize, 4, 'val')])
    lib = lib_model.Lib(m, side, addrs)
    w = msg_model.World(lib, pe, addrs)
    data = (b'\xEE' * 3 + struct.pack('<2I', *inp.get('target', (0x51, 0x62)))
            + struct.pack('<3i4h', 1, -2, 0x01020304, -5, 6, 0x7FFF, 0x1234)
            + struct.pack('<h', len(inp['actions'])) + b''.join(inp['actions']))
    wire = w.block('wire', 0x800)
    m.uc.mem_write(wire, data)
    w.p32(pdata, 0 if inp.get('null') else wire)
    w.p32(psize, len(data) + inp.get('extra', 0))
    m.uc.mem_write(this + 4, msg_model.pattern(0x3C, 13))
    w.names[this + 0xC] = 'response'
    w.remote({(0x51, 0x62): 0x1234, (0x71, 0x82): 0x777, (0x91, 0xA2): 0x888})
    w.stub('addaction', 0, lambda a: [w.name(a[0]), msg_model.read_action(w, a[1])])
    msg_model.ctor_len(w)
    w.snapshot()
    return m
