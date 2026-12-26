"""0x78A0F0 CResFile::GetFileName(sResFileName): the archive's name out of the
key table without its folders or its last four characters."""
import res_model as rm

CASE = rm.case(0x78A0F0, '?GetFileName@CResFile@@QAEHAAVCString@@@Z', 'CResFile::GetFileName', 'u8', None)
SETS = {'one-folder': dict(index=0), 'two-folders': dict(index=1), 'no-folder': dict(index=2), 'short': dict(index=3),
        'last-index': dict(index=4), 'past': dict(index=-1), 'no-table': dict(index=0, ready=0)}
STUBS = CASE.pop('stubs_')


def build(side, inp, pe, addrs, ctx):
    w = rm.World(side, pe, addrs, ctx, inp, STUBS)
    res = w.file(m_nIndex=inp['index'] & 0xFFFFFFFF)
    out = w.g.string(b'before')
    m = w.start([out], this=res)
    m.at_end.append(lambda: ['name', w.lib.get(out)])
    return m
