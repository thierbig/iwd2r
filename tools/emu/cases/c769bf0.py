"""0x769BF0 CSpawn::Read(CMemINISection* pSection) [thiscall].

The spawn-section reader: after the NULL-section assert, it assigns
SectionAlias = pSection->GetSectionName() (inline getter, mSectionName at
+0x1C in BOTH images -- verified from both listings: exe `lea eax,[ebx+
0x1c]` 0x769c37, ours `lea eax,[esi+0x1c]` 0x7da65d), calls Zark(), then
walks the INI-key table.  Every lookup is GetINIKey(pSection, key,
sValue); on a miss the key's field gets its default (field_13E=FALSE for
SpecKey, field_13F/140/141=TRUE for the AreaDiff trio) and the walk ends
at the CreFileKey gate: `if (!GetINIKey(...)) return;` -- the all-miss
cascade this case drives.

Fixture: an EMPTY CMemINISection (zeroed CPtrList head/tail/count,
m_pNodeFree/m_pBlocks 0, vptr 0 -- no virtuals are touched) whose
mSectionName CString points at a planted 'spawn_main' blob at the same
address both sides.  With an empty list every lookup misses, so the case
compares the whole default-write cascade plus Zark() run REAL on both
sides over the zeroed CSpawn (all mp* release pointers born NULL ->
releases no-op; empty CStringArray/CPtrArray RemoveAlls no-op).

set2-deciders plants a SEVEN-node section (spec_var=1, spec_var_value=7,
good_mod=5, law_mod=1, check_by_view_port=1, spec_qty=a:b, cre_file=cre1)
so the hit arms run: spec_var hit -> new CSpawnVar(pValue) ->
mpSearchKeyVar + SpawnFlags|=1 (both sides, same allocation, same planted
blob pointers); spec_var_value -> field_136=atoi("7") (0x769eb4); good_mod
-> mDeathGoodModifier=5 + |=0x400 (store 0x76a6a7, or 0x76a6b3); law_mod ->
mDeathLawModifier=1 + |=0x800 (0x76a6e2/0x76a6ee); check_by_view_port ->
|=0x80000 (0x76ac96); spec_qty="a:b" -> Find("::") misses (0x76a06f
0x7fab62, jle 0x76a0bc) -> mSearchQty=atoi("a:b")=0 (0x76a0c9); cre_file
hits the ReadValues gate with the count check stubbed to 1 (exe 0x769AA0 /
ours ?ReadValues@... -- real CStringArray fill is noise behind a verified
< 1 count gate; stub hides no known difference).  The deciders make the
wrong-key reads observable: reads of a key that is NOT planted walk the
real 7-node list and miss, so a wrong constant in ours is a member left
at its default while exe writes the planted value.

set3-ctor-specvar-colon plants a SINGLE spec_var=a:b node: the CSpawnVar
ctor (exe 0x76C010, ours CSpawnVar::CSpawnVar(CMemINIValue*)
src/CSpawn.cpp:1754) runs REAL on the "a:b" value, and its scope probe is
exe Find("::") 0x7fab62 @0x76c097 vs ours
Buffer.FindOneOf(ScopeStr) src/CSpawn.cpp:1762 -- a substring search vs a
first-char-of-set search.  On "a:b" (single colon) exe misses -> the
no-scope arm 0x76c138 (mScope = "GLOBAL" literal 0x8a7fbc) while ours'
FindOneOf hits at index 1 -> the split arm (mScope="a", mLabel="b");
the heap CSpawnVar's two CString cells are compared final state, so the
arm flip is the visible DIFF.

set4/set5-regionN plant ONLY spec_area=1,2,3,4,5 and swap ReadValues'
stub for a fill action (fill_regions) that fills the Values CStringArray
with N immortal-blob elements holding '1'..'N' (one blob each, so the
store loop's values are distinct and a wrong index is a DIFF), so the
exe spec_region block runs REAL
end to end: the zero-fill 0x76a101-0x76a112, the atol store loop
0x76a134-0x76a14c (cap index<4 at 0x76a12f; the CString cell IS its
m_pchData and goes straight to atol 0x7e7b8e), and the if/else tree
0x76a14e-0x76a16e.  set4 (N=5) is the aaedd43e5 decider: count==5 takes
the cmp ebp,2/jge RADIUS arm -- pre-fix ours' switch dropped count>=5
and lost SPAWN_SEARCH_RADIUS (DIFF in SpawnFlags); set5 (N=2) drives the
mSearchRegion[3]=1 store at 0x76a161 through ours' count==2 arm.  The
cre_file gate then misses -> Zark -> return on both sides, so ReadValues
fires exactly once per side and the runtime blk_alloc plant addresses
are identical.  The filled-array dtor paths are absorbed by existing
stubs (exe 0x7fb9c1 -> ~CString 0x7fcc1a stub -> operator delete
0x7fc984 stub; ours' real RemoveAll -> immortal blobs -> free stub).
mSearchRegion joined the members list for these sets.

Static CStrings: all 58 key statics (57 CSpawn::<Key> + ScopeStr) are
NULL in emu -- their init thunks never ran.  Every lookup derefs its
key's m_pchData (the exe compares read the CStringData header at
ptr-8), so build() plants an immortal blob per key and repoints the
static, both sides: exe gvas from the thunk-init census (gvamap), ours
via ('map', '?<Name>@CSpawn@@2VCString@@B') extras.  Blobs are allocated
in one fixed order, so all plant addresses are identical on both sides
(the runtime new(8) for the spec-var CSpawnVar then lands at the same
heap address on both sides too; CSpawnVar is non-polymorphic -- 8 bytes,
two CStrings, no vtable -- and the ctor runs REAL on both sides, its
mScope/mLabel stores going through the stubbed operator= pair, so the
heap object's two planted pointers compare EQUAL).

Abstraction waivers (mechanism only, per c42aba0):
- CString::operator= is stubbed BOTH sides with assign_ecx -- exe's COW
  refcount dance (0x7FCD07) and ours' NewBuffer/malloc copy (0x8FBC80)
  are not co-runnable; the observable is the 4-byte m_pchData store,
  which the stub performs from the planted sentinel both sides.
  inline_ok: kept out of the call streams.
- The lookup frames differ by inlining, not semantics: the exe inlined
  GetINIKey at all 13 sites (its stream would show CMemINISection::Get
  0x6A1400 directly) while ours calls the real out-of-line
  CSpawn::GetINIKey (0x7D9C60) which calls ours' CMemINISection::Get
  (0x66B1D0).  BOTH sides run their real lookup machinery over the same
  list (watched inline_ok so the unequal frame nesting leaves the
  streams).
- ReadValues is stubbed BOTH sides (exe 0x769AA0, ours out-of-line
  0x80a700): ret=1 in the plain/decider sets, where only its return
  feeds the `cmp eax,1; jl return` gate at 0x76a1b6 and the CStringArray
  fill it would do lands in mCREFiles, which is deliberately not in the
  members list.  The region sets (below) swap in a fill action instead.
  exe 0x7e7b8e and ours'
  iwd2r_atol (the atoi pair), exe 0x7FAB62 and ours' CString::Find
  (the scope-split probe) run REAL and are watched inline_ok.
- kernel32!HeapAlloc IAT (exe slot 0x8471e8 -- the file's unbound slot
  holds junk 0x4a3a90, see c47b330; ours via ('import','HeapAlloc')) is
  stubbed BOTH sides rets=[blk1, blk2] inline_ok: the spec_var arm's
  new CSpawnVar(8) (exe 0x769e54 -> 0x7fc95b -> malloc 0x7e9772 ->
  HeapAlloc; ours same shape) is allocation #1 on both sides; rets[1]
  absorbs ours' pre-fix spec_qty found-arm second allocation (the
  FindOneOf divergence -- scripted rets exhaust to 0, a single entry
  would hand the second new a NULL buffer).  The CRT malloc internals
  above it run REAL and unrecorded, their locals live on the stack and
  their return feeds nothing but the ctor.
- CString::operator=(char const*) 0x7FCD57 stubbed BOTH sides
  (assign_ecx, deref=False, arg_cstr=[None,True] per c403a40): the
  CSpawnVar ctor's no-scope arm `push 0x8a7fbc ("GLOBAL"); call
  0x7fcd57` @0x76c13f and the CString copy ctor's immortal-source
  funnel (call 0x7fcd57 @0x7fc9b7) descend into it; the exe body's
  strlen goes through unbound IAT slot ds:0x84713c (file junk
  0x4a3a90).  inline_ok: kept out of the call streams.
- exe-side CString::~CString 0x7FCC1A stubbed (ours' real dtor stays a
  watched frame): every dying non-shared-empty CString calls
  InterlockedDecrement through unbound slot ds:0x847140.  Ours' image
  has no unbound imports, so ours' dtor runs REAL.
- CGameAIBase::GetGlobalVariable 0x4686C0 stubbed BOTH sides ret=0,
  records COMPARED (cdecl, nargs 3, caller pops -- exe `add esp,0xc`
  0x76c16c): the CSpawnVar ctor tail calls it (exe 0x76c163, ours
  src/CSpawn.cpp:1777 "NOTE: Unused.") and its real body allocates
  through operator new three times plus Interlocked{Inc,Dec} IAT
  slots -- its result is discarded, so the comparison point is the
  call itself (same receiver strings, same third arg 0).

All field writes land in the field-mapped this window: the CSpawn.h
annotations are the exe offsets (SectionAlias 0x0008 .. field_141
0x0141), ours' live offsets come from the build PDB via class_layout.
"""

