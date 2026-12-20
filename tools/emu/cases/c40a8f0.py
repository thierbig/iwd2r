"""0x40A8F0 CAIIdList::LoadList(CResRef, BOOL) -- differential emu case.

The exe body is CAIIdList's CResHelper<CAIIdList, 1008>::SetResRef
inlined plus the LoadList(BOOL) tail (see src/CAIIdList.cpp:139, ours
calls the template out of line -- same logic, src/CRes.h).  Sets cover
the whole guard lattice: id==cResRef early-out, the pRes/cResRef!=""/
bLoading guard order (CancelRequest fires only when all three hold),
the id=="" clear arm, the GetResObject-fails arm and the success arm
(pRes/bLoading/Request/cResRef=id stores).

Stubs (all symmetric CHECKED pairs -- both sides reach the real
functions through jump thunks, so receivers/args compare):
- 'CRes::CancelRequest' (exe 0x77E370, ours ?CancelRequest@CRes@@QAEHXZ):
  receiver is the planted pRes blk.
- 'CDimm::GetResObject' (exe 0x786DF0, ours ?GetResObject@CDimm@@
  QAEPAVCRes@@ABVCResRef@@GH@Z): receiver g_pChitin+0x542 computed by
  both bodies; arg1 is &id -- the exe inlines SetResRef so its &id is
  the entry arg area while ours points into SetResRef's own frame, so
  the raw stack addresses cannot match and arg_cstr compares the
  pointed-to ref bytes instead (same ref passed, honest); nType is a
  ushort param, ours' codegen leaves upper-bit garbage, masked 0xFFFF
  (exe pushes clean 0x3f0 = 1008); bWarning full-width.  Per-set rets
  (c405f60 pattern): the 'success' set rets the planted res blk, every
  other set falls to default ret 0 -- that ret flip is what drives the
  success/fail branch.
- 'CRes::Request' (exe 0x77E610, ours ?Request@CRes@@QAEHXZ): fires
  only on the success arm; receiver is the GetResObject result.
- 'CAIIdList::LoadList(BOOL)' tail (exe 0x40A4D0, ours
  ?LoadList@CAIIdList@@QAEXH@Z): faster passthrough, flipped 1 in the
  'fail' set to prove the arg lane compares.
- g_pChitin globals planted with a blk so the receiver derefs resolve;
  global reads are not compared (waiver 4).

CResRef operator= parity checked by hand: exe 0x78AD40 zero-fills all
eight bytes then copies until NUL, ours does the same memset+loop
(src/CResRef.cpp:186); refs are uppercase so the uppercasing is a
no-op on both sides.  No CString seams -- CResRef is a plain 8-byte
RESREF with no dtor.
"""
import struct
from pathlib import Path

EXE_BLOADING, EXE_PRES, EXE_CRESREF = 0x4, 0x8, 0xC

