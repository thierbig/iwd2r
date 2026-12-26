"""0x554D20 CVisualEffect::Load -- FindKey-miss arm only.

That arm is the ONLY path any shipped resource can reach (evidence doc
disposition #246 A4: CHITIN.KEY has 25,819 resources and ZERO of type 1020
VEF, Override has no .VEF, so FindKey(ref,1020,TRUE) is always NULL; both
Fire call sites gate on m_sVisualEffect != "").

Semantics verified (exe 0x554D20-0x554EF5, ours src/CVisualEffect.cpp:258-268):
- cdecl STATIC entry (no this): six stack args (CString res by value,
  CGameArea* pArea, const CPoint& pos, LONG targetId, const CPoint&
  targetPos, LONG height), bare `ret` 0x554EF5 (caller cleans 24); ours
  identical static cdecl.  SEH prologue (push -1/0x81e5b0, fs:[0] swap) --
  harness maps FS through the GDT/TIB (machine.py:38).
- fallback read 0x554D3C-63: targetPos == (-1,-1) -> target = pos else
  target = targetPos.  In this arm target lives only in edi/ebp (the
  member stores are success-path only), so the branch is not
  state-observable; both sides take the same branch because the compared
  bytes are planted identically.
- res.MakeUpper() 0x7FD0F0 @0x554D67, CResRef ctor 0x78A970 @0x554D75,
  CDimmKeyTable::FindKey(&ref,0x3FC,TRUE) 0x78B410 @0x554D92 (thiscall pop
  12, receiver [0x8CF6DC]+0x78E; receiver lane masked -- ours folds its own
  cDimm.m_cKeyTable member offsets, layout drift not semantics), NULL ->
  return INVALID_INDEX global [0x851878] = 0xFFFFFFFF @0x554ECA, by-value
  res dtor 0x7FCC1A @0x554EDC, bare ret.  ours mirrors the same order
  (target -> MakeUpper -> CResRef ref(res) -> FindKey==NULL -> return
  CGameObjectArray::INVALID_INDEX).
- Stubs are the no-op CString identities from c4037a0 (MakeUpper/dtor
  never deref the fixture CString).  FindKey ret 0 pins the miss arm on
  both sides; the two sets drive both fallback input shapes.  No seam
  seeding: chitin globals stay 0 (image .data) and the receiver is never
  dereferenced by the stub.
"""

CASE = {
    'name': 'CVisualEffect::Load',
    'short': 'CVisualEffect::Load FindKey-miss arm',
    'exe': 0x554D20,
    'ours': 'CVisualEffect::Load',
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 0,
    'members': (),
    'field_mapped': False,
    'vptr_norm': True,
    'returns': 'u8',
    'extra': {
        'upper_orig': 0x7FD0F0,     # exe CString::MakeUpper
        'upper_ours': ('map', '?MakeUpper@CString@@QAEXXZ'),
        'refct_orig': 0x78A970,     # exe CResRef::CResRef(const CString&)
        'refct_ours': ('map', '??0CResRef@@QAE@ABVCString@@@Z'),
        'fkey_orig': 0x78B410,      # exe CDimmKeyTable::FindKey
        'fkey_ours': ('map',
                      '?FindKey@CDimmKeyTable@@QAEPAUCDimmKeyTableEntry@@'
                      'ABVCResRef@@HH@Z'),
        'csdtor_orig': 0x7FCC1A,    # exe CString_Destruct
        'csdtor_ours': ('map', '??1CString@@QAE@XZ'),
    },
}

SETS = {
    's01-fallback': {'px': 100, 'py': 200, 'tx': -1, 'ty': -1,
                     'tid': 0x1234, 'h': 0x10},
    's02-direct': {'px': 100, 'py': 200, 'tx': 500, 'ty': 700,
                   'tid': 0x4321, 'h': 0x22},
}


def build(side, inp, pe, addrs, ctx):
    import struct
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    p = struct.pack
    BLK_PTR[0] = BLK_LO

    # deterministic fixture allocation order both sides -> same addresses
    rescell = blk_alloc(4)      # by-value CString res (a pointer object)
    areacell = blk_alloc(4)     # pArea (unread in this arm)
    poscell = blk_alloc(4)      # const CPoint& pos
    tpcell = blk_alloc(4)       # const CPoint& targetPos
    idcell = blk_alloc(4)       # targetId
    hcell = blk_alloc(4)        # height
    posblob = blk_alloc(8)      # pos pointee (exe inline-derefs 0x554D40)
    tpblob = blk_alloc(8)       # targetPos pointee (0x554D40/0x554D51)
    sobj = blk_alloc(0x20)      # CString pointee (never deref'd: no-op stubs)
    areaobj = blk_alloc(0x20)   # pArea pointee (never deref'd)

    m = Machine(side, pe, addrs[side], 'cdecl', 0, 0,
                [('res', rescell, 4, 'val'),
                 ('pArea', areacell, 4, 'val'),
                 ('pos', poscell, 4, 'val'),
                 ('targetId', idcell, 4, 'val'),
                 ('targetPos', tpcell, 4, 'val'),
                 ('height', hcell, 4, 'val')])
    w = m.uc.mem_write
    w(rescell, p('<I', sobj))
    w(areacell, p('<I', areaobj))
    w(poscell, p('<I', posblob))
    w(tpcell, p('<I', tpblob))
    w(posblob, p('<ii', inp['px'], inp['py']))
    w(tpblob, p('<ii', inp['tx'], inp['ty']))
    m.set_arg('targetId', 0, p('<I', inp['tid']))
    m.set_arg('height', 0, p('<I', inp['h']))

    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop, 'default': {'ret': 0}}
        d.update(kw)
        m.add_stub(d)

    # no-op identities (c4037a0 precedent)
    stub('CString::MakeUpper', addrs['upper_' + side], 'thiscall', 0, 0)
    stub('CString::~CString', addrs['csdtor_' + side], 'thiscall', 0, 0)
    # CResRef ref(res): thiscall(this=&ref, &res), callee cleans 4; both
    # lanes are STACK* locals of the Load frame, compared as-is
    stub('CResRef::CResRef(const CString&)', addrs['refct_' + side],
         'thiscall', 1, 4)
    # FindKey(ref, 1020, TRUE) -> NULL pins the miss arm (the only shipped-
    # reachable path).  Receiver [chitin]+0x78E vs ours' folded
    # cDimm.m_cKeyTable offsets: masked (layout drift, not semantics);
    # &ref and the two ints are compared.
    stub('CDimmKeyTable::FindKey', addrs['fkey_' + side], 'thiscall', 3, 12,
         arg_masks=[0, None, None, None])
    return m
