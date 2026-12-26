"""CMessage95::Run (exe 0x512D50) - void thiscall(), a virtual: links two
creatures on the machines that own neither.

  0x512D7B  the first object is asked for until it is neither shared nor denied
  0x512DAF  without a network, or when this machine owns the object, it is
            released and nothing happens; the same for anything but a creature
            (0x512E01)
  0x512E54  the second object, with the same checks; each way out releases the
            first and then the second
  0x512F89  0x586F20(second, first) on the link registry, then both releases
"""
import lib_model
import msg_model
from msg_model import BAD, DENIED, SHARED, SUCCESS, TYPE_DOOR, TYPE_SPRITE

CASE = msg_model.message(
    0x14, 'CMessage95::Run', 'CMessage95::Run', 0x512D50, ('map', '?Run@CMessage95@@UAEXXZ'),
    {**lib_model.extra('cstring'),
     **msg_model.extra('getdeny', 'releasedeny', 'link_instance', 'f586F20')})

SETS = {
    'links': dict(),
    'waits': dict(rc1=[SHARED, DENIED, SUCCESS], rc2=[DENIED, SHARED, SUCCESS]),
    'first-gone': dict(rc1=[BAD]),
    'second-gone': dict(rc2=[SHARED, BAD]),
    'single-player': dict(provider=0),
    'first-ours': dict(owner1=0x77),
    'second-ours': dict(owner2=0x77),
    'first-not-creature': dict(kind1=TYPE_DOOR),
    'second-not-creature': dict(kind2=TYPE_DOOR),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x14)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x14, [])
    w = msg_model.World(lib_model.Lib(m, side, addrs), pe, addrs)
    m.uc.mem_write(this + 4, msg_model.pattern(0x10, 5))
    w.p32(this + 0xC, 0x1234)
    w.p32(this + 0x10, 0x5678)
    w.session(provider=inp.get('provider', 3))
    objs = {}
    for i, key in ((1, 0x1234), (2, 0x5678)):
        obj = w.block(f'object {i}', 0x100)
        w.vtable(obj, {4: (f'GetObjectType {i}', 0, inp.get(f'kind{i}', TYPE_SPRITE))})
        w.p32(obj + 0x62, inp.get(f'owner{i}', 0x50 + i))
        objs[key] = (inp.get(f'rc{i}', [SUCCESS]), obj)
    w.array(objs)
    w.stub('link_instance', w.block('registry', 0x10))
    w.stub('f586F20')
    w.snapshot()
    return m
