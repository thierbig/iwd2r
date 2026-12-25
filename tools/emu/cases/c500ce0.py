"""CMessageSpellHitEffectSecondaryProjectile::Run (exe 0x500CE0) - void
thiscall(), a virtual: fires the second projectile of a spell hit.

  0x500D09  the target is asked for until it is neither shared nor denied
  0x500D41  a target outside any area is released and nothing is fired
  0x500D75  DecodeProjectile gets the target only when it is an AI object (type
            bit 0), else NULL; the projectile type is a word, the last argument
            a byte
  0x500DA4  type 0x130 takes the message's seed (exe +0x356, ours +0x34C)
  0x500DD8  Fire(area, the target's id, target id, point, height, 0) through the
            projectile's vtable (+0x6C)
  0x500DFC  the target is released
"""
from pathlib import Path

import lib_model
import msg_model
from msg_model import BAD, DENIED, SHARED, SUCCESS, TYPE_DOOR, TYPE_SPRITE

CASE = msg_model.message(
    0x24, 'CMessageSpellHitEffectSecondaryProjectile::Run', 'SecondaryProjectile::Run', 0x500CE0,
    ('map', '?Run@CMessageSpellHitEffectSecondaryProjectile@@UAEXXZ'),
    {**lib_model.extra('cstring', 'mem_ours'),
     **msg_model.extra('getdeny', 'releasedeny', 'decode')})

SETS = {
    'fires': dict(),
    'waits': dict(rcs=[DENIED, SHARED, SUCCESS]),
    'gone': dict(rcs=[SHARED, BAD]),
    'no-area': dict(area=False),
    'not-ai': dict(kind=0x20),
    'ai-only': dict(kind=0x01),
    'door': dict(kind=TYPE_DOOR),
    'tornado': dict(type=0x131, made=0x130),
    'other-type': dict(type=0x130, made=0x12F),
    'wide-type': dict(type=0xFFFF, made=0xFFFF),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x24)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x24, [])
    lib = lib_model.Lib(m, side, addrs)
    w = msg_model.World(lib, pe, addrs)
    m.uc.mem_write(this + 4, msg_model.pattern(0x20, 11))
    w.p32(this + 4, 0x1234)
    w.p16(this + 0xC, inp.get('type', 0x55))
    seed = 0x356
    if side == 'ours':
        import layout
        seed = layout.our_offsets(Path(pe.path).with_suffix('.pdb'),
                                  'CProjectileWhirlwind')['m_wanderSeed'][0]
    obj, area, shot = w.block('target', 0x100), w.block('area', 0x10), w.block('shot', 0x400)
    w.vtable(obj, {4: ('GetObjectType', 0, inp.get('kind', TYPE_SPRITE))})
    w.p32(obj + 0x12, area if inp.get('area', True) else 0)
    w.p32(obj + 0x5C, 0x4321)
    w.vtable(shot, {0x6C: ('Fire', 7, 0)})
    w.p16(shot + 0x6E, inp.get('made', 0x54))
    w.stub('decode', shot)
    w.array({0x1234: (inp.get('rcs', [SUCCESS]), obj)})
    w.skip['shot'] = range(seed, seed + 4)
    m.at_end.append(lambda: ['seed', [lib.u32(shot + seed)]])
    w.snapshot()
    return m
