"""CMessage83::Run and CMessage84::Run (exe 0x511950, one body for both) - void
thiscall(), virtuals: the target is asked for until it is neither shared nor
denied (0x511979) and released at once (0x5119C9).  Nothing else happens.

Our tree has the body twice; the sets named 84 run the second one.
"""
import lib_model
import msg_model
from msg_model import BAD, DENIED, SHARED, SUCCESS

CASE = msg_model.message(
    0x18, 'CMessage83::Run', 'CMessage83/84::Run', 0x511950, ('map', '?Run@CMessage83@@UAEXXZ'),
    {**lib_model.extra('cstring'), **msg_model.extra('getdeny', 'releasedeny'),
     'run84_ours': ('map', '?Run@CMessage84@@UAEXXZ')})

SETS = {f'{cls}-{name}': dict(cls=cls, rcs=rcs) for cls in (83, 84) for name, rcs in (
    ('there', [SUCCESS]), ('waits', [SHARED, DENIED, DENIED, SUCCESS]), ('gone', [BAD]),
    ('waits-then-gone', [DENIED, BAD]))}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x18)
    entry = addrs['run84_ours'] if side == 'ours' and inp['cls'] == 84 else addrs[side]
    m = Machine(side, pe, entry, 'thiscall', this, 0x18, [])
    w = msg_model.World(lib_model.Lib(m, side, addrs), pe, addrs)
    w.p32(this + 4, 0x1234)
    w.array({0x1234: (inp['rcs'], w.block('target', 0x100))})
    w.snapshot()
    return m
