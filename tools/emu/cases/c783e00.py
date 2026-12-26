"""CDimm::InternalDemand (exe 0x783E00) - void* thiscall(CRes* pRes):
the per-resource demand path.  Entry: refcount field_40++ (exe plain
inc, ours AtomicAdd - documented DEVIATION, runs real on ours),
field_8++, field_4=1.  RESID>>20 < m_nResFiles and RESID&0xFFF00000
< 0xFC000000: EnterCS(chitin+0x35C), loader-busy loop on
chitin+0x742 (flag stays 0 here), refcount<=0 -> zero it +
CResFile::OpenFile, refcount++, LeaveCS.  Dispatch on flags:
0x04 && pRes != field_CE && 0x10 CLEAR -> early arm: (pRes &&
(flags & 0x60) == 0) -> |=0x20, vcall [vptr+0x10], &= ~0x20,
|= 0x40; then tail (field_40==1 -> field_29C += nSize) and return
m_pData - NO critical sections, NO field_8--.  Else
EnterCS(chitin+0x314): flags & 0x10 -> PSR arm (field_0=1;
pRes == field_CE -> field_270 = CE + PartialServiceRequest(CE,
nSize); field_8--; field_0=0; field_4=0; LeaveCS; EnterCS(2FC);
field_270 == pRes -> the same dance under the 0x04 && 0x60-clear
guard).  Else flags & 0x04 -> quick arm: field_8--; field_4=0;
LeaveCS; the dance OUTSIDE CS; tail + return.  Else ServiceRequest
arm: field_270 = pRes, ServiceRequest, field_8--; field_4=0;
LeaveCS; EnterCS(2FC); dance; tail + return.

Reconstruction divergences found and FIXED before this case (see
docs/evidence/783E00.md): ours' early block tested RES_FLAG_0x10 SET
instead of CLEAR; the dance's vcall and 0x20->0x40 conversion were
missing; and the early/quick arms called OnResourceFreed (vtable
slot +0x0C) where the exe calls slot +0x10 (OnResourceServiced) at
all four dance sites.

Fixture: this = CDimm blob (compared band: field_0/field_4/field_8,
field_CE, field_270, field_29C writes observed) and pRes = CRes arg
block (dwFlags, m_pData=0x51500000, nSize=0x30, field_40=cnt,
RESID@0x4C).  g_pChitin cell planted both sides -> chitin band with
the loader flag chitin+0x742 = 0 (idle) and the CRes vtable band at
chitin+0x1000: slot +0x10 -> per-side dance stub (exe lands on a
synthetic page, ours on the real ?OnResourceServiced@CRes@@UAEXXZ).
m_ppResFiles[0] -> a preseed_heap CResFile band (the refcount++
write is tracked); m_nRefCount@0x8.  Enter/LeaveCriticalSection:
the exe calls them as direct `call dword ptr [iat]` so its IAT cells
0x8472CC/0x8472C8 are re-planted to the synthetic page; ours calls
the static iwd2r_platform cdecl wrappers
?EnterCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z instead, stubbed
there with kind 'code'.  Every callee is void or has its ret
ignored (EnterCS, LeaveCS, ServiceRequest, PartialServiceRequest,
OpenFile, the dance vcall): NO stub-ret control-flow flip exists
for this function - set sensitivity comes from INPUT flips instead
(0x10 polarity, refcount 0, RESID out of range, field_40 count,
field_CE aliasing).

Waivers:
1. ours' AtomicAdd helper (exe plain inc - the documented DEVIATION)
   runs REAL and unstubbed on ours so the field_40 increment still
   lands; ours-only inline code, invisible to the stub call compare,
   result compared in the CRes blob final state.
2. ours' dance stub = the real OnResourceServiced map address; exe =
   the synthetic page.  Both void, receiver (pRes) raw-compared.
3. SleepEx is never reached (loader flag idle in every set); the
   busy-loop re-entry shape is left to the doc exemption.
"""
import struct

