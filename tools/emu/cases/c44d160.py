"""0x44D160 CGameAIBase::~CGameAIBase -- dtor over the whole 0x598 engine
object: three CObList walks (pendingTriggers head +0x432 = list +0x42E,
queuedActions +0x416 = list +0x412, timers +0x452 = list +0x44E) with
dtor+operator-delete per node and RemoveAll after each loop, seven CAIScript
members +0x3F6..+0x40E (dtor, delete, member zeroed), then the
compiler-generated member teardown (21 CString dtors 0x7FCC1A interleaved
with 3 CObList dtors 0x7FB298) and the base dtor tail.

Base-dtor SHAPE difference (sanctioned, writes still compare): the exe
inlines ~CGameObject into 0x44D160 -- vptr store 0x8486B0 (0x44D46E),
direct call CGameObject::RemoveFromArea 0x4C7F60 (0x44D47E), final CString
dtor on [esi+0x20] (0x44D48B) -- while ours' ~CGameAIBase CALLS out-of-line
??1CGameObject@@UAE@XZ whose body is RemoveFromArea() with member CString
teardown around it.  inline_ok absorbs the callee-shape difference; the
zeroed-this runs both real RemoveFromArea bodies with no observable store.

Sets:
- 'empty': zeroed this -> all three walk loops skip (heads NULL), the seven
  script guards skip; exercises the REAL RemoveAll-on-empty (head/tail/count
  zeroed: exe MFC 0x7FB278, ours inline compat), the 21+1 real CString dtors
  short-circuiting on the planted per-side empty singleton, the 3 CObList
  dtors, and the RemoveFromArea null path on both real bodies.
- 'scripts': the seven CAIScript pointers preseeded to preseed_heap blocks
  (identical bump order both sides -> identical pointer values).  ~CAIScript
  twin no-op 0x40EFC0 / ??1CAIScript@@QAE@XZ, operator-delete twin no-op
  0x7FC984 / ??3@YAXPAX@Z, so the only compared effect is the exe's
  member-zeroing stores (*this+0x3F6..0x40E = 0) vs ours' `m_x = NULL`
  sequence -- both sides must clear the same seven cells.

Live-layout claims (ours resolved from the build PDB, exe literals frozen
from the listing): m_queuedActions +0x412, m_pendingTriggers +0x42E,
m_timers +0x44E, m_overrideScript +0x3F6, m_special1Script +0x3FA,
m_teamScript +0x3FE, m_special2Script +0x402, m_combatScript +0x406,
m_special3Script +0x40A, m_movementScript +0x40E.
"""
import struct
from pathlib import Path

CASE = {
    'name': 'CGameAIBase::~CGameAIBase',
    'short': 'CGameAIBaseDtor',
    'exe': 0x44D160,
    'ours': ('map', '??1CGameAIBase@@UAE@XZ'),
    'convention': 'thiscall',
    'this_class': 'CGameAIBase',
    'this_size': 0x598,          # static_assert sizeof(CGameAIBase) == 0x598
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'vptr_norm': True,
    'extra': {
        'scdtor_orig': 0x40EFC0,
        'scdtor_ours': ('map', '??1CAIScript@@QAE@XZ'),
        'del_orig': 0x7FC984,
        'del_ours': ('map', '??3@YAXPAX@Z'),
        'deln_ours': ('map', '??3@YAXPAXI@Z'),
        # per-side empty-CString singleton (the m_pchData value a default
        # CString holds): exe 0x8C176C -- file word at 0x8C175C (the header
        # cell the dtor compares against, 0x7FCC22 `cmp ecx,[0x8C175C]`)
        # is 0x8C1760, so the nil pch is 0x8C176C (and the pch cell 0x8C1758
        # holds it); ours = compat g_empty (mfc_string.cpp) + 0xC terminator.
        'estr_orig': 0x8C176C,
        'estr_ours': ('map', '?g_empty@?A0x29e36e62@@3UEmptyStringStorage@1@A'),
    },
}

