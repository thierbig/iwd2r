"""CASE 0x4688A0 CGameSprite::BitGlobal() -> WORD (script action: combine
m_curAction.m_specificID into a variable named m_string1 "SCOPE:NAME"
(uppercased), the op picked by m_specificID2: 1 AND / 2 OR / 3 XOR, any
other value ACTION_ERROR; queues a CMessageSetVariable; ours
?BitGlobal@CGameAIBase@@QAEFXZ, src/CGameAIBase.cpp).  exe 0x4688A0..
0x469032 read against ours in task 260: every store, call and branch
matches (scope split 0x4688FE..0x46896E, GLOBAL 0x468973, LOCALS and its
TYPE_SPRITE gate 0x468C06..0x468C2D, MYAREA 0x468DEF, the three combine
switches, the new-then-AddKey order of every not-found arm, the message
ctor stores 0x468A1C..0x468A68).  No code difference.

What is compared (the verdict of every set is EQUAL(state), see 11):
the return value, the GetObjectType ret, and the ARGUMENTS of the four
stubbed callees, names and message by content -- FindKey's by-value
CString, GetArea's, the fresh variable AddKey receives (name + value),
and the queued message (both ids, scope, name, value, FALSE, 0).

Fixture: this = CGameSprite blob (0x7300) INSIDE the emulator STACK region
(writes normalize to 'stack' and drop): the exe plants m_string1 at +0x538,
m_curAction.m_specificID/+ID2 at +0x52C/+0x530, m_id at +0x5C and the
m_area CString bytes at +0x12 (all listing-verified), ours plants the same
roles at offsets LIVE-READ from the build's PDB below (they moved with the
member repack; the blob is planted per side and never written at run time,
so the exe/ours offset divergence never reaches the compare).  FV (a 0x54
CVariable blob, the stubbed FindKey result) is ordinary blk_alloc heap with
m_intValue at +0x28 BOTH sides (asserted).  The chitin blob also sits in
the STACK region (see waiver 9 for why).

Scope strings: 'GLOBAL:MYVAR' walks chitin->game->m_variables (exe inlines
[chitin+0x1C54] then GetVariables lea +0x47FC; ours runs its real getters
over the same chain, m_variables live-read); 'LOCALS:MYVAR' walks
this->m_pLocalVariables (+0x72B2 exe / live ours) via the real
GetLocalVariables; 'MYAREA:MYVAR' op=(LPCSTR)s the area name and walks
GetArea -> m_variables (+0xACE exe / live ours).  Any other scope
('FOOBAR', an empty one: no colon, or the colon first) is handed to
GetArea as it is and ends silently when no area answers.

Waivers (all confirmed against the listing before writing this case):
1. CString alloc model: the exe is COW (copy-ctor 0x7FC98F and
   op=(CString) 0x7FCD07 add refs, no alloc; Left/Right and op=(LPCSTR)
   0x7FCD57 assign-copy), ours is deep (one alloc per copy).  BOTH sides
   run their real CString code: the exe over buffers from its own in-image
   MFC fixed pools (free lists seeded at POOL, the real allocator 0x7FCA87
   runs), ours over scripted scratch pages in the STACK region (CSTR1..
   CSTR4 + the planted m_string1 blob S).  So Find / Left / Right / the
   scope strcmps really execute on both sides.  nw / ??2 / dl / ??3 /
   malloc / free are inline_ok=True per side (exe dl 1-arg vs ours ??3
   2-arg); alloc SIZES are masked: exe operator-news a 0x1E message and a
   0x54 CVariable vs ours 0x20 / a stack object -- known struct-size
   divergences.
2. NOT TESTED on the exe side: MakeUpper's body.  0x7FD0F0 unshares and
   calls the CRT _strupr, whose locale layer the emulator does not model;
   the stub uppercases the ASCII text in place (what 'locals:myvar' /
   'myarea:myvar' need to reach their arms).  Ours runs its real
   MakeUpper.  So the exe's uppercasing itself is taken from its listing,
   not measured.
3. Not-found arm INCLUDED: the exe operator-news the fresh CVariable onto
   the heap (ret NEWV, a STACK-region page) while ours builds a stack
   CVariable; both addresses live in the STACK region so the object
   writes drop; the AddKey action reads the variable back by content
   (name = 32 chars at +0, value at +0x28) on both sides.  The exe's real
   CVariable ctor + SetName 0x452C60 run; ours' real ctor runs (its
   strncpy import emulated by 'copy') but ours' CVariable::SetName is
   emulated by content (strncpy 32) -- its call goes through a
   runtime-initialized function-pointer cell the emulator never fills.
   The exe operator-deletes the heap var after AddMessage on GLOBAL and
   MYAREA (dl stub) and leaks it on an invalid op; ours' stack object
   dies with the frame.  No leak on either side.
4. MYAREA scope source divergence (NOTE in ours): the exe reads the m_area
   CString's m_pchData at this+0x12 (planted -> RES bytes "AR1000"), ours
   reads m_pArea->m_header.m_areaName at AREA+0 (char[8], offset asserted,
   planted with the same bytes).  Same op=(LPCSTR) target both sides.
5. Queued message: BOTH sides news CMessageSetVariable (exe push 0x1e +
   call operator-new 0x7FC95B at 0x468A04, then vtable 0x847b40 store,
   listing-verified; ours ??2 -> M1 + real ctor; nw/??2 inline_ok).  The
   member copies land at the same observable offsets 0xC/0x10/0x14/0x18
   on both sides; ours' extra m_dwFlags dword at 0x1C and the exe's 0x1A
   tail both write ZERO.  M1 is a STACK-region page: the write set drops;
   the AddMessage action compares the object back by content.
6. Virtual dispatch through planted vtables: the exe's GetObjectType /
   CVariableHash::FindKey / AddKey calls jump to padding pockets in the
   function tail (0x469039 got / 0x469037 fk / 0x469038 ak -- dead
   padding reused as pocket magic, stubs hook by address); ours stubs the
   real functions resolved from the build map.  FindKey sits at hash
   vtable slot +4 in the exe vs +8 in ours; one pack('<III', AddKey,
   FindKey, FindKey) plants a table that serves both layouts.  The
   sprite vtable slot +4 (exe) / +4 (ours) = GetObjectType.
7. Scope dispatch helpers run REAL on both sides: exe strcmp over image
   constants "GLOBAL"/"LOCALS"/"MYAREA"/":" (byte-verified), ours over
   its compiled constants.
8. Not-found combine target: the combine writes the FRESH variable's
   m_intValue (exe NEWV / ours stack var); the real CVariable ctors zero
   m_intValue on both sides, so the queued value is 0 | mask.
9. AddMessage handler: the exe inlines lea ecx,[chitin+0x4980] (verified
   listing) while ours calls its real GetMessageHandler, whose whole body
   is lea eax,[chitin+0x49CC]/ret (verified in the compiled binary; PDB
   m_cMessageHandler).  Both receivers are the address-of the SAME
   embedded member in the planted chitin blob -- the offsets differ only
   by the known embedded-member layout divergence -- and the chitin blob
   is planted in the STACK region, so both normalize to 'STACK*'.
10. The combine itself: the exe INLINES the op switch at 0x4689C1 /
    0x468AC2 / 0x468CDC / 0x468F53 (selector = [this+0x530]
    m_specificID2, operand = [this+0x52C] m_specificID, both LONGs) while
    ours calls its real CombineGlobalBit (un-stubbed, invisible).  Both
    write +0x28 of the variable -- read back through the AddKey /
    AddMessage actions.
11. Every set reads EQUAL(state): the receiver and the chitin / game /
    area blobs sit in the STACK region and the sprite layout is pinned
    per side, so no state cell is compared.  Trivial getters run REAL and
    un-stubbed on both sides -- exe GetObjectGame 0x40CB10 (reads
    [chitin+0x1C54], same chain as ours), GetVariables@CInfGame 0x4286A0,
    GetLocalVariables 0x45B770, CGameArea::GetVariables 0x453090 (all
    single lea/mov+ret, verified); ours' mirrors resolved from the map.
NOT TESTED: the bodies of FindKey / AddKey / AddMessage (stubs), the
exe's MakeUpper (waiver 2), ours' SetName (waiver 3), and the two failed
`new CVariable` arms (0x468AA8 / 0x468F39: the exe then calls SetName
on NULL).  blocks 138/140.
"""
import struct
from pathlib import Path

