"""0x40A3E0 CAIIdList::~CAIIdList -- differential emu case.

Six empty-list / base-teardown sets.  The node-walk arm is cut: with a
non-empty list the exe walks FreeNode chains and frees CAIId nodes via
the Plex model (chaining freed nodes onto m_pNodeFree), while ours
deletes each node with the sized delete -- the documented per-node vs
Plex representation difference (compat/mfc_list.h), so only the
empty-list shape is in scope; planting a fake exe m_pNodeFree chain to
force equality would step around that known difference.

Stubs:
- 'CString::~CString' symmetric CHECKED pair (exe 0x7FCC1A, ours
  ??1CString@@QAE@XZ behind its IC thunk): fires once per set on
  m_fileName.  The receiver is a lea (this+0x14 both sides), so the
  calls lane proves both sides destroy the member at the same offset.
  The real bodies cannot run over the fixture: the exe's dtor compares
  the m_pchData slot against its static-empty value and would
  InterlockedDecrement 0xFFFFFFF4, and ours' Release() would free
  Header() = the same bogus pointer (compat IsShared() is a pointer
  compare, not nRefs).  On a zeroed member both real bodies are
  semantically no-ops, so the seam stubs both sides under one name
  (machine.py assign_ecx precedent) instead of faking string states.
- frees: exe-only unsized 'operator delete(void*)' 0x7FC984 vs
  ours-only unsized 'operator delete[](void*)' (??_V@YAXPAX@Z behind
  its IC thunk) -- different names so the shapes never compare
  (c406110 pattern), inline_ok both.  Note the exe frees the
  m_pIdArray array through the same unsized delete as the CAIId nodes
  (0x40a44c and 0x40a42c both call 0x7FC984): the exe compiled
  `delete m_pIdArray` without brackets, benign for this POD pointer
  array, while ours correctly uses delete[]; never compared.
- exe-only inline_ok no-ops for CPtrList::RemoveAll (0x7FB278) and
  ~CPtrList (0x7FB298): ours inlines both bodies into the dtor, so a
  checked exe call with no ours counterpart would diff the calls lane;
  ours' real head/tail/count zero-stores stay recorded, exe's planted
  zeros never move -- final state equal.
- 'CRes::CancelRequest' and 'CDimm::ReleaseResObject' symmetric CHECKED
  pairs: both sides reach the real functions through jump thunks, so
  receivers/args compare (pRes planted as a blk on both sides;
  ReleaseResObject's receiver is g_pChitin+0x542 computed by both
  bodies -- +0x542 verified in both disassemblies).
- g_pChitin globals planted with a blk so the receiver derefs resolve;
  global reads are not compared (waiver 4).
"""
import struct
from pathlib import Path

EXE_BLOADING, EXE_PRES, EXE_CRESREF = 0x4, 0x8, 0xC
EXE_FILENAME = 0x14
EXE_HEAD, EXE_COUNT, EXE_NFREE, EXE_PBLOCKS, EXE_NBLOCKSIZE = \
    0x1C, 0x24, 0x28, 0x2C, 0x30
EXE_FASTER, EXE_PIDARRAY = 0x34, 0x38

