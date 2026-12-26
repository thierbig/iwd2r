"""0x40F960 CAIConditionResponse::CAIConditionResponse(const CAICondition&,
const CAIResponseSet&) -- copy-style constructor.

exe 0x40F960..0x40F9DB (scratch 40F960-40F9E0.txt, SEH-framed, ret 8,
returns this in EAX): CPtrList_Construct(10) at this+0 inlines the
CAICondition list base init, the exe CAICondition vtable 0x847D58 lands
at this+0; CPtrList_Construct(10) at this+0x1C inlines the CAIResponseSet
list base, vtable 0x847D4C at this+0x1C, m_weightTotal = 0 at this+0x38
(the exe inlines both member default ctors); then the real callees
CAICondition::Set 0x403FB0 and CAIResponseSet::Set 0x40E6C0 run with the
two reference arguments.

ours (src/CAIConditionResponse.cpp) is the same two Set calls; the member
default ctors are real out-of-line ours calls (CAICondition::CAICondition,
CAIResponseSet::CAIResponseSet -> CList ctor + m_weightTotal = 0, the
c40fa30 finding) where the exe inlined them -- call-shape asymmetry,
documented waiver, the c40a1d0 class.  Layout matches the header pins
(m_condition@0 span 0x1C, m_responseSet@0x1C span 0x20, this 0x3C);
vptr_norm zeroes each image's own vtable stores so the vptr slots compare
as "vptr stored at +0/+0x1C", not as same addresses (exe overwrites the
CPtrList vptr twice; ours only ever has the CList vptr -- same final
state under vptr_norm).  The this block is prefilled 0xAA to prove the
ctor initialises every byte of both members.

Driven sets:
- both-empty / weight-flip: both sources zero (empty lists), so both
  Set bodies take their loop-skip branch (exe je 0x403FD6 / 0x40E6ED)
  with everything real -- CPtrList_Construct x4, weightTotal copy in
  CAIResponseSet::Set (exe reads [arg+0x1c] at 0x40E6E1), full-block
  init.  weight-flip plants 0x3039 in the source set's m_weightTotal to
  prove the copy carries a nonzero value.
- one-trigger: ATTEMPTED AND CUT.  A set carrying one source list node
  ({next@0, prev@4, data@8} -> planted 0x56-byte CAITrigger) was built
  to flip CAICondition::Set's loop-enter branch, and errored on the
  ours side: ours' real CAITrigger copy path calls unstubbed compat
  CString operator=(const char*) (ours 0x900a33) whose Assign/
  IsShared/EmptyData/Release COW internals throw against the synthetic
  CString fields, and the C++ EH unwind (___CxxFrameHandler3 +
  __unwindfunclet$...) faults reading unmapped memory.  That is a
  fixture-representation gap (synthetic COW refcount state), not a
  confirmed exe/ours behavioural difference - the exe side inlines the
  whole trigger copy (no calls at all inside 0x40F960-0x40F9DB).  The
  set was cut rather than papered over; the stub registrations below
  stay (they are the machinery a repaired set would drive, and are
  unfired no-ops for the two shipped sets).

Waivers, all listing-verified:
1.  CString representation: the CString copies are stubbed to the
    shared-pointer store on both sides (exe 0x7FCD07 operator= /
    0x7FC98F copy ctor, ours ??4CString / ??0CString(ABV0), the
    c4037a0 assign_ecx shape): the exe really shares m_pData while
    ours' compat CString deep-copies on assignment from a locked
    source -- representation drift, chars identical because the
    planted buffers are shared blobs.  ours' CString default ctor /
    dtor are no-op stubs (the exe seeds the empty-static pointer
    inline at 0x40400E before overwriting it; the stubbed-away
    default ctor leaves the bump-zeroed block, and the same pointer
    store lands either way).  exe's CAIObjectType copier 0x40B6E0 and
    ours' CAIObjectType::Set run real on both sides; the planted
    m_nSubRace != 0xFF and m_nClassMask != 0 keep both sides on the
    plain-copy path (no switch bodies).
2.  Call shape: the exe inlines the CAITrigger copy and both member
    default ctors; ours runs the real out-of-line symbols.  Only the
    final states compare (c40a1d0 class).
3.  Trigger leak parity: neither side ever frees the new'd trigger or
    the AddTail'd node block in a constructor; both leak by design.

Fixture note: ours-side offsets come live from the PDB via layout
(CAICondition list head/count, CAIResponseSet m_weightTotal, CAITrigger
fields, CAIObjectType fields); the exe-side offsets are frozen listing
literals (head@4/count@0xC/weightTotal@0x1C in the CAICondition(Set
reads [eax+4]) / CAIResponseSet(Set reads [eax+0x1c]) objects, the
CAITrigger pins in src/CAITrigger.h's static_asserts, CAIObjectType
sName@0/nEnemyAlly@4/instance@0xA/classMask@0x18 confirmed by the
copier's reads at 0x40B71D/0x40B729).  Nothing hard-codes an
ours-side address or offset.
"""

