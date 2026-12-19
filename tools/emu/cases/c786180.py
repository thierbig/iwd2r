"""CDimm::FindFileInDirectoryList (exe 0x786180) - walk m_lDirectories
(+0x27C), build sDirName + node (operator+, per iteration), probe the
path, on first hit copy the node string into sFileName and return TRUE:
BOOL thiscall(const CString& sDirName, CString& sFileName).
exe 0x78619d-0x7861b3: default-ctor a local CString, then store
[0x8C1758] (exe empty-string global, never dereferenced afterwards).
m_lDirectories is a 28-byte CObList object at CDimm+0x278 (ours PDB;
exe agrees -- the head pointer sits at object+4 = 0x27C after the
vptr).  0x7861b7: esi = [esi+0x27C] head.  Loop 0x7861ca: push esi+8 (node's
embedded CString); lea ecx,[esp+0x10]; call 0x7FCD07 (operator=, local
<- node).  0x7861d7-0x7861e2: push ebp (sDirName); push the local; lea
eax = sret; call 0x7FCDFD (cdecl operator+(sret, a, b)).  0x7861e7:
eax = [eax] (concat data ptr = path).  0x7861e9-0x7861f5: push 0; push
path; lea ecx = CFileFind local; call 0x7E67E7 (CFileFind::FindFile
thiscall).  test edi,edi -> hit arm 0x786249: push the local; ecx =
[esp+0x40] = &sFileName; call 0x7FCD07 (sFileName <- local); dtors
0x7FCC1A / 0x7E6761; ret 1.  Advance 0x78620e: esi = [esi] (node+0
next).  Fail arm 0x786214: dtors, xor eax,eax; ret 8.
ours ?FindFileInDirectoryList@CDimm@@QAEHABVCString@@AAV2@@Z,
src/CDimm.cpp:1316 (arm-for-arm; head 0x4b711d mov edi,[esi+0x27C],
same offset).  Ours inlines CFileFind::FindFile at 0x4b7182-0x4b7286
(FindFirstFileA wrapper 0x8a2eb0 via thunk 0x4176f7, cmp eax,-1 miss
sentinel, inline ReverseFind separator scan over the concat blob
0x4b71dc-0x4b7202, CString::Left, operator= into the CFileFind path
member) where the exe keeps it inside 0x7E67E7.

Fixture: this = CDimm blob in the compared blk band, node chain planted
off this+0x278 (head ptr at this+0x27C; node+0 = next, node+8 =
embedded CString {data ptr});
node-string blobs and the sDirName CString blob planted identically
both sides.  sFileName arg blob starts zeroed.

Waivers (all listing-verified):
1. exe-side helpers 0x7FCDFD (operator+) / 0x7FCD07 (operator=) /
   0x7E6724 (CString ctor) / 0x7E67E7 (CFileFind::FindFile) / 0x7E6761
   + 0x7FCC1A (cleanup dtors) are internal (non-IAT; first bytes
   b8/56/b8/55/b8/56 verified, no E9 thunks) -- identity by call shape;
   hooked symmetric-by-name with ours' map symbols.
2. Only CString::operator+ enters the compared call list: one call per
   iteration on BOTH sides (exe 0x7861e2, ours 0x4b7158), so the
   compared per-set call count pins the walk length; args are masked
   (all stack addresses, token-equal) and ret 'arg0' + rets_writes
   materialize the concat {data = concat blob} identically.
3. operator= is inline_ok on BOTH sides: exe fires one per iteration,
   ours two (the inlined FindFile adds a Left + operator= pair at
   0x4b7208-0x4b7246), so counts diverge by construction.  The
   sFileName out-observable is carried by the stub's ecx-relative store
   (0, 4, <hit-node data ptr>): it lands in the compared sFileName arg
   band only on the hit path -- exe 0x786252 (this = [esp+0x40] =
   &sFileName) and ours 0x4b7339-0x4b7346 (this = [ebp-0x2B8] =
   &sFileName); loop copies target stack locals on both sides and are
   dropped.
4. FindFile probe is inline_ok per side with per-set ret scripts: exe
   CFileFind::FindFile BOOL 0/1 (test edi,edi @0x7861fe), ours
   FindFirstFileA wrapper INVALID_HANDLE -1 / handle (cmp eax,-1
   @0x4b71c6) -- different sentinels by ABI, same script shape; ours'
   CString(const char*) ctor stub is an action='store_this' member
   planter (machine.py) planting the pattern temp's data ptr
   ([ebp-0x29C] = concat blob) so the pushed path arg at 0x4b71b2 and
   the inline GetLength header read at 0x4b71e7 mov edi,[eax-8] see the
   real blob; ours' function-end/loop-head FindClose (Close()'s
   conditional free, thunk 0x404034 -> 0x8a2e70 = the FindClose map VA,
   fires once per hit set) is the same inline_ok FindClose stub; ours
   memset import is a fill action; ours @__security_check_cookie
   inline_ok keep_eax.
"""
import struct
from pathlib import Path