CASE = {
    'name': 'CDimm::InternalDemand',
    'short': 'CDimm::InternalDemand',
    'exe': 0x783E00,
    'ours': ('map', '?InternalDemand@CDimm@@QAEPAXPAVCRes@@@Z'),
    'convention': 'thiscall', 'this_class': 'CDimm', 'this_size': 0x2A8,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'extra': {
        'gchitin_orig': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'sr_orig': 0x788860,    # CDimm::ServiceRequest(CRes*)
        'sr_ours': ('map', '?ServiceRequest@CDimm@@QAEXPAVCRes@@@Z'),
        'psr_orig': 0x787830,   # CDimm::PartialServiceRequest(CRes*,UINT)
        'psr_ours': ('map', '?PartialServiceRequest@CDimm@@QAEXPAVCRes@@I@Z'),
        'open_orig': 0x78A2F0,  # CResFile::OpenFile
        'open_ours': ('map', '?OpenFile@CResFile@@QAEHXZ'),
        'onserviced_ours': ('map', '?OnResourceServiced@CRes@@UAEXXZ'),
        'entcs_ours': ('map', '?EnterCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
        'levcs_ours': ('map', '?LeaveCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
    },
    'returns': 'ptr',
}

# Per-set inputs: flags (CRes dwFlags), rc (CResFile m_nRefCount),
# resid (CRes RESID@0x4C), cnt (CRes field_40 demand count), ce
# (field_CE aliases pRes), nr (m_nResFiles).
SETS = {
    # flags 0: resfile block, then ServiceRequest arm, no dance
    'ok': dict(),
    # refcount 0 -> OpenFile called, refcount 0->1
    'open-arm': dict(rc=0),
    # flags 0x10 + pRes == field_CE -> PSR arm, dance guard fails
    'psr': dict(flags=0x10, ce=True),
    # PSR arm with 0x04 set: the 2FC dance RUNS (0x10 -> 0x40)
    'psr-dance': dict(flags=0x14, ce=True),
    # The exe's early arm (0x783EF9-0x783F34: flags 4 only, != CE, no lock)
    # has no set: ours sends a loaded resource through the locked steps, a
    # DEVIATION (src/CDimm.cpp).
    # 0x10 polarity set: flags 4|0x10, !=CE -> exe PSR arm without
    # the PSR call (ours pre-fix took a bare |=0x20 early return)
    'busy0x10': dict(flags=0x14),
    # RESID index >= m_nResFiles: resfile block skipped entirely
    'no-resfile': dict(resid=0x00300000),
    # field_40 = 2: tail skips the field_29C += nSize
    'counted': dict(cnt=2),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    a = lambda n: addrs[n + ('_ours' if side == 'ours' else '_orig')]

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    res = blk_alloc(0x80)
    page = blk_alloc(0x100)
    m = Machine(side, pe, addrs[side], CASE['convention'], this, size,
                [('pRes', res, 0x80, 'ref')])

    chitin = blk_alloc(0x1100)
    vt = chitin + 0x1000
    tgt = a('onserviced') if side == 'ours' else page
    m.uc.mem_write(a('gchitin'), pack('<I', chitin))
    m.uc.mem_write(chitin + 0x742, pack('<I', 0))
    m.uc.mem_write(vt + 0x10, pack('<I', tgt))

    rf = m.preseed_heap(0x40, bytes(0x40), 0)
    pp = blk_alloc(4)
    m.uc.mem_write(pp, pack('<I', rf))

    flags = inp.get('flags', 0)
    nr = inp.get('nr', 2)
    resid = inp.get('resid', 0x00000000)
    cnt = inp.get('cnt', 1)
    for off, val in ((0x0, vt), (0x4, flags), (0x8, 0x51500000),
                     (0x14, 0x30), (0x40, cnt), (0x4C, resid)):
        m.uc.mem_write(res + off, pack('<I', val))
    # legacy dance slot: the stale (pre-fix) ours binary calls [vptr+0x0C]
    # in the early/quick arms; a stub there makes those pre-fix runs
    # complete so the sensitivity DIFFs are state/call diffs, not crashes.
    # On the fixed binary neither side ever calls slot +0x0C.
    m.uc.mem_write(vt + 0xC, pack('<I', page + 0x30))
    m.uc.mem_write(rf + 8, pack('<I', inp.get('rc', 1)))

    for off, val in ((0x0, 0), (0x4, 0), (0x8, 0), (0xE2, nr),
                     (0x270, 0), (0x29C, 0)):
        m.uc.mem_write(this + off, pack('<I', val))
    m.uc.mem_write(this + 0xCE, pack('<I', res if inp.get('ce') else 0))
    m.uc.mem_write(this + 0xEC, pack('<I', pp))

    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

    ent, lev = page + 0x10, page + 0x20
    if side != 'ours':
        m.uc.mem_write(0x8472CC, pack('<I', ent))
        m.uc.mem_write(0x8472C8, pack('<I', lev))
    # ours' CS calls go through the static iwd2r_platform wrappers
    # (cdecl, no IAT deref at the call site); the exe calls the IAT
    # cells stdcall.  Same stub names, per-side conv/pop to match each
    # side's call shape.  Args raw-ignored (same chitin band).  Not
    # compared: ours also covers the list and flag changes (field_2FC).
    cs_conv = 'cdecl' if side == 'ours' else 'stdcall'
    cs_pop = 0 if side == 'ours' else 4
    stub('EnterCriticalSection', a('entcs') if side == 'ours' else ent,
         cs_conv, 1, cs_pop, arg_masks=[None], inline_ok=True,
         default={'ret': 0})
    stub('LeaveCriticalSection', a('levcs') if side == 'ours' else lev,
         cs_conv, 1, cs_pop, arg_masks=[None], inline_ok=True,
         default={'ret': 0})
    stub('OnResourceServiced', tgt, 'thiscall', 0, 0,
         arg_masks=[None], default={'ret': 0})
    stub('OnResourceFreed', page + 0x30, 'thiscall', 0, 0,
         arg_masks=[None], default={'ret': 0})
    stub('ServiceRequest', a('sr'), 'thiscall', 1, 4,
         arg_masks=[None], default={'ret': 0})
    stub('PartialServiceRequest', a('psr'), 'thiscall', 2, 8,
         arg_masks=[None, None], default={'ret': 0})
    stub('CResFile::OpenFile', a('open'), 'thiscall', 0, 0,
         arg_masks=[None], default={'ret': 0})
    return m