# CString members destructed by the exe teardown, as `lea ecx,[reg+N]`
# receivers in the 0x44D305..0x44D48B block: 16 on esi plus the 5 inside the
# inlined m_curAction teardown (edi = this+0x476 at 0x44D305).
CS_OFFS = (0x20, 0x6E, 0xAE, 0xEA, 0x126, 0x162, 0x19E, 0x1DA, 0x216,
           0x252, 0x28E, 0x2CA, 0x306, 0x342, 0x37E, 0x3BA,
           0x478, 0x4B4, 0x4F0, 0x538, 0x53C)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])

    script_names = ('m_overrideScript', 'm_special1Script', 'm_teamScript',
                    'm_special2Script', 'm_combatScript',
                    'm_special3Script', 'm_movementScript')
    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        oo = layout.our_offsets(pdb, 'CGameAIBase')
        for nm, lit in (('m_queuedActions', 0x412),
                        ('m_pendingTriggers', 0x42E),
                        ('m_timers', 0x44E)):
            assert oo[nm][0] == lit, (nm, oo[nm][0], lit)
        for nm, lit in zip(script_names,
                           (0x3F6, 0x3FA, 0x3FE, 0x402, 0x406, 0x40A, 0x40E)):
            assert oo[nm][0] == lit, (nm, oo[nm][0], lit)
    else:
        oo = {nm: [lit] for nm, lit in
              zip(script_names,
                  (0x3F6, 0x3FA, 0x3FE, 0x402, 0x406, 0x40A, 0x40E))}

    # Every CString member is planted with the per-side empty singleton
    # BEFORE the dtor runs (c487d10 precedent: unplanted, both sides fault
    # in their real CString dtor reading the CStringData header behind a
    # NULL m_pchData -- a fixture gap, not a code delta).  With the plant
    # the exe dtor short-circuits (0x7FCC22 je) and ours' Release() sees
    # IsShared() and only restores the same pointer; the 21+1 CString
    # dtors (exe 0x7FCC1A), the 3 CObList dtors (0x7FB298) and the 3
    # RemoveAll calls (0x7FB278) then run as REAL code on both sides,
    # store-free on this state.  Only the seams that would dereference
    # planted garbage are stubbed: ~CAIScript (the preseeded block is not
    # a real script object) and operator delete (never let a real free
    # loose on the bump allocator).  ours' sized deallocation variant gets
    # its own no-op twin; exactly one of the two fires per script, and
    # inline_ok tolerates the shape choice.
    empty = addrs['estr_' + side] + (0xC if side == 'ours' else 0)
    for off in CS_OFFS:
        m.uc.mem_write(this + off, struct.pack('<I', empty))
    m.add_stub({'name': '~CAIScript', 'kind': 'code',
                'addr': addrs['scdtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'inline_ok': True,
                'default': {'ret': 0}})
    if side == 'orig':
        m.add_stub({'name': 'operator delete', 'kind': 'code',
                    'addr': addrs['del_orig'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'inline_ok': True,
                    'default': {'ret': 0}})
    else:
        for nm, spec in (('operator delete', 'del_ours'),
                         ('operator delete sized', 'deln_ours')):
            m.add_stub({'name': nm, 'kind': 'code', 'addr': addrs[spec],
                        'conv': 'cdecl', 'nargs': 1, 'pop': 0,
                        'inline_ok': True, 'default': {'ret': 0}})

    if inp.get('scripts'):
        # seven CAIScript pointers, identical bump sequence per side
        for nm in script_names:
            blk = m.preseed_heap(0x40, bytes(0x40), 0)
            m.uc.mem_write(this + oo[nm][0], struct.pack('<I', blk))
    return m


SETS = {
    # zeroed this: walks skip, script guards skip, teardown is no-ops
    'empty': {},
    # all seven scripts live: dtor+delete stubs fire, member zeroing compares
    'scripts': {'scripts': True},
}
