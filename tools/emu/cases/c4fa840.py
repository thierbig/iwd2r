"""CMessageColorReset::Run (exe 0x4FA840) - void thiscall(), a virtual: gives a
creature its own seven colours back and removes every colour effect.

  0x4FA86B  the target is asked for until it is neither shared nor denied
  0x4FA8A8  a creature only (type 0x31)
  0x4FA8B4  the colour bytes of the base stats (+0x5C8), one SetColorRange each,
            then ClearColorEffectsAll; both through the animation's vtable
            (+0xA4, +0x98)
  0x4FA956  the target is released

Kept difference: the exe's loop runs eight slots (0x4FA8F8 `cmp esi,8`), the
last with the byte behind the colours, and CVidPalette::SetRange stores it one
past its seven entries.  Ours stops at seven (DEVIATION in the source).  The
eighth call is therefore checked here, on the exe side only, and left out of the
compared stream.
"""
import lib_model
import msg_model
from msg_model import BAD, DENIED, SHARED, SUCCESS, TYPE_DOOR, TYPE_SPRITE

CASE = msg_model.message(
    0xC, 'CMessageColorReset::Run', 'CMessageColorReset::Run', 0x4FA840,
    ('map', '?Run@CMessageColorReset@@UAEXXZ'),
    {**lib_model.extra('cstring'), **msg_model.extra('getdeny', 'releasedeny', 'assert')})

SETS = {
    'colours': dict(),
    'waits': dict(rcs=[SHARED, DENIED, SHARED, SUCCESS]),
    'gone': dict(rcs=[BAD]),
    'waits-then-gone': dict(rcs=[DENIED, BAD]),
    'not-a-creature': dict(kind=TYPE_DOOR),
    'all-ff': dict(colours=b'\xff' * 7),
    'no-animation': dict(animation=False),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0xC)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0xC, [])
    lib = lib_model.Lib(m, side, addrs)
    w = msg_model.World(lib, pe, addrs)
    w.p32(this + 4, 0x1234)
    sprite, anim = w.block('sprite', 0x7300), w.block('animation', 0x40)
    w.vtable(sprite, {4: ('GetObjectType', 0, inp.get('kind', TYPE_SPRITE))})
    m.uc.mem_write(sprite + 0x5C8, inp.get('colours', bytes(range(0x11, 0x18))) + b'\x99')
    w.p32(sprite + 0x50F0, anim if inp.get('animation', True) else 0)

    vt = w.vtable(anim, {0x98: ('ClearColorEffectsAll', 0, 0)})

    def setrange(_m, a):
        slot, colour = a[1] & 0xFF, a[2] & 0xFF
        if slot == 7:
            assert side == 'orig' and colour == 0x99, 'eighth slot'
            return 0, None
        return 0, [w.name(a[0]), slot, colour]

    m.add_stub({'name': 'SetColorRange', 'kind': 'iat', 'addr': vt + 0xA4, 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'action': setrange})
    w.array({0x1234: (inp.get('rcs', [SUCCESS]), sprite)})
    w.snapshot()
    return m
