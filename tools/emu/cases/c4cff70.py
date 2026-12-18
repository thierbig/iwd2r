"""0x4CFF70 CGameTrigger::Marshal(CAreaFileTriggerObject** ppTrigger).

    rec = new CAreaFileTriggerObject(0xC4);       (exe: plain operator new
                                                   0x7FC95B + inline rep stos
                                                   0x31 dwords; ours: ??2 +
                                                   two imported memsets --
                                                   the exe's SECOND zero pass
                                                   at 0x4cffd9 is preserved)
    *ppTrigger = rec;                             (both store EARLY, before
                                                   the record-NULL assert:
                                                   exe 0x4cffbc, ours
                                                   0x61b2bd)
    if (!rec) UtilAssert(...)                     (exe 0x4d9, ours 0x348)
    count = m_vertices.m_nPoints;                 (exe WORD this+0x5E2,
                                                   ours WORD this+0x618)
    if (count) {
      pts = new CPoint[count*4];                  (exe lea edi*4, no guard;
                                                   ours mul/cmovb guard --
                                                   same result at driven
                                                   counts; zero pass per
                                                   point: exe 2 WORDs, ours
                                                   1 DWORD)
      for i: pts[i].x = m_vertices[i].x;          (exe WORD src+i*8 ->
                                                   WORD pts+i*4; ours same
                                                   stride, re-reads count)
              pts[i].y = m_vertices[i].y;
      rec->vertexOffset = MarshalPtr(pts);        (EXE: raw pointer DWORD
                                                   at rec+0x2C 0x4d0082;
                                                   OURS: iwd2r::MarshalPtr
                                                   handle 0x61b375 -- the
                                                   survey-anticipated
                                                   pointer-vs-handle
                                                   difference)
      rec->vertexCount = count;                   (WORD rec+0x2A both,
                                                   AFTER +0x2C on both)
    }
    scalars: rec+0x22/0x24 <- WORD this+{0x59A,0x59E}; rec+0x26/0x28 <-
    WORD this+{0x5A2,0x5A6} - 1; then the bool arm (exe test ah,0x2 on
    DWORD this+0x5D6 at 0x4d00d5, ours test 0x200 on this+0x60C -- SAME
    position in the store order, before rec+0x20 on both sides):
    set  -> rec+0x84/0x86 <- WORD walkto {0x628,0x62C} / {0x660,0x664}
    clear-> rec+0x84/0x86 <- WORD m_pos    {6,0xA}    / {8,0xC}
    rec+0x20 <- WORD this+0x598/0x5CC; rec+0x34/0x38/0x3C <- DWORD
    this+{0x5AA,0x5AE,0x5B2}; 32-byte vertex-color blob this+0x5B6/0x5EC ->
    rec+0x40 (exe rep movsd ecx=8, ours 2x movups); rec+0x60/0x64 <- DWORD
    this+{0x5D6,0x5DA}; rec+0x7C/0x80 <- DWORD this+{0x5E6,0x5EA};
    strncpy(rec, this->m_scriptName, 0x20) (inline char array both sides,
    exe 0x7E83A0, ours imported); six trap WORDs this+trap0+{0,2,4,6,8,12}
    -> rec+0x68..0x72 (the last stride SKIPS trap0+10 on both sides --
    exe 0x60E..0x61A, ours 0x644..0x650, verified per listing);
    m_resRef.GetResRef(rec+0x74) (exe 0x78AEB0, ours 0x6EEAE0 -- stubbed,
    writes 8 marker dwords through the dest pointer); rec+0x88/0x8C <-
    DWORD walkto {0x628,0x62C}/{0x660,0x664}; ret 4.

Stubs: operator new (bump_new; ours names BOTH ??2 and ??_U 'operator
new' to match the exe's two plain-new calls), noreturn UtilAssert
(arg_masks mask the __LINE__ id + file/expr literals), strncpy (action
'copy' -- the
record name write must be recorded; src arg masked: the per-image name
offsets differ), GetResRef (thiscall, masks its this -- per-image CResRef
sub-object offsets; writes through dest are recorded and land in the
record identically), and two ours-only inline_ok stubs: the imported
memsets (plain, no writes -- bump_new already zeroed the record; the
exe's inline rep stos zero-writes stay in ITS sequence, an honest
granularity difference that floors the verdict at EQUAL(state)) and
iwd2r::MarshalPtr (plain, returns a DISTINCT constant 0xA5000001, NOT
the real points pointer -- the real function takes the global mutex and
pointer/handle maps of compat/marshal_ptr.cpp, which cannot run under the
emulator, and returning the real pointer would step around the known
pointer-vs-handle difference, which must surface).

KNOWN DIFF (sets 05/06/07, deliberate): exe stores the raw points heap
pointer DWORD at rec+0x2C (store 0x4d0082); ours stores an
iwd2r::MarshalPtr handle (store 0x61b375).  This is a sanctioned
representation difference -- docs/deviations.md, ruling M1-6: a 64-bit build
stores a handle in file-pointer fields because the original overwrites
those fields on load, so the saved bytes mean nothing either way.  Not
fixable on our side without reverting the ruling; per the brief these
three sets stay DIFF and the row is NOT passed to --write-evidence.
Sets 01/02 (the assert arms) are EQUAL and 03/04 (the whole scalar/
trap/resref/strncpy store walk) are EQUAL(state).

Sets drive: NULL ppTrigger (assert before any allocation), NULL record
(new->0 with count=0 -- the points-NULL asserts exe 0x4de / ours 0x357
are NOT driven: rets would have to override bump_new's retval, and the
arm is a defensive non-throwing-new check), count=0 scalar walk with the
bool arm clear and set, and count 1/3/8 polygons (the +0x2C
pointer-vs-handle difference visible in final state).

"""

