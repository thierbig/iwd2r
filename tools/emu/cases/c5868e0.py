"""0x5868E0 CProjectileAreaPoints::CProjectileAreaPoints: no users, no points, and
room for 512 of them."""
import sequence

SYM = '??0CProjectileAreaPoints@@QAE@XZ'
CASE = {'name': 'CProjectileAreaPoints::CProjectileAreaPoints', 'short': 'CProjectileAreaPoints', 'exe': 0x5868E0,
        'ours': ('map', SYM), 'convention': 'thiscall', 'this_class': None, 'this_size': 16, 'members': (),
        'field_mapped': False, 'returns': 'void', 'extra': sequence.functions(ctor=(0x5868E0, SYM))}


def build(side, inp, pe, addrs, ctx):
    q = sequence.Seq(side, pe, addrs, ctx)
    obj = q.block(0x20)
    q.m.uc.mem_write(obj, b'\xCD' * 0x14)
    q.named[obj] = 'this'
    q.call('ctor', obj, ret=q.name)
    first = obj + (4 if side == 'orig' else q.at(0, 'CProjectileAreaPoints', 'm_points'))    # VC6: an allocator in front
    q.see('points', lambda: [q.u32(first + 4) - q.u32(first), q.u32(first + 8) - q.u32(first), q.u32(first) != 0])
    q.see('users', lambda: q.i32(obj + q.at(0x10, 'CProjectileAreaPoints', 'm_nRefCount')))
    return q.done()


SETS = {'plain': {}}
