"""Differential emu case: CGameAnimationType84EEB8::SetAnimation (orig 0x55DBD0).

Sets m_g1VidCell's res to szAnimation and picks the BAM sequence:
CString temp -> CResRef temp -> the vidcell SetResRef dance -> m_header
dance -> m_bCacheHeader + m_bDoubleSize tail -> random-sequence pick ->
SequenceSet/FrameSet -> m_sAnimation assign.

The exe INLINES the whole CVidCell::SetResRef dance at 0x55dbe5..0x55dd1b
(op== 0x40f940 vs vidcell cResRef, cancel arm op!= 0x78ab40 + bLoading +
CancelRequest 0x77e370, empty arm op== 0x78abb0 -> pRes=0 + plain op=
0x78ad40, else GetResObject 0x786df0 (receiver [0x8cf6d8]+0x542, args ref,
0x3e8, 1) -> NULL-arm op= / else pRes=[eax] + bLoading=1 + Request
0x77e610 + op= 0x78ac30; join: m_header.SetResRef 0x442990 (ref, 1, 0),
[pRes+0x7E] = op==(m_header.cResRef, empty), m_bDoubleSize=0).  Ours calls
the REAL CVidCell::SetResRef 0x81f4b0 which runs the same dance out of
line (CResHelper<CResCell,1000>::SetResRef, src/CRes.h:85, then
m_header.SetResRef, then pRes->m_bCacheHeader = m_header.GetResRef() ==
"" and m_bDoubleSize = bDoubleSize -- src/CVidCell.cpp:4426; SetAnimation
passes FALSE,TRUE,TRUE).  Same leaves on both paths, so the leaves are
STUBBED under shared names (exe at its inlined call sites, ours inside
real SetResRef) and everything between runs real: CResRef ctor 0x78a970 /
ours 0x6ebc40, all CResRef ops, m_header.SetResRef (exe 0x442990 REAL;
ours the CResHelper<CResCellHeader,1100> template real) -- both m_header
dances land their own GetResObject call (ref, 0x44c, 0) on the same stub
in the same order, and the stub's per-build ret fills both pRes fields.
GetResObject is never dereferenced: g_pChitin is 0 in the zeroed image,
exe receiver [0x8cf6d8]+0x542 and ours g_pChitin+cDimm are garbage values
(masked arg 0).

Fixture: this_size 0x610; ONE constant layout shift (ours = exe - 6 in
the live build; header comments 0x406/0x5E2/0x5E7/0x5F6 are the exe
literals and stay the planting source, asserted live in build()); vidcell
internals 0xA4/0xA8/0xAC/0xB4/0xBC/0xD6 identical both sides (asserted
live from the build PDB).
Plant per set: vidcell cResRef (8 chars), pRes -> a fakeres block (>=0x82
bytes: the exe writes [pRes+0x7E] dword), bLoading, m_bDoubleSize witness,
m_currentBamSequence witness, m_bRandomSequence.  m_sAnimation: exe TString
planted with a refcount-1 buffer (m_pData -> buf+1, [buf]=1 refcount,
m_nAlloc 0x20) so the inline assign takes the in-place copy path (empty
name takes the refcount-dec + Tidy(0) release path); ours' std::string
stays zeroed (SSO).  The strings lane compares CONTENT and masks the
representation writes (exe m_pData/m_nLen/m_nAlloc + backing block, ours
SSO/heap) -- a >15-char name makes ours grow to the heap while the exe
copies in place; the lane drops ours' extra heap block.

Stub notes: rand = exe _rand 0x7e8160 / ours iwd2r_rand (cdecl, ret
scripted); GetNumberSequences ret scripted (exe ands 0xff); allocators
c572830-verbatim (exe VC6 CoW through new[]/delete[], ours scalar new/
delete + IAT memcpy).  VC6 temp machinery (c4876e0 waiver 2 form):
CString_Construct 0x7fcc88 and CString_Destruct 0x7fcc1a are no-write
inline_ok exe-only stubs -- running them real hits unbound KERNEL32
slots (lstrlenA [0x84713c] / InterlockedDecrement [0x847140]) and the
alloc helper's SEH prolog.  Instead the temp CString at entry_esp-0x20
is PRE-PLANTED (CStringData header before the bytes: nRefs 1, length,
alloc 0x20, then name+NUL; the CString object = {data, len, 0x20}), so
the CResRef ctor 0x78a970 -> worker 0x78acc0 runs REAL on planted state:
it reads ONLY [CString] (m_pData) and the length at [m_pData-8], copies
min(len,8) bytes, uppercases 0x61-0x7a over the first min(len,8), and
writes the 8 bytes into the ctor's shadow out-param.  The exe's SEH frame
(0x81e9f8 handler) is dropped from the diff by default; ours has none.
"""