CASE = {
    'name': 'CAIIdList::LoadList(CResRef,BOOL)',
    'short': 'CAIIdList LoadList resref',
    'exe': 0x40A8F0,
    'ours': ('map', '?LoadList@CAIIdList@@QAEXVCResRef@@H@Z'),
    'convention': 'thiscall',
    'this_class': 'CAIIdList',
    'this_size': 0x40,
    # bLoading/pRes/cResRef live in the CResHelper base -- not listed
    # here (machine validates members against the class layout), the
    # build() lookups use the flattened our_offsets map like row 8
    'members': ('m_fileName', 'm_idList', 'm_faster', 'm_pIdArray',
                'm_nArray'),
    'field_mapped': False,
    'extra': {
        'gch_orig': 0x8CF6D8,
        'gch_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'cr_orig': 0x77E370,
        'cr_ours': ('map', '?CancelRequest@CRes@@QAEHXZ'),
        'gro_orig': 0x786DF0,
        'gro_ours': ('map', '?GetResObject@CDimm@@QAEPAVCRes@@ABVCResRef@@GH@Z'),
        'req_orig': 0x77E610,
        'req_ours': ('map', '?Request@CRes@@QAEHXZ'),
        'lll_orig': 0x40A4D0,
        'lll_ours': ('map', '?LoadList@CAIIdList@@QAEXH@Z'),
    },
    'vptr_norm': True,
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    # deterministic blobs, identical addresses both sides
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    pres = blk_alloc(0x40)      # the CRes object pRes points at
    res2 = blk_alloc(0x40)      # the GetResObject result in 'success'
    gch = blk_alloc(0x1000)     # g_pChitin plant; receiver = gch + 0x542
    id_lo, id_hi = struct.unpack('<II', inp['id'])
    # stack args: the by-value CResRef (two dwords) + BOOL faster, each
    # as a 4-byte 'val' block; arg_blocks push in reverse so this list
    # order puts id_lo at [esp+4]
    idlo, idhi, fblk = blk_alloc(4), blk_alloc(4), blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('id', idlo, 4, 'val'),
                 ('id+4', idhi, 4, 'val'),
                 ('faster', fblk, 4, 'val')])
    m.uc.mem_write(idlo, pack('<I', id_lo))
    m.uc.mem_write(idhi, pack('<I', id_hi))
    m.uc.mem_write(fblk, pack('<I', inp['faster']))

    # field offsets: exe literals / live build-PDB offsets
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        off = layout.our_offsets(pdb, 'CAIIdList')

        def rel(name):
            return off[name][0]
    else:
        _flat = dict(bLoading=EXE_BLOADING, pRes=EXE_PRES,
                     cResRef=EXE_CRESREF)

        def rel(name):
            return _flat[name]

    # 0xAA seed, then the three CResHelper fields per set
    m.set_this(0, pack('<I', 0xAAAAAAAA) * (CASE['this_size'] // 4))
    m.uc.mem_write(this + rel('bLoading'), pack('<I', inp['loading']))
    m.uc.mem_write(this + rel('pRes'),
                   pack('<I', pres if inp['pres'] else 0))
    m.uc.mem_write(this + rel('cResRef'), inp['cref'])

    # g_pChitin: both bodies deref their own global to build the
    # GetResObject receiver
    m.uc.mem_write(addrs['gch_' + side], pack('<I', gch))

    m.add_stub({'name': 'CRes::CancelRequest', 'kind': 'code',
                'addr': addrs['cr_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})

    gro = {'name': 'CDimm::GetResObject', 'kind': 'code',
           'addr': addrs['gro_' + side], 'conv': 'thiscall',
           'nargs': 3, 'pop': 12,
           'arg_masks': [None, None, 0xFFFF, None],
           'arg_cstr': [None, True, None, None],
           'default': {'ret': 0}}
    if inp['success']:
        # per-set rets: only the success set gets a live CRes back
        gro['rets'] = [res2]
    m.add_stub(gro)

    m.add_stub({'name': 'CRes::Request', 'kind': 'code',
                'addr': addrs['req_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CAIIdList::LoadList(BOOL)', 'kind': 'code',
                'addr': addrs['lll_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'arg_masks': [None, None],
                'default': {'ret': 0}})
    return m


R1 = b'AR0001\0\0'
R2 = b'AR0002\0\0'
E = b'\0' * 8

B = dict(loading=0, pres=False, faster=0, success=False, cref=E, id=E)

SETS = {
    # id == cResRef: the two-dword compare early-outs, nothing fires
    'same': dict(B, cref=R1, id=R1),
    # mid-load swap: all three guards hold -> CancelRequest, then
    # id=="" clear arm (pRes=0, cResRef="")
    'empty': dict(B, loading=1, pres=True, cref=R1),
    # guards fail (pRes=0, bLoading=0) but id=="" still clears
    'clear': dict(B),
    # request fails: CancelRequest + GetResObject -> 0 -> pRes=0,
    # cResRef=""; faster=1 flips the tail-stub arg
    'fail': dict(B, loading=1, pres=True, cref=R1, id=R2, faster=1),
    # same fail with bLoading=0: the CancelRequest guard must NOT fire
    'fail-ng': dict(B, pres=True, cref=R1, id=R2),
    # request succeeds: GetResObject -> planted res, pRes/bLoading=1
    # stores, CRes::Request fires, cResRef=id
    'success': dict(B, loading=1, pres=True, cref=R1, id=R2,
                    success=True),
}
