"""CMessageSpriteUpdate::CMessageSpriteUpdate (exe 0x50C260) - thiscall(CGameSprite*
sprite, caller, target): copies the state of a creature that the other machines
need.

  0x50C28A  target and caller, an empty string at +0x1C, and about forty fields
            set to 0
  0x50C32E  without a creature nothing else is written
  0x50C334  the creature's fade speed, translucency, effects, spell states, both
            skill tables, sequence, position and direction (virtual +0x1C), state,
            hit points, armour, allegiance (current, live, start), morale, move
            speed (the animation's virtual +0x40), level-up flag, bonus hit points
            and destination
  0x50C4C0  inside an area its path is copied with the current step; no path, or no
            area, is an empty one

The creature is filled with a pattern, so every field that is read is told apart
from its neighbours; the object starts as a pattern too, so a field the exe leaves
alone must be left alone in ours.  Kept difference: our two points (destination
+0x14, position +0x22) start as 0, 0; without a creature the exe leaves them as they
were, so those bytes are not compared in that one set.
"""
import struct

import lib_model
import msg_model

CASE = msg_model.message(
    0, 'CMessageSpriteUpdate::CMessageSpriteUpdate', 'CMessageSpriteUpdate constructor', 0x50C260,
    ('map', '??0CMessageSpriteUpdate@@QAE@PAVCGameSprite@@HH@Z'),
    {**lib_model.extra('cstring', 'mem', 'mem_ours'), **msg_model.extra('assert')}, returns='ptr')

SETS = {
    'no-creature': dict(sprite=False),
    'no-area': dict(area=False, path=[1, 2, 3]),
    'path': dict(path=[0x101, 0x202, 0x303, 0x404], step=2),
    'no-path': dict(path=None, count=5, step=2),
    'empty-path': dict(path=[], step=1),
    'negative-path': dict(path=[7], count=-3, step=1),
    'other-values': dict(path=[9], step=0, seed=99),
    'third-seed': dict(path=[9], step=0, seed=12345),
    'no-animation': dict(path=[9], step=0, animation=False),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    # The object is a planted block, not `this`: the string model stores into it
    # without a recorded write.  It takes the first engine block's place below.
    args = [(n, blk_alloc(4), 4, 'val') for n in ('sprite', 'caller', 'target')]
    m = Machine(side, pe, addrs[side], 'thiscall', blk_alloc(4), 0, args)
    lib = lib_model.Lib(m, side, addrs)
    w = msg_model.World(lib, pe, addrs)
    this = w.block('message', 0x10C, fill=1)
    m.this_addr = this
    sprite, anim, point, ai = (w.block(n, s) for n, s in (
        ('sprite', 0x7300), ('animation', 0x20), ('position', 8), ('type', 0x40)))
    m.uc.mem_write(sprite, msg_model.pattern(0x7300, inp.get('seed', 42)))
    m.uc.mem_write(point, struct.pack('<2i', 0x11223344, -5))
    w.p8(ai + 4, 0x1E)
    w.vtable(sprite, {0x10: ('GetAIType', 0, ai), 0x1C: ('GetPos', 0, point)})
    w.vtable(anim, {0x40: ('GetMoveScale', 0, 0x99)})
    w.p32(sprite + 0x50F0, anim if inp.get('animation', True) else 0)
    w.p32(sprite + 0x12, w.game if inp.get('area', True) else 0)
    path = inp.get('path')
    steps = 0
    if path is not None:
        steps = w.block('path', 0x40)
        m.uc.mem_write(steps, struct.pack(f'<{len(path)}i', *path))
    w.p32(sprite + 0x5382, steps)
    w.p16(sprite + 0x5386, inp.get('count', len(path or ())))
    w.p16(sprite + 0x53C0, inp.get('step', 0))
    m.set_arg('sprite', 0, struct.pack('<I', sprite if inp.get('sprite', True) else 0))
    m.set_arg('caller', 0, struct.pack('<I', 0x5678))
    m.set_arg('target', 0, struct.pack('<I', 0x1234))
    w.skip['message'] = [*range(4), *range(0xC, 0x10), *range(0x1C, 0x20)]
    if not inp.get('sprite', True):
        w.skip['message'] += [*range(0x14, 0x1C), *range(0x22, 0x2A)]

    def copied():
        ptr, n = lib.u32(this + 0xC), struct.unpack('<h', w.read(this + 0x10, 2))[0]
        return ['message pointers', [lib.get(this + 0x1C), w.read(ptr, 4 * max(n, 0)) if ptr else None]]

    m.at_end.append(copied)
    w.snapshot()
    return m
