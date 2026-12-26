"""CDimm::SetNewPriority(CRes*, UINT) (exe 0x788BE0) - move a resource
between the six priority CObLists: void thiscall(pRes, nNewPriority),
ret 8.  Enters the +0x2FC crit section (@0x788BF1), gates on
pRes->field_44 > 0 (@0x788BFA) and nNewPriority != (pRes->dwFlags & 3)
(@0x788BFE-0x788C07), then dwFlags & 0x14 splits the band (@0x788C0D):
requested band removes via CList<CObject*>::RemoveAt
(exe 0x7FB3E3 @0x788C33 / ours map symbol, called when BOTH
m_pCurrentListPos and m_pCurrentList are non-null, which then zeroes
both @0x788C3A-46) and services via CList<CObject*>::AddTail
(exe 0x7FBE4E @0x788C76 / ours map symbol) storing the destination list
into pRes->m_pCurrentList (+0xC) and the returned POSITION into
m_pCurrentListPos (+0x48); serviced band has the mirror switches.  Tail
flag switch (@0x788C82-0x788C9F): 1 -> &=~1|1, 2 -> &=~2|2, default
&=~3, stored to pRes->dwFlags (+4), LeaveCS @0x788CB6, ret 8.
ours ?SetNewPriority@CDimm@@QAEXPAVCRes@@I@Z, src/CDimm.cpp:2667 (same
gates, bands, switches; PRIORITY_* 0-3 at src/CDimm.h:24-27).

Fixture: clone of c788250 -- this = CDimm blob, chitin blob in the
pre-mapped band (crit section +0x2FC), plus a planted CRes blob (exe
literals dwFlags +4 / m_pCurrentList +0xC / field_44 +0x44 /
m_pCurrentListPos +0x48 asserted = ours live CRes offsets).  The six
CObList member bases are planted as pRes->m_pCurrentList values (exe
literals 0xA/0x26/0x42/0x5E/0x7A/0x96 asserted = ours live member
offsets).

Waivers (all listing-verified):
1. RemoveAt/AddTail stubbed on BOTH sides (exe 0x7FB3E3 / 0x7FBE4E,
   ours deduped CList<CObject*,CObject*> COMDATs the linker picks for
   CDimm.obj), COMPARED (not inline_ok) so the stream proves both sides
   make the same calls with the same list/pos/element arguments.  Their
   bodies diverge by design: the exe MFC free-lists the node (FreeNode
   0x7FBE35) and allocates through AllocNode 0x7FB2C1, ours' compat
   CList uses operator new/delete -- node internals are the compat
   shim's known abstraction, so the stubs ret 0 (AddTail's POSITION
   lands in m_pCurrentListPos as 0 on both sides) and the lists are
   never walked (count stays 0, the count==0 block-free 0x7FB278 arm is
   not reached).
2. Enter/LeaveCriticalSection inline_ok on both sides (c787830
   pattern); the section pointer is never dereferenced by the stubs.
3. Ours-only @__security_check_cookie inline_ok keep_eax (c781e60
   precedent).
"""
import struct
from pathlib import Path

