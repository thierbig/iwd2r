"""0x597020 CInfCursor::Initialize (thiscall, void).

Evidence docs/evidence/597020.md (built here); survey task-224 row 3.
Exe body 0x597020..0x5972d2: builds a temp CResRef per receiver and drives
three CVidCell receivers (m_vcArrow esi+0x1E2, m_vcCursors esi+0x108,
m_vcToolTip esi+0x396), then calls CInfToolTip::Initialize and stores
m_bVisible = TRUE.  All three CVidCell::SetResRef expansions are INLINED
in the exe: arrow/tooltip compare the receiver's cResRef against the temp
(CResRef::operator== 0x40f940, receivers at +0xAC of each CVidCell); on
mismatch with a live pRes the base CResHelper<CResCell,1000> subobject
(+"A4: bLoading, +A8: pRes, +AC: cResRef", sizeof 0xDA per
m_vcCursors==0x108 / m_vcArrow==0x1E2) is cancelled (CRes::CancelRequest
0x77e370) and the temp is assigned; GetResObject 0x786df0 fetches through
the [0x8cf6d8] image global (+0x542), CRes::Request 0x77e610 re-requests.
m_header (+B4, CResHelper<CResCellHeader,1100>) always gets
CResHelper_CResBAH_SetResRef 0x442990 (cursors additionally
CResHelper_CResCell_SetResRef 0x4428a0 on its base helper), then a tail
stores the empty-compare result (CResRef::operator== 0x78abb0 vs the
0x8c5cf8 empty resref) into [pRes+0x7E], and each receiver's m_bDoubleSize
(+D6) is zeroed.

Ours (src/CInfCursor.cpp Initialize) is three out-of-line
CVidCell::SetResRef(CResRef("CURSARW"/"CURSORS"/"TOOLTIP"), FALSE, TRUE,
TRUE) calls (??SetResRef@CVidCell@@QAEXABVCResRef@@HHH@Z), then
m_vcToolTip.Initialize() and m_bVisible = TRUE.  Same helper lattice,
factored differently: exe inlines SetResRef and splits it per-helper,
ours keeps one call.  Fixture stubs BOTH bodies' callees so the compare
is the call stream + resulting state, not the two code layouts.

Stub net (all no-write, inline_ok so one-sided asymmetry is absorbed):
both sides stub CResRef::CResRef(const char*) (exe 0x78a990 / ours map
??0CResRef@@QAE@PBD@Z) and CInfToolTip::Initialize (exe 0x597ee0 / ours
map ?Initialize@CInfToolTip@@QAEXXZ).  Exe-only: the two operator==
flavours, operator!=, the two operator= flavours, GetResObject,
CancelRequest, Request and the two CResHelper SetResRef instantiations
(names from our source // 0x comments).  Ours-only: CVidCell::SetResRef
(no-write swallow).  0x40f940 is the control-flow driver and is scripted
per set (match 1/1, mismatch 0/0); GetResObject returns the shared res
block or 0.  All exe stores into the receiver land 0-over-0 or
same-over-same (preseeded pRes/bLoading, zeroed m_bDoubleSize, tail
store of ret 0 into the zeroed res block), so no state diff survives and
the verdict rides on state + the call stream.

Sets: match-default (resref already matches, pRes NULL), match+tail
(pRes live, tail stores run), mismatch+request (preseeded pRes/bLoading,
CancelRequest + Request + reassign lanes), mismatch+nullres (GetResObject
returns NULL, operator= lane, tails skipped).  Expected EQUAL(state) on
every set -- ours' stubbed SetResRef swallows the per-helper work, so the
write sequences differ by construction while final state and the driven
call lattice agree.
"""

import struct