import struct


def emu_strpbrk(m, raw):
    # Faithful strpbrk(s, set) over live emulated memory: address of the
    # first s byte present in set, else 0.  ours' CString::FindOneOf
    # (compat thunk target 0x984170) subtracts the base for its int
    # index, so the returned in-buffer pointer must be real.  One-sided
    # here -- the exe's scope probe is CString::Find, never FindOneOf --
    # and absorbed by inline_ok.
    uc = m.uc
    s, cs = raw[0], raw[1]
    i = 0
    while True:
        b = uc.mem_read(s + i, 1)[0]
        if not b:
            return 0, None
        j = 0
        while True:
            cb = uc.mem_read(cs + j, 1)[0]
            if not cb:
                break
            if cb == b:
                return (s + i) & 0xFFFFFFFF, None
            j += 1
        i += 1


def fill_regions(m, raw, rv):
    # Callable action for CSpawn::ReadValues on the region sets: fills the
    # Values CStringArray (raw[2] = &Values) the way exe 0x769aa0 would so
    # both spec_region store loops run real.  CArray layout per exe ctor
    # 0x7fb98e (vptr, m_pData +4, m_nSize +8, m_nMaxSize +0xc, m_nGrowBy
    # +0x10) matches ours' compat/mfc_array.h.  Each element is one
    # immortal blob (nRefs=-1 CStringData header) whose m_pchData is
    # planted DIRECTLY as the m_pData[i] cell: the CString cell IS its
    # m_pchData, and exe 0x76a134-0x76a13c passes that dword straight to
    # atol 0x7e7b8e while ours' Regions[index] resolves the same pointer.
    # Runtime blk_alloc is deterministic across sides -- both builds
    # allocate identically and the stub fires exactly once per side (the
    # cre_file gate then misses -> Zark -> return).  One blob per element
    # with text '1'..'N' so the store loop's values are DISTINCT: a
    # store-index bug would then be a DIFF, not a masked match.  Immortal
    # blobs keep ours' real element dtor (RemoveAll -> DestroyN ->
    # ~CString) from freeing; the exe dtor path (0x7fb9c1 -> ~CString
    # 0x7fcc1a stub -> operator delete 0x7fc984 stub) is absorbed by
    # existing stubs.
    from machine import blk_alloc
    arr = blk_alloc(rv * 4)
    for i in range(rv):
        txt = str(i + 1).encode()
        b = txt + b'\0'
        blob = blk_alloc(12 + len(b))
        m.uc.mem_write(blob, struct.pack('<iii', -1, len(txt), len(txt)) + b)
        m.uc.mem_write(arr + 4 * i, struct.pack('<I', blob + 12))
    m.uc.mem_write(raw[2] + 4, struct.pack('<III', arr, rv, rv))
    return rv, None


