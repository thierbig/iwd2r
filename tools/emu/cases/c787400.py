"""CDimm::DebugDumpResourceLists(int) -- the defunct Ctrl+O dump, 0x787400.

exe (0x787400, thiscall, ret 4, void): walks all seven resource lists in
order (freed 0xB6, serviced high/medium/low 0x46/0x2A/0x0E, requested
high/medium/low 0x9A/0x7E/0x62 -- each walk head at member+4, verified
0x78743D/7874A4/78750B/787572/7875D9/787643/7876AA).  Per node with data
pRes != 0: the exe FIRST adds [pRes+0x14] (CRes::nSize) into a dead group
total (0x787457 `add ebp,edx` -- read even when the key-table entry is
NULL, feeds nothing, dropped by the port per 787400.md NOTE; a read is
invisible to the write/call stream), then loads keyEntry = [pRes+0x10];
when keyEntry != 0 it builds the resref into a stack temp ([keyEntry+0]/
[keyEntry+4]), assigns it to local sText through CString::operator=(
LPCSTR) 0x7FCD57 (0x78747D), and dispatches g_pChitin->TranslateType
(nResType word at [keyEntry+0x12], &sRes) through [vtable+0x4C]
(0x787499).  Scope exit destructs sRes then sText (0x7FCC1A x2).  The int
argument is never read (ours' port names it nUnused and ignores it).

ours: same seven walks, same per-entry guard (`pRes != NULL &&
pRes->m_pDimmKeyTableEntry != NULL`), resRef.CopyToString(sText) -- ours
runs the out-of-line COMDAT 0x6EC0F0 where the exe inlined the
temp-resref-to-CString idiom; net effect is one op= call entry per armed
entry on both sides -- then the TranslateType vcall through OUR vtable
slot ([vtable+0x48]: the CObject slot-shift standing divergence, exe slot
19 vs ours slot 18).  Two CString dtors at scope exit through the ILT.

Sets: s0 drives the empty-object arm (no nodes anywhere: only the two
scope-exit dtors); s1 pins the first walk's per-entry shape (one armed
entry in m_lFreed); s2 drives ALL SEVEN lists with distinct nResType
0x3E9..0x3EF and distinct resrefs, pinning the full walk order; s3 drives
the null-keyEntry arm (pRes present, key-table entry NULL -- exe still
reads the dead total, neither side calls anything for that node); s4
drives the null-data arm (node data NULL mid-walk); s5 drives an
intra-list chain armed/null-data/null-key/armed, pinning pNext order and
mid-chain skips.

Stub waivers, none hiding a ported-logic diff:
- CString::operator=(char const*) stubbed BOTH sides (exe 0x7FCD57 / ours
  op=(PBD) COMDAT reached through CopyToString's ILT): machine.py's
  standing COW stance -- the exe reuses the target buffer in place on
  re-assignment, ours' compat Assign() always NewBuffer+memcpy+Release,
  so the heap write streams diverge for a second assignment into the same
  CString (s2/s5 do 2+).  The stub keeps the call entry with both args
  (this=&sText, arg=&stack temp) compared -- both land in the STACK_LO
  range and normalize to STACK* on each side.
- CChitin::TranslateType stubbed BOTH sides (exe frozen 0x424610
  void(int, CString&) / ours' own ported COMDAT via the fake vtable): the
  body is its own ported function (22-case type switch writing literals
  through op=) -- running it real would stream a second function into
  this row.  The stub pins the dispatch: receiver = the fake chitin blk
  (identical bump address both sides), nResType at full width (both
  sides zero-extend the word: exe `xor esi,esi; mov si,[eax+0x12]`,
  ours movzx), &sRes -> STACK*.
- CString::~CString stubbed BOTH sides (exe 0x7FCC1A direct calls / ours
  0x8FADB0 COMDAT through the ILT 0x42058B): both bodies are no-ops on
  these still-empty strings (exe's empty-buffer guard hits; ours
  re-stores the static empty ptr) -- stubbed to compare the two scope-
  exit call entries; no behavior is lost.
- ours-only @__security_check_cookie@4 inline_ok (our /GS; absent in
  VC6): fires from ours' real CopyToString epilogue once per armed entry.
  CopyToString is void and never reloads EAX after the check, so the
  stub's ret is dead.
- CString ctors run REAL on ours (each stores the static empty-buffer
  ptr 0xEA1C7C into its stack local -- a dropped stack write); the exe
  INLINES its ctors as static loads (`mov eax,[0x8C1758]` into the two
  stack slots) -- no ctor call entries on either side.
- Fake chitin vtable: 32 identical TranslateType slots so the exe
  [vtable+0x4C] vs ours [vtable+0x48] index divergence is invisible by
  design (c785C10 precedent).  Both sides' CObList nodes are hardcoded
  {pNext +0, pPrev +4, data +8} (PDB template names too gnarly for
  nested_offset; c785C10 precedent).

Expected verdict EQUAL (full-seq): zero kept writes on both sides -- every
store either side makes is a stack or TIB write -- so the verdict rides
entirely on the calls stream: per armed entry (op=, TranslateType) then
the two scope-exit dtors.  Not driven: nothing -- every reachable arm has
a set (the exe's dead-total addition is read-only and stream-invisible by
design).
"""