# STACK region (machine-mapped wholesale): alloc/scratch/object pages --
# every write into them drops from the compare.
CSTR1 = 0x10050000  # MakeUpper unshare (exe) / GetString1 deep copy (ours)
CSTR2 = 0x10060000  # Left
CSTR3 = 0x10070000  # Right
CSTR4 = 0x1007F000  # spare: op=(LPCSTR), by-value temps, ctor assigns
S = 0x10048000  # planted m_string1 CStringData blob (header at S-0xC)
BALDUR = 0x10038000  # chitin blob, STACK region: AddMessage receivers
# (exe chitin+0x4980 inline / ours GetMessageHandler chitin+0x49CC) both
# normalize to 'STACK*'; the only real read is [chitin+pObjectGame].
RES = 0x1007A000  # exe m_area bytes "AR1000"
AREA = 0x10079000  # CGameArea blob (GetArea ret + ours MYAREA source)
M1 = 0x1007B000  # the queued CMessageSetVariable
NEWV = 0x10081000  # exe not-found heap CVariable
GAME = 0x10088000  # CInfGame blob (m_variables +0x47FC exe / live ours)
THIS = 0x10090000  # sprite blob, 0x7300 bytes
POOL = 0x100A0000  # seeded exe CString fixed-pool free lists (orig only)
VT = 0x1F000000  # sprite vtable (fixed area, mem_map)
HVT = 0x1F001000  # CVariableHash vtable (fixed area, mem_map)

