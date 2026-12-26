"""0x789A20 CResFile::GetCachingRequirement(): how many bytes the archive
needs in the disk cache; 0 when in use, on the hard disk or in a data folder,
unresolved or missing, the packed size's header value for a BIFC."""
import struct

import res_model as rm

CASE = rm.case(0x789A20, '?GetCachingRequirement@CResFile@@QAEIXZ', 'CResFile::GetCachingRequirement', 'u32', None)
STUBS = CASE.pop('stubs_')
A = {'hd0\\two.bif': 'D:\\two.bif'}
BIFC = b'BIFCV1.0' + struct.pack('<I', 123456) + b'x' * 30
_B = dict(index=1, files={'D:\\two.bif': b'BIFFV1  ' + b'y' * 40}, alias=A)
SETS = {'plain': {}, 'packed': dict(files={'D:\\two.bif': BIFC}), 'packed-lower': dict(files={'D:\\two.bif': BIFC.lower()}),
        'short-packed': dict(files={'D:\\two.bif': BIFC[:11]}), 'just-header': dict(files={'D:\\two.bif': BIFC[:12]}),
        'in-use': dict(refs=1), 'no-folder': dict(cwd=0), 'no-name': dict(resname=None), 'hard-disk': dict(drive=1),
        'data-folder': dict(drive=0x200), 'high-drive': dict(drive=0x102), 'no-drive': dict(drive=0),
        'unresolved': dict(alias={}), 'missing': dict(files={}), 'no-table': dict(ready=0), 'past': dict(index=9)}
SETS = {k: dict(_B, **v) for k, v in SETS.items()}


def build(side, inp, pe, addrs, ctx):
    w = rm.World(side, pe, addrs, ctx, inp, STUBS)
    return w.start([], this=w.file(m_nIndex=inp['index'], m_nRefCount=inp.get('refs', 0)))
