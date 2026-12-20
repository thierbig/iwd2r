"""0x7B2ED0 CVidBitmap::GetImageDimensions(CSize& size, uchar bDemanded)

exe 0x7B2ED0, ret 8, no SEH / no /GS cookie:

  0x7B2ED0  push ebp; mov ebp,esp; push esi; mov esi,ecx
  0x7B2ED6  test esi,esi           ; NULL this -> UtilAssert(0x780C00) with
  0x7B2ED8  jne  0x7B2EE0          ; (0x1c6d,0x8bac90,0x8afc08,0), then a
                                   ; recheck and xor eax,eax / ret 8.  The
                                   ; fixture never passes NULL this, so the
                                   ; assert arm is not exercised (ours' arm
                                   ; is the same shape: assert 0x4069ec then
                                   ; int3, noreturn).
  0x7B2EE0  (bDemanded != 0, [ebp+0xC]):
            push [esi+0xB6]        ; m_bDoubleSize
            push [ebp+8]           ; size (CSize&)
            mov  ecx,[esi+0xA4]    ; pRes (CResHelper<CResBitmap,1> base)
            call 0x77EF70          ; CResBitmap::GetImageDimensions
            mov  eax,1
            ret  8                 ; no Demand, no Release
  0x7B2EF1  (bDemanded == 0):
            call 0x77EC60          ; CRes::Demand
            test eax,eax
            je   -> xor eax,eax; ret 8        ; Demand() == NULL arm
            push [esi+0xB6]; push [ebp+8]
            mov  ecx,[esi+0xA4]
            call 0x77EF70          ; CResBitmap::GetImageDimensions
            call 0x77F190          ; CRes::Release
            mov  eax,1
            ret  8

ours ?GetImageDimensions@CVidBitmap@@QAEHAAVCSize@@E@Z (map 0x819F00,
from /tmp/t153/ours_getters.txt) is call-for-call the same: entry assert
0x4069ec (only on NULL this), callees Demand 0x413304 / GetImageDimensions
0x4097c8 / Release 0x405420 (ILT thunks), Demand-NULL arm falls through
with eax = 0, ret 8.  No secchk / memset / SEH in ours.

Fixture: size out-param is a ('sz', blk, 8, 'ref') stack arg -- the
CResBitmap::GetImageDimensions stub writes cx=0x140 / cy=0xC0 THROUGH the
pointer in stack slot 0 ('writes': [(0, [0x140, 0xC0])], machine.py takes
(slot, [(val, nbytes)]) where slot indexes STACK args), identically on both
sides.  pRes is planted per side (exe 0xA4 frozen from the listing above;
ours resolved live from the build PDB via layout.our_offsets -- never
pinned); CASE['members'] = () because the body writes nothing to this and
the exe-side layout table cannot resolve CResHelper<CResBitmap,1>
template-base members ("assumed empty" harness warning).

Stub waivers (inline_ok-free, both sides stubbed identically):
- CRes::Demand, CRes::Release, CResBitmap::GetImageDimensions: the
  demand/release refcount plumbing and the inner resolver are separate
  units; the demand-null set scripts Demand to return 0 once
  (default={'rets':[0]}) to cover the Demand()==NULL -> FALSE arm.
"""
import struct

CASE = {
    'name': 'CVidBitmap::GetImageDimensions',
    'short': 'CVidBitmap::GetImageDimensions',
    'exe': 0x7B2ED0,
    'ours': ('map', '?GetImageDimensions@CVidBitmap@@QAEHAAVCSize@@E@Z'),
    'convention': 'thiscall',
    'this_class': 'CVidBitmap',
    'this_size': 0xBA,
    # members (): the body WRITES nothing to this -- size is written through
    # the ref arg and pRes / m_bDoubleSize are only read (the exe-side layout
    # table can not resolve CResHelper<CResBitmap,1> template-base members
    # like pRes: the exe_offsets_dir "assumed empty" warning).  The fixture
    # still plants pRes per side, exe 0xA4 frozen / ours from the live PDB.
    'members': (),
    'field_mapped': False,
    'extra': {
        'demand_orig': 0x77EC60,        # frozen: CResBitmap::Demand
        'demand_ours': ('map', '?Demand@CResBitmap@@QAEPAXXZ'),
        'gid_orig': 0x77EF70,           # frozen: CResBitmap::GetImageDimensions
        'gid_ours': ('map', '?GetImageDimensions@CResBitmap@@QAEXAAVCSize@@H@Z'),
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
    sizeblk = blk_alloc(8)                 # CSize out-param, stub-written
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('sz', sizeblk, 8, 'ref'),
                 ('bd', blk_alloc(4), 4, 'val')])
    m.set_arg('bd', 0, struct.pack('<I', inp['bd']))
    # pRes = the fake res block.  Exe offset frozen from the listing
    # (0x7B2EF6 mov ecx,[esi+0xa4]); ours resolved live from the build PDB.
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

    # Demand returns the fake res block; the demand-null set scripts a
    # single 0 return (sequence exhausts to 0) to take the NULL arm.
    demand_ret = {'rets': [0]} if inp.get('demand_null') else \
        {'ret': fakeres}
    stub('CResBitmap::Demand', addrs['demand_' + side], 'thiscall', 0, 0,
         default=demand_ret)
    # void CResBitmap::GetImageDimensions(CSize&, int): writes cx/cy
    # through the CSize& held in stack slot 0 (0x320x0x190 in both
    # exe/ours semantics -- the value is stub-chosen, not body-chosen).
    stub('CResBitmap::GetImageDimensions', addrs['gid_' + side],
         'thiscall', 2, 8, writes=[(0, [0x140, 0xC0])])
    stub('CRes::Release', addrs['rel_' + side], 'thiscall', 0, 0,
         default={'ret': 0})
    return m


SETS = {
    'bd0-demand-release': dict(bd=0),
    'bd1-direct': dict(bd=1),
    'bd0-demand-null': dict(bd=0, demand_null=True),
}
