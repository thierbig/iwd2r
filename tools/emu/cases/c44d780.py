"""0x44D780 CGameAIBase::DoAction -- the AI action-state pump: asks the
virtual action state (vtable 0x8485EC slot +0x84 = ExecuteAction 0x44DC10,
returns SHORT) and dispatches on it:
- SHORT in {-1,-2,-3} (ACTION_DONE/ERROR/STOPPED): exe-inlines the CAIAction
  default ctor onto the stack (3x CAIObjectType ctor 0x40AE80, 2x CString
  assign-from-global 0x7FCD57), calls GetNextAction 0x45B970, then the
  virtual SetCurrAction (slot +0x90 = 0x45D190, 1 stack arg), and -- exe
  inlines ResetCurrResponse here -- stores -1 SHORTs into m_curResponseNum
  /m_curResponseSetNum/m_curScriptNum (+0x46A/+0x46C/+0x46E) iff
  m_curAction.m_actionID (+0x476) == NO_ACTION.
- else if !(m_interrupt (+0x470) && SHORT == ACTION_INTERRUPTABLE(1)):
  m_actionCount (+0x474)++ only.
- else (interrupt branch): m_actionCount++, stack CAIAction, GetNextAction,
  virtual SetCurrAction, m_interrupt = FALSE.

Shape differences (sanctioned, writes still compare): the exe INLINES
CAIAction's ctor and ResetCurrResponse into 0x44D780 while ours calls
CAIAction::CAIAction and CGameAIBase::ResetCurrResponse out-of-line -- both
run as real code on the stack object / on this (+0x46A..+0x46E stores), and
real calls are unrecorded, so inline_ok-style shape drift never reaches the
compare.  SetCurrAction and GetNextAction are twin no-op stubs on both
sides: SetCurrAction would memcpy a CAIAction (with CStrings) into
m_curAction -- a whole-row seam of its own -- and GetNextAction pops
m_queuedActions (compared by the 0x44D160 row).  ExecuteAction is twin
stubbed with the per-set SHORT state; it is the row's driver input.

Fixture: this gets a planted heap vtable (identical bump address both
sides) whose +0x84/+0x90 slots hold the per-side stub addresses, so both
virtual calls land in the twin stubs.  The exe's inlined ctor assigns the
stack CStrings from the global char* DAT_008c5cf8, whose image value is
NULL: CString::operator=(NULL) (0x7FCD57) tests psz and skips the unbound
strlen IAT slot 0x84713c, Assign(NULL,0) yields the empty string -- the
same end state as ours' "" literal assign via compat Assign(len<=0) ->
Release() only.  m_actionCount is preseeded 5 so both ++ branches change a
non-zero cell.

Sets:
- 'done-reset': state -1, m_curAction.m_actionID 0 -> full done branch, the
  three -1 stores fire.
- 'done-keep': state -2, m_actionID 0x2A3 -> done branch, stores skipped.
- 'interrupt': state 1, m_interrupt 7 -> interrupt branch: count++,
  SetCurrAction stub, m_interrupt 7 -> 0.
- 'bump': state 2, m_interrupt 0 -> else branch: count++ only.

Live-layout claims (ours resolved from the build PDB, exe literals frozen
from the listing): m_curResponseNum +0x46A, m_curResponseSetNum +0x46C,
m_curScriptNum +0x46E, m_interrupt +0x470, m_actionCount +0x474,
m_curAction +0x476.
"""
import struct
from pathlib import Path

CASE = {
    'name': 'CGameAIBase::DoAction',
    'short': 'CGameAIBaseDoAction',
    'exe': 0x44D780,
    'ours': ('map', '?DoAction@CGameAIBase@@UAEXXZ'),
    'convention': 'thiscall',
    'this_class': 'CGameAIBase',
    'this_size': 0x598,          # static_assert sizeof(CGameAIBase) == 0x598
    'members': (),
    'field_mapped': False,
    'returns': 'void',
    'vptr_norm': True,
    'extra': {
        'exec_orig': 0x44DC10,
        'exec_ours': ('map', '?ExecuteAction@CGameAIBase@@UAEFXZ'),
        'setca_orig': 0x45D190,
        'setca_ours': ('map', '?SetCurrAction@CGameAIBase@@UAEXABVCAIAction@@@Z'),
        'gna_orig': 0x45B970,
        'gna_ours': ('map', '?GetNextAction@CGameAIBase@@QAEAAVCAIAction@@AAV2@@Z'),
        # orig-only: exe's CString::operator=(const char*) 0x7FCD57 (see
        # Notes; no ours twin -- ours' real Assign("") path is fault-free)
        'opasg_orig': 0x7FCD57,
    },
}