CASE = {
    'name': 'CSpawn::Read',
    'short': 'Read',
    'exe': 0x769BF0,
    'ours': ('map', '?Read@CSpawn@@QAEXPAVCMemINISection@@@Z'),
    'convention': 'thiscall',
    'this_class': 'CSpawn',
    'this_size': 0x144,          # annotations end at field_141 0x0141
    'members': ('SectionAlias', 'DataIsValid', 'SpawnFlags',
                'mSearchQty', 'mSearchRegion',
                'mpSearchKeyVar', 'mpSearchQtyVar',
                'field_132', 'field_136', 'field_13A',
                'field_13E', 'field_13F', 'field_140', 'field_141',
                'mDeathGoodModifier', 'mDeathLawModifier',
                'mSpawnPointArray'),
    'field_mapped': True,
    'returns': 'void',
    'extra': {
        'opasg_orig': 0x7FCD07,  # CString::operator=(const CString&)
        'opasg_ours': ('map', '??4CString@@QAEAAV0@ABV0@@Z'),
        'zark_orig': 0x769840,   # CSpawn::Zark -- REAL both sides
        'zark_ours': ('map', '?Zark@CSpawn@@QAEXXZ'),
        'get_orig': 0x6A1400,    # CMemINISection::Get -- real, inline_ok
        'get_ours': ('map', '?Get@CMemINISection@@QAEPAVCMemINIValue@@ABVCString@@@Z'),
        # ours-only frame (exe inlined GetINIKey at every site) -- real
        'gik_ours': ('map', '?GetINIKey@CSpawn@@QAEHPAVCMemINISection@@ABVCString@@AAV3@@Z'),
        # ours-only CString local ctor/dtor frames -- real over the
        # locked empty singleton
        'ccto_ours': ('map', '??0CString@@QAE@XZ'),
        'cdto_ours': ('map', '??1CString@@QAE@XZ'),
        # ReadValues -- stubbed ret=1 both sides (count-gate feeder only);
        # region sets swap in the fill_regions action instead (see docstring)
        'rv_orig': 0x769AA0,     # src/CSpawn.cpp:760 annotation
        'rv_ours': ('map', '?ReadValues@CSpawn@@QAEHABVCString@@AAVCStringArray@@@Z'),
        # the atoi-like helper and CString::Find -- REAL, inline_ok
        'atol_orig': 0x7E7B8E,
        'atol_ours': ('map', '?iwd2r_atol@@YAHPBD@Z'),
        'find_orig': 0x7FAB62,   # CString::Find(char const*)
        'find_ours': ('map', '?Find@CString@@QBEHPBD@Z'),
        # UtilAssert noreturn both sides -- an assert fires as a recorded
        # termination the pair-compare can judge (exe 0x780C00; ours'
        # real 0x842fd0 formats via unbound CRT imports, so entry at the
        # call is the only honest seam).
        'assert_orig': 0x780C00,
        'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
        # kernel32!HeapAlloc IAT slot (unbound junk 0x4a3a90 in the
        # file) -- exe-side allocation root only.
        'heapalloc_orig': 0x8471E8,
        # ours' ucrt imports (api-ms-win-crt-heap): operator new
        # 0xc51825 loops on __imp__malloc and compat CString release
        # (compat/mfc_string.cpp:114 std::free) descends __imp__free --
        # both slots are unbound file junk in emu without these
        # (EMU_DEBUG_TRACE chain: thunk 0x409507 -> operator new ->
        # jmp [0x10d6bf0] junk 0xcdb2b6 -> UC_ERR_EXCEPTION).
        'mallociat_ours': ('import', 'malloc'),
        'freeiat_ours': ('import', 'free'),
        # vcruntime!memcpy -- ours' CString AssignCopy copy loop ends in
        # jmp [__imp__memcpy 0x10d6a5c] (thunk 0xc5464b); the stub
        # performs the copy ('copy' reads dst,src,n off the cdecl args).
        'memcpyiat_ours': ('import', 'memcpy'),
        # ucrt strpbrk -- ours' CString::FindOneOf (compat obj 0x984170)
        # ends in jmp [__imp__strpbrk 0x10d6efc] (thunk via EMU_DEBUG_TRACE
        # chain 0x983dc8 -> ... -> 0x98417b); the pre-fix src calls
        # FindOneOf for the scope split, the exe calls Find.
        'strpbrk_ours': ('import', 'strpbrk'),
        # vcruntime strstr -- post-fix ours' CString::Find(char const*,
        # int) 0x984120 ends in jmp [__imp__strstr 0x10d6a5c-family,
        # thunk 0xc54687] (EMU_DEBUG_TRACE chain 0x98413a -> 0xc54687);
        # machine.py's 'strstr' action runs the real substring scan over
        # the emulated bytes so the int index Find returns is honest.
        'strstr_ours': ('import', 'strstr'),
        # exe CString::operator=(char const*) -- CSpawnVar ctor "GLOBAL"
        # assign @0x76c13f + copy-ctor immortal funnel @0x7fc9b7; the
        # real body's strlen uses unbound IAT slot ds:0x84713c.
        'casg_orig': 0x7FCD57,
        'casg_ours': ('map', '??4CString@@QAEAAV0@PBD@Z'),
        # exe-side dtor only: non-shared-empty dying strings call
        # InterlockedDecrement via unbound slot ds:0x847140.
        'cdto_orig': 0x7FCC1A,
        # CGameAIBase::GetGlobalVariable (static, cdecl) -- ctor tail
        # call, result discarded; real body allocates 3x via operator new.
        'gv_orig': 0x4686C0,
        'gv_ours': ('map',
                    '?GetGlobalVariable@CGameAIBase@@SAPAVCVariable@@'
                    'ABVCString@@0H@Z'),
        # operator delete -- exe cdecl 1-arg (0x7FC984; Zark's deleting
        # helper 0x769a80 does `push esi; call 0x7fc984; add esp,0x4`
        # 0x769a8f-0x769a95, caller pops); ours' sized delete
        # ??3@YAXPAXI@Z is cdecl 2-arg (ptr, size).  Freed pointers
        # differ across sides by construction -> no recorded args.
        'opdel_orig': 0x7FC984,
        'opdel_ours': ('map', '??3@YAXPAXI@Z'),
        # CSpawnPointArray::Parse -- the spawn_point count-gate feeder,
        # stubbed ret=1 both sides (see waiver).
        'parse_orig': 0x76BD90,
        'parse_ours': ('map', '?Parse@CSpawnPointArray@@QAEHABVCString@@@Z'),
        # ours-only: the real CRT free behind the dying Left/Mid temps
        # reaches HeapFree; the exe's free paths are stubbed ABOVE the
        # CRT internals (operator delete 0x7FC984, ~CString 0x7FCC1A).
    },
}

