"""0x5FF320 CUIPanel::SetBackgroundResRef -- emulator case.

Shape (exe 0x5FF320..0x5FF44C; ours
?SetBackgroundResRef@CUIPanel@@QAEXVCResRef@@H@Z): sets the panel's
background MOS.  Ours delegates to the embedded CVidMosaic's inherited
CResHelper<CResMosaic,1004>::SetResRef (src/CRes.h:93) and then stores
m_bDoubleSize; the exe inlines that whole helper body into the panel
function operating on the CVidMosaic subobject at +0x3E (bLoading +0xDE,
pRes +0xE2, cResRef +0xE6, m_bDoubleSize +0xEE == CVidMosaic+0xB0), so
the compared streams are the shared callee shapes, not the call sites:

  1. cNewResRef == cResRef (exe: two inline dword compares at 0x5ff32a;
     ours: real CResRef operator!=) -> only the m_bDoubleSize store.
  2. pRes != 0 && cResRef != "" && bLoading -> CRes::CancelRequest.
  3. cNewResRef == "" -> pRes = 0, cResRef = "" (operator= LPCTSTR).
  4. else CDimm::GetResObject(&cNewResRef, 0x3EC, TRUE) through
     [g_pChitin]+0x542: NULL -> pRes = 0, cResRef = ""; hit -> pRes =
     new, bLoading = 1, CRes::Request, cResRef = cNewResRef
     (operator= const CResRef&).
  5. Unconditional bDoubleSize store (+0xEE), ret 0xC (void).

Fixture: panel this 0x12A with the old ref planted at +0xE6, pRes and
bLoading per set; g_pChitin globals planted both sides so the GetResObject
receivers land on chitin+0x542 (ours' cDimm offset asserted via live PDB);
the res blob is allocated at the same deterministic address both sides so
the Request/CancelRequest pRes receivers compare for real.  The by-value
CResRef argument is two dword 'val' blocks (arg0/arg1), bDoubleSize arg2.

Exe-only inline_ok stubs (the exe's out-of-line CResRef shapes; ours runs
the same logic inline as real code over the planted bytes): operator!=
(LPCTSTR) 0x78AB40 ("old ref not empty", ret per set), operator== (LPCTSTR)
0x78ABB0 ("new ref empty", ret per set), operator=(LPCTSTR) 0x78AD40 and
operator=(const CResRef&) 0x78AC30 -- the exe returns CResRef BY VALUE with
a hidden sret pointer as the FIRST stack arg (source pushed first, sret
last; frame local from the sub esp,8 slot), unlike ours' reference-return
ABI -- both stubbed store_this: the 8 new-ref bytes through ECX
(cResRef), sret/src masked.  eax unconsumed (void) -> ret 0.

Compared stubs (same names both sides): CDimm::GetResObject,
CRes::Request, CRes::CancelRequest.

Expected streams (plus the +0xEE store in every set's final state):
  same-ref          [] (quick reject: ours' operator!= real compare)
  same-ref-empty    [] ("" == "" dwords -> reject)
  replace-live      [CancelRequest, GetResObject, Request]
  replace-noloading [GetResObject, Request] (bLoading 0 skips cancel)
  replace-nores     [GetResObject, Request] (pRes NULL skips cancel)
  fetch-null        [CancelRequest, GetResObject] (reset to "")
  newref-empty      [CancelRequest] (reset to "")
  double-flag       [CancelRequest, GetResObject, Request] (+0xEE = 1)
"""