# member offsets the row compares (asserted against ours' PDB below)
MEMB = (('m_curResponseNum', 0x46A), ('m_curResponseSetNum', 0x46C),
        ('m_curScriptNum', 0x46E), ('m_interrupt', 0x470),
        ('m_actionCount', 0x474), ('m_curAction', 0x476))


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size, [])

    if side == 'ours':
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        oo = layout.our_offsets(pdb, 'CGameAIBase')
        for nm, lit in MEMB:
            assert oo[nm][0] == lit, (nm, oo[nm][0], lit)

    # planted heap vtable: identical bump address both sides, per-side stub
    # addresses in the ExecuteAction / SetCurrAction slots (the exe's real
    # CGameAIBase vtable 0x8485EC carries 0x44DC10 / 0x45D190 there).
    vt = m.preseed_heap(0xA0, bytes(0xA0), 0)
    m.uc.mem_write(vt + 0x84, struct.pack('<I', addrs['exec_' + side]))
    m.uc.mem_write(vt + 0x90, struct.pack('<I', addrs['setca_' + side]))
    m.uc.mem_write(this, struct.pack('<I', vt))

    m.uc.mem_write(this + 0x474, struct.pack('<h', 5))   # m_actionCount = 5
    m.uc.mem_write(this + 0x470, struct.pack('<I', inp['intr']))
    m.uc.mem_write(this + 0x476, struct.pack('<h', inp['actid']))
    # No orig preseed: the exe's inlined ctor assigns the stack CStrings
    # from the global char* DAT_008c5cf8 whose image value (and only value
    # here) is NULL -- CString::operator=(NULL) (0x7FCD57) tests psz, skips
    # the unbound strlen IAT slot 0x84713c entirely, and Assign(NULL, 0)
    # yields the empty string, the same end state as ours' "" assign.

    m.add_stub({'name': 'ExecuteAction', 'kind': 'code',
                'addr': addrs['exec_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'inline_ok': True,
                'default': {'ret': inp['state']}})
    m.add_stub({'name': 'SetCurrAction', 'kind': 'code',
                'addr': addrs['setca_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'inline_ok': True,
                'default': {'ret': 0}})
    m.add_stub({'name': 'GetNextAction', 'kind': 'code',
                'addr': addrs['gna_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'inline_ok': True,
                'default': {'ret': 0}})
    if 'opasg_orig' in addrs:
        # CString::operator=(const char*): the ctor assigns the stack
        # strings from the empty char array at 0x8C5CF8 (pushed by value
        # of ADDRESS at 0x44d854/0x44d882).  exe strlen goes through the
        # MFC function-pointer slot 0x84713c into CRT locale dispatch
        # (0x4a3748 reads [0x8cf6dc], 0x4f750c virtual-calls [eax+4]),
        # which needs CRT-startup state the raw image lacks.  The whole
        # call is a provable no-op seam: the ctor already planted
        # m_pchData = [0x8C1758] (nil singleton, statically initialized)
        # at 0x44d835/0x44d83a/0x44d841, and Assign(empty) on a shared
        # empty string rewrites the identical pointer.  Ours runs its own
        # real operator= -> Assign("",0) -> Release(), also net-zero.
        m.add_stub({'name': 'CString op=(char*) empty', 'kind': 'code',
                    'addr': addrs['opasg_orig'], 'conv': 'thiscall',
                    'nargs': 1, 'pop': 4, 'inline_ok': True,
                    'default': {'ret': 0}})
    return m


SETS = {
    # done branch with NO_ACTION cur action: three -1 response stores fire
    'done-reset': {'state': -1, 'actid': 0, 'intr': 0},
    # done branch with a live action id: stores skipped
    'done-keep': {'state': -2, 'actid': 0x2A3, 'intr': 0},
    # interrupt branch: count++, SetCurrAction stub, m_interrupt -> FALSE
    'interrupt': {'state': 1, 'actid': 0x2A3, 'intr': 7},
    # else branch: count++ only
    'bump': {'state': 2, 'actid': 0x2A3, 'intr': 0},
}