CASE = {
    'name': 'CAIIdList::~CAIIdList',
    'short': 'CAIIdList dtor',
    'exe': 0x40A3E0,
    'ours': ('map', '??1CAIIdList@@UAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CAIIdList',
    'this_size': 0x40,
    'members': ('m_fileName', 'm_idList', 'm_faster', 'm_pIdArray',
                'm_nArray'),
    'field_mapped': False,
    'extra': {
        'cst_orig': 0x7FCC1A,
        'cst_ours': ('map', '??1CString@@QAE@XZ'),
        'del_orig': 0x7FC984,
        'del_ours': ('map', '??_V@YAXPAX@Z'),
        'rm_orig': 0x7FB278,
        'vp_orig': 0x7FB298,
        'cr_orig': 0x77E370,
        'cr_ours': ('map', '?CancelRequest@CRes@@QAEHXZ'),
        'ro_orig': 0x787CE0,
        'ro_ours': ('map', '?ReleaseResObject@CDimm@@QAEXPAVCRes@@@Z'),
        'gch_orig': 0x8CF6D8,
        'gch_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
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
    parr = blk_alloc(0x10)      # m_pIdArray target for the faster sets
    gch = blk_alloc(0x1000)     # g_pChitin plant; receiver = gch + 0x542
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])

    # field offsets: exe literals / live build-PDB offsets
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        off = layout.our_offsets(pdb, 'CAIIdList')

        def rel(name):
            return off[name][0]

        def nrel(name):
            return layout.nested_offset(pdb, 'CAIIdList', ('m_idList', name))
    else:
        _flat = dict(bLoading=EXE_BLOADING, pRes=EXE_PRES,
                     cResRef=EXE_CRESREF, m_fileName=EXE_FILENAME,
                     m_faster=EXE_FASTER, m_pIdArray=EXE_PIDARRAY)
        _list = dict(m_pNodeHead=EXE_HEAD, m_pNodeTail=EXE_HEAD + 4,
                     m_nCount=EXE_COUNT, m_pNodeFree=EXE_NFREE,
                     m_pBlocks=EXE_PBLOCKS, m_nBlockSize=EXE_NBLOCKSIZE)

        def rel(name):
            return _flat[name]

        def nrel(name):
            return _list[name]

    # 0xAA seed, then real-shaped fields: CString slot, every m_idList
    # field and m_pIdArray zero, so ours' real inlined head/tail/count
    # teardown stores land on zeros and the exe's Plex teardown (kept
    # out by the no-op seam) has nothing to walk either way.
    m.set_this(0, pack('<I', 0xAAAAAAAA) * (CASE['this_size'] // 4))
    for name in ('m_fileName', 'm_pIdArray'):
        m.uc.mem_write(this + rel(name), pack('<I', 0))
    for name in ('m_pNodeHead', 'm_pNodeTail', 'm_nCount', 'm_pNodeFree',
                 'm_pBlocks', 'm_nBlockSize'):
        m.uc.mem_write(this + nrel(name), pack('<I', 0))
    m.uc.mem_write(this + rel('m_pIdArray'),
                   pack('<I', parr if inp['arr'] else 0))

    # base fields per set: bLoading / pRes / cResRef (8 bytes)
    m.uc.mem_write(this + rel('bLoading'), pack('<I', inp['loading']))
    m.uc.mem_write(this + rel('pRes'), pack('<I', pres if inp['pres'] else 0))
    m.uc.mem_write(this + rel('cResRef'), inp['resref'])

    # g_pChitin: both bodies deref their own global to build the
    # ReleaseResObject receiver
    m.uc.mem_write(addrs['gch_' + side], pack('<I', gch))

    # ~CString seam: symmetric, fires once per set on m_fileName
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['cst_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})

    if side == 'orig':
        m.add_stub({'name': 'operator delete(void*)', 'kind': 'code',
                    'addr': addrs['del_orig'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': 0}})
        # exe-only list teardown (ours inlines both); no-op stubs keep
        # the calls lane clean
        m.add_stub({'name': 'CPtrList::RemoveAll', 'kind': 'code',
                    'addr': addrs['rm_orig'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': 0}})
        m.add_stub({'name': 'CPtrList::~CPtrList', 'kind': 'code',
                    'addr': addrs['vp_orig'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': 0}})
    else:
        m.add_stub({'name': 'operator delete(void*,size_t)', 'kind': 'code',
                    'addr': addrs['del_ours'], 'conv': 'cdecl',
                    'nargs': 2, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': 0}})

    # resource teardown: symmetric checked pairs
    m.add_stub({'name': 'CRes::CancelRequest', 'kind': 'code',
                'addr': addrs['cr_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CDimm::ReleaseResObject', 'kind': 'code',
                'addr': addrs['ro_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'arg_masks': [None, None],
                'default': {'ret': 0}})
    return m


B = dict(loading=0, pres=False, faster=0, arr=False, resref=b'\0' * 8)

SETS = {
    # clean teardown: nothing loaded, no faster array, empty ref
    'clean': dict(B),
    # faster: the delete seams fire on the planted m_pIdArray (both
    # sides, each through its own sized/unsized shape)
    'faster-arr': dict(B, faster=1, arr=True),
    # faster with NULL array: delete(NULL) edge
    'faster-null': dict(B, faster=1),
    # mid-load: bLoading set, pRes live, ref non-empty -- CancelRequest
    # + bLoading=0 + ReleaseResObject + pRes=0
    'load': dict(B, loading=1, pres=True, resref=b'AR0001\0\0'),
    # finished load: bLoading clear but pRes live -- ReleaseResObject +
    # pRes=0 only
    'noload': dict(B, pres=True, resref=b'AR0001\0\0'),
    # ref equals "": the CResRef compare short-circuits to the pRes=0
    # store with neither seam firing (pRes=0 is stored on both paths)
    'noref': dict(B, loading=1, pres=True),
}
