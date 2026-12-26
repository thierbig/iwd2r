"""0x7A9020 CSound::CopyData: lock the whole buffer, let the resource write its
samples into the first part, unlock both parts; 1190 bytes count as failure.

The buffer is DirectSound's in the original and compat/'s in ours, an ordinary
class with fewer virtual functions in front.
"""
import sequence

FN = sequence.functions(CopyData=(0x7A9020, '?CopyData@CSound@@QAEHXZ'),
                        CopyWaveData=(0x77EA60, '?CopyWaveData@CResWave@@QAEHPAE@Z'))
CASE = {'name': 'CSound::CopyData', 'short': 'CopyData', 'exe': 0x7A9020, 'ours': ('map', '?CopyData@CSound@@QAEHXZ'),
        'convention': 'thiscall', 'this_class': None, 'this_size': 16, 'members': (), 'field_mapped': False,
        'returns': 'void', 'extra': FN}


def build(side, inp, pe, addrs, ctx):
    q = sequence.Seq(side, pe, addrs, ctx)
    obj, buf, res = q.block(0x100), q.block(8), q.block(0x40)
    q.named.update({buf: 'buffer', res: 'resource'})
    q.poke(obj + q.at(0x58, 'CSound', 'pSoundBuffer'), buf)
    q.poke(obj + q.at(0x18, 'CSound', 'm_nBuffer'), 0x5678)
    q.poke(obj + q.at(0x8, 'CSound', 'pRes'), res)

    def lock(a):
        for at, v in zip(a[3:7], (0x11110000, 0x222, 0x33330000, 0x444)):
            q.poke(at, v)
        return inp['lock'] & 0xFFFFFFFF, [q.name(a[0]), a[1], a[2], a[7]]
    com = side == 'orig'
    conv = 'stdcall' if com else 'thiscall'
    q.vtable(buf, {0x2C if com else 0x1C: ('Lock', conv, 7 + com, lock),
                   0x4C if com else 0x3C: ('Unlock', conv, 4 + com, lambda a: (0, [q.name(a[0]), *a[1:]]))})
    q.stub('CopyWaveData', 'thiscall', 1, lambda a: (inp['bytes'], [q.name(a[0]), a[1]]))
    q.call('CopyData', obj, ret=lambda v: v)
    return q.done()


SETS = {
    'plain': {'lock': 0, 'bytes': 4096},
    'uncompressed': {'lock': 0, 'bytes': 0},
    '1190': {'lock': 0, 'bytes': 1190},
    '1189': {'lock': 0, 'bytes': 1189},
    'lost': {'lock': 0x88780096, 'bytes': 1},
    'priority': {'lock': 0x88780046, 'bytes': 1},
    'bad': {'lock': 0x80070057, 'bytes': 1},
    'invalid call': {'lock': 0x88780032, 'bytes': 1},
    'positive': {'lock': 1, 'bytes': 1},
}