CASE = {
    'name': 'CUIPanel::SetBackgroundResRef(CResRef, BOOL)',
    'short': 'CUIPanel::SetBackgroundResRef: ref-compare lanes + CResHelper delegate vs inline',
    'exe': 0x5FF320,
    'ours': ('map', '?SetBackgroundResRef@CUIPanel@@QAEXVCResRef@@H@Z'),
    'convention': 'thiscall',
    'this_class': 'CUIPanel',
    'this_size': 0x12A,
    'members': (),
    'field_mapped': False,
    'extra': {
        'go': 0x786DF0,
        'go_ours': ('map', '?GetResObject@CDimm@@QAEPAVCRes@@ABVCResRef@@GH@Z'),
        'req': 0x77E610,
        'req_ours': ('map', '?Request@CRes@@QAEHXZ'),
        'can': 0x77E370,
        'can_ours': ('map', '?CancelRequest@CRes@@QAEHXZ'),
        'cne': 0x78AB40,
        'ceqs': 0x78ABB0,
        'cass': 0x78AD40,
        'cass2': 0x78AC30,
        'chitin': 0x8CF6D8,
        'chitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
    },
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    import struct
    from pathlib import Path
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']

    # refs as 8 zero-padded bytes (CResRef: "" == 8 zero bytes)
    oldref = inp['old'].encode()[:8].ljust(8, b'\x00')
    newref = inp['new'].encode()[:8].ljust(8, b'\x00')

    # deterministic order both sides: this, chitin, res blob, args
    this = blk_alloc(CASE['this_size'])
    chitin = blk_alloc(0x1000)      # covers +0x542 CDimm receiver
    res = blk_alloc(0x40)           # the pRes the GetResObject stub hands out
    oldb = blk_alloc(8)
    newb = blk_alloc(8)
    bdb = blk_alloc(4)
    m = Machine(side, pe, addrs[side], CASE['convention'], this,
                CASE['this_size'], [
                    ('newref0', newb, 4, 'val'),
                    ('newref1', newb + 4, 4, 'val'),
                    ('bdouble', bdb, 4, 'val')])
    m.uc.mem_write(newb, newref)
    m.uc.mem_write(bdb, pack('<I', inp['bdouble']))

    # -- panel plants ------------------------------------------------------
    m.uc.mem_write(this + 0xDE, pack('<I', inp['bloading']))   # bLoading
    pres = res if inp['pres'] else 0
    m.uc.mem_write(this + 0xE2, pack('<I', pres))              # pRes
    m.uc.mem_write(this + 0xE6, oldref)                        # cResRef

    # -- g_pChitin plants (GetResObject receiver = chitin+0x542) -----------
    m.uc.mem_write(a('chitin'), pack('<I', chitin))

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        cc = layout.our_offsets(pdb, 'CChitin')
        assert cc['cDimm'][0] == 0x542

    # -- compared stubs ----------------------------------------------------
    m.add_stub({'name': 'CDimm::GetResObject', 'kind': 'code',
                'addr': a('go'), 'conv': 'thiscall', 'nargs': 3, 'pop': 12,
                # receiver chitin+0x542 equal both sides (dropped); &cNewResRef
                # is a per-side stack frame (forced); nType/bWarning compared
                'arg_masks': [None, 0, None, None],
                'default': {'ret': res if inp['fetch'] else 0}})
    m.add_stub({'name': 'CRes::Request', 'kind': 'code',
                'addr': a('req'), 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CRes::CancelRequest', 'kind': 'code',
                'addr': a('can'), 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})

    # -- exe-only inline_ok CResRef shapes (ours runs the same logic inline
    #    as real code over the planted 8-byte refs) -------------------------
    if side == 'orig':
        # old cResRef != "" -- guard gate 2
        m.add_stub({'name': 'CResRef::operator!=(LPCTSTR)', 'kind': 'code',
                    'addr': addrs['cne'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
                    'default': {'ret': 1 if inp['old'] else 0},
                    'inline_ok': True})
        # cNewResRef == "" -- the empty-newref gate
        m.add_stub({'name': 'CResRef::operator==(LPCTSTR)', 'kind': 'code',
                    'addr': addrs['ceqs'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
                    'default': {'ret': 0 if inp['new'] else 1},
                    'inline_ok': True})
        # cResRef = "" -- sret=&frame-local first stack arg, src=&EMPTY
        # second; the 8 bytes land through ECX (cResRef), ret unconsumed
        z0, z1 = 0, 0
        m.add_stub({'name': 'CResRef::operator=(LPCTSTR)', 'kind': 'code',
                    'addr': addrs['cass'], 'conv': 'thiscall',
                    'nargs': 2, 'pop': 8,
                    'arg_masks': [0xFFFFFFFF, 0, None],
                    'action': 'store_this',
                    'stores': [(0, 4, z0), (4, 4, z1)],
                    'default': {'ret': 0}, 'inline_ok': True})
        # cResRef = cNewResRef -- sret first, &cNewResRef second; same
        # store through ECX
        n0, n1 = struct.unpack('<II', newref)
        m.add_stub({'name': 'CResRef::operator=(const CResRef&)',
                    'kind': 'code', 'addr': addrs['cass2'], 'conv': 'thiscall',
                    'nargs': 2, 'pop': 8,
                    'arg_masks': [0xFFFFFFFF, 0, None],
                    'action': 'store_this',
                    'stores': [(0, 4, n0), (4, 4, n1)],
                    'default': {'ret': 0}, 'inline_ok': True})
    return m


W = dict(old='AR1000GO', new='MOS1000', bdouble=0, pres=1, bloading=1,
         fetch=1)

SETS = {
    # cNewResRef == cResRef, both non-empty -> quick reject (exe: inline
    # dword compares; ours: real operator!=), only the +0xEE store; the
    # planted pRes/bLoading prove no reset path fired.
    'same-ref': dict(W, new='AR1000GO', bdouble=1),
    # "" == "" dwords compare equal -> reject on the empty lane too.
    'same-ref-empty': dict(W, old='', new=''),
    # Full live replacement: cancel, fetch, request, assign.
    'replace-live': dict(W),
    # bLoading 0 -> the cancel gate skips (pRes/cResRef still valid).
    'replace-noloading': dict(W, bloading=0),
    # pRes NULL -> the cancel gate skips (NULL guard kept).
    'replace-nores': dict(W, pres=0),
    # Fetch fails -> pRes 0, cResRef reset to "".
    'fetch-null': dict(W, fetch=0),
    # Empty new ref -> cancel then reset to "".
    'newref-empty': dict(W, new=''),
    # Same stream as replace-live with the double-size flag set.
    'double-flag': dict(W, bdouble=1),
}