import struct

EXE_OFF = {'pos_x': 0x6, 'pos_y': 0xA, 'rec20src': 0x598, 'rec22src': 0x59A,
           'rec24src': 0x59E, 'rec26src': 0x5A2, 'rec28src': 0x5A6,
           'rec34src': 0x5AA, 'rec38src': 0x5AE, 'rec3Csrc': 0x5B2,
           'blob': 0x5B6, 'flag': 0x5D6, 'rec64src': 0x5DA, 'pts_ptr': 0x5DE,
           'count': 0x5E2, 'rec7Csrc': 0x5E6, 'rec80src': 0x5EA,
           'name32': 0x5EE, 'trap0': 0x60E, 'getresref_this': 0x61E,
           'walk_x': 0x628, 'walk_y': 0x62C}
OURS_OFF = {'pos_x': 0x8, 'pos_y': 0xC, 'rec20src': 0x5CC, 'rec22src': 0x5D0,
            'rec24src': 0x5D4, 'rec26src': 0x5D8, 'rec28src': 0x5DC,
            'rec34src': 0x5E0, 'rec38src': 0x5E4, 'rec3Csrc': 0x5E8,
            'blob': 0x5EC, 'flag': 0x60C, 'rec64src': 0x610, 'pts_ptr': 0x614,
            'count': 0x618, 'rec7Csrc': 0x61C, 'rec80src': 0x620,
            'name32': 0x624, 'trap0': 0x644, 'getresref_this': 0x654,
            'walk_x': 0x660, 'walk_y': 0x664}

# OURS_OFF was measured on a build where CGameAIBase::m_randValue sat at
# 0x5DC.  #249 packed CAIObjectType and moved every CGameTrigger member from
# the AI base upward by the same amount (0x4C), so the table is rebased on
# the live PDB instead of re-pinned: the 0x100+ entries follow m_randValue,
# and the asserts fail loudly if the move ever stops being uniform.
OURS_ANCHOR = 0x5DC


def ours_off(ctx):
    import layout
    from pathlib import Path
    ao = layout.our_offsets(Path(ctx['pdb']), 'CGameTrigger')
    delta = ao['m_randValue'][0] - OURS_ANCHOR
    assert ao['m_pos'][0] == OURS_OFF['pos_x'], hex(ao['m_pos'][0])
    assert ao['m_nPolygon'][0] == 0x63C + delta, hex(ao['m_nPolygon'][0])
    assert ao['m_drawPoly'][0] == 0x680 + delta, hex(ao['m_drawPoly'][0])
    return {k: (v + delta if v >= 0x100 else v) for k, v in OURS_OFF.items()}

