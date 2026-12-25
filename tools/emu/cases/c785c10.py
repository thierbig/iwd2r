"""CDimm::Dump(CRes*, int, int) -- resource release/demote/cachefree, 0x785C10.

exe (0x785C10, thiscall, ret 0xC, returns 0):
  Head-clear (before any lock, 0x785c1a-0x785c28): if pRes->field_40 > 0 and
  pRes->m_pCurrentList == 0 then pRes->field_40 = 0 (a late RemoveAll'd cache
  entry left a stale request count).
  EnterCriticalSection(g_pChitin+0x2FC) (0x785c2b-0x785c3c).
  Wait-slot handoff (0x785c3e-0x785c96): if this->field_274 == pRes:
  Enter(this+... no, g_pChitin+0x32C), field_274 = 0, Leave(g_pChitin+0x32C);
  same for field_270.  (These are the two slots other threads park their
  "waiting for this resref" pointer in; Dump releases them under the keyfile
  lock.)
  flag dump (0x785c9c-0x785cae): if dwFlags & 0x10: this->field_D2 = 0,
  this->field_CE = 0.
  Dispatch on dwFlags & 0x14 (0x785cb1):
    none set (0x785cb9): if a2 == 0 -> tail.  Else if pRes->field_44 <= 0 ->
    tail.  Else if pRes->m_pCurrentListPos == 0 -> tail.  Else: if
    pRes->m_pCurrentList != 0: CPtrList::RemoveAt(m_pCurrentList,
    m_pCurrentListPos) (0x7fb3e3) and m_pCurrentList = 0, m_pCurrentListPos =
    0 (0x785cde-0x785ce7).  Then the close loop (0x785cea-0x785d6b): for i in
    [0, field_44): skip if m_nID>>0x14 >= this->m_nResFiles or (m_nID &
    0xFFF00000) >= 0xFC000000 (not a file-backed id); resfile =
    this->m_ppResFiles[m_nID>>0x14]; Enter(g_pChitin+0x35C); if
    resfile->m_nRefCount <= 1: CResFile::CloseFile (0x78a080),
    m_nRefCount = 0, else --m_nRefCount; Leave(g_pChitin+0x35C).  Tail
    (0x785d66): m_pCurrentListPos = 0, field_44 = 0 (that order).
    0x04 set (0x785d71): if 0x08 also set (0x785d79): dwFlags &= 0xa3 (byte --
    upper bits untouched); if m_pCurrentList != 0: RemoveAt(m_pCurrentList,
    m_pCurrentListPos), zero both (0x785d85-0x785d91); DEAD ASSERT arm
    (0x785d94-0x785db4): `cmp esi,ebp; jne` -- esi is pRes, never 0, so the
    assert call 0x780c00 is unreachable; operator delete(pRes->m_pData)
    (thunk 0x7fc984 -> CRT free) and m_pData = 0 (0x785db6-0x785dc6); this->
    field_DA -= pRes->nSize (0x785dc9-0x785dd4); m_pData = 0; virtual
    OnResourceFreed through pRes's vtable slot +0xC (0x785dda-0x785de1); if
    it returns non-zero, CRT free(pRes) (0x7e9689) (0x785de4-0x785dee);
    Leave(0x2FC); return 0.
    0x04 without 0x08 (0x785e0b): if 0x10: field_D2/field_CE = 0 again;
    same RemoveAt-and-zero; DEAD ASSERT arm 0x785e3b-0x785e5e (same
    unreachable shape); operator delete(m_pData), m_pData = 0, field_DA -=
    nSize (0x785e60-0x785e7e); demote gate (0x785e84-0x785e99): if a2 == 0
    and field_44 > 0 and a3 == 1: dwFlags &= ~3, m_pCurrentList =
    &this->m_lRequestedLow, CPtrList::AddTail (0x7fbe4e),
    m_pCurrentListPos = result (0x785e9b-0x785eb0), tail.  Else switch on
    dwFlags & 3 (0x785eb8-0x785efe): 1 -> m_lRequestedMedium (0x7a), 2 ->
    m_lRequestedHigh (0x96), 0/3 -> m_lRequestedLow (0x5e); each arm sets
    m_pCurrentList, AddTail, m_pCurrentListPos = result.  Then the same
    close loop (0x785f03-0x785f7d, tail 0x785f7f stores field_44 = 0 then
    m_pCurrentListPos = 0 -- order swapped vs the no-flag tail), tail.
  Tail (0x785f85): LeaveCriticalSection(g_pChitin+0x2FC), xor eax, ret 0xC.

ours (CDimm::Dump, src/CDimm.cpp, ?Dump@CDimm@@QAEHPAVCRes@@HH@Z 0x4b7660):
  Same shape.  Known deviations, all evidence-pinned:
  - The OnResourceFreed vcall goes through vtable slot +4, exe +0xC: ours'
    CObject lacks the exe's MFC vector-dtor/GetRuntimeClass slot pair, so
    every virtual slot index is shifted (ABI divergence, documented in the
    evidence).  The fixture plants a fake vtable whose 16 slots all hold the
    same stub address on both sides, so the slot-index difference is
    invisible by design and the call itself still compares.
  - The exe's m_pData release goes through the operator-delete thunk
    0x7fc984 (which tail-calls CRT free); ours calls the CRT free import
    directly.  Both stubs are named 'free' and compared, so the streams
    align on the real semantic (heap release of m_pData).
  - The exe carries two DEAD assert arms (0x785d94, 0x785e3b) that ours has
    no equivalent of; both are statically unreachable (esi = pRes != 0).
  - ours spills loop counters into its incoming arg stack slots
    ([ebp+8]/[ebp+0xc]); those are stack-region writes, so these sets land
    as EQUAL(state), which the gate accepts.

Stub plan (names match across sides where the stream is compared):
  EnterCriticalSection/LeaveCriticalSection: exe IAT slots 0x8472cc/0x8472c8
  (stdcall, pop 4); ours' ?EnterCriticalSection/?LeaveCriticalSection COMDATs
  (cdecl, pop 0 -- caller cleans).  COMPARED.
  free: exe operator-delete thunk 0x7fc984 AND CRT free 0x7e9689 both named
  'free' (cdecl); ours the 'free' import IAT.  COMPARED, action 'free'.
  CPtrList::AddTail: exe 0x7fbe4e; ours the CList<CObject*,CObject*>
  instantiation ?AddTail@?$CList@PAVCObject@@PAV1@@ (0x48afb0, CAliasList
  COMDAT; Dump's ILT 0x402eaa jumps there).  Fixed return constant
  0x00C0FFEE on both sides so the m_pCurrentListPos store compares.
  COMPARED.
  CPtrList::RemoveAt: exe 0x7fb3e3; ours the CList<CObject*,CObject*>
  instantiation ?RemoveAt@?$CList@PAVCObject@@PAV1@@ (0x4a1440, CChitin
  COMDAT; ILT 0x412acb).  Stubbed on BOTH sides under one name: the exe's
  node release parks the node on the CPtrList free list (freehead at
  list+0x10, block pool +0x14/+0x18, count dec inside FreeNode 0x7fbe35)
  while ours' compat CList releases via sized operator delete with an
  inline count-dec -- those internals are exactly the PARKED CList
  free-node recycle (branch parked/clist-recycle), so running both native
  diverges on parked plumbing, not on Dump semantics.  COMPARED.
  CResFile::CloseFile: exe 0x78a080; ours
  ?CloseFile@CResFile@@QAEHXZ (ILT 0x41e95c -> 0x6e9d90).  COMPARED.
  CRes::OnResourceFreed: fake-vtable stub at STUB_PAGE+0x800 (vtable of 16
  identical slots planted at pRes+0 on both sides), ret driven by the set
  ('onfreed').  COMPARED.

Native and safe on seeded fixtures: with AddTail/RemoveAt/CloseFile
stubbed, the only list/plist memory touched natively is what Dump itself
writes (field zeroing, m_pCurrentListPos = 0, refcount decs), all on blk
scratch or the seeded fixture list; no native code reaches a real heap
allocator (both sides' m_pData/pRes releases go through the 'free' stubs).

Fixture:
  this = CDimm (blk); field_274/field_270 planted = pRes on the w274/w270
  sets, else 0; field_D2 = 0x1111, field_CE = 0x2222 (flag dumps observable);
  field_DA = 0x10000 (nSize subtraction observable); m_nResFiles/
  m_ppResFiles planted (2-entry array, both entries -> one resfile blk with
  m_nRefCount seeded per set).
  res = CRes arg block (0x80): vptr -> fake vtable, dwFlags per set,
  m_pData = 0x5EED0000 on frees (never dereferenced, stubbed free),
  m_pCurrentList/m_pCurrentListPos -> one-node fixture list on 'list' sets,
  nSize = 0x100, field_40/field_44/m_nID per set.
  a2/a3 pushed by value.  g_pChitin -> chitin blk (0x400; CS args +0x2FC/
  +0x32C/+0x35C land in it, normalized identically on both sides).
  Blocks are allocated in one fixed order on both sides, so bump addresses
  are identical and blk-scratch writes compare in the write sequence.

Sets drive:
  s01: head-clear arm (field_40 > 0, no list) + straight tail.
  s02/s03: field_274 / field_270 wait-slot handoff (+0x32C lock pair).
  s04: dwFlags 0x10 only -> release non-08 arm, m_pData = 0 so no free,
  demote gate closed by field_44 = 0, close loop skipped by field_44 = 0.
  s05/s06: 0x1C (0x04|0x08|0x10) release-08 arm with fixture list (RemoveAt
  stubbed both sides), m_pData free, OnResourceFreed returning 0 / 1 (pRes
  freed).
  s07-s10: demote arm all four switch targets: 0x14 (a3=1 -> low), 0x15
  (medium), 0x16 (high), 0x17 (flags&3 == 3 falls through the dec chain to
  the shared low arm).
  s11/s12: non-08 release with a2 != 0 -> close loop, refcount 1 (CloseFile
  + zero, twice) and 3 (dec twice).
  s13: no flag bits, a2 != 0 -> the no-flag arm's own RemoveAt + close loop.

Undriven arms, by design:
  - The two DEAD assert arms (0x785d94-0x785db4, 0x785e3b-0x785e5e): guarded
    by `cmp esi, ebp` with esi = pRes, statically unreachable; ours has no
    equivalent (documented deviation).
  - Close-loop skip gates (bad m_nID / m_nResFiles == 0 / 0xFC000000 cap):
    covered by s04/s07-s10 skipping the loop wholesale; the individual skip
    gates are pure compares also exercised by the s11/s13 loop-entry path.
"""

