"""CDimm::RequestsPendingCount(int nPriority) (exe 0x7881B0) - per-priority
pending-request count: INT thiscall(int).  Enters g_pChitin's FIRST crit
section (+0x2FC, IAT EnterCriticalSection 0x8472CC @0x7881BF / Leave
0x8472C8 @0x788204), switches nPriority ([esp+0xC] @0x7881C5):
==0 -> esi = [edi+0x6A] (m_lRequestedLow count) @0x7881CD; ==1 ->
[edi+0x86] (m_lRequestedMedium) @0x7881D7; ==2 -> [edi+0xA2]
(m_lRequestedHigh) @0x7881DF; otherwise esi = High + Medium + Low
(register adds @0x7881EA-F5, NO memory writes).  LeaveCS, eax = esi,
ret 4.
ours ?RequestsPendingCount@CDimm@@QAEHH@Z, src/CDimm.cpp:2279 (same
switch, default sums High+Low+Medium -- same registers, no observable
order difference; compat CList::GetCount is a header inline so ours also
reads the count fields raw, no stub).

Fixture: this = CDimm blob in the COMPARED blk band; only the three
requested-list counts are planted (at member+0xC -- exe literals
0x6A/0x86/0xA2, asserted = ours live m_nCount via the build PDB; heads
are never touched).  chitin blob in the pre-mapped band with the crit
section at +0x2FC.

Waivers (all listing-verified):
1. Enter/LeaveCriticalSection stubbed inline_ok on both sides; both pass
   the same crit pointer (shared chitin blob +0x2FC), exe through IAT
   slots 0x8472CC / 0x8472C8, ours through its platform wrappers
   ?EnterCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z /
   ?LeaveCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z (c787830 pattern).
2. Ours-only @__security_check_cookie inline_ok keep_eax (c781e60
   precedent).
"""
import struct
from pathlib import Path

CASE = {
    'name': 'CDimm::RequestsPendingCount(int)',
    'short': 'CDimm::RequestsPendingCount',
    'exe': 0x7881B0,
    'ours': ('map', '?RequestsPendingCount@CDimm@@QAEHH@Z'),
    'convention': 'thiscall', 'this_class': 'CDimm', 'this_size': 0x2A8,
    'members': ('m_lRequestedLow', 'm_lRequestedMedium', 'm_lRequestedHigh'),
    'field_mapped': False,
    'extra': {
        'gchitin_orig': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'ecs_orig': 0x8472CC,      # EnterCriticalSection IAT slot
        'ecs_ours': ('map', '?EnterCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
        'lcs_orig': 0x8472C8,      # LeaveCriticalSection IAT slot
        'lcs_ours': ('map', '?LeaveCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
        'secchk_ours': ('map', '@__security_check_cookie@4'),
    },
    'returns': 'u32',
}

# exe count-field literals (listing-verified): member base + 0xC
_EXE_COUNTS = {'m_lRequestedLow': 0x6A, 'm_lRequestedMedium': 0x86,
               'm_lRequestedHigh': 0xA2}

SETS = {
    'low-0': dict(p=0, low=3, med=5, high=7),
    'med-1': dict(p=1, low=3, med=5, high=7),
    'high-2': dict(p=2, low=3, med=5, high=7),
    # default arm sums all three (no memory writes)
    'default-5': dict(p=5, low=3, med=5, high=7),
    'default-neg': dict(p=-1, low=3, med=5, high=7),
    'all-zero': dict(p=2, low=0, med=0, high=0),
    # default arm again: only the low list is non-empty
    'low-only': dict(p=99, low=2, med=0, high=0),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    a = lambda n: addrs[n + ('_ours' if side == 'ours' else '_orig')]
    pdb = Path(pe.path).with_suffix('.pdb')

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    nbzb = blk_alloc(4)        # holds the by-value nPriority ('val' push)
    m = Machine(side, pe, addrs[side], CASE['convention'], this, size,
                [('nPriority', nbzb, 4, 'val')])
    m.uc.mem_write(nbzb, pack('<i', inp.get('p', 0)))

    counts = dict(_EXE_COUNTS)
    if side == 'ours':
        import layout
        di = layout.our_offsets(pdb, 'CDimm')
        for name, exe_off in _EXE_COUNTS.items():
            off = layout.nested_offset(pdb, 'CDimm', (name, 'm_nCount'))
            # exe read is the raw count field (member + 0xC, CObList shape)
            assert off == exe_off, (name, hex(off))
            counts[name] = off

    # plant the three counts identically on both sides
    for name, off in counts.items():
        v = inp.get({'m_lRequestedLow': 'low', 'm_lRequestedMedium': 'med',
                     'm_lRequestedHigh': 'high'}[name], 0)
        m.uc.mem_write(this + off, pack('<I', v & 0xFFFFFFFF))

    # g_pChitin -> chitin blob; crit section state at +0x2FC (band is
    # pre-mapped by the harness -- no mem_map, c789710 pattern)
    chitin = 0x10048000
    m.uc.mem_write(chitin + 0x2FC, pack('<I', 0x1004A000))
    m.uc.mem_write(addrs['gchitin_' + side], pack('<I', chitin))

    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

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
