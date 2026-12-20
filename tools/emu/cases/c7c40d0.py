"""Differential case for CVidImage::SetPolyColor
(exe 0x7C40D0, evidence docs/evidence/7C40D0.md).

exe shape (69 bytes, thiscall dwFlags ret 4; dwFlags unused):
  push 1.0f x4; call dword ptr [0x9075A8]   ; CVideo3d::glColor4f (stdcall)
  eax = [0x8CF6D8]                          ; g_pChitin
  eax = [eax+0x3C4]                         ; pActiveEngine (CChitin, inlined
  test eax, eax                             ;  GetCurrentVideoMode)
  je null -> xor eax,eax; push 0; mov ecx,eax; call 0x7BEA80
  else  eax = [eax+4]                       ; CWarp::pVidMode
        push 0; mov ecx,eax; call 0x7BEA80  ; CVidMode::CheckResults3d
  ret 4

ours (map ?SetPolyColor@CVidImage@@QAEXI@Z 0x830D40, verified same):
  call dword ptr [0xEF6C3C]                 ; CVideo3d::glColor4f static PFN
  mov ecx,[0xECC280]; call GetCurrentVideoMode (REAL, out-of-line: exe has
  it inlined -- allowed asymmetry, real code over preseeded fake data);
  push 0; mov ecx,eax; call CheckResults3d (stubbed); ret 4.

Fixtures:
- glColor4f is a static PFN slot called through -- stub kind:'iat' at the
  slot on BOTH sides (machine rewrites the slot to its stub page);
  PFNGLCOLOR4FPROC is stdcall (callee pops 16, neither call site cleans).
- CheckResults3d stubbed thiscall 1 arg pop 4 on both sides.
- g_pChitin preseeded per side (exe literal 0x8CF6D8; ours by map symbol
  ?g_pChitin@@3PAVCChitin@@A); pActiveEngine / pVidMode offsets read LIVE
  from layout (exe literals 0x3C4 / 4 are the exe side only).
- this unused on both sides (never dereferenced).
"""
import struct
from pathlib import Path

EXE = {
    'glcolor': 0x9075A8,       # CVideo3d::glColor4f static PFN slot
    'gchitin': 0x8CF6D8,       # g_pChitin
    'check3d': 0x7BEA80,       # CVidMode::CheckResults3d
}

OURS = {
    'glcolor': ('map', '?glColor4f@CVideo3d@@2P6GXMMMM@ZA'),
    'gchitin': ('map', '?g_pChitin@@3PAVCChitin@@A'),
    'check3d': ('map', '?CheckResults3d@CVidMode@@QAEHH@Z'),
}

CASE = {
    'name': 'CVidImage::SetPolyColor',
    'short': 'CVidImage::SetPolyColor',
    'exe': 0x7C40D0,
    'ours': ('map', '?SetPolyColor@CVidImage@@QAEXI@Z'),
    'convention': 'thiscall',
    'this_class': 'CVidImage',
    'this_size': 0x10,
    'members': (),
    'field_mapped': False,
    'extra': {**{k + '_orig': v for k, v in EXE.items()},
              **{k + '_ours': v for k, v in OURS.items()}},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    import layout
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    suffix = '_orig' if side == 'orig' else '_ours'
    src = EXE if side == 'orig' else OURS
    a = {k: addrs[k + suffix] for k in src}

    if side == 'orig':
        off_engine, off_vid = 0x3C4, 4
    else:
        pdb = Path(pe.path).with_suffix('.pdb')
        off_engine = layout.our_offsets(pdb, 'CChitin')['pActiveEngine'][0]
        off_vid = layout.our_offsets(pdb, 'CWarp')['pVidMode'][0]

    fakevm = blk_alloc(0x40)
    fakeengine = blk_alloc(0x40)
    fakechitin = blk_alloc(0x800)
    this = blk_alloc(CASE['this_size'])
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('flags', blk_alloc(4), 4, 'val')])
    m.set_arg('flags', 0, struct.pack('<I', inp['flags']))

    engine = fakeengine if inp['engine_set'] else 0
    m.uc.mem_write(a['gchitin'], struct.pack('<I', fakechitin))
    m.uc.mem_write(fakechitin + off_engine, struct.pack('<I', engine))
    if engine:
        m.uc.mem_write(fakeengine + off_vid, struct.pack('<I', fakevm))

    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

    # static PFN slot: 'iat' kind (machine redirects the slot to its page)
    m.add_stub({'name': 'CVideo3d::glColor4f', 'kind': 'iat',
                'addr': a['glcolor'], 'conv': 'cdecl', 'nargs': 4, 'pop': 16,
                'default': {'ret': 0}})
    stub('CVidMode::CheckResults3d', a['check3d'], 'thiscall', 1, 4,
         default={'ret': 0})
    return m


SETS = {
    # active engine set: CheckResults3d called on its pVidMode
    'vm-set': dict(flags=0x2A, engine_set=True),
    # pActiveEngine NULL: GetCurrentVideoMode -> NULL, this=NULL call
    'vm-null': dict(flags=0x2A, engine_set=False),
}
