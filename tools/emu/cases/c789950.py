"""CResFile::AddCacheCount -- 0x789950 (exe) / ?AddCacheCount@CResFile@@QAEHXZ (ours).

BOOL CResFile::AddCacheCount()
thiscall; plain ret (0 stack args).

exe 0x789950 (listing-verified):
  0x789954 mov ebp,ecx                      (this)
  0x789956 mov eax,[0x8cf6d8]               (g_pChitin)
  0x78995c lea esi,[eax+0x632]              (&cDimm.cResCache: cDimm at
                                             chitin+0x542, cResCache at +0xF0)
  0x789960 add eax,0x35c                    (&field_35C CRITICAL_SECTION)
  0x789966 call [0x8472cc]                  (EnterCriticalSection, stdcall ret 4)
  -- outer spin: cResCache.field_110 (chitin+0x742) == 1 -> wait block
  0x78996d/0x789971 mov eax,[esi+0x110]; cmp eax,edi(1); jne 0x7899c5
  -- wait block 0x78997b: push ebx; mov ebx,[0x84733c] (SleepEx fn ptr)
  0x789989 call [0x8472c8]                  (LeaveCriticalSection)
  -- inner loop: field_110 != 1 -> exit inner; else SleepEx(50, FALSE), loop
  0x789991/0x789995 cmp [esi+0x110],edi; jne 0x7899a9
  0x78999b push 0; push 0x32; call ebx      (SleepEx(50, 0))
  0x7899a9-0x7899b6 EnterCriticalSection again; cmp [esi+0x110],edi
  0x7899ba je 0x789982                      (still 1 -> back into wait block)
  -- FALSE arm 0x7899c5: m_nRefCount ([ebp+8]) != 0 -> LeaveCS 0x7899cc,
     xor eax,eax / ret (FALSE)
  -- success 0x7899e5: mov eax,[ebp+0xc] (m_nCacheCount); test/ja 0x7899f3;
     0x7899ef mov dword ptr [ebp+0xc],0     (the ==0 -> =0 noop, both sides)
     0x7899f3 inc dword ptr [ebp+0xc]
     0x7899f7 mov [esi+0x110],edi           (field_110 = 1)
     0x7899fd LeaveCS; 0x789a12 mov eax,edi (TRUE); ret

ours build 0x6eec10 (disasm-verified, identical logic): g_pChitin
[0xecc280] 0x6eec10; cs at +0x35c 0x6eec16; EnterCS call 0x4124ae (cdecl,
caller-cleans add esp,4) 0x6eec1e; field_110 [eax+0x742] 0x6eec2b; wait
block 0x6eec34-0x6eec84 (LeaveCS 0x40e39f, SleepEx call 0x410f41
0x6eec54, re-loop edges 0x6eec68/0x6eec84); refcount [esi+8] 0x6eec86;
FALSE arm 0x6eec8c-0x6eec9d.
  COMPILER TRAFFIC on the noop: exe materializes the redundant store
  (0x7899ef mov dword ptr [ebp+0xc],0 when the count is 0, then inc);
  ours folds ==0?0:count into cmove eax,ecx (0x6eec9e-0x6eecad) and
  always issues exactly ONE store -- so acc-first (count 0) compares
  EQUAL(state) (exe lane has the extra to-0 store, final cc identical)
  and every other set compares EQUAL.
  THE CHITIN OFFSETS MATCH EXACTLY (+0x35C cs, cDimm.cResCache at +0x632,
  field_110 at +0x742): the fixture drives both sides' real loads against
  ONE chitin blob at a shared address, so any ours-side CChitin/CDimm/
  CResCache layout drift lands as a DIFF instead of passing silently.

Fixture: fake CResFile this blob (m_nRefCount +8, m_nCacheCount +0xC --
PDB-live-checked below); g_pChitin planted to a fixed band blob (0x10048000,
pre-mapped by the harness, c789710 pattern) with field_110 planted per set.

not driven: the SleepEx(50, FALSE) call pair itself (exe push 0/push 0x32/
call [0x84733c] 0x78999b-0x78999f; ours push 0/push 0x32/call 0x410f41
0x6eec50-0x6eec54 -- code-verified identical).  The contended-wait set
clears field_110 during the first LeaveCriticalSection via rets_writes, so
the inner loop exits before its first SleepEx; the mid-sleep clear cannot
be scripted -- machine.py's write primitives take their target from
stack-arg-held pointers and SleepEx's args are (50, 0).  The LeaveCS clear
rides a 4-byte-stride write list from the CRITICAL_SECTION pointer;
cs->field_110 is 0x3E6 (not 4-aligned), so the list pads 249 zero-to-zero
dwords to land the clear at +0x3E4/+0x3E8 -- the pads rewrite already-zero
bytes and the CS stubs are inline_ok (their synthetic writes drop from the
lanes), so they are state- and lane-neutral; the clear lands in real
memory and both sides' final_state shows field_110 back to 1 via the
function's own store.

Precedents: c787ba0 (g_pChitin ('map') plant + fixed chitin band +
IAT-vs-cdecl EnterCriticalSection/LeaveCriticalSection stub pair),
c78a7e0 (same-class member offsets live-checked, clean-build evidence
flow).
"""

