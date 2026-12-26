"""Differential case: CAIConditionResponse::~CAIConditionResponse.

exe 0x40F9E0 (76 bytes, thiscall, plain ret): SEH-scoped teardown that
makes exactly two calls - ~CAIResponseSet (0x40E4B0) at this+0x1C then
~CAICondition (0x403F10) at this+0 - and touches nothing else.  The body
is fully linear (no jcc/cmp/test in 0x40F9E0-0x40FA2B); the SEH scope
guards only the callee throws, never taken here.

Each member dtor ends in the MFC CPtrList teardown (RemoveAll): nulls
head/tail/count and, in the exe's MFC, frees the Plex chain and nulls
m_pNodeFree/m_pBlocks.  The compat shim's RemoveAll frees per NODE and
nulls only head/tail/count; per-node vs per-Plex-block freeing is a
documented representation difference (compat/mfc_list.h), so a list
actually holding nodes would DIFF by design - node fixtures are out of
scope and this case proves the EMPTY teardown.

Sets (input = a faithfully constructed empty object):
- fresh: both lists in post-ctor empty state (head/tail/count/free/
  blocks NULL, blocksize 10) and m_weightTotal 0.
- weight-flip: same but m_weightTotal 0x3039, to prove neither side's
  destructor scrubs the tally the ctor/copy machinery maintains.

All scaffolding words start 0, i.e. the state a real post-ctor object
carries - c40f960's post-ctor EQUAL(state) pins that both sides build
exactly this.  Any Plex nulling the exe's RemoveAll does lands on
already-zero bytes, matching what a real empty-list destruction leaves
behind; remaining 0xAA bytes (if layout padding exists) must survive
the teardown untouched on both sides.

Both sets run every callee REAL on both sides - no stubs at all (empty
lists: no nodes to delete, no CStrings alive in CAICondition/
CAIResponseSet themselves).

Waiver (listing-verified): call shape - the exe calls its own real
~CAIResponseSet/~CAICondition, ours calls its real symbols; final
states compare only (c40a1d0 class).  vptr_norm is on.

Fixture note: ours-side offsets come live from the build PDB via
layout.nested_offset; the exe side uses the frozen listing literals
(list at +0 / +0x1C, MFC afxcoll order head+4 tail+8 count+0xC free+
0x10 blocks+0x14 blocksize+0x18, weightTotal this+0x38 from the ctor's
in_ECX[0xe]=0 store).  Nothing hard-codes an ours-side address or
offset.
"""

CASE = {
    'name': 'CAIConditionResponse::~CAIConditionResponse',
    'short': 'dtor: ~CAIResponseSet at +0x1C then ~CAICondition at +0',
    'exe': 0x40F9E0,
    'ours': ('map', '??1CAIConditionResponse@@QAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CAIConditionResponse',
    'this_size': 0x3C,
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'vptr_norm': True,
    'extra': {},
}

LIST_FIELDS = (
    'm_pNodeHead', 'm_pNodeTail', 'm_nCount',
    'm_pNodeFree', 'm_pBlocks', 'm_nBlockSize',
)


def build(side, inp, pe, addrs, ctx):
    from struct import pack

    from machine import Machine, blk_alloc

    if side == 'ours':
        import layout
        from pathlib import Path
        pdb = Path(pe.path).with_suffix('.pdb')

        def off(*path):
            return layout.nested_offset(pdb, 'CAIConditionResponse', path)

        lists = [off('m_condition', 'm_triggerList'),
                 off('m_responseSet', 'm_responseList')]
        rel = {f: off('m_condition', 'm_triggerList', f) - lists[0]
               for f in LIST_FIELDS}
        woff = off('m_responseSet', 'm_weightTotal')
    else:
        # frozen listing literals: MFC afxcoll.h order, c40f960-verified
        lists = [0x0, 0x1C]
        rel = {'m_pNodeHead': 4, 'm_pNodeTail': 8, 'm_nCount': 0xC,
               'm_pNodeFree': 0x10, 'm_pBlocks': 0x14, 'm_nBlockSize': 0x18}
        woff = 0x38                     # ctor store in_ECX[0xe] = this+0x38

    this = blk_alloc(0x3C)
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x3C, [])
    m.set_this(0, b'\xAA' * 0x3C)

    for base in lists:                  # post-ctor empty-list scaffolding
        for f in LIST_FIELDS:
            val = 10 if f == 'm_nBlockSize' else 0
            m.uc.mem_write(this + base + rel[f], pack('<I', val))

    if inp['weight']:
        m.uc.mem_write(this + woff, pack('<I', inp['weight']))
    return m


SETS = {
    'fresh': dict(weight=0),
    'weight-flip': dict(weight=0x3039),
}
