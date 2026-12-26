"""0x7C4120 CVidCell::StoreBackground(x, y, rClip, rStorage, bNumbered): the
screen rectangle of the pointer's picture, widened to hold the count drawn at
its hot spot, cut at the clip edges."""
import struct

import gfx_model as gm

CASE = gm.case(0x7C4120, '?StoreBackground@CVidCell@@UAEXHHABVCRect@@AAV2@E@Z', 'CVidCell::StoreBackground', 'void')
_B = dict(at=(50, 40), frame=(32, 30, 4, 5), clip=(0, 0, 100, 90), number=0, got=1)
SETS = {f'{n}-{k}': dict(number=k, **v) for k in (0, 1) for n, v in (
    ('whole', {}), ('small', dict(frame=(8, 9, 3, 2))), ('edge', dict(at=(2, 1))), ('corner', dict(at=(95, 88))),
    ('exact', dict(at=(72, 65))), ('negative-centre', dict(frame=(8, 9, -3, -20))), ('outside', dict(at=(300, 300))),
    ('big', dict(frame=(0x9000, 0x9001, 0, 0))), ('no-frame', dict(got=0)))}
SETS = {k: dict(_B, **v) for k, v in SETS.items()}


def build(side, inp, pe, addrs, ctx):
    g = gm.Gfx(side, pe, addrs, ctx)
    v, vt = g.vid_image('CVidCell', 0x100), g.blob(b'', 0x40)
    frame, out = g.blob(struct.pack('<HHhhI', *inp['frame'], 0)), g.rect((1, 2, 3, 4))
    m = g.start([*inp['at'], g.rect(inp['clip']), out, inp['number']], this=v)
    g.write(v, 'I', vt)

    def get(this, demanded):
        g.write(v + g.off('CVidCell', 'm_pFrame'), 'I', frame if inp['got'] else 0)
        return inp['got'], [this == v, demanded & 0xFF]
    g.write(vt + 0x18, 'I', g._model('GetFrame', 'thiscall', 1, get))
    m.at_end.append(lambda: ['storage', g.rd_rect(out)])
    return m