import struct
from pathlib import Path

CASE = {
    'name': 'CResFile::AddCacheCount',
    'short': 'CResFile::AddCacheCount',
    'exe': 0x789950,
    'ours': ('map', '?AddCacheCount@CResFile@@QAEHXZ'),
    'convention': 'thiscall',
    'this_class': 'CResFile',
    'this_size': 0x3C,
    'members': ('m_nRefCount', 'm_nCacheCount'),
    'field_mapped': False,
    'extra': {
        'gchitin_orig': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'ecs_orig': 0x8472CC,      # EnterCriticalSection IAT slot
        'ecs_ours': ('map',
                     '?EnterCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
        'lcs_orig': 0x8472C8,      # LeaveCriticalSection IAT slot
        'lcs_ours': ('map',
                     '?LeaveCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
    },
    'returns': 'u32',
}

# f110 = cResCache.field_110 (chitin+0x742) / refc = m_nRefCount /
# cc = m_nCacheCount
SETS = {
    # uncontended first acquire: ==0 -> =0 noop arm taken, count 0 -> 1
    'acc-first': dict(f110=0, refc=0, cc=0),
    # uncontended re-acquire: noop skipped (count != 0), 5 -> 6
    'acc-again': dict(f110=0, refc=0, cc=5),
    # refcount held: FALSE, count untouched
    'acc-refcount': dict(f110=0, refc=1, cc=7),
    # contended: outer spin enters wait block, LeaveCS#1 clears field_110,
    # inner loop exits before SleepEx, re-acquire succeeds, 2 -> 3
    'acc-wait': dict(f110=1, refc=0, cc=2),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    a = lambda n: addrs[n + ('_ours' if side == 'ours' else '_orig')]
    pdb = Path(pe.path).with_suffix('.pdb')

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)

    if side == 'ours':
        import layout
        rf = layout.our_offsets(pdb, 'CResFile')
        assert rf['m_nRefCount'][0] == 8, rf
        assert rf['m_nCacheCount'][0] == 0xC, rf

    m = Machine(side, pe, addrs[side], CASE['convention'], this, size, [])

    m.uc.mem_write(this + 8, pack('<I', inp['refc']))
    m.uc.mem_write(this + 0xC, pack('<I', inp['cc']))

    # g_pChitin -> fixed band blob (pre-mapped by the harness, c789710
    # pattern); CRITICAL_SECTION at +0x35C, cResCache.field_110 at +0x742
    chitin = 0x10048000
    m.uc.mem_write(chitin + 0x742, pack('<I', inp['f110']))
    m.uc.mem_write(a('gchitin'), pack('<I', chitin))

    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

    # cs -> field_110 is 0x3E6, not 4-aligned: pad 249 zero-to-zero dwords
    # so the clear lands at +0x3E4 (covers 0x740-0x743) and +0x3E8/2
    # (covers 0x744-0x745); see docstring.  Only the contended set arms it.
    clear = [(0, 4)] * 249 + [(0, 4), (0, 2)]
    lw = [[(0, clear)], []] if inp['f110'] else [[]]

    if side == 'orig':
        stub('ecs', a('ecs'), 'stdcall', 1, 4, kind='iat', inline_ok=True,
             default={'ret': 0})
        stub('lcs', a('lcs'), 'stdcall', 1, 4, kind='iat', inline_ok=True,
             default={'ret': 0}, rets_writes=lw)
    else:
        stub('ecs', a('ecs'), 'cdecl', 1, 0, inline_ok=True,
             default={'ret': 0})
        stub('lcs', a('lcs'), 'cdecl', 1, 0, inline_ok=True,
             default={'ret': 0}, rets_writes=lw)
    return m
