"""0x78A2F0 CResFile::OpenFile(): opens the archive and reads its header and
tables; a packed one (BIFC) goes through the disk cache first.  A failure frees
what was read and clears the pointers (0x78A7AA)."""
import struct

import res_model as rm

CASE = rm.case(0x78A2F0, '?OpenFile@CResFile@@QAEHXZ', 'CResFile::OpenFile', 'u32', None)
STUBS = CASE.pop('stubs_')


def biff(nvar=3, nfix=2, cut=None, magic=b'BIFFV1  ', off=0x1A):
    d = magic + struct.pack('<III', nvar, nfix, off)
    d = d.ljust(off, b'.') + bytes((i * 7) & 0xFF for i in range(16 * nvar + 20 * nfix))
    return d[:cut]


D, H, C = 'D:\\two.bif', 'hd0\\two.bif', 'C:\\hd0:Cache\\cd2\\Data\\two.bif'
K = 'hd0:Cache\\cd2\\Data\\two.bif'
_B = dict(index=1, files={D: biff()}, alias={H: D})
P = dict(files={D: biff(magic=b'BIFCV1.0')}, alias={H: D, K: C}, copied=biff(2, 1))
SETS = {'both-tables': {}, 'only-variable': dict(files={D: biff(3, 0)}), 'only-fixed': dict(files={D: biff(0, 2)}),
        'no-tables': dict(files={D: biff(0, 0)}), 'already-open': dict(open=1), 'no-name': dict(resname=None),
        'unresolved': dict(alias={}, files={H: biff()}), 'missing': dict(files={}),
        'short-header': dict(files={D: biff(cut=19)}), 'other-magic': dict(files={D: biff(magic=b'BAM V1  ')}),
        'other-version': dict(files={D: biff(magic=b'BIFFV2  ')}),
        'short-variable': dict(files={D: biff(cut=0x1A + 40)}), 'short-fixed': dict(files={D: biff(cut=0x1A + 60)}),
        'short-only-fixed': dict(files={D: biff(0, 2, cut=0x1A + 10)}),
        'cd-name': dict(resname=b'cd3\\two.bif', alias={'cd3\\two.bif': D}),
        'capital-cd': dict(resname=b'CD3\\two.bif', alias={'CD3\\two.bif': D}),
        'packed': P, 'packed-unresolved': dict(P, files={H: biff(magic=b'BIFCV1.0')}, alias={}, copied=None),
        'packed-no-table': dict(P, ready=0), 'packed-past': dict(P, index=9), 'packed-no-place': dict(P, setup=0),
        'packed-copy-fails': dict(P, copy=0), 'packed-not-there': dict(P, copied=None),
        'packed-short-copy': dict(P, copied=biff(cut=12))}
SETS = {k: dict(_B, **v) for k, v in SETS.items()}


def build(side, inp, pe, addrs, ctx):
    w = rm.World(side, pe, addrs, ctx, inp, STUBS)
    res = w.file(m_nIndex=inp['index'], m_bOpen=inp.get('open', 0))
    m = w.start([], this=res)
    w.show('file', res, 'CResFile', ('m_bOpen', 'm_pHeader', 'm_pVarEntries', 'm_pFixedEntries'))
    m.at_end.append(lambda: ['from cd', w.g.read(res + w.g.off('CResFile', 'field_38'), 'B')[0]])
    lo = res - rm.gm.HEAP
    m.heap_map = lambda off: rm.gm.SCRATCH - rm.gm.HEAP if lo <= off < lo + 0x80 else off
    return m