CASE = {
    'name': 'CGameAIBase::BitGlobal',
    'short': 'BitGlobal',
    'exe': 0x4688A0,
    'ours': ('map', '?BitGlobal@CGameAIBase@@QAEFXZ'),
    'convention': 'thiscall',
    'this_class': 'CGameSprite',
    'this_size': 0x7300,
    'members': (),
    'field_mapped': False,
    'returns': 'u16',
    'image': [],
    'extra': {
        # COMPARED stubs (exe literal pocket / ours map-resolved)
        'got': 0x469039,  # exe vtable call [edx+4] -> tail padding pocket
        'got_ours': ('map', '?GetObjectType@CGameObject@@UAEEXZ'),
        'fk': 0x469037,  # exe CVariableHash vtable slot +4 pocket
        'fk_ours': ('map', '?FindKey@CVariableHash@@UAEPAVCVariable@@VCString@@@Z'),
        'ak': 0x469038,  # exe CVariableHash vtable slot +0 pocket
        'ak_ours': ('map', '?AddKey@CVariableHash@@UAEHAAVCVariable@@@Z'),
        'ga': 0x5B7510,
        'ga_ours': ('map', '?GetArea@CInfGame@@QAEPAVCGameArea@@VCString@@@Z'),
        'am': 0x4F7500,
        'am_ours': ('map', '?AddMessage@CMessageHandler@@QAEFPAVCMessage@@H@Z'),
        # alloc/free, never compared (arity drift + known size divergence)
        'nw': 0x7FC95B,
        'nw_ours': ('map', '??2@YAPAXI@Z'),
        'dl': 0x7FC984,
        'dl_ours': ('map', '??3@YAXPAXI@Z'),
        'malloc_ours': ('import', 'malloc'),
        'free_ours': ('import', 'free'),
        'mcpyiat_ours': ('import', 'memcpy'),
        'msetiat_ours': ('import', 'memset'),
        'strstr_ours': ('import', 'strstr'),
        # fresh CVariable ctor name copies (ours only; the exe's ctor
        # runs its in-image _strncpy 0x7E83A0)
        'sncpy_ours': ('import', 'strncpy'),
        # fresh-var name store (ours only, not-found arm)
        'sn_ours': ('map', '?SetName@CVariable@@QAEXVCString@@@Z'),
        # planted global (exe literal 0x8CF6DC)
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
}

W = dict(str='GLOBAL:MYVAR', op1=0xF0, op2=1, fv=0xFF, got=49, fk=1, area=1)
SETS = {
    'global-and-found': dict(W),
    'global-or-found': dict(W, op2=2),
    'global-xor-found': dict(W, op2=3),
    'global-badop-found': dict(W, op2=0),
    'global-notfound': dict(W, fk=0),
    'locals-found': dict(W, str='LOCALS:MYVAR'),
    'locals-notfound': dict(W, str='LOCALS:MYVAR', fk=0),
    'locals-nonsprite': dict(W, str='LOCALS:MYVAR', fk=0, got=17),
    'area-found': dict(W, str='MYAREA:MYVAR'),
    'area-notfound': dict(W, str='MYAREA:MYVAR', area=0),
    'unknown-scope': dict(W, str='FOOBAR:MYVAR', area=0),
    # -- task 260 read-through (exe 0x4688A0..0x469032 against ours) --
    'global-nonsprite': dict(W, got=17),  # GLOBAL asks no object type
    'global-nonsprite-notfound': dict(W, got=17, fk=0),
    'global-notfound-or': dict(W, fk=0, op2=2),  # fresh 0 | mask
    'global-notfound-xor': dict(W, fk=0, op2=3),
    'global-notfound-badop': dict(W, fk=0, op2=0),  # exe leaks the new var
    'global-mask-high-word': dict(W, op2=0x10001),  # DWORD compare: not 1
    'global-mask-neg': dict(W, op1=-1, fv=0x80000000),
    'locals-nonsprite-found': dict(W, str='LOCALS:MYVAR', got=17),
    'locals-found-or': dict(W, str='LOCALS:MYVAR', op2=2),
    'locals-found-badop': dict(W, str='LOCALS:MYVAR', op2=0),
    'locals-notfound-xor': dict(W, str='LOCALS:MYVAR', fk=0, op2=3),
    'locals-notfound-badop': dict(W, str='LOCALS:MYVAR', fk=0, op2=0),
    'area-nonsprite': dict(W, str='MYAREA:MYVAR', got=17),  # no type gate
    'area-var-notfound': dict(W, str='MYAREA:MYVAR', fk=0),  # 0x468EF3
    'area-var-notfound-or': dict(W, str='MYAREA:MYVAR', fk=0, op2=2),
    'area-var-notfound-badop': dict(W, str='MYAREA:MYVAR', fk=0, op2=0),
    'area-null-parea': dict(W, str='MYAREA:MYVAR', area=0, parea=0),
    'global-no-colon': dict(W, str='MYVAR', area=0),  # Left(-1)/Right(len)
    'colon-first': dict(W, str=':MYVAR', area=0),
    'global-colon-last': dict(W, str='GLOBAL:'),  # empty name
    'global-double-colon': dict(W, str='GLOBAL:A:B'),
    'unknown-badop': dict(W, str='FOOBAR:MYVAR', area=0, op2=0),
    # the OR / XOR arms of LOCALS and MYAREA, a failed message allocation
    # (AddMessage(NULL, FALSE)), the real MakeUpper, and a 40-character
    # name (SetName keeps 32 characters, the message carries all 40)
    'global-and-found-msgnull': dict(W, msgnull=1),
    'locals-found-msgnull': dict(W, str='LOCALS:MYVAR', msgnull=1),
    'area-found-msgnull': dict(W, str='MYAREA:MYVAR', msgnull=1),
    # the same failed message allocation after a fresh variable (exe
    # 0x468B8D / 0x46900E: AddMessage(NULL, FALSE), then the delete)
    'global-notfound-msgnull': dict(W, fk=0, msgnull=1),
    'area-var-notfound-msgnull': dict(W, str='MYAREA:MYVAR', fk=0, msgnull=1),
    'locals-found-xor': dict(W, str='LOCALS:MYVAR', op2=3),
    'locals-notfound-or': dict(W, str='LOCALS:MYVAR', fk=0, op2=2),
    'area-found-or': dict(W, str='MYAREA:MYVAR', op2=2),
    'area-found-xor': dict(W, str='MYAREA:MYVAR', op2=3),
    'area-var-notfound-xor': dict(W, str='MYAREA:MYVAR', fk=0, op2=3),
    'locals-lower': dict(W, str='locals:myvar'),
    'area-lower': dict(W, str='myarea:myvar'),
    'global-long-name': dict(W, str='GLOBAL:' + 'N' * 40),
}


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    a = lambda n: addrs[n if side == 'orig' else n + '_ours']
    pdb = Path(pe.path).with_suffix('.pdb')

    if side == 'ours':
        import layout
        ai = layout.our_offsets(pdb, 'CGameAIBase')
        ca = layout.our_offsets(pdb, 'CAIAction')
        off_cur = ai['m_curAction'][0]
        off_str = layout.nested_offset(
            pdb, 'CGameAIBase', ('m_curAction', 'm_string1'))
        off_spec1 = off_cur + ca['m_specificID'][0]
        off_spec2 = off_cur + ca['m_specificID2'][0]
        assert off_spec2 == off_spec1 + 4  # adjacent WORD pair, exe +0x52C/+0x530
        assert off_str == off_cur + ca['m_string1'][0]
        off_id = ai['m_id'][0]
        off_pv = layout.our_offsets(pdb, 'CGameSprite')['m_pLocalVariables'][0]
        off_area = ai['m_pArea'][0]
        off_hv = layout.our_offsets(pdb, 'CInfGame')['m_variables'][0]
        ga = layout.our_offsets(pdb, 'CGameArea')
        off_av = ga['m_variables'][0]
        off_an = layout.nested_offset(
            pdb, 'CGameArea', ('m_header', 'm_areaName'))
        off_pg = layout.our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        sv = layout.our_offsets(pdb, 'CMessageSetVariable')
        assert sv['m_sScope'][0] == 0xC  # exe ctor fills the same roles
        assert sv['m_sName'][0] == 0x10
        assert sv['m_nValue'][0] == 0x14
        assert sv['m_bIncrement'][0] == 0x18
        assert layout.our_offsets(pdb, 'CVariable')['m_intValue'][0] == 0x28
    else:
        # exe offsets, each verified against the vanilla listing (see the
        # evidence doc): m_string1 0x538 = m_curAction 0x476 + 0xC2 via
        # accessor 0x41E1B0; spec1/spec2 0x52C/0x530; m_id 0x5C;
        # m_pLocalVariables 0x72B2; m_area CString ptr 0x12; CInfGame
        # m_variables 0x47FC (GetVariables 0x4286A0); CGameArea m_variables
        # 0xACE (0x453090); area-name 0; pObjectGame 0x1C54.
        off_str, off_spec1, off_spec2, off_id = 0x538, 0x52C, 0x530, 0x5C
        off_pv, off_area, off_an = 0x72B2, 0x12, 0
        off_hv, off_av, off_pg = 0x47FC, 0xACE, 0x1C54

    fv = blk_alloc(0x54)   # found CVariable: FV+0x28 is the compared cell
    h2 = blk_alloc(0x10)   # the hash object the real getters hand back
    m = Machine(side, pe, addrs['orig' if side == 'orig' else 'ours'],
                CASE['convention'], THIS, 0x7300, [])

    m.uc.mem_map(0x1F000000, 0x2000)

    # orig only: the exe's CString AllocBuffer (0x7FCA87, verified listing)
    # hands out blocks from four MFC fixed-size pools (0xa169d0 <=0x40 /
    # 0xa169a8 <=0x80 / 0xa16980 <=0x100 / 0xa16958 <=0x200); >0x200 falls
    # back to operator new.  Pool pop 0x7E729C reads [pool+0xC] (free head)
    # and pops one node (node[0] = next).  CRT/MFC init never runs under the
    # emu so the pools start empty and the pop would read through a null
    # head; seed each pool's free list with chained stack-region blocks
    # (stack writes drop, so only the returned buffers' CONTENT is observed,
    # and the real allocator code runs unchanged).  Node[0] of the last
    # block self-loops so the free head stays valid however many allocs a
    # set performs.
    if side == 'orig':
        pools = ((0xa169d0, 0x40, 8), (0xa169a8, 0x80, 2),
                 (0xa16980, 0x100, 2), (0xa16958, 0x200, 2))
        cur = POOL
        for pa, bsz, cnt in pools:
            nodes = [cur + i * bsz for i in range(cnt)]
            for i, node in enumerate(nodes):
                m.uc.mem_write(node, pack('<I', nodes[i + 1] if i + 1 <
                                          len(nodes) else node))
            m.uc.mem_write(pa + 0xC, pack('<I', nodes[0]))
            cur = nodes[-1] + bsz

    # vtables: one pack serves both layouts (exe FindKey slot +4, ours +8;
    # AddKey slot 0, GetObjectType sprite slot 4 on both sides)
    m.uc.mem_write(VT + 4, pack('<I', a('got')))
    m.uc.mem_write(HVT, pack('<III', a('ak'), a('fk'), a('fk')))
    m.uc.mem_write(THIS, pack('<I', VT))

    # m_string1 over a real CStringData header so both sides' CString code
    # can copy from it; then the per-role per-side sprite plants.
    text = inp['str'].encode()
    m.uc.mem_write(S - 0xC, pack('<iii', 1, len(text), len(text))
                   + text + bytes(1))
    m.uc.mem_write(THIS + off_str, pack('<I', S))
    m.uc.mem_write(THIS + off_spec1, pack('<I', inp['op1'] & 0xFFFFFFFF))
    m.uc.mem_write(THIS + off_spec2, pack('<I', inp['op2']))
    m.uc.mem_write(THIS + off_id, pack('<I', 0x77))
    m.uc.mem_write(THIS + off_pv, pack('<I', h2))
    m.uc.mem_write(h2, pack('<I', HVT))

    # GLOBAL: chitin global -> baldur -> game -> variables
    chglob = 0x8CF6DC if side == 'orig' else a('chitin')
    m.uc.mem_write(chglob, pack('<I', BALDUR))
    m.uc.mem_write(BALDUR + off_pg, pack('<I', GAME))
    m.uc.mem_write(GAME + off_hv, pack('<I', HVT))

    # AREA arm: GetArea rets AREA; the MYAREA scope SOURCE diverges (exe
    # m_area CString bytes at this+0x12 -> RES, ours
    # m_pArea->m_header.m_areaName) -- same "AR1000" bytes.
    m.uc.mem_write(RES, b'AR1000' + bytes(2))
    parea = 0 if not inp.get('parea', 1) else 1
    if side == 'orig':
        m.uc.mem_write(THIS + 0x12, pack('<I', RES * parea))
    else:
        m.uc.mem_write(THIS + off_area, pack('<I', AREA * parea))
        m.uc.mem_write(AREA + off_an, b'AR1000' + bytes(2))
    m.uc.mem_write(AREA + off_av, pack('<I', HVT))

    # found CVariable: m_intValue at +0x28 on both sides (asserted)
    m.uc.mem_write(fv + 0x28, pack('<I', inp['fv']))

    # alloc rets: consumed in run order per side; anything unexpected falls
    # into the trailing CSTR4 spares (STACK region, writes drop either way).
    scope = inp['str'].split(':')[0].upper()  # the real MakeUpper ran
    ok_op = inp['op2'] in (1, 2, 3)
    sprite_ok = inp['got'] == 49
    # GLOBAL and MYAREA ask no object type (exe: no GetObjectType call
    # before 0x4689B4 / 0x468E5B); only LOCALS gates on TYPE_SPRITE
    scope = scope or 'MYAREA'
    reaches_msg = ok_op and (
        scope in ('GLOBAL', 'MYAREA') and (scope != 'MYAREA' or inp['area'])
        or scope == 'LOCALS' and sprite_ok)
    if side == 'orig':
        # The exe's short strings (MakeUpper unshare, Left, Right, the
        # MYAREA op=) come from its in-image fixed pools, seeded above;
        # its call list shows a single operator new on these paths (the
        # message), so the script holds only the two heap objects the
        # function can ask for.
        rets = []
        if not inp['fk'] and scope in ('GLOBAL', 'MYAREA') and (
                scope != 'MYAREA' or inp['area']):
            # exe news the not-found CVariable before it tests the operator
            # (an invalid one returns at 0x46902B and leaks it); LOCALS
            # builds its variable on the stack
            rets.append(NEWV)
        if reaches_msg:
            # operator new the message (0 = it failed: 0x468A6D queues NULL)
            rets.append(0 if inp.get('msgnull') else M1)
    else:
        rets = [CSTR1, CSTR2, CSTR3]  # GetString1 deep copy + Left + Right
        # A copy lands on the page of the string it copies while that
        # string is live.  There are only four pages and the message's
        # fields are compared by content, so a temp must not overwrite a
        # live neighbour: the old script gave the FindKey temp CSTR2,
        # sScope's own buffer, and the queued message read scope=MYVAR.
        if scope == 'MYAREA':
            rets.append(CSTR4)  # op=(LPCSTR)
            if inp['area']:
                rets += [CSTR2, CSTR3]  # GetArea temp (scope) + FindKey temp (name)
                if not inp['fk']:
                    rets.append(CSTR3)  # SetName by-value temp (the body is a strncpy)
        elif scope == 'GLOBAL' or scope == 'LOCALS' and sprite_ok:
            if scope == 'LOCALS':
                rets.append(CSTR4)  # sLocalName (a copy of the name, lives on)
            rets.append(CSTR3)  # FindKey by-value temp (a copy of the name)
            if not inp['fk']:
                rets.append(CSTR3)  # SetName by-value temp (the body is a strncpy)
        if reaches_msg:
            # ctor op=(sScope) + op=(sName / sLocalName)
            rets += [CSTR2, CSTR4 if scope == 'LOCALS' else CSTR3]
        rets += [CSTR4, CSTR4]  # spares
    malloc_rets = rets

    # COMPARED stubs - same spec shape on both sides (a() resolves per
    # side).  task 260: fk / ga / ak / am are Python actions, so the
    # by-value CString NAMES are compared by content (an empty name is an
    # in-image singleton on each side: exe 0x8C176C, ours' own), the fresh
    # variable behind AddKey by its name and value, the queued message by
    # its fields.
    def cstr_field(mach, addr):
        # addr = the address of a CString object (its first dword is the
        # data pointer)
        return cstr_ptr(mach, struct.unpack(
            '<I', mach.uc.mem_read(addr, 4))[0])

    def cstr_ptr(mach, ptr):
        # ptr = the data pointer itself: a by-value CString argument sits
        # in its own stack slot, so the raw argument IS m_pchData
        data = bytearray()
        while ptr and len(data) < 0x100:
            c = mach.uc.mem_read(ptr + len(data), 1)[0]
            if c == 0:
                break
            data.append(c)
        return data.decode('latin-1')

    def fk_act(mach, raw):
        return fv if inp['fk'] else 0, [
            '0x00000000', 'cstr:' + cstr_ptr(mach, raw[1])]

    def ga_act(mach, raw):
        return AREA if inp['area'] else 0, [
            mach._norm(raw[0]), 'cstr:' + cstr_ptr(mach, raw[1])]

    def ak_act(mach, raw):
        var = raw[1]
        name = bytes(mach.uc.mem_read(var, 32)).split(b'\0')[0]
        svalue = struct.unpack('<i', mach.uc.mem_read(var + 0x28, 4))[0]
        return 0, ['0x00000000', mach._norm(var),
                   'name=' + name.decode('latin-1'), 'int=%d' % svalue]

    def am_act(mach, raw):
        this, msg, flag = raw
        head = [mach._norm(this), mach._norm(msg) if msg else 'NULL']
        if not msg:
            return 0, head + ['%d' % flag]
        ids = struct.unpack('<ii', mach.uc.mem_read(msg + 4, 8))
        value = struct.unpack('<i', mach.uc.mem_read(msg + 0x14, 4))[0]
        inc = mach.uc.mem_read(msg + 0x18, 1)[0]
        return 0, head + ['id=%d/%d' % ids,
                          'scope=' + cstr_field(mach, msg + 0xC),
                          'name=' + cstr_field(mach, msg + 0x10),
                          'value=%d' % value, 'inc=%d' % inc, '%d' % flag]

    m.add_stub({'name': 'got', 'addr': a('got'), 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'rets': [inp['got']]})
    # ours' CVariable::SetName leaf, emulated by content: strncpy(m_name,
    # the by-value temp's text, 32), NUL-padded (the stub below).
    def sn_act(mach, raw):
        src = raw[1]
        if src:
            data = bytes(mach.uc.mem_read(src, 32)).split(b'\0', 1)[0]
            mach.uc.mem_write(raw[0], data.ljust(32, b'\0'))
        return 0, None

    # exe MakeUpper (0x7FD0F0): GetBuffer/unshare (0x7FCBC3) + CRT _strupr
    # (0x7EB13E).  _strupr goes through the VC6 locale layer (locale lock,
    # malloc -> kernel32!HeapAlloc IAT) which the emu does not model, so the
    # call is modelled here by what it does to the text -- the 'C' locale's
    # ASCII upper in place.  Ours runs its real MakeUpper (plain loop).
    def mu_act(mach, raw):
        ptr = struct.unpack('<I', mach.uc.mem_read(raw[0], 4))[0]
        n = 0
        while ptr and n < 0x400:
            c = mach.uc.mem_read(ptr + n, 1)[0]
            if c == 0:
                break
            if 0x61 <= c <= 0x7A:
                mach.uc.mem_write(ptr + n, bytes([c - 0x20]))
            n += 1
        return 0, None

    for name, act, nargs in (('fk', fk_act, 1), ('ak', ak_act, 1),
                             ('ga', ga_act, 1), ('am', am_act, 2)):
        m.add_stub({'name': name, 'addr': a(name), 'conv': 'thiscall',
                    'nargs': nargs, 'pop': 4 * nargs, 'action': act})

    if side == 'orig':
        for spec in (
            {'name': 'nw', 'addr': a('nw'), 'conv': 'cdecl', 'nargs': 1,
             'pop': 0, 'arg_masks': [0], 'rets': malloc_rets,
             'inline_ok': True},
            {'name': 'dl', 'addr': a('dl'), 'conv': 'cdecl', 'nargs': 1,
             'pop': 0, 'arg_masks': [None], 'inline_ok': True},
            # kernel32 imports through the exe IAT (slot VAs 0x847138 /
            # 0x847140, stdcall, callee pops the arg).  Our side imports
            # neither name -- compat CString refcounts with plain ++/-- --
            # so these are orig-only.  They MUST actually bump the refcount
            # (machine 'interlocked_inc'/'interlocked_dec' actions): a plain
            # ret stub leaves the shared CString block at nRefs=1, so the
            # out-temp's release sees <= 0 and FreeBuffer()s a block tempA
            # still points into -- the next pool pop (LIFO) reuses it for
            # Right()'s result and writes 'MYVAR' over the live 'GLOBAL'
            # scope string, sending the scope compare down the wrong arm.
            {'name': 'ii', 'addr': 0x847138, 'kind': 'iat',
             'conv': 'stdcall', 'nargs': 1, 'pop': 4,
             'arg_masks': [None], 'inline_ok': True,
             'action': 'interlocked_inc'},
            {'name': 'id', 'addr': 0x847140, 'kind': 'iat',
             'conv': 'stdcall', 'nargs': 1, 'pop': 4,
             'arg_masks': [None], 'inline_ok': True,
             'action': 'interlocked_dec'},
            # Slot 0x84713C sits between them and is NOT an interlocked
            # import: the VC6 CString(LPCTSTR) ctor 0x7FCD57 does
            # `call dword ptr [0x84713C]` to take lstrlenA(str) before
            # AssignCopy (verified listing fmt.txt).  The slot's bound
            # value is exe thunk 0x4A373C -- a mid-instruction byte
            # offset that decodes as garbage and wanders into a real
            # AddMessage helper (fires 'am' spuriously), so it MUST be
            # stubbed.  machine's 'strlen' action is exact.
            {'name': 'ls', 'addr': 0x84713C, 'kind': 'iat',
             'conv': 'stdcall', 'nargs': 1, 'pop': 4,
             'arg_masks': [None], 'inline_ok': True,
             'action': 'strlen'},
            # kernel32 crit-section pair (slots 0x8472CC / 0x8472C8): the
            # VC6 CString lock helper 0x7FCA87 (entered from Left/Right/
            # Find via alloc helper 0x7FCC44, verified listing) wraps its
            # buffer work in them.  Precedent c477550.py stubs the same
            # pair; single-threaded emu => ret-0 is faithful.  Ours' compat
            # CString has no lock (plain refcount), so orig-only.
            {'name': 'EnterCriticalSection', 'addr': 0x8472CC,
             'kind': 'iat', 'conv': 'stdcall', 'nargs': 1, 'pop': 4,
             'arg_masks': [None], 'inline_ok': True,
             'default': {'ret': 0}},
            {'name': 'LeaveCriticalSection', 'addr': 0x8472C8,
             'kind': 'iat', 'conv': 'stdcall', 'nargs': 1, 'pop': 4,
             'arg_masks': [None], 'inline_ok': True,
             'default': {'ret': 0}},
            # exe MakeUpper (0x7FD0F0, thiscall on the scope temp): verified
            # body = GetBuffer/unshare (0x7FCBC3) + CRT _strupr (0x7EB13E).
            # _strupr routes through the VC6 locale layer (locale lock,
            # malloc -> kernel32!HeapAlloc IAT) which the emu does not
            # model, so the call is stubbed.  task 260: the stub now does
            # what the body does to the text -- ASCII upper in place -- so
            # the lowercase-scope sets compare the real scope split
            # (before, with an identity stub, 'locals:myvar' reached
            # GetArea on the exe side and GetObjectType on ours').  Ours
            # runs its real MakeUpper (plain loop, no CRT imports); the
            # stub is inline_ok so neither side's call list carries an
            # entry.
            {'name': 'mu', 'addr': 0x7FD0F0, 'conv': 'thiscall',
             'nargs': 0, 'pop': 0, 'arg_masks': [0],
             'inline_ok': True, 'action': mu_act},
        ):
            m.add_stub(spec)
    else:
        for spec in (
            {'name': 'nw', 'addr': a('nw'), 'conv': 'cdecl', 'nargs': 1,
             'pop': 0, 'arg_masks': [0],
             'rets': [0 if inp.get('msgnull') else M1, CSTR4, CSTR4],
             'inline_ok': True},
            {'name': 'dl', 'addr': a('dl'), 'conv': 'cdecl', 'nargs': 2,
             'pop': 0, 'arg_masks': [None, 0], 'inline_ok': True},
            {'name': 'malloc', 'addr': a('malloc'), 'kind': 'iat',
             'conv': 'cdecl', 'nargs': 1, 'pop': 0, 'arg_masks': [None],
             'rets': malloc_rets, 'inline_ok': True},
            {'name': 'free', 'addr': a('free'), 'kind': 'iat',
             'conv': 'cdecl', 'nargs': 1, 'pop': 0, 'arg_masks': [None],
             'inline_ok': True, 'default': {'ret': 0}},
            {'name': 'mcpyiat', 'addr': a('mcpyiat'), 'kind': 'iat',
             'conv': 'cdecl', 'nargs': 3, 'pop': 0, 'action': 'copy',
             'inline_ok': True, 'default': {'ret': 0}},
            {'name': 'msetiat', 'addr': a('msetiat'), 'kind': 'iat',
             'conv': 'cdecl', 'nargs': 3, 'pop': 0, 'action': 'fill',
             'inline_ok': True, 'default': {'ret': 0}},
            # ours' CString::Find scans through ucrt strstr (vcruntime140
            # IAT slot, unbound-junk crash otherwise); the exe's MFC Find
            # runs its in-image CRT -- both consume the in-buffer pointer
            # internally (int index = ret - base), so the stub is inline_ok
            {'name': 'strstr', 'addr': a('strstr'), 'kind': 'iat',
             'conv': 'cdecl', 'nargs': 2, 'pop': 0, 'action': 'strstr',
             'inline_ok': True},
            # ours' real CVariable ctor copies m_name via the ucrt
            # strncpy import (twice per 921959fdf); the exe's ctor runs
            # its in-image _strncpy.  The fixture source is NUL-padded,
            # so the 'copy' action is exact (same as c480480 'sncpy').
            {'name': 'sncpy', 'addr': a('sncpy'), 'kind': 'iat',
             'conv': 'cdecl', 'nargs': 3, 'pop': 0,
             'arg_masks': [None, None, None], 'action': 'copy',
             'inline_ok': True},
            # ours' CVariable::SetName (fresh-var name store, not-found
            # arm only) copies via an anonymous static function-pointer
            # cell (SetName+9: `call dword ptr [0x1030ef4]`, a
            # runtime-initialized dispatch cell that CRT/SDL init would
            # fill; the emu never runs it, so the call lands on the cell's
            # file value, mid-instruction in SDL3-static, and faults).
            # task 260: the leaf is emulated here by content -- strncpy
            # (m_name, the by-value temp's text, 32), NUL-padded -- so the
            # AddKey action below reads the name ours really stores; the
            # exe runs its real SetName 0x452C60 (internals inline_ok).
            {'name': 'sn', 'addr': a('sn'), 'conv': 'thiscall',
             'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
             'inline_ok': True, 'action': sn_act},
        ):
            m.add_stub(spec)

    return m