import struct

CASE = {
    'name': 'CDimm::DebugDumpResourceLists',
    'short': 'CDimm::DebugDumpResourceLists',
    'exe': 0x787400,
    'ours': ('map', '?DebugDumpResourceLists@CDimm@@QAEXH@Z'),
    'convention': 'thiscall',
    'this_class': 'CDimm',
    'this_size': 0x2A8,
    'members': ('m_lServicedLow', 'm_lServicedMedium', 'm_lServicedHigh',
                'm_lRequestedLow', 'm_lRequestedMedium',
                'm_lRequestedHigh', 'm_lFreed'),
    'field_mapped': False,
    'vptr_norm': False,
    'extra': {
        'gchitin_orig': 0x8CF6D8,
        'gchitin_ours': ('map', '?g_pChitin@@3PAVCChitin@@A'),
        'op_orig': 0x7FCD57,        # frozen: CString::operator=(LPCSTR)
        'op_ours': ('map', '??4CString@@QAEAAV0@PBD@Z'),
        'tt_orig': 0x424610,        # frozen: CChitin::TranslateType(int, CString&)
        'tt_ours': ('map', '?TranslateType@CChitin@@UAEXHAAVCString@@@Z'),
        'dtor_orig': 0x7FCC1A,      # frozen: CString::~CString
        'dtor_ours': ('map', '??1CString@@QAE@XZ'),
        'secchk_ours': ('map', '@__security_check_cookie@4'),
    },
    'returns': 'void',
}

# exe walk heads as (member name, this+offset): each CObList's m_pNodeHead
# sits 4 into the member (verified against the exe walk loads cited in the
# docstring); ours resolves the same offsets live from the PDB.
_EXE_LISTS = (
    ('m_lFreed', 0xB6),
    ('m_lServicedHigh', 0x46),
    ('m_lServicedMedium', 0x2A),
    ('m_lServicedLow', 0x0E),
    ('m_lRequestedHigh', 0x9A),
    ('m_lRequestedMedium', 0x7E),
    ('m_lRequestedLow', 0x62),
)

# exe CDimmKeyTableEntry field offsets (resRef dwords at +0/+4 via
# 0x787463/0x787465, nResType word at +0x12 via 0x787494) and the exe CRes
# m_pDimmKeyTableEntry offset (+0x10, verified 0x787457 block); ours
# resolves both live from the PDB.
_EXE_KEYENT = {('resRef',): 0, ('nResType',): 0x12}
_EXE_KEYPTR = 0x10