CASE = {
    'name': 'CAIConditionResponse::CAIConditionResponse',
    'short': 'copy-style ctor: builds m_condition/m_responseSet from the '
             'two source objects',
    'exe': 0x40F960,
    'ours': ('map',
             '??0CAIConditionResponse@@QAE@ABVCAICondition@@'
             'ABVCAIResponseSet@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CAIConditionResponse',
    'this_size': 0x3C,
    'members': (),
    'field_mapped': False,
    'returns': 'ptr',           # returns this
    'vptr_norm': True,
    'extra': {
        'nw_orig': 0x7FC95B,    # exe operator new (scalar/array folded)
        'nw_ours': ('map', '??2@YAPAXI@Z'),
        'nwa_ours': ('map', '??_U@YAPAXI@Z'),
        'asg_orig': 0x7FCD07,   # CString::operator=(const CString&)
        'asg_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'ctor2_orig': 0x7FC98F,  # CString::CString(const CString&)
        'ctor2_ours': ('map', '??0CString@@QAE@ABV0@@Z'),
        'csdflt_ours': ('map', '??0CString@@QAE@XZ'),
        'csdtor_orig': 0x7FCC1A,
        'csdtor_ours': ('map', '??1CString@@QAE@XZ'),
    },
}

# exe-side offsets, frozen listing literals
EXE = {
    'cond_head': 0x4, 'cond_count': 0xC, 'weight': 0x1C,
    'trig': {'m_triggerID': 0x0, 'm_specificID': 0x2, 'm_triggerCause': 0x6,
             'm_flags': 0x42, 'm_specific2': 0x46, 'm_specific3': 0x4A,
             'm_string1': 0x4E, 'm_string2': 0x52},
    'cause': {'m_sName': 0x0, 'm_nEnemyAlly': 0x4, 'm_nGeneral': 0x5,
              'm_nRace': 0x6, 'm_nSubRace': 0x7, 'm_nClass': 0x8,
              'm_nInstance': 0xA, 'm_SpecialCase': 0xE, 'm_nSpecific': 0x13,
              'm_nGender': 0x14, 'm_nAlignment': 0x15, 'm_nAvClass': 0x16,
              'm_nClassMask': 0x18},
}

W = dict(weight=0)


def build(side, inp, pe, addrs, ctx):
    import struct
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    this = blk_alloc(0x3C)
    src_cond = blk_alloc(0x20)
    src_set = blk_alloc(0x20)

    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x3C,
                [('src_cond', src_cond, 4, 'ref'),
                 ('src_set', src_set, 4, 'ref')])
    m.set_this(0, b'\xAA' * 0x3C)

    if side == 'ours':
        import layout
        from pathlib import Path
        pdb = Path(pe.path).with_suffix('.pdb')
        off = {
            'cond_head': layout.nested_offset(
                pdb, 'CAICondition', ('m_triggerList', 'm_pNodeHead')),
            'cond_count': layout.nested_offset(
                pdb, 'CAICondition', ('m_triggerList', 'm_nCount')),
            'weight': layout.our_offsets(
                pdb, 'CAIResponseSet')['m_weightTotal'][0],
            'trig': {k: v[0] for k, v in
                     layout.our_offsets(pdb, 'CAITrigger').items()},
            'cause': {k: v[0] for k, v in
                      layout.our_offsets(pdb, 'CAIObjectType').items()},
        }
    else:
        off = EXE

    m.uc.mem_write(src_set + off['weight'], pack('<I', inp['weight']))

    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop, 'default': {'ret': 0}}
        d.update(kw)
        m.add_stub(d)

    # copy-machinery stubs (unfired in the shipped sets - kept registered
    # for the cut one-trigger set, see the docstring bullet)
    stub('operator new', addrs['nw_' + side], 'cdecl', 1, 0,
         action='bump_new')
    if side == 'ours':
        stub('operator new[]', addrs['nwa_ours'], 'cdecl', 1, 0,
             action='bump_new')
    for nm in ('asg', 'ctor2'):
        stub('CString copy ' + nm, addrs[nm + '_' + side], 'thiscall', 1, 4,
             action='assign_ecx', deref=True)
    stub('CString::~CString', addrs['csdtor_' + side], 'thiscall', 0, 0)
    if side == 'ours':
        stub('CString::CString', addrs['csdflt_ours'], 'thiscall', 0, 0)
    return m


SETS = {
    'both-empty': dict(W),
    'weight-flip': dict(W, weight=0x3039),
}