CASE = {
    'name': 'CDimm::FindFileInDirectoryList',
    'short': 'CDimm::FindFileInDirectoryList',
    'exe': 0x786180,
    'ours': ('map', '?FindFileInDirectoryList@CDimm@@QAEHABVCString@@AAV2@@Z'),
    'convention': 'thiscall', 'this_class': 'CDimm', 'this_size': 0x2A8,
    'members': ('m_lDirectories',),
    'field_mapped': False,
    'extra': {
        'opadd_orig': 0x7FCDFD,    # operator+(sret, const CString&, const CString&)
        'opadd_ours': ('map', '??H@YA?AVCString@@ABV0@0@Z'),
        'opas_orig': 0x7FCD07,     # CString::operator=(const CString&)
        'opas_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'ctorbd_orig': 0x7E6724,   # local CString ctor (see docstring)
        'ctorbd_ours': ('map', '??0CString@@QAE@PBD@Z'),
        'ffind_orig': 0x7E67E7,    # CFileFind::FindFile(this, path, 0)
        'ffind_ours': ('map', '?FindFirstFileA@@YAPAXPBDPAUWIN32_FIND_DATAA@@@Z'),
        'fcls_orig': 0x7E6761,     # cleanup dtor 1
        'fcls_ours': ('map', '?FindClose@@YAHPAX@Z'),
        'dt1_orig': 0x7FCC1A,      # cleanup dtor 2
        'dt1_ours': ('map', '??1CString@@QAE@XZ'),
        'left_ours': ('map', '?Left@CString@@QBE?AV1@H@Z'),
        'msetiat_ours': ('import', 'memset'),
        'secchk_ours': ('map', '@__security_check_cookie@4'),
    },
    'returns': 'u32',
}

