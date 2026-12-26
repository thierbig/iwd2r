"""CVidFont::SetResRef -- 0x793170 (exe) vs ours.

exe 0x793170 (148 instrs, ret 0xc, no /GS): wrapper whose body is two fully
inlined CResHelper<CRes,...> refresh expansions plus the CVidFont tail store:

  helper1  m_header (CResCell, 1000 tick)  bLoading@0xA4 pRes@0xA8 cResRef@0xAC
  helper2  m_header2 (CResCellHeader, 0x44c tick) bLoading@0xB4 pRes@0xB8
           cResRef@0xBC
  shared:  if ([this+cResRef] != cNewResRef) skip helper;
           if (pRes && op!=(cResRef, "") && bLoading) CancelRequest();
           if (op==(cNewResRef, ""))  -> clear path: pRes=0 then
              cResRef = "" (opassign_str, sret);
           else pRes = g_pChitin->field_542 (CDimm).GetResObject(cNewResRef,
              0x3e8/0x44c, bWarning=1/0); on success: pRes=res, and if
              bSetAutoRequest { bLoading=1; res->Request(); }
              cResRef = res->cResRef (opassign_resref, sret);
  tail:    if (pRes1) m_header2.pRes->m_bCacheHeader = op==(cResRef2, "");
           rgbForeground=rgbBackground=0x00FFFFFF; m_bDoubleSize(+0xD6,dword)
           = bDoubleSize; words +0x4E8/+0x4EA = 0xFFFF; dword +0x4DE = 0.
           eax = 0xFFFFFFFF at the single exit.

ours: src/CVidFont.cpp CVidFont::SetResRef (address comment 0x793170, matches
the row) delegates to CVidCell::SetResRef (0x825d70 in our build, ret 0x10,
/GS-protected) which contains BOTH helper expansions inlined with identical
runtime literals, then the CVidFont tail stores.  Known deltas absorbed here:

  * exe writes +0xD6 in the wrapper tail AFTER 0x4F0; ours writes it inside
    CVidCell::SetResRef BEFORE 0x4EC -> write-SEQUENCE mismatch with equal
    final bytes -> EQUAL(state) expected on every set (state/calls/ret equal).
  * exe cancel test = op!=(CResRef&,CResRef&); ours compares against a
    char* empty literal via op!=(char*) (overload-shape delta only).
  * exe fetch/tail tests = op==(char*); ours uses op!=(char*) (same answers
    inverted) and a separate op==(char*) for the tail.  All predicate
    overloads are inline_ok stubs with per-set scripted rets, so shape
    deltas leave the compared call lists identical.
  * compared pairs: CancelRequest / CDimm::GetResObject / CRes::Request /
    opassign_resref (store_this plants cNewResRef bytes at the receiver,
    which is this+0xAC or this+0xBC -> lands in the compared 'this' lane) /
    opassign_str (arg_cstr derefs the static empty-string pointer -- exe
    0x8C5CF8 vs ours' own static -- to the same 'cstr:' token; receiver
    store zeroes the block).
  * pRes targets + GetResObject return block are preseed_heap lanes because
    the tail writes pRes->m_bCacheHeader (+0x7E) into the compared heap.
"""

import struct

CASE = {
    'name': 'CVidFont::SetResRef',
    'short': 'VidFont::SetResRef',
    'exe': 0x793170,
    'ours': ('map', '?SetResRef@CVidFont@@QAEXABVCResRef@@HH@Z'),
    'convention': 'thiscall',
    'this_class': 'CVidFont',
    'this_size': 0x500,
    'members': (),
    'field_mapped': False,
    # no vptr_norm: nothing here constructs an object, and ours' image span
    # covers 0xFFFFFF, so the zap would eat the tail's 0x00FFFFFF color stores
    'vptr_norm': False,
    'returns': 'u32',
    'extra': {
        'gchitin_orig': 0x8CF6D8,   # exe g_pChitin
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'scc_ours': ('map', '@__security_check_cookie@4'),
        'cancel_ours': ('map', '?CancelRequest@CRes@@QAEHXZ'),
        'gres_ours': ('map', '?GetResObject@CDimm@@QAEPAVCRes@@ABVCResRef@@GH@Z'),
        'req_ours': ('map', '?Request@CRes@@QAEHXZ'),
        'opass_ref_ours': ('map', '??4CResRef@@QAE?AV0@ABV0@@Z'),
        'opass_str_ours': ('map', '??4CResRef@@QAE?AV0@PBD@Z'),
        'opne_ref_ours': ('map', '??9CResRef@@QBEHABV0@@Z'),
        'opne_str_ours': ('map', '??9CResRef@@QBEHPBD@Z'),
        'opeq_str_ours': ('map', '??8CResRef@@QBEHPBD@Z'),
    },
}

