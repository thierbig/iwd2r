"""CDimm::ResumeServicing (exe 0x788250) - restart the RS thread when
requests are pending: BOOL thiscall().  No crit section of its own:
calls RequestsPending(PRIORITY_ANY=3) DIRECTLY (exe `push 3; call
0x7880E0` @0x788253-55, no stub -- the nested callee runs for real on
both sides and enters/leaves the +0x2FC section itself); FALSE when it
returns 0 (@0x7882BE xor eax).  Else field_DA (+0xDA) vs field_D6
(+0xD6): DA > CD -> ReduceFreedList(0x124F80) (exe 0x7879C0 @0x788275,
re-check with the literal 1200000 pushed @0x78826E), and if DA >= CD
still (@0x788288 jae) FALSE.  Otherwise ResumeThread(g_pChitin->
m_hRSThread) (IAT 0x847100 @0x788297 / 0x7882B1; chitin +0x378, src/
CChitin.h:232) and TRUE.
ours ?ResumeServicing@CDimm@@QAEHXZ, src/CDimm.cpp:2321 (same branches;
PRIORITY_ANY = 3, src/CDimm.h:24-27).

Fixture: clone of c7881b0/c7880e0 -- this = CDimm blob (counts at
member+0xC exe literals 0x6A/0x86/0xA2 asserted = ours live m_nCount;
field_D6/field_DA literals 0xD6/0xDA asserted from the build PDB),
chitin blob in the pre-mapped band with the crit section at +0x2FC and
m_hRSThread at +0x378 (asserted both sides).  RequestsPending is NOT
stubbed: exe and ours each execute their own 0x7880E0-shaped callee on
the planted counts, so the nested crit-section calls hit the same ecs/
lcs inline_ok stubs.

Waivers (all listing-verified):
1. ReduceFreedList stubbed on BOTH sides (exe 0x7879C0 / ours map
   symbol), void thiscall(UINT) -- non-virtual direct call; a no-op ret
   0 keeps field_DA above field_D6, so the post-reduce `jae` FALSE arm
   is what fires (the reduce-flips-DA interleaving is not drivable
   without modeling the freed list; the DA <= CD TRUE path covers the
   ResumeThread arm).
2. ResumeThread stubbed (exe kind='iat' slot 0x847100 stdcall pop 4 /
   ours platform wrapper ?ResumeThread@@YAIPAX@Z cdecl pop 0), COMPARED
   (not inline_ok) so the stream proves both sides call it with the
   same handle; ret 0 both sides.
3. Enter/LeaveCriticalSection inline_ok on both sides (c787830
   pattern), reached from the nested RequestsPending only.
4. Ours-only @__security_check_cookie inline_ok keep_eax (c781E60
   precedent).
"""
import struct
from pathlib import Path

CASE = {
    'name': 'CDimm::ResumeServicing',
    'short': 'CDimm::ResumeServicing',
    'exe': 0x788250,
    'ours': ('map', '?ResumeServicing@CDimm@@QAEHXZ'),
    'convention': 'thiscall', 'this_class': 'CDimm', 'this_size': 0x2A8,
    'members': ('m_lRequestedLow', 'm_lRequestedMedium', 'm_lRequestedHigh',
                'field_D6', 'field_DA'),
    'field_mapped': False,
    'extra': {
        'gchitin_orig': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'rfl_orig': 0x7879C0,      # CDimm::ReduceFreedList(UINT)
        'rfl_ours': ('map', '?ReduceFreedList@CDimm@@QAEXI@Z'),
        'rt_orig': 0x847100,       # ResumeThread IAT slot
        'rt_ours': ('map', '?ResumeThread@@YAIPAX@Z'),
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
    # RequestsPending(3) == 0 -> early FALSE, nothing else runs
    'no-pending': dict(low=0, med=0, high=0, d6=10, da=5),
    # pending, DA <= CD -> straight ResumeThread + TRUE
    'direct-resume': dict(low=1, med=2, high=3, d6=10, da=5),
    # pending, DA == CD -> jbe (<=) arm, ResumeThread + TRUE
    'direct-resume-equal': dict(low=0, med=2, high=0, d6=10, da=10),
    # pending, DA > CD -> ReduceFreedList fires, DA >= CD still -> FALSE
    'reduce-then-false': dict(low=0, med=0, high=1, d6=10, da=11),
    # same arm, all three lists non-empty
    'reduce-all-pending': dict(low=1, med=1, high=1, d6=4, da=9),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    a = lambda n: addrs[n + ('_ours' if side == 'ours' else '_orig')]
    pdb = Path(pe.path).with_suffix('.pdb')

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    m = Machine(side, pe, addrs[side], CASE['convention'], this, size, [])

    counts = dict(_EXE_COUNTS)
    off_d6, off_da, off_hrs = 0xD6, 0xDA, 0x378
    if side == 'ours':
        import layout
        di = layout.our_offsets(pdb, 'CDimm')
        assert di['field_D6'][0] == 0xD6
        assert di['field_DA'][0] == 0xDA
        ci = layout.our_offsets(pdb, 'CChitin')
        assert ci['m_hRSThread'][0] == 0x378
        for name, exe_off in _EXE_COUNTS.items():
            off = layout.nested_offset(pdb, 'CDimm', (name, 'm_nCount'))
            # exe read is the raw count field (member + 0xC, CObList shape)
            assert off == exe_off, (name, hex(off))
            counts[name] = off

    # plant the three counts + the two service fields identically
    for name, off in counts.items():
        v = inp.get({'m_lRequestedLow': 'low', 'm_lRequestedMedium': 'med',
                     'm_lRequestedHigh': 'high'}[name], 0)
        m.uc.mem_write(this + off, pack('<I', v & 0xFFFFFFFF))
    m.uc.mem_write(this + off_d6, pack('<I', inp.get('d6', 0)))
    m.uc.mem_write(this + off_da, pack('<I', inp.get('da', 0)))

    # g_pChitin -> chitin blob; crit section +0x2FC, RS handle +0x378
    # (band is pre-mapped by the harness -- no mem_map, c789710 pattern)
    chitin = 0x10048000
    m.uc.mem_write(chitin + 0x2FC, pack('<I', 0x1004A000))
    m.uc.mem_write(chitin + 0x378, pack('<I', 0x1004B000))
    m.uc.mem_write(addrs['gchitin_' + side], pack('<I', chitin))

    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

    # COMPARED calls: the freed-list trim (void) and the thread resume
    # (same planted handle both sides, ret 0 both sides)
    stub('CDimm::ReduceFreedList', a('rfl'), 'thiscall', 1, 4,
         default={'ret': 0})
    if side == 'orig':
        stub('ResumeThread', a('rt'), 'stdcall', 1, 4, kind='iat',
             default={'ret': 0})
        stub('ecs', a('ecs'), 'stdcall', 1, 4, kind='iat', inline_ok=True,
             default={'ret': 0})
        stub('lcs', a('lcs'), 'stdcall', 1, 4, kind='iat', inline_ok=True,
             default={'ret': 0})
    else:
        stub('ResumeThread', a('rt'), 'cdecl', 1, 0, default={'ret': 0})
        stub('ecs', a('ecs'), 'cdecl', 1, 0, inline_ok=True,
             default={'ret': 0})
        stub('lcs', a('lcs'), 'cdecl', 1, 0, inline_ok=True,
             default={'ret': 0})
        stub('@__security_check_cookie@4', a('secchk'), 'cdecl', 0, 0,
             inline_ok=True, keep_eax=True)
    return m
