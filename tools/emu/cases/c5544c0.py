"""0x5544C0 CVisualEffectFile::CVisualEffectFile(CResRef)
(evidence docs/evidence/5544C0.md).

Explicit ctor of the VEF resource wrapper (CResHelper<CResBinary, 1020>).
Both sides UNCONDITIONALLY pre-init before anything else: default-construct
the embedded cResRef (""), clear pRes, clear bLoading (exe 0x5544e6/4f9/501,
ours 0x848085/092/0a2 -- the inlined CResHelper helper prologue).  The
ctor's own pre-init therefore clobbers ANY fixture plant of those members,
which shapes what is drivable here:

- guard `cResRef != res`: at the guard cResRef is ALWAYS the freshly
  default-constructed "" (exe inline two-dword compare 0x554503-16 vs the
  "" literal 0x8C5CF8; ours op!=(const CResRef&) 0x6EBF50 via thunk
  0x414371, a two-dword compare too).  Equal only when the param is 8
  zero bytes -> early exit to the epilogue (exe je 0x5545bd, ours je
  0x848152).
- pending-release cancel arm (pRes != NULL && cResRef != "" && bLoading,
  exe 0x55451c-38 / ours 0x8480c3-e2): DEAD in a fresh ctor -- the
  pre-init just zeroed pRes/bLoading and set cResRef = "".  Unreachable
  on BOTH sides (icount-verified: sets with pRes/bLoading planted run
  instruction-for-instruction identical to their pRes=NULL twins), so it
  is not driven and CancelRequest stays registered only as a guard stub.
- empty-ref clear arm (res == "" -> pRes = NULL, cResRef = "", exe
  0x55454f-63 / ours 0x8480f8-10): reachable ONLY via a param whose LOW
  dword is 0 but high dword is not -- not two-dword-equal to the default
  cResRef, yet an empty C-string; set a4 pins exactly that (and the
  two-dword guard width).
- found arm (GetResObject(res, 0x3FC, TRUE) on g_pChitin+0x542): found ->
  pRes = res, bLoading = 1, CRes::Request(); not found -> pRes = NULL,
  cResRef = "".
- tail CResRef::operator=(const CResRef&) copy of the param (exe
  0x5545a4-8 through a hidden sret temp, ours 0x848142-4d) fires ONLY on
  the found path; every other path jumps past it to the epilogue.  Raw
  by-ref copy -- a lowercase param stays lowercase (set a5).

Sets: a1 early exit (param == 8 zero bytes, pre-init writes only), a2
not-found, a3 found, a4 low-dword-0/high-dword-set param (guard's FIRST
compare hits, SECOND falls through -> body sees an empty C-string ->
clear arm), a5 lowercase found (pins the tail copy does not uppercase).

Fixture notes:
- The CResRef param is passed BY VALUE (8 bytes): two 4-byte 'val' arg
  blocks, callee `ret 8` on both sides; &param lands at the same ABI slot
  [entry_esp+4] on both sides (exe frame esp = entry-0x2C, param at
  [esp+0x30]/[esp+0x34]).
- CVisualEffectFile's data members live in the CResHelper<CResBinary,
  1020> template base, which exe_offsets_dir cannot walk (c792fb0
  precedent); the pre-init makes member plants pointless, so none are
  planted -- this_size 0x10 both sides (ctx['our_end'] enlarges if ours'
  layout ever grows) and the pre-init fully determines the final block.
- ALL CResRef member ops run as real image code on both sides and are
  pure (exe: default ctor 0x78A960, op=(const char*) 0x78AD40,
  op!=(const char*) 0x78AB40, op==(const char*) 0x78ABB0, op=(const
  CResRef&) 0x78AC30; ours: 0x6EBD00 / 0x6EBE00 / 0x6EBFB0 / 0x6EBED0 /
  0x6EBD10 via ILT thunks).  Unstubbed and unwatched, so they add no
  calls traffic; their writes land on cResRef, whose final bytes are
  identical.
- WAIVER (compiler store variance, VC6-vs-MSVC -- c5367c0 precedent):
  exe's default ctor and op=(const char*) pre-zero/copy cResRef as TWO
  dword stores, ours' 0x6EBD00/0x6EBE00 use ONE movq; exe's op=(const
  CResRef&) copies lo-then-hi, ours' 0x6EBD10 hi-then-lo.  Same bytes in
  final_state, different write-seq tuples -> every set lands EQUAL(state)
  at best; nothing here steps around a ported-logic diff (the ops are
  the same source, the store SHAPE is compiler-owned).
- ours' real /GS check (@__security_check_cookie@4 via thunk 0x40C6E4 ->
  0xB96044) runs as image code, NOT stubbed: prologue/epilogue cookie
  math closes over the same [0xEAC600] memory, the check writes nothing
  and leaves EAX alone, so it is inert here.  VC6 exe has no /GS.
- Stubs, none hiding a ported-logic diff (each is its own row):
  - CRes::CancelRequest 0x77E370 BOTH sides: registered but unreachable
    (see cancel arm above), writes nothing, ret 0.
  - CDimm::GetResObject 0x786DF0 BOTH sides: writes nothing, returns the
    found block or NULL; all three args compare (ref ptr is the ABI
    stack slot, 0x3FC and TRUE are literals).
  - CRes::Request 0x77E610 BOTH sides: writes nothing, ret 0.
- NOT driven: g_pChitin == NULL (exe derefs it unguarded, ours' port is
  faithful and would die the same way; the game always has a chitin by
  the time VEFs load).
"""