# The key statics: (member name, string, exe gva of the CString object).
# ours' addresses come from the iwd2r.map via ('map',...) extras below
# (?<Name>@CSpawn@@2VCString@@B; ScopeStr is file-scope ?ScopeStr@@3V...).
KEYS = [
    ('ScopeStr', '::', 0x8FA838),
    ('AlignmentKey', 'ai_alignment', 0x8FA7C8),
    ('AreaDiff1Key', 'area_diff_1', 0x8FA768),
    ('AreaDiff2Key', 'area_diff_2', 0x8FA868),
    ('AreaDiff3Key', 'area_diff_3', 0x8FA794),
    ('CanSeeKey', 'ignore_can_see', 0x8FA348),
    ('ClassKey', 'ai_class', 0x8FA818),
    ('CreFileKey', 'cre_file', 0x8FA828),
    ('CreateQtyKey', 'create_qty', 0x8FA764),
    ('CreatureTimesKey', 'time_of_day', 0x8FA75C),
    ('CrowdCheckKey', 'check_crowd', 0x8FA7A8),
    ('DeathGoodKey', 'good_mod', 0x8FA84C),
    ('DeathLadyKey', 'lady_mod', 0x8FA778),
    ('DeathLawKey', 'law_mod', 0x8FA798),
    ('DeathMurderKey', 'murder_mod', 0x8FA80C),
    ('DialogFileKey', 'dialog', 0x8FA7E0),
    ('DontSpawnKey', 'do_not_spawn', 0x8FA83C),
    ('EAKey', 'ai_ea', 0x8FA7D4),
    ('EqualToKey', 'equal_to', 0x8FA840),
    ('FacePointVarKey', 'spawn_facing_global', 0x8FA760),
    ('FacingKey', 'facing', 0x8FA330),
    ('FactionKey', 'ai_faction', 0x8FA76C),
    ('GenderKey', 'ai_gender', 0x8FA858),
    ('GeneralKey', 'ai_general', 0x8FA7D8),
    ('GreaterThanKey', 'greater_than', 0x8FA848),
    ('HoldSelectedPointKey', 'hold_selected_point_key', 0x8FA810),
    ('IncrementPointIndexKey', 'inc_spawn_point_index', 0x8FA7BC),
    ('LessThanKey', 'less_than', 0x8FA7E8),
    ('NotEqualToKey', 'not_equal_to', 0x8FA804),
    ('ObitFactionKey', 'death_faction', 0x8FA850),
    ('ObitScripnameKey', 'death_scriptname', 0x8FA7F4),
    ('ObitTeamKey', 'death_team', 0x8FA834),
    ('OverrideScriptKey', 'script_override', 0x8FA814),
    ('PointSelectKey', 'point_select', 0x8FA758),
    ('PointVarKey', 'point_select_var', 0x8FA854),
    ('RaceKey', 'ai_race', 0x8FA7EC),
    ('SafeSpotKey', 'find_safest_point', 0x8FA864),
    ('SaveFacingVarKey', 'save_selected_facing', 0x8FA770),
    ('SavePointVarKey', 'Save_selected_point', 0x8FA7A0),
    ('ScriptCombatKey', 'script_combat', 0x8FA7E4),
    ('ScriptMovementKey', 'script_movement', 0x8FA7CC),
    ('ScriptNameKey', 'script_name', 0x8FA7C4),
    ('ScriptSpecial1Key', 'script_special_1', 0x8FA7C0),
    ('ScriptSpecial2Key', 'script_special_2', 0x8FA784),
    ('ScriptSpecial3Key', 'script_special_3', 0x8FA808),
    ('ScriptTeamKey', 'script_team', 0x8FA830),
    ('SpawnFromPointVarKey', 'spawn_point_global', 0x8FA7D0),
    ('SpawnPointsKey', 'spawn_point', 0x8FA340),
    ('SpecKey', 'spec', 0x8FA7B0),
    ('SpecQtyKey', 'spec_qty', 0x8FA860),
    ('SpecRegionKey', 'spec_area', 0x8FA7B4),
    ('SpecVarIncKey', 'spec_var_inc', 0x8FA354),
    ('SpecVarKey', 'spec_var', 0x8FA7AC),
    ('SpecVarOperationKey', 'spec_var_operation', 0x8FA34C),
    ('SpecVarValueKey', 'spec_var_value', 0x8FA820),
    ('SpecificsKey', 'ai_specifics', 0x8FA350),
    ('TeamKey', 'ai_team', 0x8FA7B8),
    ('ViewPortKey', 'check_by_view_port', 0x8FA780),
]

