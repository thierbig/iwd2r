"""CDimm::Alloc (exe 0x789710) - CRes* Alloc(CRes* pRes, UINT nSize): the
cache allocator.  BOOL thiscall(pRes, nSize); enters g_pChitin's critical
section (global 0x8CF6D8 @0x789710, +0x2FC @0x789717, EnterCriticalSection
IAT 0x8472CC @0x789720); if pRes->m_pData (+8, read @0x78972A) is live it
frees it (0x7FC984 @0x789754), NULLs +8 (@0x78975C) and subtracts nSize
([ebp+0x14], +0xDA -= @0x789763..0x78976E); always ReduceFreedList(0x124F80
= 1,200,000) @0x789775..0x78977C; then two eviction loops while field_DA >
field_D6 (+0xDA/+0xD6 @0x789781..0x789789) over m_lServicedLow (head
[esi+0xE] @0x78978D) and m_lServicedMedium (head [esi+0x2A] @0x7897F2):
node walk [node]=next / [node+8]=CRes* @0x789798..0x78979C, gate
[res+0x40]==0 @0x7897A3, virtual OnResourceFreed [res]+0xC @0x7897AE ->
TRUE: Dump(res,1,0) (0x785C10, three pushes @0x7897B3..0x7897BC) +
free(res) (0x7E9689 @0x7897C2), FALSE: Dump(res,0,0) @0x7897CC..0x7897D1;
leaves the section (IAT 0x8472C8 @0x789858); if field_DA still > field_D6
returns FALSE @0x789871..0x789874 WITHOUT allocating; else nSize =
[esp+0x14] @0x789877, malloc 0x7FC95B @0x78987B..0x78987C -> +8
(@0x789881), +0xDA += nSize @0x789884..0x78988F, NULL -> FALSE
@0x789895..0x78989F, and if nSize >= 4 the "Yuki" tag 0x596D6B75 goes at
buf+nSize-4 (byte stores @0x7898A2..0x7898B6); return TRUE @0x7898BD.
ours ?Alloc@CDimm@@QAEHPAVCRes@@I@Z, src/CDimm.cpp:3010.

Fixture: this = CDimm blob in the COMPARED blk band (blk_alloc), so the
+0xDA / +0xD6 / head-pointer state and the Yuki-tagged buffer are
observed, not dropped.  pRes, the old m_pData buffer, the evicted CRes and
its list node are blk blobs too; OnResourceFreed's vtable slot 0xC is
planted in the fixed VT band (excluded from compare, per-side target
resolved by a()); node = {next=0, data=cRes2} matches both sides' node
layout (exe walk 0x789798 / ours compat CNode {pNext,pPrev,data},
compat/mfc_list.h:43).

Waivers (all listing-verified):
1. malloc / free run per side with the SAME blk-band rets: exe
   operator-delete 0x7FC984 and CRes-delete 0x7E9689 are two code stubs
   named 'dl' (one name, two addrs) vs ours' single 'free' import serving
   both calls -- call lists pair by name, freed POINTERS are compared in
   full.  malloc compared on the requested size; rets hand out the shared
   BUF address so the +8 store and Yuki bytes compare.
2. ReduceFreedList stubbed on BOTH sides (exe 0x7879C0 / ours map
   symbol), arg compared full-width: both bodies walk m_lFreed, empty in
   every set, and the stub keeps their (out-of-scope) delete chains out
   of the compare; the threshold constant 0x124F80 IS pinned by the arg.
3. Dump stubbed on BOTH sides (0x785C10 / map), all args compared in
   full: its real body (list removal + service side effects) is out
   of scope; the pin is WHICH resource and WHICH mode reached it.  With
   Dump stubbed neither side decrements +0xDA inside the loops, so both
   loop exits ride on node->next == 0 -- symmetric.
4. Enter/LeaveCriticalSection stubbed inline_ok on both sides; both pass
   the same crit pointer (the shared chitin blob +0x2FC), exe through IAT
   slots 0x8472CC / 0x8472C8, ours through its platform wrappers
   ?EnterCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z /
   ?LeaveCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z (0x88B3B0/0x88B570;
   ours' imports are never bound in the raw image).  The malloc/free
   call sites in ours ARE direct [IAT] calls (0x1036BD0/0x1036BC8), so
   they ride the 'iat' slot-patch; exe side hooks its static CRT bodies
   0x7FC95B / 0x7FC984 / 0x7E9689.
5. pRes == NULL never driven: exe would enter the assert path
   (0x780C00 @0x789749) with terminal semantics the emu does not model;
   ours asserts.  The m_pData-NULL arm IS driven ('fresh').
6. Ours-only @__security_check_cookie inline_ok keep_eax (precedent
   c781E60).
"""
import struct
from pathlib import Path

