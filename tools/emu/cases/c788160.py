"""CASE 0x788160 CDimm::RequestsPendingCount() (ours
?RequestsPendingCount@CDimm@@QAEHXZ, src/CDimm.cpp:2265; the sum of the
three request-list counts under g_pChitin->field_2FC's critical section).

exe body 0x788160-0x7881a0 vs ours 0x4b9cc0-0x4b9cff: SAME shape --
EnterCriticalSection(&g_pChitin->field_2FC) / read the three inlined
CPtrList::GetCount results DIRECTLY off the this pointer / leave /
lea+add the sum, ret.  exe: mov eax,[0x8cf6d8] (g_pChitin); add eax,0x2fc;
push; call [0x8472cc] (kernel32!EnterCriticalSection IAT); counts
edi=[esi+0x6a], ebx=[esi+0x86], esi=[esi+0xa2]; call [0x8472c8]
(LeaveCriticalSection); lea eax,[esi+ebx]; add eax,edi.
ours: mov eax,[0xecc280] (?g_pChitin@@3PAVCChitin@@A); add eax,0x2fc (SAME
chitin critical-section offset); call ILT 0x4124ae ->
?EnterCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z 0x889ac0 (our platform
shim, cdecl void); counts [esi+0x6a]/[esi+0x86]/[esi+0xa2] (SAME list
count offsets both sides -- GetCount is inlined to a member read, no
call); call ILT 0x40e39f -> ?LeaveCriticalSection@@... 0x889c80.

Compared stub pairs (same name both sides, per-side kind/conv/pop --
exe calls stdcall imports through the IAT, ours calls its cdecl void
platform shims through ILTs):
- 'ent' EnterCriticalSection  exe IAT 0x8472CC  ours 0x889ac0
  nargs 1, pop 4 (exe) / 0 (ours); arg0 = &g_pChitin->field_2FC compared
  -- both sides' build() resets the module blk cursor (BLK_PTR[0] =
  BLK_LO, the c786E50 precedent) so chitin lands at the same blk+X and
  the arg normalizes to 'blk+0x2fc' on BOTH sides, pinning the chitin
  +0x2FC offset the listings show; ret default 0 both sides (body
  ignores it, ours' shim is void).
- 'lea' LeaveCriticalSection  exe IAT 0x8472C8  ours 0x889c80  same shape.

The three count fields are planted directly at this+0x6A / +0x86 / +0xA2
-- the real CPtrList::GetCount bodies are inlined to those member reads
on both compilers, so no list objects are needed (nothing dereferences
the list heads).

Sets: rp-zero (0/0/0 -> 0) / rp-lo (1/0/0) / rp-mixed (2/5/9 -> 16) /
rp-big (0x1234/0x5678/0x9abc, sum crosses 16 bits to prove all three
terms are added).
"""
import struct

CASE = {
    'name': 'CDimm::RequestsPendingCount',
    'short': 'DimmReqPend',
    'exe': 0x788160,
    'ours': ('map', '?RequestsPendingCount@CDimm@@QAEHXZ'),
    'convention': 'thiscall',
    'this_class': 'CDimm',
    'this_size': 0x100,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',
    'image': [],
    'extra': {
        'ent': 0x8472CC,
        'ent_ours': ('map',
                     '?EnterCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
        'lea': 0x8472C8,
        'lea_ours': ('map',
                     '?LeaveCriticalSection@@YAXPAUCRITICAL_SECTION@@@Z'),
        'chitin': 0x8CF6D8,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
    },
}

W = dict(lo=0, med=0, hi=0)
SETS = {
    'rp-zero': dict(W),
    'rp-lo': dict(W, lo=1),
    'rp-mixed': dict(W, lo=2, med=5, hi=9),
    'rp-big': dict(W, lo=0x1234, med=0x5678, hi=0x9abc),
}


def build(side, inp, pe, addrs, ctx):
    from machine import Machine, blk_alloc, BLK_LO, BLK_PTR

    # per-SIDE cursor reset: pins blk-derived records (the &field_2FC stub
    # arg) at the same blk+X both sides -- run.py resets per SET only.
    BLK_PTR[0] = BLK_LO

    pack = struct.pack
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    orig = side == 'orig'

    this = blk_alloc(0x100)
    chitin = blk_alloc(0x800)
    m = Machine(side, pe, addrs['orig' if orig else 'ours'],
                'thiscall', this, 0x100, [])
    m.uc.mem_write(a('chitin'), pack('<I', chitin))
    m.uc.mem_write(this + 0x6A, pack('<I', inp['lo']))
    m.uc.mem_write(this + 0x86, pack('<I', inp['med']))
    m.uc.mem_write(this + 0xA2, pack('<I', inp['hi']))

    m.add_stub({'name': 'EnterCriticalSection',
                'kind': 'iat' if orig else 'code', 'addr': a('ent'),
                'conv': 'stdcall' if orig else 'cdecl', 'nargs': 1,
                'pop': 4 if orig else 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'LeaveCriticalSection',
                'kind': 'iat' if orig else 'code', 'addr': a('lea'),
                'conv': 'stdcall' if orig else 'cdecl', 'nargs': 1,
                'pop': 4 if orig else 0, 'default': {'ret': 0}})

    return m
