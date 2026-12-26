"""0x7AE010 CVidCell::IsEndOfSequence(bDemanded): past the last frame, an
empty sequence, or no resource.  The sequence number compares unsigned
(0x7AE084) and the frame signed (0x7AE0C1); the header, sequences and the
release come from the separate header resource when one is set."""
import struct

import gfx_model as gm

STUBS = {'Demand': (0x7AD490, '?Demand@CVidCell@@QAEHAAE@Z', 'thiscall', 1),
         'Cell': (0x77F820, '?Release@CResCell@@QAEHXZ', 'thiscall', 0),
         'Header': (0x77FE40, '?Release@CResCellHeader@@QAEHXZ', 'thiscall', 0)}
CASE = gm.case(0x7AE010, '?IsEndOfSequence@CVidCell@@QAEHE@Z', 'CVidCell::IsEndOfSequence', 'u32', STUBS)
_B = dict(seq=1, frame=0, header=0, demanded=0, take=0, res=1, ok=1, cached=1)
SETS = {
    'first': {}, 'before-last': dict(frame=3), 'last': dict(frame=4), 'past': dict(frame=9),
    'negative-frame': dict(frame=-2), 'empty-sequence': dict(seq=2, frame=-3), 'one-frame': dict(seq=0),
    'past-sequences': dict(seq=3), 'negative-sequence': dict(seq=-1), 'live-header': dict(cached=0, seq=3),
    'live-header-in': dict(cached=0, seq=4, frame=2), 'demanded': dict(demanded=1, frame=4),
    'demand-sets-flag': dict(take=1), 'no-res': dict(res=0), 'demand-fails': dict(ok=0),
    'header-res': dict(header=1), 'header-res-last': dict(header=1, frame=6),
    'header-res-past': dict(header=1, seq=2), 'header-res-demanded': dict(header=1, demanded=1),
}
SETS = {k: dict(_B, **v) for k, v in SETS.items()}


def build(side, inp, pe, addrs, ctx):
    g = gm.Gfx(side, pe, addrs, ctx, stubs=STUBS)
    seqs = lambda *n: g.blob(b''.join(struct.pack('<hH', c, 0) for c in n))
    hdr = lambda n: g.blob(b'BAM V1  ' + struct.pack('<HB', 3, n), 0x18)
    cell = g.res('CResCell', m_pBamHeader=hdr(5), m_pBamHeaderCopy=hdr(3), m_bCacheHeader=inp['cached'],
                 m_pSequences=seqs(1, 5, 0, 4, 4))
    head = g.res('CResCellHeader', m_pBamHeaderCopy=hdr(2), m_pSequences=seqs(1, 7))
    who = {cell: 'cell', head: 'header'}
    v = g.blob(b'', 0x200)
    g.poke(v + g.off('CVidCell', 'pRes'), 'I', cell if inp['res'] else 0)
    h = v + g.off('CVidCell', 'm_header')
    g.poke(h + 4, 'I', head)
    g.poke(h + 8, '8s', b'HEADER' if inp['header'] else b'')
    g.poke(v + g.off('CVidCell', 'm_nCurrentFrame'), 'h', inp['frame'])
    g.poke(v + g.off('CVidCell', 'm_nCurrentSequence'), 'h', inp['seq'])

    def demand(this, flag):
        was = g.read(flag, 'B')[0]
        if inp['take']:
            g.write(flag, 'B', 1)
        return inp['ok'], [this == v, was]
    g.on('Demand', demand)
    g.on('Cell', lambda this: (1, [who.get(this)]))
    g.on('Header', lambda this: (1, [who.get(this)]))
    return g.start([inp['demanded']], this=v)
