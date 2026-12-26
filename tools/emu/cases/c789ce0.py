"""0x789CE0 CResFile::LoadCache(): copies the archive into the disk cache.
Not when in use or on the hard disk; one in a data folder is only counted; a
failed copy takes the count back.  Waits (SleepEx(5)) while the display updates."""
import res_model as rm

CASE = rm.case(0x789CE0, '?LoadCache@CResFile@@QAEHXZ', 'CResFile::LoadCache', 'u32', None)
STUBS = CASE.pop('stubs_')
_B = dict(index=1, alias={'hd0\\two.bif': 'D:\\two.bif'}, counts=1)
SETS = {'copied': {}, 'in-use': dict(refs=2), 'no-folder': dict(cwd=0), 'no-name': dict(resname=None),
        'hard-disk': dict(drive=1), 'data-folder': dict(drive=0x200), 'data-folder-busy': dict(drive=0x200, count=0),
        'both': dict(drive=0x201), 'unresolved': dict(alias={}), 'no-place': dict(setup=0), 'busy': dict(count=0),
        'copy-fails': dict(copy=0), 'copy-fails-two': dict(copy=0, counts=2), 'copy-fails-none': dict(copy=0, counts=0),
        'copy-fails-huge': dict(copy=0, counts=0xFFFFFFFF),
        'waits-display': dict(stale=1), 'waits-update': dict(sync=1), 'other-flag': dict(stale=2, sync=2),
        'no-table': dict(ready=0), 'past': dict(index=9)}
SETS = {k: dict(_B, **v) for k, v in SETS.items()}


def build(side, inp, pe, addrs, ctx):
    w = rm.World(side, pe, addrs, ctx, dict(inp, cache=dict(field_110=1)), STUBS)
    g = w.g
    for n, k in (('m_bInSynchronousUpdate', 'sync'), ('m_bDisplayStale', 'stale')):
        g.poke(rm.gm.CHITIN + g.off('CChitin', n), 'I', inp.get(k, 0))
    res = w.file(m_nIndex=inp['index'], m_nRefCount=inp.get('refs', 0), m_nCacheCount=inp['counts'])
    m = w.start([], this=res)
    w.show('file', res, 'CResFile', ('m_nCacheCount',))
    w.show('cache', w.cache, 'CResCache', ('field_110',))
    return m