def build(side, inp, pe, addrs, ctx):
    import layout
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO                    # same block addresses both sides

    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    vtbl = blk_alloc(0x80)
    chitin = blk_alloc(0x10)

    nublk = blk_alloc(4)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('nUnused', nublk, 4, 'val')])
    m.set_arg('nUnused', 0, struct.pack('<I', inp.get('unused', 0)))

    if side == 'ours':
        from pathlib import Path
        pdb = Path(pe.path).with_suffix('.pdb')

        def KENT(path):
            return layout.nested_offset(pdb, 'CDimmKeyTableEntry', path)

        KEYENT = layout.nested_offset(pdb, 'CRes',
                                      ('m_pDimmKeyTableEntry',))
        HEAD = {name: layout.nested_offset(pdb, 'CDimm',
                                           (name, 'm_pNodeHead'))
                for name, _ in _EXE_LISTS}
    else:
        def KENT(path):
            return _EXE_KEYENT[path]

        KEYENT = _EXE_KEYPTR
        HEAD = {name: off for name, off in _EXE_LISTS}

    # Fake chitin: vptr -> 32 identical TranslateType slots (exe slot 19 /
    # ours slot 18 divergence hidden), and g_pChitin -> the chitin.
    for i in range(32):
        m.uc.mem_write(vtbl + 4 * i,
                       struct.pack('<I', addrs['tt_' + side]))
    m.uc.mem_write(chitin, struct.pack('<I', vtbl))
    m.uc.mem_write(addrs['gchitin_' + side], struct.pack('<I', chitin))

    # Per-list node chains.  Entry dicts: t = nResType, d0/d1 = resref
    # dwords, key = key-table entry present, res = node data non-NULL.
    lists = inp.get('lists', {})
    for name, _ in _EXE_LISTS:
        entries = lists.get(name, [])
        datas = []
        for e in entries:
            res = 0
            if e.get('res'):
                res = blk_alloc(0x20)
                if e.get('key'):
                    ke = blk_alloc(0x18)
                    m.uc.mem_write(ke + KENT(('resRef',)),
                                   struct.pack('<II', e['d0'], e['d1']))
                    m.uc.mem_write(ke + KENT(('nResType',)),
                                   struct.pack('<H', e['t']))
                    m.uc.mem_write(res + KEYENT, struct.pack('<I', ke))
                # key=False leaves the key-table ptr NULL (skip arm)
            datas.append(res)
        nodes = [blk_alloc(0xC) for _ in datas]
        for i, res in enumerate(datas):
            nxt = nodes[i + 1] if i + 1 < len(nodes) else 0
            m.uc.mem_write(nodes[i], struct.pack('<III', nxt, 0, res))
        if nodes:
            m.uc.mem_write(this + HEAD[name],
                           struct.pack('<I', nodes[0]))

    def stub(name, addr, conv, nargs, pop, masks=None, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        if masks is not None:
            d['arg_masks'] = masks
        d.update(kw)
        m.add_stub(d)

    stub('CString::operator=(char const*)', addrs['op_' + side],
         'thiscall', 1, 4)
    stub('CChitin::TranslateType', addrs['tt_' + side], 'thiscall', 2, 8)
    stub('CString::~CString', addrs['dtor_' + side], 'thiscall', 0, 0)
    if side == 'ours':
        # Our /GS cookie check fires from CopyToString's epilogue once per
        # armed entry; void callee, EAX dead after the check.
        stub('@__security_check_cookie@4', addrs['secchk_ours'], 'cdecl',
             0, 0, inline_ok=True)
    return m


SETS = {
    # No nodes anywhere: only the two scope-exit dtors.
    's0-empty': dict(),
    # One armed entry in the FIRST walk (m_lFreed): the per-entry shape --
    # op= then TranslateType -- plus the dtors.
    's1-first-entry': dict(lists={'m_lFreed': [
        dict(t=0x3E9, d0=0x30305241, d1=0x00003130, key=True, res=True)]}),
    # One armed entry in EACH list, nResType 0x3E9..0x3EF and resrefs
    # AR0011..AR0017: pins the full seven-walk order (freed, serviced
    # high/medium/low, requested high/medium/low).
    's2-all-lists': dict(lists={
        'm_lFreed': [
            dict(t=0x3E9, d0=0x30305241, d1=0x00003131, key=True,
                 res=True)],
        'm_lServicedHigh': [
            dict(t=0x3EA, d0=0x30305241, d1=0x00003132, key=True,
                 res=True)],
        'm_lServicedMedium': [
            dict(t=0x3EB, d0=0x30305241, d1=0x00003133, key=True,
                 res=True)],
        'm_lServicedLow': [
            dict(t=0x3EC, d0=0x30305241, d1=0x00003134, key=True,
                 res=True)],
        'm_lRequestedHigh': [
            dict(t=0x3ED, d0=0x30305241, d1=0x00003135, key=True,
                 res=True)],
        'm_lRequestedMedium': [
            dict(t=0x3EE, d0=0x30305241, d1=0x00003136, key=True,
                 res=True)],
        'm_lRequestedLow': [
            dict(t=0x3EF, d0=0x30305241, d1=0x00003137, key=True,
                 res=True)]}),
    # Null key-table entry in the first walk (exe still reads the dead
    # total at pRes+0x14, no calls for that node) + one armed entry in the
    # last walk so the set is not vacuous.
    's3-null-key': dict(lists={
        'm_lFreed': [
            dict(t=0x777, d0=0x30305241, d1=0x00003231, key=False,
                 res=True)],
        'm_lRequestedLow': [
            dict(t=0x3EF, d0=0x30305241, d1=0x00003232, key=True,
                 res=True)]}),
    # Null node data mid-walk (both sides skip before touching pRes) + one
    # armed entry in m_lRequestedMedium.
    's4-null-data': dict(lists={
        'm_lServicedHigh': [
            dict(t=0x777, d0=0x30305241, d1=0x00003241, key=True,
                 res=False)],
        'm_lRequestedMedium': [
            dict(t=0x3EE, d0=0x30305241, d1=0x00003242, key=True,
                 res=True)]}),
    # Intra-list chain armed/null-data/null-key/armed in m_lServicedHigh:
    # pins pNext order and mid-chain skips (op,tt,op,tt + dtors).
    's5-multi-chain': dict(lists={
        'm_lServicedHigh': [
            dict(t=0x3EA, d0=0x30305241, d1=0x00003251, key=True,
                 res=True),
            dict(t=0x777, d0=0x30305241, d1=0x00003252, key=True,
                 res=False),
            dict(t=0x777, d0=0x30305241, d1=0x00003253, key=False,
                 res=True),
            dict(t=0x3EB, d0=0x30305241, d1=0x00003254, key=True,
                 res=True)]}),
}
