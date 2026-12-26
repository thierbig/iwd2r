"""CMessageSpriteEquipment::UnmarshalMessage (exe 0x50B9A0) - BOOL thiscall(BYTE*
data, DWORD size), a virtual: reads the equipment that 0x50B680 wrote.

  0x50B9C8  no data: an assert
  0x50BA0E  the two network ids give the local target, -1 when unknown
  0x50BA2A  the number of items, the selected weapon, its ability, the weapon
            set; all 0x33 slots are emptied
  0x50BA8C  per item: slot, name with a byte length, three use counts, wear and
            flags; a new CItem goes into the slot
  0x50BB7E  the size must have been used up, an assert

The wear is a word on the wire and an int argument of CItem: the exe pushes a
dword whose upper half it never wrote, so it is compared as a word.
"""
import struct

import lib_model
import msg_model

CASE = msg_model.message(
    0xE4, 'CMessageSpriteEquipment::UnmarshalMessage', 'SpriteEquipment::Unmarshal', 0x50B9A0,
    ('map', '?UnmarshalMessage@CMessageSpriteEquipment@@UAEHPAEI@Z'),
    {**lib_model.extra('cstring', 'mem', 'mem_ours'), 'm_new_ours': ('map', '??2@YAPAXI@Z'),
     **msg_model.extra('find', 'assert', 'newitem', 'ctorlen')}, returns='u32')


def item(slot, name, uses=(1, 2, 3), wear=4, flags=5):
    return struct.pack('<HB', slot, len(name)) + name + struct.pack('<4HI', *uses, wear, flags)


SETS = {
    'empty': dict(items=[]),
    'one': dict(items=[item(0x2B, b'00SWDL01')]),
    'many': dict(items=[item(0, b'A'), item(0x32, b'00rngX', (0xFFFF, 0, 0x8000), 0x8001, 0xFFFFFFFF),
                        item(0xF, b'POTN08', (0, 0, 0), 0, 0)]),
    'no-name': dict(items=[item(7, b'')]),
    'same-slot': dict(items=[item(3, b'FIRST'), item(3, b'SECOND')]),
    'negative-count': dict(items=[], count=-1),
    'unknown-target': dict(items=[item(1, b'X')], target=(9, 9)),
    'no-data': dict(items=[], null=True),
    'size-wrong': dict(items=[item(1, b'X')], extra=-1),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this, pdata, psize = blk_alloc(0xE4), blk_alloc(4), blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0xE4,
                [('pData', pdata, 4, 'val'), ('dwSize', psize, 4, 'val')])
    lib = lib_model.Lib(m, side, addrs)
    w = msg_model.World(lib, pe, addrs)
    data = (b'\xEE' * 3 + struct.pack('<2I', *inp.get('target', (0x51, 0x62)))
            + struct.pack('<hBHB', inp.get('count', len(inp['items'])), 0x2D, 0x8102, 3)
            + b''.join(inp['items']))
    wire = w.block('wire', 0x400)
    m.uc.mem_write(wire, data)
    w.p32(pdata, 0 if inp.get('null') else wire)
    w.p32(psize, len(data) + inp.get('extra', 0))
    m.uc.mem_write(this + 4, msg_model.pattern(0xE0, 13))
    made = []

    def newitem(a):
        made.append(a[0])
        w.names[a[0]] = f'item {len(made)}'
        return a[0]

    w.stub('newitem', newitem, lambda a: [
        struct.pack('<2I', a[1], a[2]), a[3] & 0xFFFF, a[4] & 0xFFFF, a[5] & 0xFFFF, a[6] & 0xFFFF,
        hex(a[7])])
    m.at_end.append(lambda: ['slots', [(i, w.name(v)) for i in range(0x33)
                                       if (v := lib.u32(this + 0xC + 4 * i))]])
    w.remote({(0x51, 0x62): 0x1234})
    msg_model.ctor_len(w)
    w.snapshot()
    return m
