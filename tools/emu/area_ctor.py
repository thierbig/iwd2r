"""The constructors of area projectiles (fireball, clouds, webs): every member is
compared, the containers by content.

The base constructor and those of the animations, sounds and the target type
are stand-ins that record which member they make.
"""
import sequence

BASE = 'CProjectileArea'


def functions(**more):
    return sequence.functions(
        base=(0x578110, '??0CProjectileSingleTarget@@QAE@VCResRef@@@Z'),
        type=(0x40AE80, '??0CAIObjectType@@QAE@EEEEEEEEHEH@Z'),
        settype=(0x40B6E0, '?Set@CAIObjectType@@QAEXABV1@@Z'),
        cell=(0x7ACD70, '??0CVidCell@@QAE@XZ'),
        sound=(0x7A8BB0, '??0CSound@@QAE@XZ'),
        assign=(0x7FCD57, '??4CString@@QAEAAV0@PBD@Z'), **more)


def build(cls, args, sets, leave=()):
    """`sets` {exe offset: member} are the class's own std::sets."""
    def run(side, inp, pe, addrs, ctx):
        q = sequence.Seq(side, pe, addrs, ctx, nils=(0x8D48B4, 0x8E3E38, 0x8E28C8), refs=(0x8D48B0, 0x8E3E34, 0x8E28C4))
        strings = [(o + i, o + i + 4) for o in (0x4E2, 0x50E, 0x540) for i in (0, 0x10)]      # an allocator nobody writes
        obj = q.object(cls, leave=[(0x4C4, 0x4D4), (0x64E, 0x65E), *strings, *((o, o + 0x10) for o in sets), *leave])
        q.named[obj] = 'this'
        for exe, name in ((0x2BE, 'm_targetType'), (0x308, 'm_animation1'), (0x3E6, 'm_animation2'), (0x17E, 'm_sVisualEffect'),
                          (0x586, 'm_explosionSound'), (0x5EA, 'm_loopingSound')):
            q.named[obj + q.at(exe, cls, name)] = name
        anyone = {addrs['anyone_' + side]: 'ANYONE'}
        q.stub('base', 'thiscall', 2, lambda a: (a[0], [q.name(a[0]), q.m.uc.mem_read(q.m.uc.reg_read(sequence.ESP) + 4, 8).decode()]))
        q.stub('type', 'thiscall', 11, lambda a: (a[0], [q.name(a[0]), *(v & 0xFF for v in a[1:9]), a[9], a[10] & 0xFF, a[11]]))
        q.stub('settype', 'thiscall', 1, lambda a: (0, [q.name(a[0]), anyone.get(a[1], hex(a[1]))]))
        for fn in ('cell', 'sound'):
            q.stub(fn, 'thiscall', 0, lambda a: (a[0], [q.name(a[0])]))
        q.stub('assign', 'thiscall', 1, lambda a: (a[0], [q.name(a[0]), q.lib.chars(a[1]).decode()]))
        q.call('ctor', obj, *(inp.get(a, 0) for a in args), ret=q.name)
        for exe, name in ((0x4C4, 'm_targetHits'), (0x64E, 'm_excludedTargets'), *sets.items()):
            q.see(name, lambda exe=exe, name=name: q.tree(obj + q.at(exe, cls, name)))
        return q.done()
    return run


def case(exe, cls, sym):
    fn = functions(ctor=(exe, sym))
    fn.update({'anyone_orig': 0x8C7748, 'anyone_ours': ('map', '?ANYONE@CAIObjectType@@2V1@B')})
    return {'name': f'{cls}::{cls}', 'short': cls, 'exe': exe, 'ours': ('map', sym), 'convention': 'thiscall',
            'this_class': None, 'this_size': 16, 'members': (), 'field_mapped': False, 'returns': 'void', 'extra': fn}