# nodes = chain length; hit = 1-based node that matches (0 = miss)
SETS = {
    'empty-list': dict(nodes=0),
    'hit-first': dict(nodes=2, hit=1),
    'hit-second': dict(nodes=2, hit=2),
    'miss-both': dict(nodes=2),
    'hit-third-of-3': dict(nodes=3, hit=3),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_PTR, BLK_LO, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    a = lambda n: addrs[n + ('_ours' if side == 'ours' else '_orig')]
    pdb = Path(pe.path).with_suffix('.pdb')

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    sdir = blk_alloc(0x10)
    sfname = blk_alloc(0x10)
    m = Machine(side, pe, addrs[side], CASE['convention'], this, size,
                [('sDirName', sdir, 0x10, 'ref'),
                 ('sFileName', sfname, 0x10, 'ref')])

    if side == 'ours':
        import layout
        di = layout.our_offsets(pdb, 'CDimm')
        off_ldir = di['m_lDirectories'][0]      # list object (CObList)
        # head pointer = object+4 (vptr at object+0); listing-verified:
        # exe 0x7861b7 mov esi,[esi+0x27C], ours 0x4b711d mov
        # edi,[esi+0x27C] -- same
        assert off_ldir == 0x278
        off_head = off_ldir + 4
        assert off_head == 0x27C
    else:
        off_head = 0x27C

    # sDirName CString {data = "DIRA\NAME"}; the concat blob the operator+
    # stub materializes; header = [len, alloc] at data-8/data-4
    hdr = lambda s: struct.pack('<II', len(s), 0x100) + s + b'\0'
    concat = blk_alloc(0x40)
    m.uc.mem_write(concat, hdr(b'DIRA\\NAME\\NODE_1'))
    CONCAT = concat + 8
    ds = blk_alloc(0x20)
    m.uc.mem_write(sdir, pack('<I', ds + 8))
    m.uc.mem_write(ds, hdr(b'DIRA\\NAME'))

    # node chain: node+0 = next, node+8 = embedded CString {data ptr}
    nnodes = inp.get('nodes', 0)
    hit = inp.get('hit', 0)
    strdata = []
    prev = None
    for i in range(nnodes):
        node = blk_alloc(0x10)
        sb = blk_alloc(0x20)
        m.uc.mem_write(sb, hdr(b'NODE_%d' % (i + 1)))
        strdata.append(sb + 8)
        if prev is None:
            m.uc.mem_write(this + off_head, pack('<I', node))
        else:
            m.uc.mem_write(prev, pack('<I', node))
        m.uc.mem_write(node + 8, pack('<I', sb + 8))
        prev = node
    if prev is not None:
        m.uc.mem_write(prev, pack('<I', 0))
    else:
        m.uc.mem_write(this + off_head, pack('<I', 0))
    hitval = strdata[hit - 1] if hit else 0

    # per-set probe scripts: exe BOOL vs ours INVALID_HANDLE/handle
    hit1 = 0x1004A100
    if hit:
        exe_rets = [0] * (hit - 1) + [1]
        ours_rets = [0xFFFFFFFF] * (hit - 1) + [hit1]
    else:
        exe_rets = [0] * max(nnodes, 1)
        ours_rets = [0xFFFFFFFF] * max(nnodes, 1)

    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

    # COMPARED: one operator+ per iteration on both sides (walk length)
    stub('CString::operator+', a('opadd'), 'cdecl', 3, 12,
         arg_masks=[0, 0, 0], ret='arg0',
         rets_writes=[[(0, [CONCAT])]] * 3)
    # inline_ok: see waiver 3 -- operator= counts diverge by construction
    stub('CString::operator=', a('opas'), 'thiscall', 1, 4,
         inline_ok=True, ret='ecx', stores=[(0, 4, hitval)])
    if side == 'ours':
        # action 'store_this' (machine.py) is what applies stores: plant
        # the pattern temp's data ptr ([ebp-0x29C] = concat blob) so the
        # pushed path arg at 0x4b71b2 push [ebp-0x29C] and the inline
        # GetLength header read at 0x4b71e7 mov edi,[eax-8] see the real
        # blob planted in setup.
        stub('CString::CString(const char*)', a('ctorbd'), 'thiscall',
             1, 4, inline_ok=True, ret='ecx', action='store_this',
             stores=[(0, 4, CONCAT)])
        stub('CString::Left', a('left'), 'thiscall', 2, 8,
             inline_ok=True, ret='arg0',
             rets_writes=[[(0, [CONCAT])]] * 3)
        stub('CFileFind::FindFile', a('ffind'), 'cdecl', 2, 8,
             inline_ok=True, rets=ours_rets, default={'ret': 0xFFFFFFFF})
        stub('FindClose', a('fcls'), 'cdecl', 1, 0, inline_ok=True,
             default={'ret': 1})
        stub('CString::~CString', a('dt1'), 'thiscall', 0, 0,
             inline_ok=True, default={'ret': 0})
        stub('msetiat', a('msetiat'), 'cdecl', 3, 0, kind='iat',
             action='fill', inline_ok=True, default={'ret': 0})
        stub('@__security_check_cookie@4', a('secchk'), 'cdecl', 0, 0,
             inline_ok=True, keep_eax=True)
    else:
        # default ctor: lea ecx,[esp+0x10]; call 0x7e6724 -- NO pushes
        # (0x78619d-0x7861a1), so 0 stack args
        stub('CString::CString()', a('ctorbd'), 'thiscall', 0, 0,
             inline_ok=True, ret='ecx')
        stub('CFileFind::FindFile', a('ffind'), 'thiscall', 2, 8,
             inline_ok=True, rets=exe_rets, default={'ret': 0})
        stub('CFileFind::~CFileFind', a('fcls'), 'thiscall', 0, 0,
             inline_ok=True, default={'ret': 0})
        stub('CString::~CString', a('dt1'), 'thiscall', 0, 0,
             inline_ok=True, default={'ret': 0})
    return m