import struct

EXE_GRES = 0x786DF0     # CDimm::GetResObject (orig)
EXE_REQ = 0x77E610      # CRes::Request (orig)
EXE_CANCEL = 0x77E370   # CRes::CancelRequest (orig)
EXE_GNS = 0x7ADF40      # CVidCell::GetNumberSequences (orig)
EXE_SEQSET = 0x7AE290   # CVidCell::SequenceSet (orig)
EXE_FRAMESET = 0x7ADFF0  # CVidCell::FrameSet (orig)
EXE_RAND = 0x7E8160     # _rand (orig, cdecl)
EXE_CSTR_CTOR = 0x7FCC88  # CString ctor (LPCSTR) (orig, stubbed no-op)
EXE_CSTR_DTOR = 0x7FCC1A  # ~CString (orig, stubbed no-op)

# exe-side vidcell internals (listing: edi = this+0x406)
EXE_VC = 0x406          # m_g1VidCell
EXE_BLOADING = 0xA4
EXE_PRES = 0xA8
EXE_CRESREF = 0xAC
EXE_HEADER = 0xB4       # m_header (CResHelper<CResCellHeader,1100>)
EXE_DBL = 0xD6          # m_bDoubleSize
EXE_SEQ = 0x5E2         # m_currentBamSequence (WORD)
EXE_RND = 0x5E7         # m_bRandomSequence
EXE_SDATA = 0x5FA       # m_sAnimation.m_pData (TString object 0x5F6)
FAKERES_SZ = 0x90       # >= 0x82: [pRes+0x7E] m_bCacheHeader dword write

EMPTY_CONST = 0x8C5CF8  # exe empty-CResRef const (op= args; real code reads it)

# default input: fresh demand, deterministic pick, double-size witness set
W = dict(anim='CHAFB01', cur='', pres=0, loading=0, rand_seq=0,
         gns=7, randv=3, seq0=5, dbl=1, gres=1)