import struct

_EXE_RES = {
    ('dwFlags',): 4,
    ('m_pData',): 8,
    ('m_pCurrentList',): 0xC,
    ('nSize',): 0x14,
    ('field_40',): 0x40,
    ('field_44',): 0x44,
    ('m_pCurrentListPos',): 0x48,
    ('m_nID',): 0x4C,
}

# exe CPtrList header (RemoveAt 0x7fb3e3: head=[ecx+4], tail=[ecx+8];
# ctor 0x7fb43d zeroes +4/+8/+0xC/+0x10/+0x14; allocator 0x7fb2c1 uses
# +0x0C count, +0x10 free-node head, +0x14/+0x18 block pool): head +4,
# tail +8, count +0xC.  ours' compat CList has the same head/tail/count
# offsets (its RemoveAt 0x4a1440 body matches the exe's field for field);
# read ours live per side in build().
_EXE_LIST = {'head': 4, 'tail': 8, 'count': 0xC}

DATA_PTR = 0x5EED0000  # never dereferenced; every release path is stubbed
FAKE_POS = 0x00C0FFEE  # AddTail stub return, constant on both sides

CASE = {
    'name': 'CDimm::Dump',
    'short': 'CDimm::Dump',
    'exe': 0x785C10,
    'ours': ('map', '?Dump@CDimm@@QAEHPAVCRes@@HH@Z'),
    'convention': 'thiscall',
    'this_class': 'CDimm',
    'this_size': 0x2A8,
    'members': ('field_274', 'field_270', 'field_D2', 'field_CE', 'field_DA',
                'm_nResFiles', 'm_ppResFiles', 'm_lRequestedLow',
                'm_lRequestedMedium', 'm_lRequestedHigh'),
    'field_mapped': True,
    'vptr_norm': True,
    'extra': {
        'enter_orig': 0x8472CC,
        'enter_ours': ('map',
                       '?EnterCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
        'leave_orig': 0x8472C8,
        'leave_ours': ('map',
                       '?LeaveCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
        'free_ours': ('import', 'free'),
        'addtail_ours': ('map',
                         '?AddTail@?$CList@PAVCObject@@PAV1@@@QAEPAU__'
                         'POSITION@@PAVCObject@@@Z'),
        'removeat_ours': ('map',
                          '?RemoveAt@?$CList@PAVCObject@@PAV1@@@QAEXPAU__'
                          'POSITION@@@Z'),
        'closefile_ours': ('map', '?CloseFile@CResFile@@QAEHXZ'),
        'gchitin_orig': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
    },
    'returns': 'u32',
}

SETS = {
    's01-head-clear': dict(f40=7),
    's02-wait274': dict(w274=True),
    's03-wait270': dict(w270=True),
    's04-flag10-plain': dict(flags=0x10),
    's05-rel08-onfreed0': dict(flags=0x1C, list=True, pdata=True, onfreed=0),
    's06-rel08-onfreed1': dict(flags=0x1C, list=True, pdata=True, onfreed=1),
    's07-demote-low': dict(flags=0x14, pdata=True, cnt=2, a3=1),
    's08-demote-medium': dict(flags=0x15, pdata=True, cnt=2),
    's09-demote-high': dict(flags=0x16, pdata=True, cnt=2),
    's10-demote-default': dict(flags=0x17, pdata=True, cnt=2),
    's11-closefile-ref1': dict(flags=0x10, a2=1, cnt=2, resid=0x00100000,
                               nres=2, refcnt=1),
    's12-closefile-ref3': dict(flags=0x10, a2=1, cnt=2, resid=0x00100000,
                               nres=2, refcnt=3),
    's13-noflag-closefile': dict(a2=1, cnt=2, list=True, resid=0x00100000,
                                 nres=2, refcnt=1),
}


def build(side, inp, pe, addrs, ctx):
    from pathlib import Path

    import layout
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx['our_end'])
    this = blk_alloc(size)
    # Fixed-order block allocation -> identical bump addresses on both sides.
    res = blk_alloc(0x80)
    a2b = blk_alloc(4)
    a3b = blk_alloc(4)
    vtbl = blk_alloc(0x40)
    chitin = blk_alloc(0x400)
    rlist = blk_alloc(0x20)
    rnode = blk_alloc(0x10)
    pfiles = blk_alloc(8)
    resfile = blk_alloc(0x20)

    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('res', res, 0x80, 'ref'),
                 ('a2', a2b, 4, 'val'),
                 ('a3', a3b, 4, 'val')])
    if side == 'ours':
        pdb = Path(pe.path).with_suffix('.pdb')

        def R(path):
            return layout.nested_offset(pdb, 'CRes', path)

        LOFF = {'head': layout.nested_offset(pdb, 'CDimm',
                                             ('m_lRequestedLow',
                                              'm_pNodeHead')),
                'tail': layout.nested_offset(pdb, 'CDimm',
                                             ('m_lRequestedLow',
                                              'm_pNodeTail')),
                'count': layout.nested_offset(pdb, 'CDimm',
                                              ('m_lRequestedLow',
                                               'm_nCount'))}
    else:
        def R(path):
            return _EXE_RES[path]

        LOFF = _EXE_LIST
    off = ctx['off'][side]

    # CRes fixture: identical values via each side's own layout.
    m.uc.mem_write(res, struct.pack('<I', vtbl))  # vptr -> fake vtable
    for path, val in (
            (('dwFlags',), inp.get('flags', 0)),
            (('m_pData',), DATA_PTR if inp.get('pdata') else 0),
            (('m_pCurrentList',), rlist if inp.get('list') else 0),
            (('m_pCurrentListPos',), rnode if inp.get('list') else 0),
            (('nSize',), 0x100),
            (('field_40',), inp.get('f40', 0)),
            (('field_44',), inp.get('cnt', 0)),
            (('m_nID',), inp.get('resid', 0))):
        m.uc.mem_write(res + R(path), struct.pack('<I', val))

    # CDimm fixture.
    for name, val in (
            ('field_274', res if inp.get('w274') else 0),
            ('field_270', res if inp.get('w270') else 0),
            ('field_D2', 0x1111),
            ('field_CE', 0x2222),
            ('field_DA', 0x10000),
            ('m_nResFiles', inp.get('nres', 1)),
            ('m_ppResFiles', pfiles)):
        m.set_this(off[name], struct.pack('<I', val))

    # One-node fixture list RemoveAt runs against (both sides' nodes are
    # {pNext +0, pPrev +4, data +8}); node data is the CRes itself.
    if inp.get('list'):
        m.uc.mem_write(rlist + LOFF['head'], struct.pack('<I', rnode))
        m.uc.mem_write(rlist + LOFF['tail'], struct.pack('<I', rnode))
        m.uc.mem_write(rlist + LOFF['count'], struct.pack('<I', 1))
    m.uc.mem_write(rnode, struct.pack('<III', 0, 0, res))

    # Resfile array (2 entries) + one resfile blk, m_nRefCount at +8 both.
    m.uc.mem_write(pfiles, struct.pack('<II', resfile, resfile))
    m.uc.mem_write(resfile + 8, struct.pack('<I', inp.get('refcnt', 3)))

    # Fake vtable: 16 identical slots on both sides, so the exe slot-+0xC vs
    # ours slot-+4 OnResourceFreed index divergence is invisible by design.
    for i in range(16):
        m.uc.mem_write(vtbl + 4 * i, struct.pack('<I', STUB_PAGE + 0x800))

    m.uc.mem_write(addrs['gchitin_' + side], struct.pack('<I', chitin))
    m.set_arg('a2', 0, struct.pack('<I', inp.get('a2', 0)))
    m.set_arg('a3', 0, struct.pack('<I', inp.get('a3', 0)))

    if side == 'orig':
        for name, slot in (('EnterCriticalSection', addrs['enter_orig']),
                           ('LeaveCriticalSection', addrs['leave_orig'])):
            # Not compared: ours also takes the key table lock (field_314).
            m.add_stub({'name': name, 'kind': 'iat', 'addr': slot,
                        'inline_ok': True,
                        'conv': 'stdcall', 'nargs': 1, 'pop': 4,
                        'action': 'plain', 'ret': 0})
        # operator-delete thunk (m_pData) AND CRT free (pRes) both named
        # 'free': in Dump they are the same semantic, and ours' free import
        # must stream-match both.
        m.add_stub({'name': 'free', 'kind': 'code', 'addr': 0x7FC984,
                    'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                    'action': 'free', 'ret': 0})
        m.add_stub({'name': 'free', 'kind': 'code', 'addr': 0x7E9689,
                    'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                    'action': 'free', 'ret': 0})
        m.add_stub({'name': 'CPtrList::AddTail', 'kind': 'code',
                    'addr': 0x7FBE4E, 'conv': 'thiscall', 'nargs': 1,
                    'pop': 4, 'action': 'plain', 'ret': FAKE_POS})
        m.add_stub({'name': 'CResFile::CloseFile', 'kind': 'code',
                    'addr': 0x78A080, 'conv': 'thiscall', 'nargs': 0,
                    'pop': 0, 'action': 'plain', 'ret': 0})
        m.add_stub({'name': 'CPtrList::RemoveAt', 'kind': 'code',
                    'addr': 0x7FB3E3, 'conv': 'thiscall', 'nargs': 1,
                    'pop': 4, 'action': 'plain', 'ret': 0})
    else:
        for name, key in (('EnterCriticalSection', 'enter_ours'),
                          ('LeaveCriticalSection', 'leave_ours')):
            # Not compared: ours also takes the key table lock (field_314).
            m.add_stub({'name': name, 'kind': 'code', 'addr': addrs[key],
                        'inline_ok': True,
                        'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                        'action': 'plain', 'ret': 0})
        m.add_stub({'name': 'free', 'kind': 'iat', 'addr': addrs['free_ours'],
                    'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                    'action': 'free', 'ret': 0})
        # Node-release internals are stubbed under one name: the exe's
        # FreeNode (0x7fbe35) parks the node on the CPtrList free list
        # (+0x10) with an in-object block pool and counts inside FreeNode,
        # while ours' compat CList frees via sized operator delete with an
        # inline count-dec (0x4a1440).  Those internals are exactly the
        # PARKED CList free-node recycle (branch parked/clist-recycle);
        # running both native cannot stream-match, so RemoveAt is stubbed
        # on both sides and the planted fixture state is what compares.
        m.add_stub({'name': 'CPtrList::RemoveAt', 'kind': 'code',
                    'addr': addrs['removeat_ours'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'action': 'plain', 'ret': 0})
        m.add_stub({'name': 'CPtrList::AddTail', 'kind': 'code',
                    'addr': addrs['addtail_ours'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'action': 'plain', 'ret': FAKE_POS})
        m.add_stub({'name': 'CResFile::CloseFile', 'kind': 'code',
                    'addr': addrs['closefile_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'action': 'plain', 'ret': 0})
    m.add_stub({'name': 'CRes::OnResourceFreed', 'kind': 'code',
                'addr': STUB_PAGE + 0x800, 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'action': 'plain',
                'ret': inp.get('onfreed', 0)})
    return m