for _nm, _txt, _gva in KEYS:
    CASE['extra']['%s_orig' % _nm] = _gva
    if _nm == 'ScopeStr':
        CASE['extra']['%s_ours' % _nm] = ('map', '?ScopeStr@@3VCString@@B')
    else:
        CASE['extra']['%s_ours' % _nm] = (
            'map', '?%s@CSpawn@@2VCString@@B' % _nm)

SETS = {
    # empty section: every key misses, Read returns at the CreFile gate
    'set1-empty-section': {},
    # seven hit arms over a planted list -- the deciders (see docstring)
    'set2-deciders': {'deciders': True},
    # single spec_var=a:b node -- the CSpawnVar ctor's Find-vs-FindOneOf
    # probe on a single-colon value (see docstring)
    'set3-ctor-specvar-colon': {'deciders': True, 'only': True,
                                'specvar': 'a:b'},
    # spec_area='1,2,3,4,5' with ReadValues filled to 5 elements: the
    # spec_region store loop atols '1'..'4' (cap index<4, exe 0x76a12f)
    # and count==5 takes the cmp ebp,2/jge RADIUS arm (0x76a168 or 0x8) --
    # the aaedd43e5 decider (pre-fix ours' switch dropped count>=5 and
    # lost SPAWN_SEARCH_RADIUS).
    'set4-region5': {'region': True, 'rv': 5},
    # count==2: mSearchRegion[3]=1 (exe 0x76a161) + RADIUS -- proves the
    # else-if arm's region[3] store on ours' side too.
    'set5-region2': {'region': True, 'rv': 2},
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    size = max(CASE['this_size'], ctx.get('our_end') or 0)
    this = blk_alloc(size)
    sec = blk_alloc(0x20)            # CMemINISection, zeroed
    name = blk_alloc(12)
    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('pSection', sec, 0x20, 'ref')])
    m.uc.mem_write(name, b'spawn_main\0')
    # mSectionName CString at +0x1C in BOTH images (verified from both
    # listings); only its m_pchData pointer is ever read (the getter is
    # inline) and the assign stub copies that dword into SectionAlias.
    m.set_arg('pSection', 0x1C, struct.pack('<I', name))

    def blob(txt):
        b = txt.encode() + b'\0'
        a = blk_alloc(12 + len(b))
        # CStringData header: nRefs=-1 (immortal), length, alloc length
        m.uc.mem_write(a, struct.pack('<iii', -1, len(txt), len(txt)) + b)
        return a + 12                # m_pchData

    # -- static CString fixups ------------------------------------------------
    # The init thunks never ran in emu, so every key static is NULL;
    # plant its blob and repoint the static (exactly what the thunk does).
    # Fixed allocation order -> identical addresses on both sides.
    for nm, txt, _gva in KEYS:
        m.uc.mem_write(addrs['%s_%s' % (nm, side)],
                       struct.pack('<I', blob(txt)))

    if inp.get('region'):
        # region sets: plant ONLY spec_area -- the spec_region block runs
        # (exe 0x76a0d5-0x76a16e, ours src/CSpawn.cpp:920-946) and the
        # cre_file gate then misses -> Zark -> return, so the ReadValues
        # stub fires exactly once per side.  Same CMemINIValue/CPtrList
        # node shape as the deciders branch, as a single-node list.
        items = [('spec_area', inp.get('spec_area', '1,2,3,4,5'))]
        v = blk_alloc(12)
        kb = blob(items[0][0])
        vb = blob(items[0][1])
        m.uc.mem_write(v, struct.pack('<III', 0, kb, vb))
        n = blk_alloc(12)
        m.uc.mem_write(n, struct.pack('<III', 0, 0, v))
        m.uc.mem_write(sec + 0x04, struct.pack('<I', n))
        m.uc.mem_write(sec + 0x08, struct.pack('<I', n))
        m.uc.mem_write(sec + 0x0C, struct.pack('<I', 1))
    elif inp.get('deciders'):
        # CMemINIValue {vptr, mName CString, mValue CString} 12 bytes;
        # CPtrList CNode {pNext, pPrev, data} 12 bytes -- shared layout
        # both sides.
        def value(key, val):
            v = blk_alloc(12)
            kb = blob(key)
            vb = blob(val)
            m.uc.mem_write(v, struct.pack('<III', 0, kb, vb))
            n = blk_alloc(12)
            return (n, v)

        items = [('spec_var', inp.get('specvar', '1'))]
        if not inp.get('only'):
            items += [('spec_var_value', '7'),
                      ('good_mod', '5'),
                      ('law_mod', '1'),
                      ('check_by_view_port', '1'),
                      ('spec_qty', 'a:b'),
                      ('cre_file', 'cre1')]
        if inp.get('gate'):
            items.append(('spawn_point', 'x'))
        if inp.get('probes'):
            items += [('spawn_point', 'x'),
                      ('create_qty', 'c:d'),
                      ('spawn_facing_global', 'f:g'),
                      ('save_selected_facing', 'h:i')]
        vals = [value(k, v) for k, v in items]
        nodes = [n for n, _v in vals]
        for i, (n, v) in enumerate(vals):
            prev = nodes[i - 1] if i else 0
            nxt = nodes[i + 1] if i + 1 < len(nodes) else 0
            m.uc.mem_write(n, struct.pack('<III', nxt, prev, v))
        m.uc.mem_write(sec + 0x04, struct.pack('<I', nodes[0]))
        m.uc.mem_write(sec + 0x08, struct.pack('<I', nodes[-1]))
        m.uc.mem_write(sec + 0x0C, struct.pack('<I', len(nodes)))

    def stub(name, addr, conv, nargs, pop, **kw):
        d = {'name': name, 'kind': 'code', 'addr': addr, 'conv': conv,
             'nargs': nargs, 'pop': pop}
        d.update(kw)
        m.add_stub(d)

    def watch(name, addr, conv, nargs, **kw):
        d = {'name': name, 'addr': addr, 'conv': conv, 'nargs': nargs}
        d.update(kw)
        m.add_watch(d)

    # CString operator= -- mechanism stub both sides; the sentinel dword
    # store into this+8 is a this-window write the final state compares.
    stub('CString::operator=', addrs['opasg_' + side], 'thiscall',
         1, 4, arg_masks=[0], action='assign_ecx', inline_ok=True)
    # Zark is REAL on both sides and the only visible stream callee.
    watch('CSpawn::Zark', addrs['zark_' + side], 'thiscall', 0)
    # Real lookup machinery, unequal nesting per side -> inline_ok.
    watch('CMemINISection::Get', addrs['get_' + side], 'thiscall', 1,
          inline_ok=True)
    if side == 'ours':
        watch('CSpawn::GetINIKey', addrs['gik_ours'], 'thiscall', 3,
              inline_ok=True)
        watch('CString::CString()', addrs['ccto_ours'], 'thiscall', 0,
              inline_ok=True)
        watch('CString::~CString', addrs['cdto_ours'], 'thiscall', 0,
              inline_ok=True)
    # set2 machinery (fires only when the matching arm runs):
    # ReadValues stubbed to ret 1 -- the cre_file count-gate feeder.
    # Region sets swap in the fill action (fill_regions) so the exe
    # spec_region store loop 0x76a134-0x76a14c runs real on both sides.
    if inp.get('region'):
        stub('CSpawn::ReadValues', addrs['rv_' + side], 'thiscall', 2, 8,
             action=lambda mm, raw: fill_regions(mm, raw,
                                                 int(inp.get('rv', 5))),
             inline_ok=True)
    else:
        stub('CSpawn::ReadValues', addrs['rv_' + side], 'thiscall', 2, 8,
             default={'ret': 1}, inline_ok=True)
    # the atoi-like helper and the scope-split probe run REAL both sides
    watch('iwd2r_atol', addrs['atol_' + side], 'cdecl', 1, inline_ok=True)
    watch('CString::Find', addrs['find_' + side], 'thiscall', 1,
          inline_ok=True)
    # Allocation root -- buffer #1 = the spec_var new(8); the rest feed
    # ours' found-arm allocations (each `new CString(sValue.Left(..))`
    # is 2 allocs: the Left temp buffer + the object).  ours peaks
    # at 14, exe peaks at 1 -- scripted rets exhaust to 0, so headroom
    # is free; a NULL would fault a real ctor.  exe descends operator
    # new 0x7fc95b -> malloc 0x7e9772 -> HeapAlloc IAT; ours descends
    # operator new 0xc51825 -> __imp__malloc (ucrt api-ms-win-crt-heap
    # import, unbound junk without the stub -- see extras) and compat
    # CString release's free descends __imp__free
    # (compat/mfc_string.cpp:114).
    allocs = [blk_alloc(0x40) for _i in range(16)]
    stub('CUtil::UtilAssert', addrs['assert_' + side], 'cdecl', 4, 0,
         noreturn=True, arg_masks=[0, 0, 0, 0], default={'ret': 0})
    if side == 'orig':
        stub('HeapAlloc', addrs['heapalloc_orig'], 'stdcall', 3, 12,
             kind='iat', rets=allocs, inline_ok=True)
    else:
        stub('malloc', addrs['mallociat_ours'], 'cdecl', 1, 0,
             kind='iat', rets=allocs, inline_ok=True)
        stub('free', addrs['freeiat_ours'], 'cdecl', 1, 0, kind='iat',
             default={'ret': 1}, inline_ok=True)
        stub('memcpy', addrs['memcpyiat_ours'], 'cdecl', 3, 0,
             kind='iat', action='copy', inline_ok=True)
        stub('strpbrk', addrs['strpbrk_ours'], 'cdecl', 2, 0,
             kind='iat', action=emu_strpbrk, inline_ok=True)
        stub('strstr', addrs['strstr_ours'], 'cdecl', 2, 0,
             kind='iat', action='strstr', inline_ok=True)
    # CString::operator=(char const*) both sides (see waiver list): the
    # ctor's "GLOBAL" store and the copy-ctor immortal funnel.
    stub('CString::operator=(char const*)', addrs['casg_' + side],
         'thiscall', 1, 4, action='assign_ecx', deref=False,
         arg_cstr=[None, True], inline_ok=True)
    # exe-only dtor stub; ours' real dtor stays a watched frame above.
    stub('CString::~CString', addrs['cdto_orig'], 'thiscall', 0, 0,
         default={'ret': 0}, inline_ok=True)
    # GetGlobalVariable both sides, records COMPARED (same two CString
    # refs, third arg literal 0; result discarded by both callers).
    stub('CGameAIBase::GetGlobalVariable', addrs['gv_' + side], 'cdecl',
         3, 0, default={'ret': 0})
    # operator delete -- exe cdecl 1-arg (Zark's deleting helper
    # 0x769a80: push esi/call 0x7fc984/add esp,0x4 @0x769a8f-0x769a95,
    # caller pops), ours' sized delete cdecl 2-arg (ptr, size_t).
    # Without it the exe Zark-on-miss path descends CRT free into the
    # junk HeapFree-family IAT (0x4a3a84) -> fault 0x4a3bd3.  No
    # recorded args: freed pointers differ across sides by design.
    stub('operator delete', addrs['opdel_' + side], 'cdecl', 1, 0,
         default={'ret': 0}, inline_ok=True)
    if side == 'ours':
        stub('operator delete sized', addrs['opdel_ours'], 'cdecl', 2, 0,
             default={'ret': 0}, inline_ok=True)
    # CSpawnPointArray::Parse -- only its return feeds the count gate
    # (cmp eax,1 / jl Zark); internals are 0x76BD90's own row.
    stub('CSpawnPointArray::Parse', addrs['parse_' + side], 'thiscall',
         1, 4, default={'ret': 1}, inline_ok=True)
    return m