CASE = {
    'name': 'CDimm::SetNewPriority',
    'short': 'CDimm::SetNewPriority',
    'exe': 0x788BE0,
    'ours': ('map', '?SetNewPriority@CDimm@@QAEXPAVCRes@@I@Z'),
    'convention': 'thiscall', 'this_class': 'CDimm', 'this_size': 0x2A8,
    'members': ('m_lServicedLow', 'm_lServicedMedium', 'm_lServicedHigh',
                'm_lRequestedLow', 'm_lRequestedMedium', 'm_lRequestedHigh'),
    'field_mapped': False,
    'extra': {
        'rmat_orig': 0x7FB3E3,     # CList<CObject*>::RemoveAt(POSITION)
        'rmat_ours': ('map',
                      '?RemoveAt@?$CList@PAVCObject@@PAV1@@@QAEXPAU__POSITION@@@Z'),
        'atail_orig': 0x7FBE4E,    # CList<CObject*>::AddTail(CObject*)
        'atail_ours': ('map',
                       '?AddTail@?$CList@PAVCObject@@PAV1@@@QAEPAU__POSITION@@PAVCObject@@@Z'),
        'ecs_orig': 0x8472CC,      # EnterCriticalSection IAT slot
        'ecs_ours': ('map', '?EnterCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
        'lcs_orig': 0x8472C8,      # LeaveCriticalSection IAT slot
        'lcs_ours': ('map', '?LeaveCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
        'secchk_ours': ('map', '@__security_check_cookie@4'),
    },
    'returns': 'void',
}

# exe literals (listing-verified): CRes fields / CDimm CObList member bases
_EXE_CRES = {'dwFlags': 0x4, 'm_pCurrentList': 0xC, 'field_44': 0x44,
             'm_pCurrentListPos': 0x48}
_EXE_LISTS = {'m_lServicedLow': 0xA, 'm_lServicedMedium': 0x26,
              'm_lServicedHigh': 0x42, 'm_lRequestedLow': 0x5E,
              'm_lRequestedMedium': 0x7A, 'm_lRequestedHigh': 0x96}
# cur: which planted list pRes claims to live in ('key' or None)
SETS = {
    # field_44 == 0 -> skip both gates' bodies; flags still rewritten
    'early-zero-refs': dict(refs=0, flags=0x01, p=2, cur=None),
    # p == dwFlags & 3 -> skip the move; MEDIUM flag arm rewrites 0x11
    'same-priority': dict(refs=1, flags=0x11, p=1, cur=None),
    # requested band low -> high: RemoveAt + AddTail(+0x96), flags |= 2
    'req-low-to-high': dict(refs=1, flags=0x00, p=2, cur='m_lRequestedLow'),
    # requested band high -> medium: AddTail(+0x7A), flags |= 1
    'req-high-to-med': dict(refs=1, flags=0x02, p=1, cur='m_lRequestedHigh'),
    # serviced band high -> low: AddTail(+0xA), flags &=~1 |=2 keeps 0x16
    'svc-high-to-low': dict(refs=1, flags=0x16, p=0, cur='m_lServicedHigh'),
    # serviced band medium -> low: default serviced arm, flags &=~3
    'svc-med-to-low': dict(refs=1, flags=0x15, p=0, cur='m_lServicedMedium'),
    # nNewPriority 3 (ANY) -> default arms: AddTail(+0x5E), flags &=~3
    'prio-any': dict(refs=1, flags=0x02, p=3, cur='m_lRequestedHigh'),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    a = lambda n: addrs[n + ('_ours' if side == 'ours' else '_orig')]
    pdb = Path(pe.path).with_suffix('.pdb')

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)

    cres_off = dict(_EXE_CRES)
    lists = dict(_EXE_LISTS)
    if side == 'ours':
        import layout
        ri = layout.our_offsets(pdb, 'CRes')
        for name, exe_off in _EXE_CRES.items():
            off = ri[name][0]
            # exe read/write is the raw field (exe CRes shape)
            assert off == exe_off, (name, hex(off))
            cres_off[name] = off
        di = layout.our_offsets(pdb, 'CDimm')
        for name, exe_off in _EXE_LISTS.items():
            off = di[name][0]
            # exe switch bases are the raw member offsets (CObList shape)
            assert off == exe_off, (name, hex(off))
            lists[name] = off

    # plant the CRes blob: dwFlags, refcount, current list + position
    cres = blk_alloc(0x50)
    cur = inp.get('cur')
    pos = 0x1004C000 if cur else 0  # fake node: RemoveAt never derefs it
    cres_writes = [
        (cres + cres_off['dwFlags'], pack('<I', inp.get('flags', 0))),
        (cres + cres_off['field_44'], pack('<I', inp.get('refs', 0))),
        (cres + cres_off['m_pCurrentList'],
         pack('<I', this + lists[cur]) if cur else pack('<I', 0)),
        (cres + cres_off['m_pCurrentListPos'], pack('<I', pos)),
    ]
    # crit section at chitin +0x2FC (band is pre-mapped -- no mem_map)
    chitin = 0x10048000
    cres_writes.append((chitin + 0x2FC, pack('<I', 0x1004A000)))

    # args: pRes (pointer to the planted CRes) + nPriority (by value)
    nb = blk_alloc(4)
    cres_writes.append((nb, pack('<I', inp.get('p', 0))))
    args = [('pRes', cres, 4, 'ref'), ('nPriority', nb, 4, 'val')]

    m = Machine(side, pe, addrs[side], CASE['convention'], this, size, args)
    for at, val in cres_writes:
        m.uc.mem_write(at, val)

    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

    # COMPARED calls: the list move (same list/pos/element args both sides)
    stub('CList<CObject*>::RemoveAt', a('rmat'), 'thiscall', 1, 4,
         default={'ret': 0})
    stub('CList<CObject*>::AddTail', a('atail'), 'thiscall', 1, 4,
         default={'ret': 0})
    if side == 'orig':
        stub('ecs', a('ecs'), 'stdcall', 1, 4, kind='iat', inline_ok=True,
             default={'ret': 0})
        stub('lcs', a('lcs'), 'stdcall', 1, 4, kind='iat', inline_ok=True,
             default={'ret': 0})
    else:
        stub('ecs', a('ecs'), 'cdecl', 1, 0, inline_ok=True,
             default={'ret': 0})
        stub('lcs', a('lcs'), 'cdecl', 1, 0, inline_ok=True,
             default={'ret': 0})
        stub('@__security_check_cookie@4', a('secchk'), 'cdecl', 0, 0,
             inline_ok=True, keep_eax=True)
    return m