# exe pins (disasm 0x793170-0x793382)
EXE = {
    'opne_ref': 0x78AB40,    # op!=(const CResRef&) -- cancel test
    'opeq_str': 0x78ABB0,    # op==(const char*) -- fetch tests + tail
    'cancel': 0x77E370,      # CRes::CancelRequest
    'gres': 0x786DF0,        # CDimm::GetResObject
    'req': 0x77E610,         # CRes::Request
    'opass_ref': 0x78AC30,   # op=(const CResRef&) sret
    'opass_str': 0x78AD40,   # op=(const char*) sret
    'gchitin': 0x8CF6D8,
}

SETS = {
    # both cResRefs already equal cNewResRef -> helpers skipped, no calls
    's1-both-equal-skip': {
        'new': b'MYFONT01', 'res1': b'MYFONT01', 'res2': b'MYFONT01',
        'pres1': 0, 'pres2': 0, 'bl1': 0, 'bl2': 0,
        'autos': 1, 'dbl': 0, 'gres_ok': 1,
    },
    # fetch success x2, auto-request on -> GetResObject/Request/opass_ref x2
    's2-fetch-success-request': {
        'new': b'MYFONT01', 'res1': b'', 'res2': b'',
        'pres1': 0, 'pres2': 0, 'bl1': 0, 'bl2': 0,
        'autos': 1, 'dbl': 1, 'gres_ok': 1,
    },
    # fetch success, auto-request off -> no Request, no bLoading store
    's3-fetch-success-noreq': {
        'new': b'MYFONT01', 'res1': b'', 'res2': b'',
        'pres1': 0, 'pres2': 0, 'bl1': 0, 'bl2': 0,
        'autos': 0, 'dbl': 0, 'gres_ok': 1,
    },
    # GetResObject fails (ret 0) both helpers -> clear path: pRes=0 +
    # opassign_str x2.  Flip of s2's control-flow-driving stub ret.
    's4-fetch-fail-clear': {
        'new': b'MYFONT01', 'res1': b'', 'res2': b'',
        'pres1': 0, 'pres2': 0, 'bl1': 0, 'bl2': 0,
        'autos': 1, 'dbl': 1, 'gres_ok': 0,
    },
    # both helpers hold live old res -> CancelRequest x2, then fetch/request
    's5-cancel-both': {
        'new': b'MYFONT01', 'res1': b'OLDCELL1', 'res2': b'OLDHDR01',
        'pres1': 1, 'pres2': 1, 'bl1': 1, 'bl2': 1,
        'autos': 1, 'dbl': 1, 'gres_ok': 1,
    },
    # only helper1 holds a live res (helper2 cResRef empty -> cancel
    # predicate flips to 0 mid-set, CancelRequest fires once)
    's6-cancel-first-only': {
        'new': b'MYFONT01', 'res1': b'OLDCELL1', 'res2': b'',
        'pres1': 1, 'pres2': 1, 'bl1': 1, 'bl2': 1,
        'autos': 1, 'dbl': 1, 'gres_ok': 1,
    },
    # helpers skipped (equal), pRes1 preset -> tail op==(header cResRef,"")
    # fires TRUE -> m_bCacheHeader(+0x7E) = 1  (new == "" here)
    's7-tail-header-empty': {
        'new': b'', 'res1': b'', 'res2': b'',
        'pres1': 1, 'pres2': 0, 'bl1': 0, 'bl2': 0,
        'autos': 1, 'dbl': 0, 'gres_ok': 1,
    },
    # same lane, tail predicate FALSE (nonempty header cResRef) -> +0x7E = 0
    's8-tail-header-nonempty': {
        'new': b'SAMEWRD1', 'res1': b'SAMEWRD1', 'res2': b'SAMEWRD1',
        'pres1': 1, 'pres2': 0, 'bl1': 0, 'bl2': 0,
        'autos': 1, 'dbl': 1, 'gres_ok': 1,
    },
}

EXE_OFF = {'bl1': 0xA4, 'pres1': 0xA8, 'ref1': 0xAC,
           'bl2': 0xB4, 'pres2': 0xB8, 'ref2': 0xBC}