CASE = {
    'name': 'CInfCursor::Initialize',
    'short': 'CInfCursor::Initialize',
    'exe': 0x597020,
    'ours': ('map', '?Initialize@CInfCursor@@QAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CInfCursor',
    'this_size': 0xA08,
    'members': ('m_vcCursors', 'm_vcArrow', 'm_vcToolTip'),
    'field_mapped': True,
    'extra': {
        'ctor_orig': 0x78A990,
        'ctor_ours': ('map', '??0CResRef@@QAE@PBD@Z'),
        'ttinit_orig': 0x597EE0,
        'ttinit_ours': ('map', '?Initialize@CInfToolTip@@QAEXXZ'),
        'setresref_ours': ('map', '?SetResRef@CVidCell@@QAEXABVCResRef@@HHH@Z'),
    },
    'returns': 'void',
}

# exe CVidCell receiver-relative sub-offsets (base CResHelper at +A4:
# bLoading/+A8: pRes; the per-receiver CInfCursor offsets 0x286/0x1AC/0x43A
# etc. are receiver_base + these, esi-relative).  Ours-side equivalents
# resolved live from the build PDB in build() and land on the same numbers
# (0xA4/0xA8), so preseeds add ctx['off'][side] + sub uniformly.
EXE_SUB = dict(bLoading=0xA4, pRes=0xA8)
RES_NAMES = ('m_vcArrow', 'm_vcCursors', 'm_vcToolTip')


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO

    this = blk_alloc(CASE['this_size'])
    res = blk_alloc(0x80)
    m = Machine(side, pe, addrs[side], 'thiscall', this, CASE['this_size'], [])

    # ours-side CVidCell sub-offsets, live from the build PDB.  _our_flat
    # walks base classes in declaration order (CVidImage, then the
    # CResHelper<CResCell,1000> base), so index 0 of a duplicated name is
    # the base-helper member (+A4 lane).
    if side == 'ours':
        import layout
        from pathlib import Path
        pdb = Path(pe.path).with_suffix('.pdb')
        cv = layout.our_offsets(pdb, 'CVidCell')
        sub = dict(bLoading=cv['bLoading'][0], pRes=cv['pRes'][0])
    else:
        sub = EXE_SUB
    base = ctx['off'][side]

    # The live-res precondition.  Machine.__init__ snapshots this_init
    # (machine.py) BEFORE build() returns, so a bare uc.mem_write preseed
    # never reaches final_state (replayed from this_init + the write log)
    # and any exe store the stubbed ours-side callee doesn't repeat reads
    # as a phantom diff.  Land each preseed in live memory AND log it via
    # _rec_write on BOTH sides; the exe's run-time stores then rewrite the
    # same values over them (s03) or nothing needs rewriting (s02), and
    # the logged preseeds enter both write sequences identically.
    if inp.get('live_res'):
        for name in RES_NAMES:
            addr = this + base[name] + sub['pRes']
            m.uc.mem_write(addr, struct.pack('<I', res))
            m._rec_write(addr, 4, res)
    if inp.get('loading'):
        for name in RES_NAMES:
            addr = this + base[name] + sub['bLoading']
            m.uc.mem_write(addr, b'\x01')
            m._rec_write(addr, 1, 1)

    def code(name, addr, nargs, **kw):
        spec = {'name': name, 'kind': 'code', 'addr': addr,
                'conv': 'thiscall', 'nargs': nargs, 'pop': 4 * nargs,
                'inline_ok': True, 'default': {'ret': 0}}
        spec.update(kw)
        m.add_stub(spec)

    # CResRef::operator== (0x40f940): the resref-changed control-flow
    # driver -- scripted per set, two calls (arrow, tooltip).
    code('CResRef::operator==', 0x40F940, 1,
         rets=[inp.get('match', 0)] * 2)
    # CResRef::operator== empty-check flavour (0x78abb0): post-cancel
    # branch driver and the tail store value; ret 0 = not empty / store 0.
    code('CResRef::operator==Empty', 0x78ABB0, 1)
    # operator!= (0x78ab40): the cancel gate; scripted true so the
    # s03 cancel lane fires (it is only reached with a live pRes, i.e.
    # s03; s04's null pRes short-circuits before the call).
    code('CResRef::operator!=', 0x78AB40, 1, rets=[1, 1])
    code('CResRef::operator=', 0x78AD40, 2)
    code('CResRef::operator=Assign', 0x78AC30, 2)
    # GetResObject (0x786df0): two calls max (arrow, tooltip), shared res
    # block or NULL; the [0x8cf6d8] image global stays 0 so the stub is
    # reached with ecx = 0x542 and never dereferenced.
    code('GetResObject', 0x786DF0, 3,
         rets=[res if inp.get('getres') else 0] * 2)
    code('CRes::CancelRequest', 0x77E370, 0)
    code('CRes::Request', 0x77E610, 0)
    code('CResHelper_CResBAH_SetResRef', 0x442990, 3)
    code('CResHelper_CResCell_SetResRef', 0x4428A0, 3)

    # both-sides: temp CResRef construction and CInfToolTip::Initialize
    code('CResRef::CResRef(const char*)', addrs['ctor_' + side], 1)
    code('CInfToolTip::Initialize', addrs['ttinit_' + side], 0)
    # ours-only: the out-of-line CVidCell::SetResRef the exe inlined
    if side == 'ours':
        m.add_stub({'name': 'CVidCell::SetResRef', 'kind': 'code',
                    'addr': addrs['setresref_ours'], 'conv': 'thiscall',
                    'nargs': 4, 'pop': 0x10, 'inline_ok': True,
                    'default': {'ret': 0}})
    return m


SETS = {
    's01-match-default': dict(match=1),
    's02-match-tail': dict(match=1, live_res=True),
    's03-mismatch-request': dict(match=0, live_res=True, loading=True,
                                 getres=True),
    's04-mismatch-nullres': dict(match=0),
}