CASE = {
    'name': 'CGameAnimationType84EEB8::SetAnimation',
    'short': 'set animation: vidcell SetResRef dance (same-name early-out, '
             'cancel arm, empty arm, GetResObject demand with NULL arm) + '
             'm_header dance + [pRes+0x7E] bCacheHeader + m_bDoubleSize=0 '
             '+ random sequence pick + SequenceSet/FrameSet + m_sAnimation',
    'exe': 0x55DBD0,
    'ours': ('map', '?SetAnimation@CGameAnimationType84EEB8@@QAEXPBD@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameAnimationType84EEB8',
    'this_size': 0x610,
    'members': ('m_g1VidCell', 'm_currentBamSequence', 'm_bRandomSequence',
                'm_sAnimation'),
    'field_mapped': True,
    # string lane: m_sAnimation, exe TString m_pData (member 0x5F6 + 4);
    # ours patched LIVE in build() from the build PDB
    'strings': [{'orig': EXE_SDATA, 'ours': EXE_SDATA}],
    'extra': {
        'gres_orig': EXE_GRES,
        'gres_ours': ('map', '?GetResObject@CDimm@@QAEPAVCRes@@ABVCResRef@@GH@Z'),
        'req_orig': EXE_REQ,
        'req_ours': ('map', '?Request@CRes@@QAEHXZ'),
        'cancel_orig': EXE_CANCEL,
        'cancel_ours': ('map', '?CancelRequest@CRes@@QAEHXZ'),
        'gns_orig': EXE_GNS,
        'gns_ours': ('map', '?GetNumberSequences@CVidCell@@QAEFE@Z'),
        'seqset_orig': EXE_SEQSET,
        'seqset_ours': ('map', '?SequenceSet@CVidCell@@QAEHF@Z'),
        'frameset_orig': EXE_FRAMESET,
        'frameset_ours': ('map', '?FrameSet@CVidCell@@QAEHF@Z'),
        'rand_orig': EXE_RAND,
        'rand_ours': ('map', '?iwd2r_rand@@YAHXZ'),
        'new_orig': 0x7FC95B, 'delete_orig': 0x7FC984,
        'new_ours': ('map', '??2@YAPAXI@Z'),
        'delete_ours': ('map', '??3@YAXPAX@Z'),
        'memcpy_ours': ('import', 'memcpy'),
        'memmove_ours': ('import', 'memmove'),
        'malloc_ours': ('import', 'malloc'),
        'free_ours': ('import', 'free'),
    },
    'returns': 'void',
}

SETS = {
    # vidcell cResRef already names the request: op== early-out, zero dance
    # calls; join still runs the m_header dance + tail + sequence pick
    'same-name-early-out': dict(W, cur='CHAFB01', pres=1, loading=1),
    # fresh demand: empty current -> GetResObject -> fakeres -> Request +
    # bLoading=1 + cResRef; m_header dance lands the second GetResObject
    'fresh-demand-success': dict(W),
    # GetResObject refuses: NULL arm both dances, pRes=0 + cResRef="",
    # bCacheHeader write skipped (pRes null), no Request
    'refuse-null': dict(W, gres=0),
    # cancel arm: different current + pRes + bLoading -> CancelRequest,
    # then demand success
    'cancel-arm': dict(W, cur='OLDNAME1', pres=1, loading=1),
    # bLoading clear: no CancelRequest, demand success
    'skip-cancel-not-loading': dict(W, cur='OLDNAME1', pres=1, loading=0),
    # pRes null: no CancelRequest even with bLoading set
    'skip-cancel-no-res': dict(W, cur='OLDNAME1', pres=0, loading=1),
    # random pick, zero sequences: seq WORD = 0, _rand never called
    'random-zero-seqs': dict(W, rand_seq=1, gns=0),
    # random pick 3 of 7: rand() % 7 -> 3
    'random-3-of-7': dict(W, rand_seq=1, gns=7, randv=3),
    # modulo wrap: rand() = 10, % 7 -> 3 (pins the idiv remainder path)
    'random-modulo-wrap': dict(W, rand_seq=1, gns=7, randv=10),
    # non-random: seq = 0 over the witness, no gns/rand calls
    'non-random-zero': dict(W),
    # empty name: cancel arm first, then the empty arm -> pRes=0 +
    # cResRef=""; TString assign releases the shared buffer (refcount dec
    # + Tidy) vs ours' SSO clear (strings lane compares "" both sides)
    'empty-name-release': dict(W, anim='', cur='X7NAME99', pres=1,
                               loading=1),
    # >15-char name: exe copies in place into the planted m_nAlloc 0x20
    # buffer, ours' std::string grows to the heap (lane reconciles)
    'long-name': dict(W, anim='MANTICDEATTERAXIS20CHARSNAME'),
}


def build(side, inp, pe, addrs, ctx):
    from machine import (BLK_LO, BLK_PTR, STACK_LO, Machine, blk_alloc)
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    # bump order identical both sides: param string block, its pointer
    # block, the fake CRes, the planted m_sAnimation buffer
    name = inp['anim'].encode() + b'\x00'
    strblk = blk_alloc(len(name))
    argb = blk_alloc(4)
    fakeres = blk_alloc(FAKERES_SZ)
    msabuf = blk_alloc(0x40)
    tbuf = blk_alloc(0x40)

    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('szAnimation', argb, 4, 'value')])
    m.set_arg('szAnimation', 0, pack('<I', strblk))
    m.uc.mem_write(strblk, name)

    off = ctx['off'][side]

    # layout pin: ONE constant shift between ours and the exe across the
    # planted members (ours = exe - 6 in the live build, the c6eda20
    # precedent); vidcell internals identical both sides (asserted live --
    # the exe literals above stay the planting source for the exe side)
    vc = off['m_g1VidCell']
    shift = vc - EXE_VC
    assert off['m_currentBamSequence'] - EXE_SEQ == shift
    assert off['m_bRandomSequence'] - EXE_RND == shift
    assert off['m_sAnimation'] - (EXE_SDATA - 4) == shift
    from pathlib import Path
    import layout
    if side == 'ours':
        pdb = Path(pe.path).with_suffix('.pdb')
        ou = layout.our_offsets(pdb, 'CVidCell')
        hdr = layout.nested_offset(pdb, 'CVidCell', ('m_header', 'cResRef'))
        assert ou['bLoading'][0] == EXE_BLOADING
        assert ou['pRes'][0] == EXE_PRES
        assert ou['cResRef'][0] == EXE_CRESREF
        assert ou['m_header'][0] == EXE_HEADER
        assert ou['m_bDoubleSize'][0] == EXE_DBL
        assert hdr == EXE_HEADER + 8
        # string-lane ours offset resolves LIVE (c572830 precedent)
        CASE['strings'][0]['ours'] = off['m_sAnimation']

    # vidcell state per set: current name, pRes, bLoading
    cur = inp['cur'].encode()[:8]
    m.set_this(vc + EXE_CRESREF, cur + b'\x00' * (8 - len(cur)))
    m.set_this(vc + EXE_PRES, pack('<I', fakeres if inp['pres'] else 0))
    m.set_this(vc + EXE_BLOADING, pack('<I', inp['loading']))
    # witnesses the tail must overwrite
    m.set_this(vc + EXE_DBL, pack('<I', inp['dbl']))
    m.set_this(off['m_currentBamSequence'], pack('<H', inp['seq0']))
    m.set_this(off['m_bRandomSequence'], pack('<B', inp['rand_seq']))
    # exe m_sAnimation: refcount-1 buffer, in-place-copy capacity.  mData
    # points at buf+1 so the refcount byte [m_pData-1] is buf[0]; ours'
    # std::string stays zeroed (representation writes are lane-masked).
    if side == 'orig':
        m.uc.mem_write(msabuf, b'\x01' + b'INITSTR1\x00'
                       + b'\x00' * (0x40 - 9))
        m.set_this(EXE_SDATA, pack('<I', msabuf + 1))
        m.set_this(EXE_SDATA + 4, pack('<I', 8))
        m.set_this(EXE_SDATA + 8, pack('<I', 0x20))
        # temp CString at entry-esp-0x20 (the ctor stub leaves it alone):
        # CStringData {nRefs 1, length, alloc 0x20} + name, object = data ptr.
        # entry esp is start()'s ESP0 - 4*nargs - 4 (sentinel ret)
        import machine
        esp0 = machine.ESP0 - 4 * len(m.arg_blocks) - 4
        m.uc.mem_write(tbuf, pack('<III', 1, len(name) - 1, 0x20)
                       + name + b'\x00' * (0x40 - 0xC - len(name)))
        m.uc.mem_write(esp0 - 0x20,
                       pack('<III', tbuf + 0xC, len(name) - 1, 0x20))

    # GetResObject(ref, nType, warn) thiscall: receiver garbage (0x542-ish
    # both sides) and the stack ref masked; nType 0x3e8/0x44c and warn
    # 1/0 compared raw, in the same call order both sides.  One ret per
    # build (fakeres or 0) fills both the vidcell and m_header dances.
    gres = fakeres if inp['gres'] else 0
    m.add_stub({'name': 'CDimm::GetResObject',
                'addr': addrs['gres_orig'] if side == 'orig'
                else addrs['gres_ours'], 'conv': 'thiscall',
                'nargs': 3, 'pop': 12, 'arg_masks': [0, 0, None, None],
                'default': {'ret': gres}})
    # both are plain thiscalls ret 0 (exe 0x55dcd3 `mov ecx,eax; call`,
    # 0x55dc5a `mov ecx,[edi+0xa8]; call` -- no stack args, caller-clean)
    m.add_stub({'name': 'CRes::Request',
                'addr': addrs['req_orig'] if side == 'orig'
                else addrs['req_ours'], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CRes::CancelRequest',
                'addr': addrs['cancel_orig'] if side == 'orig'
                else addrs['cancel_ours'], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CVidCell::GetNumberSequences',
                'addr': addrs['gns_orig'] if side == 'orig'
                else addrs['gns_ours'], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
                'default': {'ret': inp['gns']}})
    m.add_stub({'name': 'CVidCell::SequenceSet',
                'addr': addrs['seqset_orig'] if side == 'orig'
                else addrs['seqset_ours'], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'CVidCell::FrameSet',
                'addr': addrs['frameset_orig'] if side == 'orig'
                else addrs['frameset_ours'], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
                'default': {'ret': 0}})
    m.add_stub({'name': 'rand',
                'addr': addrs['rand_orig'] if side == 'orig'
                else addrs['rand_ours'], 'conv': 'cdecl',
                'nargs': 0, 'pop': 0,
                'default': {'ret': inp['randv']}})
    if side == 'orig':
        # VC6 temp machinery (c4876e0 waiver 2): no-write, inline_ok --
        # running the real ctor hits unbound lstrlenA [0x84713c], the real
        # dtor unbound InterlockedDecrement [0x847140]; the temp CString is
        # pre-planted above instead
        m.add_stub({'name': 'CString ctor (LPCSTR)', 'kind': 'code',
                    'addr': EXE_CSTR_CTOR, 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'inline_ok': True,
                    'default': {'ret': 0}})
        m.add_stub({'name': 'CString dtor', 'kind': 'code',
                    'addr': EXE_CSTR_DTOR, 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': 0}})
        # the VC6 CoW path allocates through operator new[] 0x7FC95B
        m.add_stub({'name': 'operator new[]', 'kind': 'code',
                    'addr': addrs['new_orig'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'action': 'bump_new',
                    'inline_ok': True})
        m.add_stub({'name': 'operator delete[]', 'kind': 'code',
                    'addr': addrs['delete_orig'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'action': 'free',
                    'inline_ok': True})
    else:
        # ours' compat CString allocates through the CRT (std::malloc/
        # std::free in compat/mfc_string.cpp, c4876e0 waiver 3): malloc
        # returns a low STACK-region scratch (frames grow down from
        # ESP0, so +0x1000 is untouched; the ctor's CStringData stores
        # there are dropped by the write filter), free/memcpy no-ops
        scratch = STACK_LO + 0x1000
        m.add_stub({'name': 'malloc', 'kind': 'iat',
                    'addr': addrs['malloc_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': scratch}})
        m.add_stub({'name': 'free', 'kind': 'iat',
                    'addr': addrs['free_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'action': 'free',
                    'inline_ok': True})
        # ours' compat CString + std::string grow through scalar new
        m.add_stub({'name': 'operator new', 'kind': 'code',
                    'addr': addrs['new_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'action': 'bump_new',
                    'inline_ok': True})
        m.add_stub({'name': 'operator delete', 'kind': 'code',
                    'addr': addrs['delete_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'action': 'free',
                    'inline_ok': True})
        m.add_stub({'name': 'memcpy', 'kind': 'iat',
                    'addr': addrs['memcpy_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'copy',
                    'inline_ok': True})
        # std::string::operator=(const char*) copies via VCRUNTIME memmove
        # (thunk 0xbc34d9 -> IAT slot 0x102fa1c); an unbound slot holds its
        # raw file-image value -> wild jump -> CRT cookie failure -> the
        # 0x449dd6 _Tidy_deallocate fault. Same shape as memcpy.
        m.add_stub({'name': 'memmove', 'kind': 'iat',
                    'addr': addrs['memmove_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'copy',
                    'inline_ok': True})
    return m
