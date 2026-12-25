"""CMessageInsertResponse::MarshalMessage (exe 0x5017E0) - void thiscall(BYTE**
data, DWORD* size), a virtual: writes a response with its actions for the wire.

  0x501950  the target is asked for (GetShare) until neither shared nor denied;
            without it the size is 0 and nothing is written (0x501984)
  0x501A13  the size: 0x1E, and per action 2 + 3 x (name + 0x1C) + 0xC, the two
            strings with a word each, and 8
  0x501B38  the target's two network ids, the three flags, four words of the
            response, the number of actions
  0x501BAA  per action: its id; the three object types, each normalised by
            CAIObjectType::Set first (0x501BF7), as name with a word length, nine
            bytes, the class mask, the two network ids of the instance (0 and -1
            when it is gone), five special-case bytes; three longs; two strings;
            the point

Everything below the object array runs for real on both sides, the object types
included; the whole buffer is compared.
"""
import lib_model
import msg_model
from msg_model import BAD, DENIED, NONE, SHARED, SUCCESS

CASE = msg_model.message(
    0x40, 'CMessageInsertResponse::MarshalMessage', 'InsertResponse::Marshal', 0x5017E0,
    ('map', '?MarshalMessage@CMessageInsertResponse@@UAEXPAPAEPAI@Z'),
    {**lib_model.extra('cstring', 'mem', 'mem_ours'), 'm_new_ours': ('map', '??2@YAPAXI@Z'),
     **msg_model.extra('getshare', 'releaseshare', 'assert')})


def otype(name=b'', sel=(0,) * 9, mask=0, instance=NONE, special=(0,) * 5):
    return dict(name=name, sel=sel, mask=mask, instance=instance, special=special)


PLAIN = dict(id=0x1E, types=[otype()] * 3, ids=(0, 0, 0), strings=(b'', b''), dest=(0, 0))
FULL = dict(id=0x8123,
            types=[otype(b'NPC001', (1, 2, 3, 4, 5, 6, 7, 8, 9), 0x10, 0x51, (1, 2, 3, 4, 5)),
                   otype(b'', (0xFF, 2, 0xFF, 0xFF, 5, 0xFF, 1, 0, 0xFF), 0, 0x52, (9, 8, 7, 6, 5)),
                   otype(b'A_LONGER_NAME_THAN_THAT', (0, 0, 0, 1, 0xFF, 0, 0, 0x80, 0), 0xFFFFFFFF,
                         0x99, (0xFF, 0, 0x80, 0, 1))],
            ids=(-1, 0x7FFFFFFF, 0x01020304), strings=(b'REF1', b'second string'),
            dest=(-0x80000000, 1234))
SETS = {
    'no-actions': dict(actions=[]),
    'plain': dict(actions=[PLAIN]),
    'full': dict(actions=[FULL]),
    'three': dict(actions=[FULL, PLAIN, dict(FULL, id=7, strings=(b'', b'x'))]),
    'classes': dict(actions=[dict(PLAIN, types=[
        otype(b'c', (0, 0, 0, 0, c, 0, 0, 0, 0), 0) for c in cls]) for cls in (
            (1, 2, 3), (4, 5, 6), (7, 8, 9), (10, 11, 12), (0, 0xFF, 13), (0x65, 0xC9, 0xD0))]),
    'instance-waits': dict(actions=[FULL], instance=[DENIED, SHARED, SUCCESS]),
    'waits': dict(actions=[PLAIN], rcs=[SHARED, DENIED, SUCCESS]),
    'gone': dict(actions=[FULL], rcs=[DENIED, BAD]),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this, pdata, psize = blk_alloc(0x40), blk_alloc(4), blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x40,
                [('pData', pdata, 4, 'ref'), ('dwSize', psize, 4, 'ref')])
    lib = lib_model.Lib(m, side, addrs)
    w = msg_model.World(lib, pe, addrs)
    wire = w.block('wire', 0x800, fill=77)
    w.p32(pdata, wire)
    w.p32(psize, 0xDEADBEEF)
    w.p32(this + 4, 0x1234)
    m.uc.mem_write(this + 0xC, bytes.fromhex('1122334455667788'))
    m.uc.mem_write(this + 0x30, msg_model.pattern(12, 3))
    nodes = [w.lib.big_block(12) for _ in inp['actions']]
    for i, action in enumerate(inp['actions']):
        w.p32(nodes[i], nodes[i + 1] if i + 1 < len(nodes) else 0)
        w.p32(nodes[i] + 4, nodes[i - 1] if i else 0)
        w.p32(nodes[i] + 8, msg_model.plant_action(w, action))
    w.p32(this + 0x18, nodes[0] if nodes else 0)
    w.p32(this + 0x1C, nodes[-1] if nodes else 0)
    w.p32(this + 0x20, len(nodes))
    objs = {}
    for key, rcs, ids in ((0x1234, inp.get('rcs', [SUCCESS]), (0x51515151, 0x62626262)),
                          (0x51, inp.get('instance', [SUCCESS]), (0x71717171, 0x82828282)),
                          (0x52, [SUCCESS], (0x91919191, 0xA2A2A2A2))):
        obj = w.block(f'object {key:#x}', 0x80)
        w.p32(obj + 0x62, ids[0])
        w.p32(obj + 0x66, ids[1])
        objs[key] = (rcs, obj)
    w.array(objs, share=True)
    w.snapshot()
    return m
