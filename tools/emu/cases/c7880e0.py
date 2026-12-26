"""CDimm::RequestsPending(int nPriority) (exe 0x7880E0) - per-priority
pending-request predicate: BOOL thiscall(int).  Enters g_pChitin's FIRST
crit section (+0x2FC, IAT EnterCriticalSection 0x8472CC @0x7880F1 /
Leave 0x8472C8 @0x78814A-ish tail), switches nPriority ([esp+0xC]
@0x7880F7): ==0 -> IsEmpty test on [esi+0x6A] @0x7880FF; ==1 -> [esi+
0x86] @0x78810D; ==2 -> [esi+0xA2] @0x78811C; otherwise High || Medium
|| Low non-empty (@0x78812A-13D).  Any non-empty count -> edi = 1
(@0x78813F), else edi stays 0; LeaveCS, eax = edi, ret 4.
ours ?RequestsPending@CDimm@@QAEHH@Z, src/CDimm.cpp:2230 (same switch;
compat CList::IsEmpty is the header inline `m_nCount == 0` -- exactly
what the exe inlines as count reads, no stub on either side).

Fixture: clone of c7881b0 -- this = CDimm blob in the COMPARED blk band;
only the three requested-list counts are planted (member+0xC: exe
literals 0x6A/0x86/0xA2 asserted = ours live m_nCount).  chitin blob in
the pre-mapped band, crit section at +0x2FC.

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
    'name': 'CDimm::RequestsPending(int)',
    'short': 'CDimm::RequestsPending',
    'exe': 0x7880E0,
    'ours': ('map', '?RequestsPending@CDimm@@QAEHH@Z'),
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
    'low-nonempty': dict(p=0, low=1, med=2, high=3),
    'low-empty': dict(p=0, low=0, med=2, high=3),
    'med-nonempty': dict(p=1, low=0, med=4, high=0),
    'med-empty': dict(p=1, low=5, med=0, high=6),
    'high-nonempty': dict(p=2, low=0, med=0, high=5),
    'high-empty': dict(p=2, low=0, med=7, high=0),
    # default arm: any of the three non-empty -> 1, all empty -> 0
    'default-med-nonempty': dict(p=9, low=0, med=6, high=0),
    'default-neg-all-empty': dict(p=-1, low=0, med=0, high=0),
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