import struct

CASE = {
    'name': 'CVisualEffectFile::CVisualEffectFile(CResRef)',
    'short': 'CVisualEffectFile::ctor',
    'exe': 0x5544C0,
    'ours': '??0CVisualEffectFile@@QAE@VCResRef@@@Z',
    'convention': 'thiscall',
    'this_class': 'CVisualEffectFile',
    'this_size': 0x10,      # exe sizeof (bLoading +0, pRes +4, cResRef +8);
                            # ctx['our_end'] enlarges if ours' layout grows
    'members': (),          # template base, see docstring
    'field_mapped': False,
    'extra': {
        'gchitin_orig': 0x8CF6D8,
        'gchitin_ours': ('map', 'g_pChitin'),
        'cancel_orig': 0x77E370,        # frozen: CRes::CancelRequest
        'cancel_ours': ('map', '?CancelRequest@CRes@@QAEHXZ'),
        'getres_orig': 0x786DF0,        # frozen: CDimm::GetResObject
        'getres_ours':
            ('map', '?GetResObject@CDimm@@QAEPAVCRes@@ABVCResRef@@GH@Z'),
        'req_orig': 0x77E610,           # frozen: CRes::Request
        'req_ours': ('map', '?Request@CRes@@QAEHXZ'),
    },
    'returns': 'ptr',       # mov eax, esi (this) on both sides
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO                    # same block addresses both sides

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    chitin = blk_alloc(0x400)              # shape-free; only +0x542 receiver
    foundres = blk_alloc(0x20)             # GetResObject found return
    resblk = blk_alloc(8)                  # byvalue CResRef param staging

    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'],
                [('res0', resblk, 4, 'val'), ('res1', resblk + 4, 4, 'val')])
    ref = (inp['ref'].encode() + b'\x00' * 8)[:8]
    m.set_arg('res0', 0, ref[:4])
    m.set_arg('res1', 0, ref[4:])
    m.uc.mem_write(addrs['gchitin_' + side], struct.pack('<I', chitin))

    def stub(name, addr, conv, nargs, pop, masks=None, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        if masks is not None:
            d['arg_masks'] = masks
        d.update(kw)
        m.add_stub(d)

    # CancelRequest: registered but unreachable in a fresh ctor (the
    # pre-init zeroes pRes/bLoading first; see docstring).
    stub('CRes::CancelRequest', addrs['cancel_' + side], 'thiscall', 0, 0,
         default={'ret': 0})
    stub('CDimm::GetResObject', addrs['getres_' + side], 'thiscall', 3, 12,
         default={'ret': foundres if inp['getres'] else 0})
    stub('CRes::Request', addrs['req_' + side], 'thiscall', 0, 0,
         default={'ret': 0})
    return m


SETS = {
    # a1: param == 8 zero bytes == the pre-init'd cResRef -> guard equal,
    # early exit; pre-init writes only, no stub calls.
    'a1-earlyexit':           dict(ref='', getres=0),
    # a2/a3: guard unequal -> body; param C-string nonempty so the
    # empty-clear arm is skipped -> GetResObject path: not-found clear and
    # found (pRes + bLoading 1 + Request + tail copy).
    'a2-notfound':            dict(ref='NEWNAME ', getres=0),
    'a3-found':               dict(ref='NEWNAME ', getres=1),
    # a4: low dword 0 / high dword set -- guard's FIRST compare hits, the
    # SECOND falls through (two-dword guard width pinned both sides),
    # body sees an empty C-string -> empty-ref clear arm, no GetResObject.
    'a4-empty-hidword-clear': dict(ref='\x00\x00\x00\x00BBBB', getres=0),
    # a5: lowercase ref pins that the tail copy is a raw by-ref CResRef
    # copy (no uppercase normalize on assignment -- only operator=(const
    # char*) uppercases).
    'a5-lowercase-found':     dict(ref='newname ', getres=1),
    # not driven: the pending-release cancel arm (dead in a fresh ctor,
    # see docstring; icount-verified on both sides) and g_pChitin NULL
    # (exe derefs unguarded; see docstring).
}