CASE = {
    'name': 'CGameTrigger::Marshal',
    'short': 'CGameTrigger::Marshal',
    'exe': 0x4CFF70,
    'ours': 'CGameTrigger::Marshal',
    'convention': 'thiscall',
    'this_class': 'CGameTrigger',
    'this_size': 0x680,
    'members': (),
    'field_mapped': False,
    'extra': {'opnew_exe': 0x7FC95B,
              'opnew_ours_ctor': ('map', '??2@YAPAXI@Z'),
              'opnew_ours_arr': ('map', '??_U@YAPAXI@Z'),
              'assert_orig': 0x780C00,
              'assert_ours': ('map', '?UtilAssert@CUtil@@SAXHPBD00@Z'),
              'strncpy_orig': 0x7E83A0,
              'strncpy_ours': ('import', 'strncpy'),
              'getresref_orig': 0x78AEB0,
              'getresref_ours': ('map', '?GetResRef@CResRef@@QBEXPAE@Z'),
              'memsetiat_ours': ('import', 'memset'),
              'marshalptr_ours': ('map', '?MarshalPtr@iwd2r@@YAIPBX@Z')},
    'returns': 'void',
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    off = EXE_OFF if side == 'orig' else ours_off(ctx)
    BLK_PTR[0] = BLK_LO
    this = blk_alloc(0x680)
    ptblk = blk_alloc(4)         # CGameTrigger** ppTrigger
    srcpts = blk_alloc(0x40)     # m_vertices data: 8 x/y WORD pairs
    mode = 'val' if inp['pp_null'] else 'ref'
    m = Machine(side, pe, addrs[side], 'thiscall', this, 0x680,
                [('ppTrigger', ptblk, 4, mode)])
    m.uc.mem_write(this + off['pos_x'], struct.pack('<H', 0x1111))
    m.uc.mem_write(this + off['pos_y'], struct.pack('<H', 0x2222))
    m.uc.mem_write(this + off['rec20src'], struct.pack('<H', 0x3333))
    m.uc.mem_write(this + off['rec22src'], struct.pack('<H', 0x4444))
    m.uc.mem_write(this + off['rec24src'], struct.pack('<H', 0x5555))
    m.uc.mem_write(this + off['rec26src'], struct.pack('<H', 0x6666))
    m.uc.mem_write(this + off['rec28src'], struct.pack('<H', 0x7777))
    m.uc.mem_write(this + off['rec34src'], struct.pack('<I', 0xAAAA0001))
    m.uc.mem_write(this + off['rec38src'], struct.pack('<I', 0xAAAA0002))
    m.uc.mem_write(this + off['rec3Csrc'], struct.pack('<I', 0xAAAA0003))
    for i in range(8):           # 32-byte blob -> rec+0x40..0x5F
        m.uc.mem_write(this + off['blob'] + 4 * i,
                       struct.pack('<I', 0xBBBB0000 + i))
    # bool arm: bit 0x200 differs; the whole dword also lands at rec+0x60
    m.uc.mem_write(this + off['flag'],
                   struct.pack('<I', 0xA200 if inp['flag_set'] else 0xA000))
    m.uc.mem_write(this + off['rec64src'], struct.pack('<I', 0xCCCC0001))
    m.uc.mem_write(this + off['pts_ptr'], struct.pack('<I', srcpts))
    m.uc.mem_write(this + off['count'], struct.pack('<H', inp['count']))
    m.uc.mem_write(this + off['rec7Csrc'], struct.pack('<I', 0xDDDD0001))
    m.uc.mem_write(this + off['rec80src'], struct.pack('<I', 0xDDDD0002))
    if inp.get('full_name'):
        name = bytes(range(0x41, 0x61))    # 32 non-NUL bytes
    else:
        name = b'ar1000' + bytes(32 - 6)
    m.uc.mem_write(this + off['name32'], name)
    # six trap words; the 6th sits at trap0+12 (stride skips trap0+10)
    for j, delta in enumerate((0, 2, 4, 6, 8, 12)):
        m.uc.mem_write(this + off['trap0'] + delta,
                       struct.pack('<H', 0x2201 + j))
    # m_vertices points data: x=0x1000+i, y=0x2000+i (WORDs, stride 8)
    for i in range(8):
        m.uc.mem_write(srcpts + 8 * i, struct.pack('<HH', 0x1000 + i,
                                                   0x2000 + i))
    m.uc.mem_write(this + off['walk_x'], struct.pack('<I', 0x8881))
    m.uc.mem_write(this + off['walk_y'], struct.pack('<I', 0x8882))

    new = {'name': 'operator new', 'kind': 'code',
           'addr': addrs['opnew_exe'] if side == 'orig'
           else addrs['opnew_ours_ctor'], 'conv': 'cdecl',
           # cdecl: CALLER cleans the stack, so the stub must pop only the
           # retaddr (pop 0) -- a callee-pop 4 double-cleans and drifts ESP
           # into the epilogue (final ret then reads a zeroed slot above the
           # args -> fetch at 0)
           'nargs': 1, 'pop': 0, 'action': 'bump_new'}
    new_arr = dict(new)
    if side == 'ours':
        new_arr['addr'] = addrs['opnew_ours_arr']
    if inp.get('new_null'):
        for spec in (new, new_arr):
            spec['action'] = 'plain'
            spec['default'] = {'ret': 0}
    m.add_stub(new)
    if side == 'ours':
        m.add_stub(new_arr)
    m.add_stub({'name': 'CUtil::UtilAssert', 'kind': 'code',
                'addr': addrs['assert_' + side], 'conv': 'cdecl',
                'nargs': 4, 'pop': 0, 'noreturn': True,
                # arg0 is the __LINE__ id (per-source-tree: exe 0x4d3
                # null-ppTrigger / 0x4d9 record-NULL, ours 0x342 / 0x348;
                # the points-NULL arms 0x4de / 0x357 are not driven) and
                # args 1/2 are the file/expr string literal POINTERS
                # (per-image data-segment addresses) -- mask all three,
                # keep msg (c588cb0 precedent)
                'arg_masks': [0, 0, 0, None]})
    m.add_stub({'name': 'strncpy', 'kind': 'code' if side == 'orig' else 'iat',
                'addr': addrs['strncpy_' + side], 'conv': 'cdecl',
                'nargs': 3, 'pop': 0, 'action': 'copy',
                # src is this+name32: per-image offsets, mask the value
                'arg_masks': [None, 0, None]})
    m.add_stub({'name': 'CResRef::GetResRef', 'kind': 'code',
                'addr': addrs['getresref_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                # mask the CResRef sub-object this (per-image offsets);
                # dest (rec+0x74) is at matched heap offsets
                'arg_masks': [0, None],
                'default': {'writes': [(0, [0xEEEE0000 + i for i in range(8)])],
                            'ret': 0}})
    if side == 'ours':
        # imported memsets: bump_new already zeroed the record; inline_ok
        # hides the ours-only call, no writes recorded (granularity floor)
        m.add_stub({'name': 'memset', 'kind': 'iat',
                    'addr': addrs['memsetiat_ours'], 'conv': 'cdecl',
                    'nargs': 3, 'pop': 0, 'action': 'plain',
                    'default': {'ret': 0}, 'inline_ok': True})
        # magic-static std::map cannot run under the emulator; the DISTINCT
        # constant (not the real points pointer) keeps the pointer-vs-handle
        # difference visible in final state
        m.add_stub({'name': 'iwd2r::MarshalPtr', 'kind': 'code',
                    'addr': addrs['marshalptr_ours'], 'conv': 'cdecl',
                    'nargs': 1, 'pop': 0, 'action': 'plain',
                    'default': {'ret': 0xA5000001}, 'inline_ok': True})
    return m


SETS = {
    # NULL ppTrigger: assert before any allocation (exe 0x4d3 / ours 0x342)
    'set01-null-pptrigger': dict(pp_null=True, new_null=False, count=0,
                                 flag_set=False, full_name=False),
    # operator new -> NULL with count=0: record-NULL assert (0x4d9 / 0x348)
    'set02-record-null': dict(pp_null=False, new_null=True, count=0,
                              flag_set=False, full_name=False),
    # count=0: polygon skipped entirely (no MarshalPtr, no points alloc)
    'set03-scalar-clear': dict(pp_null=False, new_null=False, count=0,
                               flag_set=False, full_name=False),
    'set04-scalar-walkset': dict(pp_null=False, new_null=False, count=0,
                                 flag_set=True, full_name=False),
    # polygons: rec+0x2C = raw points ptr (exe) vs MarshalPtr handle (ours)
    'set05-poly1': dict(pp_null=False, new_null=False, count=1,
                        flag_set=False, full_name=False),
    'set06-poly3': dict(pp_null=False, new_null=False, count=3,
                        flag_set=True, full_name=False),
    'set07-poly8-name-full': dict(pp_null=False, new_null=False, count=8,
                                  flag_set=False, full_name=True),
}