def build(side, inp, pe, addrs, ctx):
    from pathlib import Path

    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    p = struct.pack
    orig = side == 'orig'

    BLK_PTR[0] = BLK_LO
    if orig:
        off = dict(EXE_OFF)
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        off = {
            'bl1': layout.nested_offset(pdb, 'CVidCell', ('bLoading',)),
            'pres1': layout.nested_offset(pdb, 'CVidCell', ('pRes',)),
            'ref1': layout.nested_offset(pdb, 'CVidCell', ('cResRef',)),
            'bl2': layout.nested_offset(pdb, 'CVidCell', ('m_header', 'bLoading')),
            'pres2': layout.nested_offset(pdb, 'CVidCell', ('m_header', 'pRes')),
            'ref2': layout.nested_offset(pdb, 'CVidCell', ('m_header', 'cResRef')),
        }
        assert off['bl1'] == 0xA4, hex(off['bl1'])
        assert off['pres1'] == 0xA8, hex(off['pres1'])
        assert off['ref1'] == 0xAC, hex(off['ref1'])
        assert off['bl2'] == 0xB4, hex(off['bl2'])
        assert off['pres2'] == 0xB8, hex(off['pres2'])
        assert off['ref2'] == 0xBC, hex(off['ref2'])

    # identical per-side allocation order -> identical addresses -> the raw
    # receiver/return tokens compare equal
    newb = blk_alloc(8)    # cNewResRef (arg1, by ref)
    dblb = blk_alloc(4)    # bDoubleSize
    atob = blk_alloc(4)    # bSetAutoRequest
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [
        ('cNewResRef', newb, 8, 'ref'),
        ('bDoubleSize', dblb, 4, 'val'),
        ('bSetAutoRequest', atob, 4, 'val'),
    ])

    # compared heap lanes: preset pRes targets (tail writes +0x7E into them),
    # the GetResObject return block, and the fake CChitin whose +0x542 CDimm
    # is the fetch receiver
    pres1 = m.preseed_heap(0x100, b'', 1) if inp['pres1'] else None
    pres2 = m.preseed_heap(0x100, b'', 1) if inp['pres2'] else None
    gres = m.preseed_heap(0x100, b'', 1)
    chitin = m.preseed_heap(0x1000, b'', 1)
    m.uc.mem_write(addrs['gchitin_' + side], p('<I', chitin))

    new8 = inp['new'].ljust(8, b'\0')[:8]
    res1 = inp['res1'].ljust(8, b'\0')[:8]
    res2 = inp['res2'].ljust(8, b'\0')[:8]
    m.set_arg('cNewResRef', 0, new8)
    m.set_arg('bDoubleSize', 0, p('<I', inp['dbl']))
    m.set_arg('bSetAutoRequest', 0, p('<I', inp['autos']))
    m.set_this(off['ref1'], res1)
    m.set_this(off['ref2'], res2)
    m.set_this(off['bl1'], p('<I', inp['bl1']))
    m.set_this(off['bl2'], p('<I', inp['bl2']))
    m.set_this(off['pres1'], p('<I', pres1 or 0))
    m.set_this(off['pres2'], p('<I', pres2 or 0))

    # ---- path steering (identical branch decisions both sides) ----
    ne1 = int(res1 != new8)                 # helper1 runs?
    ne2 = int(res2 != new8)                 # helper2 runs?
    # cancel predicate: op!=(cResRef, "") -- both overload shapes answer
    # "cResRef is nonempty"; consumed only when pRes && bLoading
    c1 = int(bool(res1.rstrip(b'\0')))
    c2 = int(bool(res2.rstrip(b'\0')))
    # tail predicate: op==(m_header2.cResRef, "") evaluated AFTER helper2
    # ran (opassign_resref planted cNewResRef, or the clear path zeroed it)
    if ne2 and inp['gres_ok']:
        ref2_now = new8
    elif ne2:
        ref2_now = b'\0' * 8
    else:
        ref2_now = res2
    t = int(ref2_now == b'\0' * 8)

    # exe predicate rets, consumed in call order per stub address
    e_cancel = ([c1] if inp['pres1'] and ne1 else []) + \
               ([c2] if inp['pres2'] and ne2 else [])
    # ours fires op!=(CResRef&) as the FIRST compare of BOTH helpers
    o_first = [ne1, ne2]
    # ours' ONE op!=(char*) stub serves TWO roles per helper, in call order:
    # the cancel test (old cResRef nonempty -> c_i, fires iff pres_i) then
    # the fetch test (cNewResRef nonempty -> f, fires whenever the helper
    # runs; mirrors exe's inverted op==("",cNewResRef) fetch test)
    f = int(new8 != b'\0' * 8)
    o_cancel = ([c1] if inp['pres1'] and ne1 else []) + \
               ([f] if ne1 else []) + \
               ([c2] if inp['pres2'] and ne2 else []) + \
               ([f] if ne2 else [])
    # exe op==(char*): fetch test helper1 (skipped if !ne1), fetch test
    # helper2 (skipped if !ne2), tail (fires iff pres1).  Fetch answer is
    # constant 0: cNewResRef is nonempty in every set that reaches a fetch.
    e_eq = ([0] if ne1 else []) + ([0] if ne2 else []) + \
           ([t] if inp['pres1'] else [])
    # ours tail op==(char*) only
    o_tail = [t] if inp['pres1'] else []

    def _s(**kw):
        sp = {'kind': 'code', 'conv': 'thiscall'}
        sp.update(kw)
        return sp

    if orig:
        m.add_stub(_s(name='CResRef::op_ne_empty_ref', addr=EXE['opne_ref'],
                      nargs=1, pop=4, rets=e_cancel, inline_ok=True))
        m.add_stub(_s(name='CResRef::op_eq_empty_str', addr=EXE['opeq_str'],
                      nargs=1, pop=4, rets=e_eq, inline_ok=True))
        cancel_addr = EXE['cancel']
        gres_addr = EXE['gres']
        req_addr = EXE['req']
        opass_ref_addr = EXE['opass_ref']
        opass_str_addr = EXE['opass_str']
    else:
        m.add_stub(_s(name='CResRef::op_ne_resref',
                      addr=addrs['opne_ref_ours'], nargs=1, pop=4,
                      rets=o_first, inline_ok=True))
        m.add_stub(_s(name='CResRef::op_ne_str',
                      addr=addrs['opne_str_ours'], nargs=1, pop=4,
                      rets=o_cancel, inline_ok=True))
        m.add_stub(_s(name='CResRef::op_eq_str_tail',
                      addr=addrs['opeq_str_ours'], nargs=1, pop=4,
                      rets=o_tail, inline_ok=True))
        m.add_stub(_s(name='__security_check_cookie',
                      addr=addrs['scc_ours'], conv='cdecl', nargs=0, pop=0,
                      rets=[0], keep_eax=True, inline_ok=True))
        cancel_addr = addrs['cancel_ours']
        gres_addr = addrs['gres_ours']
        req_addr = addrs['req_ours']
        opass_ref_addr = addrs['opass_ref_ours']
        opass_str_addr = addrs['opass_str_ours']

    # compared: opassign_resref plants the cNewResRef bytes AT THE RECEIVER
    # (this+0xAC / this+0xBC) -- the receiver-targeting proof lands in the
    # compared 'this' lane
    d0, d1 = struct.unpack('<II', new8)
    m.add_stub(_s(name='CResRef::opassign_resref', addr=opass_ref_addr,
                  nargs=2, pop=8, action='store_this',
                  stores=[(0, 4, d0), (4, 4, d1)], default={'ret': 0}))
    # compared: clear path opassign_str -- arg 2 is the static empty-string
    # pointer (exe 0x8C5CF8 vs ours' own static); arg_cstr derefs both to
    # the same 'cstr:' token.  Stores zero the receiver block.
    m.add_stub(_s(name='CResRef::opassign_str', addr=opass_str_addr,
                  nargs=2, pop=8, arg_cstr=[None, None, True],
                  action='store_this', stores=[(0, 4, 0), (4, 4, 0)],
                  default={'ret': 0}))
    m.add_stub(_s(name='CRes::CancelRequest', addr=cancel_addr,
                  nargs=0, pop=0, arg_masks=[0], default={'ret': 1}))
    # THE control-flow-driving ret: success vs fail (s2 vs s4)
    m.add_stub(_s(name='CDimm::GetResObject', addr=gres_addr,
                  nargs=3, pop=12,
                  arg_masks=[None, None, None, None],
                  default={'ret': gres if inp['gres_ok'] else 0}))
    m.add_stub(_s(name='CRes::Request', addr=req_addr,
                  nargs=0, pop=0, arg_masks=[0], default={'ret': 1}))
    return m