# this blob + all fixture blobs live in the blk band (COMPARED); VT band
# excluded from compare (c465d50 precedent).
CASE = {
    'name': 'CDimm::Alloc', 'short': 'CDimm::Alloc',
    'exe': 0x789710, 'ours': ('map', '?Alloc@CDimm@@QAEHPAVCRes@@I@Z'),
    'convention': 'thiscall', 'this_class': 'CDimm', 'this_size': 0x2A8,
    'members': ('field_DA', 'field_D6', 'm_lServicedLow',
                'm_lServicedMedium'),
    'field_mapped': False, 'vptr_norm': True,
    'extra': {
        'malloc': 0x7FC95B,           # exe operator-new provider @0x78987C
        'malloc_ours': ('import', 'malloc'),
        'dl': 0x7FC984,               # exe operator-delete @0x789754
        'dl2': 0x7E9689,              # exe CRes delete @0x7897C2
        'dl_ours': ('import', 'free'),
        'rfl': 0x7879C0,              # ReduceFreedList @0x78977C
        'rfl_ours': ('map', '?ReduceFreedList@CDimm@@QAEXI@Z'),
        'dump': 0x785C10,             # Dump @0x7897BC / @0x7897D1
        'dump_ours': ('map', '?Dump@CDimm@@QAEHPAVCRes@@HH@Z'),
        'orf': 0x7898C6,              # vtable slot +0xC -> tail nop pocket
        'orf_ours': ('map', '?OnResourceFreed@CRes@@UAEHXZ'),
        'ecs': 0x8472CC,              # EnterCriticalSection IAT @0x789720
        'ecs_ours': ('map', '?EnterCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
        'lcs': 0x8472C8,              # LeaveCriticalSection IAT @0x789858
        'lcs_ours': ('map', '?LeaveCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
        'secchk_ours': ('map', '@__security_check_cookie@4'),
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
    },
    'returns': 'u32',
}

W = dict(pdata=0, psize=0x100, da=0, d6=0x2000000, orf=0, low=0)  # RAM cap (field_D6); kept outside our image range for the address lint
SETS = {
    # no old buffer: malloc + Yuki + TRUE
    'fresh': dict(W),
    # old m_pData freed (+8 -> 0, +0xDA -= psize), then malloc + Yuki + TRUE
    'refill': dict(W, pdata=1, psize=0x200, da=0x500),
    # +0xDA above the threshold with empty lists: ReduceFreedList, loops
    # skip, LeaveCS, early FALSE -- no malloc at all
    'over': dict(W, psize=0x40, da=0xC000000),
    # one serviced-low node whose CRes answers OnResourceFreed()==0 ->
    # Dump(res,0,0), no free; loops end on next==0; early FALSE
    'evict-low-keep': dict(W, psize=0x40, da=0xC000000, low=1, orf=0),
    # same node answering TRUE -> Dump(res,1,0) + free(res); early FALSE
    'evict-low-free': dict(W, psize=0x40, da=0xC000000, low=1, orf=1),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    pdb = Path(pe.path).with_suffix('.pdb')

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    pres = blk_alloc(0x50)   # CRes: +8 m_pData / +0x14 nSize / +0x40 gate
    cres2 = blk_alloc(0x50)  # the evicted CRes (list node data)
    node = blk_alloc(0x10)   # {next=0, data=cres2}
    old = blk_alloc(0x20)    # the live m_pData buffer ('refill')
    buf = blk_alloc(inp['psize'])  # malloc ret (both sides share it)
    pszb = blk_alloc(4)      # holds the by-value nSize ('val' push)
    m = Machine(side, pe, addrs[side], CASE['convention'], this, size,
                [('pres', pres, 0x50, 'ref'), ('psize', pszb, 4, 'val')])
    m.uc.mem_write(pszb, pack('<I', inp['psize']))

    if side == 'ours':
        import layout
        oi = layout.our_offsets(pdb, 'CDimm')
        off_da = oi['field_DA'][0]
        off_d6 = oi['field_D6'][0]
        off_low = layout.nested_offset(
            pdb, 'CDimm', ('m_lServicedLow', 'm_pNodeHead'))
        off_med = layout.nested_offset(
            pdb, 'CDimm', ('m_lServicedMedium', 'm_pNodeHead'))
        ri = layout.our_offsets(pdb, 'CRes')
        # exe offsets, listing-verified: +0xDA/+0xD6 @0x78976E / @0x789781,
        # low head +0xE @0x78978D, med head +0x2A @0x7897F2, CRes +8
        # @0x78972A, nSize +0x14 @0x789763, gate +0x40 @0x7897A3
        assert off_da == 0xDA
        assert off_d6 == 0xD6
        assert off_low == 0xE
        assert off_med == 0x2A
        assert ri['m_pData'][0] == 8
        assert ri['nSize'][0] == 0x14
        assert ri['field_40'][0] == 0x40
    else:
        off_da, off_d6, off_low, off_med = 0xDA, 0xD6, 0xE, 0x2A

    # CRes vtable (fixed band, excluded from compare): slot +0xC =
    # OnResourceFreed (exe call [edi]+0xC @0x7897AE; ours CRes.h 000C)
    m.uc.mem_map(0x1F000000, 0x2000)
    m.uc.mem_write(0x1F000000 + 0xC, pack('<I', a('orf')))

    # pRes plant; old buffer only 'live' in the refill set
    m.uc.mem_write(pres + 8, pack('<I', old if inp['pdata'] else 0))
    m.uc.mem_write(pres + 0x14, pack('<I', inp['psize']))
    m.uc.mem_write(cres2 + 0, pack('<I', 0x1F000000))  # vptr
    m.uc.mem_write(cres2 + 0x40, pack('<I', 0))        # eviction gate == 0
    m.uc.mem_write(node + 0, pack('<I', 0))            # next
    m.uc.mem_write(node + 8, pack('<I', cres2))        # data

    # CDimm state: thresholds + list heads (node planted when 'low')
    m.uc.mem_write(this + off_da, pack('<I', inp['da']))
    m.uc.mem_write(this + off_d6, pack('<I', inp['d6']))
    m.uc.mem_write(this + off_low, pack('<I', node if inp['low'] else 0))
    m.uc.mem_write(this + off_med, pack('<I', 0))

    # g_pChitin -> chitin blob (STACK band; the crit-section pointer arg is
    # masked): exe global 0x8CF6D8 @0x789710 / ours map global
    chitin = 0x10048000
    m.uc.mem_write(chitin + 0x2FC, pack('<I', 0x1004A000))
    if side == 'orig':
        m.uc.mem_write(0x8CF6D8, pack('<I', chitin))
    else:
        m.uc.mem_write(a('chitin'), pack('<I', chitin))

    def stub(name, addr, conv, nargs, pop, kind='code', **kw):
        d = {'name': name, 'kind': kind, 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

    # COMPARED calls: which size was requested, which buffers freed, which
    # resource reached Dump in which mode, what OnResourceFreed answered,
    # and the ReduceFreedList threshold.
    # Unbound IAT slots and unimported CRT wrappers land in garbage when
    # called raw: kind 'iat' patches the slot with the stub magic
    # (machine.add_stub).  Ours enters/leaves the crit through its
    # iwd2r_platform wrappers (0x88B3B0/0x88B570 via ILT 0x41278D), not
    # the kernel32 imports, so those hook flat by map name.
    iat = 'code' if side == 'orig' else 'iat'
    stub('malloc', a('malloc'), 'cdecl', 1, 0, kind=iat, rets=[buf],
         inline_ok=True)
    stub('dl', a('dl'), 'cdecl', 1, 0, kind=iat, inline_ok=True)
    stub('rfl', a('rfl'), 'thiscall', 1, 4, ret=0)
    stub('dump', a('dump'), 'thiscall', 3, 12, ret=0)
    stub('orf', a('orf'), 'thiscall', 0, 0, rets=[inp['orf']])
    if side == 'orig':
        stub('dl', a('dl2'), 'cdecl', 1, 0, inline_ok=True)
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
