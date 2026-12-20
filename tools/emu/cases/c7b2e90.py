"""0x7B2E90 CVidBitmap::GetBitCount(BOOL bDemanded) -- bit-depth getter
(evidence docs/evidence/7B2E90.md).  First case of the CVidBitmap
getter shape (0x7B2E90 / 0x7B2ED0 / 0x7B2F60 clone family): a small
leaf that delegates to the pRes pointee (CResHelper<CResBitmap,1>
base, pRes at this+0xA4 both images -- exe listing 0x7B2E9D /
ours' PDB 0xA4, the latter resolved live via layout.our_offsets).

Exe flow (0x7B2E90-0x7B2ECA, ret 4, one stack arg bDemanded; no SEH
frame, no /GS cookie): esi = ecx (this); ebx = [esp+8] (bDemanded);
test ebx,ebx / jne 0x7B2EA8 -- !bDemanded: ecx = [esi+0xA4], call
0x77EC60 CRes::Demand (result discarded); ecx = [esi+0xA4], call
0x77ECA0 CResBitmap::GetBitDepth (SHORT in eax), edi = eax; test
ebx,ebx / jne 0x7B2EC4 -- !bDemanded: ecx = [esi+0xA4], call 0x77F190
CRes::Release; mov ax,di; pop edi/esi/ebx; ret 4.  NOTE the exe never
NULL-checks pRes here -- it derefs [esi+0xA4] unconditionally -- and
ours' source (src/CVidBitmap.cpp GetBitCount) has no guard either.

Ours (0x819EA0-0x819EE3, verified in the build disasm): same shape
call-for-call -- Demand 0x413304, GetBitDepth 0x407315, Release
0x405420 (ILT thunks into ours' CRes/CResBitmap symbols) -- no
secchk, no memset, no SEH.  One codegen widening: ours movzx-es the
SHORT result (movzx esi,ax at 0x819EC9 / movzx eax,ax at 0x819EDE)
and returns the zero-extended eax, while the exe's `mov ax,di`
(0x7B2EC4) leaves eax's high word holding whatever the GetBitDepth
stub returned -- with the stub returning a clean 0x34 (zero high
word) both images return eax = 0x34, so the widened compare sees the
same value (the exe's high-word garbage is ABI-unspecified, the same
story as the SetType arg-mask waiver in c7b2a40/c7b2ad0).

Sets: bDemanded 0 (Demand + GetBitDepth + Release) and 1 (GetBitDepth
only) -- the two input arms, no machine-state reads beyond this and
the pRes load, stub returns constant.

Stub waivers, none hiding a ported-logic diff (all three callees are
out-of-body CRT/resource plumbing; the getters' own field reads stay
real):
- CRes::Demand stubbed BOTH sides (exe 0x77EC60 / ours
  ?Demand@CRes@@QAEPAXXZ, thiscall 0/0): the res-lock acquire walks
  the CDimm resource-manager lists (real file I/O lane below); the emu
  has no resmanager.  Ret: the fixture's fake-res block (a real
  non-NULL pointer) so any Demand-result consumer sees the same
  value; GetBitCount discards it.
- CResBitmap::GetBitDepth stubbed BOTH sides (exe 0x77ECA0 / ours
  ?GetBitDepth@CResBitmap@@QAEHXZ, thiscall 0/0): reads the loaded
  BITMAP header through pRes's own resource buffer -- no loaded
  resource exists in the emu.  Ret 0x34 both sides: pins the return
  lane (and the SHORT widening above) with a distinguishable value.
- CRes::Release stubbed BOTH sides (exe 0x77F190 / ours
  ?Release@CRes@@QAEHXZ, thiscall 0/0): the res-lock release, the
  Demand twin; ret 0.
- Expected verdict EQUAL: no member writes, no vtable stores, no
  image-span values -- both sides end with eax = 0x34 and this
  untouched.
"""

import struct

CASE = {
    'name': 'CVidBitmap::GetBitCount',
    'short': 'CVidBitmap::GetBitCount',
    'exe': 0x7B2E90,
    'ours': ('map', '?GetBitCount@CVidBitmap@@QAEFH@Z'),
    'convention': 'thiscall',
    'this_class': 'CVidBitmap',
    'this_size': 0xBA,
    # members (): the body WRITES nothing to this -- pRes is only read
    # (the exe-side layout table can not resolve it: the
    # CResHelper<CResBitmap,1> template base has no exe header, the
    # exe_offsets_dir "assumed empty" warning; the fixture still plants
    # it per side, exe 0xA4 frozen / ours from the live PDB).
    'members': (),
    'field_mapped': False,
    'extra': {
        'demand_orig': 0x77EC60,        # frozen: CResBitmap::Demand
        'demand_ours': ('map', '?Demand@CResBitmap@@QAEPAXXZ'),
        'gbd_orig': 0x77ECA0,           # frozen: CResBitmap::GetBitDepth
        'gbd_ours': ('map', '?GetBitDepth@CResBitmap@@QAEHXZ'),
        'rel_orig': 0x77F190,           # frozen: CRes::Release
        'rel_ours': ('map', '?Release@CRes@@QAEHXZ'),
    },
    'returns': 'u32',
}


def build(side, inp, pe, addrs, ctx):
    from pathlib import Path
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO                    # same block addresses both sides

    this = blk_alloc(CASE['this_size'])
    fakeres = blk_alloc(0x20)              # non-NULL pRes pointee (unread)

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('bd', blk_alloc(4), 4, 'val')])
    m.set_arg('bd', 0, struct.pack('<I', inp['bd']))

    # pRes = the fake res block.  Exe offset frozen from the listing
    # (0x7B2E9D mov ecx,[esi+0xa4]); ours resolved live from the build
    # PDB (never pinned -- the CResHelper<CResBitmap,1> base could move).
    if side == 'ours':
        import layout
        pres = layout.our_offsets(Path(pe.path).with_suffix('.pdb'),
                                  'CVidBitmap')['pRes'][0]
    else:
        pres = 0xA4
    m.set_this(pres, struct.pack('<I', fakeres))

    def stub(name, addr, conv, nargs, pop, masks=None, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        if masks is not None:
            d['arg_masks'] = masks
        d.update(kw)
        m.add_stub(d)

    stub('CResBitmap::Demand', addrs['demand_' + side], 'thiscall', 0, 0,
         default={'ret': fakeres})
    stub('CResBitmap::GetBitDepth', addrs['gbd_' + side], 'thiscall', 0, 0,
         default={'ret': 0x34})
    stub('CRes::Release', addrs['rel_' + side], 'thiscall', 0, 0,
         default={'ret': 0})
    return m


SETS = {
    # !bDemanded: Demand -> GetBitDepth -> Release, return the depth.
    'bd0-demand-release': dict(bd=0),
    # bDemanded: GetBitDepth only (no lock round-trip).
    'bd1-direct': dict(bd=1),
}
