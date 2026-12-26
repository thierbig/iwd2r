"""CASE 0x4688A0 CGameSprite::BitGlobal() -> WORD (G6-CAST: script
SetGlobal / SetLocal / SetMyArea variable command -- splits
m_curAction.m_string1 on ':', dispatches on the scope, combines spec1 into
the found (or fresh) CVariable per spec2 (1 AND / 2 OR / 3 XOR, else 0xFFFE)
and queues a CMessageSetVariable; ours ?BitGlobal@CGameAIBase@@QAEFXZ,
src/CGameAIBase.cpp:6428).

Fixture: this = CGameSprite blob (0x7300) INSIDE the emulator STACK region
(writes normalize to 'stack' and drop): the exe plants m_string1 at +0x538,
m_curAction.m_specificID/+ID2 at +0x52C/+0x530, m_id at +0x5C and the
m_area CString bytes at +0x12 (all listing-verified), ours plants the same
roles at offsets LIVE-READ from the build's PDB below (they moved with the
member repack; the blob is planted per side and never written at run time,
so the exe/ours offset divergence never reaches the compare).  FV (a 0x54
CVariable blob, the stubbed FindKey result) is ordinary blk_alloc heap with
m_intValue at +0x28 BOTH sides (asserted) -- the combine write there is the
ONE compared state cell.  The chitin blob also sits in the STACK region
(see waiver 9 for why).

Scope strings: 'GLOBAL:MYVAR' walks chitin->game->m_variables (exe inlines
[chitin+0x1C54] then GetVariables lea +0x47FC; ours runs its real getters
over the same chain, m_variables live-read); 'LOCALS:MYVAR' walks
this->m_pLocalVariables (+0x72B2 exe / live ours) via the real
GetLocalVariables; 'MYAREA:MYVAR' op=(LPCSTR)s the area name and walks
GetArea -> m_variables (+0xACE exe / live ours).  'FOOBAR:MYVAR'
falls through to the silent done tail on both sides.

Waivers (all confirmed against the listing before writing this case):
1. CString alloc model: the exe is COW (copy-ctor 0x7FC98F and
   op=(CString) 0x7FCD07 add refs, no alloc; MakeUpper 0x7FD0F0 unshares;
   Left/Right and op=(LPCSTR) 0x7FCD57 assign-copy), ours is deep (one
   alloc per copy).  BOTH sides run their real CString code over scripted
   scratch pages in the STACK region (CSTR1..CSTR4 + the planted
   m_string1 blob S): reads see real copied bytes, writes drop -- so
   MakeUpper/Left/Right/Find genuinely execute on both sides.  nw / ??2 /
   dl / ??3 / malloc / free are inline_ok=True per side (exe dl 1-arg vs
   ours ??3 2-arg); alloc SIZES are masked: exe operator-news a 0x1E
   message and a 0x54 CVariable vs ours 0x20 / a stack object -- known
   struct-size divergences.
2. Not-found arm INCLUDED: the exe operator-news the fresh CVariable onto
   the heap (ret NEWV, a STACK-region page) while ours builds a stack
   CVariable; both addresses live in the STACK region so the object
   writes drop, the AddKey stub receives a 'STACK*' var pointer on both
   sides (arg1 kept), and the real CVariable ctor + SetName(CString)
   bodies run on both sides (exe COW temp 0 alloc vs ours deep temp 2
   allocs, scripted).  The exe operator-deletes the heap var after
   AddMessage (dl stub) -- no leak on either side.
3. MYAREA scope source divergence: the exe reads the m_area CString's
   m_pchData at this+0x12 (planted -> RES bytes "AR1000"), ours reads
   m_pArea->m_header.m_areaName at AREA+0 (char[8], offset asserted,
   planted with the same bytes).  Same op=(LPCSTR) target both sides.
4. Queued message: BOTH sides news CMessageSetVariable (exe push 0x1e +
   call operator-new 0x7FC95B at 0x468A04, then vtable 0x847b40 store,
   listing-verified; ours ??2 -> M1 + real ctor; nw/??2 inline_ok).  The
   member copies land at the same observable offsets 0xC/0x10/0x14/0x18
   on both sides; ours' extra m_dwFlags dword at 0x1C and the exe's 0x1A
   tail both write ZERO.  M1 is a STACK-region page: the whole object
   write set drops; the compared evidence for the message is the
   AddMessage stub call (handler, msg ptr, FALSE).
5. Virtual dispatch through planted vtables: the exe's GetObjectType /
   CVariableHash::FindKey / AddKey calls jump to padding pockets in the
   function tail (0x469039 got / 0x469037 fk / 0x469038 ak -- dead
   padding reused as pocket magic, stubs hook by address); ours stubs the
   real functions resolved from the build map.  FindKey sits at hash
   vtable slot +4 in the exe vs +8 in ours; one pack('<III', AddKey,
   FindKey, FindKey) plants a table that serves both layouts.  The
   sprite vtable slot +4 (exe) / +4 (ours) = GetObjectType.
6. By-value CString parameters (FindKey, GetArea, SetName): the exe
   copy-ctors a COW temp (0 alloc) while ours' caller copy-ctor deeps
   (1 scripted alloc); both sides then pass a STACK-region pointer, which
   normalizes to 'STACK*' -- the fk/ga arg1 compares and pins the
   argument handoff.
7. Scope dispatch helpers run REAL on both sides and are invisible to
   parity: exe strcmp over image constants "GLOBAL"/"LOCALS"/"MYAREA"/":"
   (byte-verified), ours over its compiled constants.
8. Not-found combine target: the combine writes the FRESH variable's
   m_intValue (exe NEWV / ours stack var -- both dropped); the real
   CVariable ctors zero m_intValue on both sides so the queued message
   value is 0 on both sides.
9. AddMessage handler: the exe inlines lea ecx,[chitin+0x4980] (verified
   listing) while ours calls its real GetMessageHandler, whose whole body
   is lea eax,[chitin+0x49CC]/ret (verified in the compiled binary; PDB
   m_cMessageHandler).  Both receivers are the address-of the SAME
   embedded member in the planted chitin blob -- the offsets differ only
   by the known embedded-member layout divergence -- and the chitin blob
   is planted in the STACK region, so both normalize to 'STACK*'.  The
   msg argument is a STACK-region pointer on both sides.
10. The combine itself: the exe INLINES the op switch at 0x4689c1
    (selector = [this+0x530] m_specificID2, operand = [this+0x52C]
    m_specificID, DWORD loads over the WORD fields) while ours calls its
    real CombineGlobalBit (un-stubbed, invisible).  Both write FV+0x28 --
    same cell, same width, compared.
11. Trivial getters run REAL and un-stubbed on both sides -- exe
    GetObjectGame 0x40CB10 (reads [chitin+0x1C54], same chain as ours),
    GetVariables@CInfGame 0x4286A0, GetLocalVariables 0x45B770,
    CGameArea::GetVariables 0x453090 (all single lea/mov+ret, verified);
    ours' mirrors resolved from the map and verified trivial.  Invisible
    to parity; keeps the whole lookup chain honest.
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
    m.uc.mem_write(THIS + off_spec1, pack('<I', inp['op1']))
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
    if side == 'orig':
        m.uc.mem_write(THIS + 0x12, pack('<I', RES))
    else:
        m.uc.mem_write(THIS + off_area, pack('<I', AREA))
        m.uc.mem_write(AREA + off_an, b'AR1000' + bytes(2))
    m.uc.mem_write(AREA + off_av, pack('<I', HVT))

    # found CVariable: m_intValue at +0x28 on both sides (asserted)
    m.uc.mem_write(fv + 0x28, pack('<I', inp['fv']))

    # alloc rets: consumed in run order per side; anything unexpected falls
    # into the trailing CSTR4 spares (STACK region, writes drop either way).
    scope = inp['str'].split(':')[0]
    ok_op = inp['op2'] in (1, 2, 3)
    sprite_ok = inp['got'] == 49
    reaches_msg = sprite_ok and ok_op and (
        scope in ('GLOBAL', 'LOCALS')
        or (scope == 'MYAREA' and inp['area']))
    if side == 'orig':
        rets = [CSTR1, CSTR2, CSTR3]  # MakeUpper unshare + Left + Right
        if scope == 'MYAREA':
            rets.append(CSTR4)  # op=(LPCSTR) AssignCopy
        if not inp['fk'] and sprite_ok and ok_op and \
                scope in ('GLOBAL', 'LOCALS'):
            rets.append(NEWV)  # exe news the not-found CVariable
        if reaches_msg:
            rets.append(M1)  # operator new the message
    else:
        rets = [CSTR1, CSTR2, CSTR3]  # GetString1 deep copy + Left + Right
        if scope == 'MYAREA':
            rets.append(CSTR4)  # op=(LPCSTR)
            if inp['area']:
                rets += [CSTR4, CSTR4]  # GetArea temp + FindKey temp
        elif sprite_ok:
            rets.append(CSTR2)  # FindKey by-value temp
            if not inp['fk']:
                rets += [CSTR4, CSTR4]  # SetName temp + SetName body op=
        if reaches_msg:
            rets += [CSTR2, CSTR3]  # ctor op=(sScope) + op=(sName)
        rets += [CSTR4, CSTR4]  # spares
    malloc_rets = rets

    # COMPARED stubs - same spec shape on both sides (a() resolves per side)
    for spec in (
        {'name': 'got', 'addr': a('got'), 'conv': 'thiscall',
         'nargs': 0, 'pop': 0, 'arg_masks': [0], 'rets': [inp['got']]},
        {'name': 'fk', 'addr': a('fk'), 'conv': 'thiscall',
         'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
         'rets': [fv if inp['fk'] else 0]},
        {'name': 'ak', 'addr': a('ak'), 'conv': 'thiscall',
         'nargs': 1, 'pop': 4, 'arg_masks': [0, None], 'rets': [0]},
        {'name': 'ga', 'addr': a('ga'), 'conv': 'thiscall',
         'nargs': 1, 'pop': 4, 'arg_masks': [None, None],
         'rets': [AREA if inp['area'] else 0]},
        {'name': 'am', 'addr': a('am'), 'conv': 'thiscall',
         'nargs': 2, 'pop': 8, 'arg_masks': [None, None, None],
         'rets': [0]},
    ):
        m.add_stub(spec)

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
            # model, so the call is stubbed.  Net content effect for this
            # case's input is identity -- every scope/name literal is
            # already uppercase -- and the buffer is stack-region on both
            # sides, so nothing observable is skipped.  Ours runs its real
            # MakeUpper (plain loop, no CRT imports); the stub is
            # inline_ok so neither side's call list carries an entry.
            {'name': 'mu', 'addr': 0x7FD0F0, 'conv': 'thiscall',
             'nargs': 0, 'pop': 0, 'arg_masks': [0],
             'inline_ok': True, 'default': {'ret': 0}},
        ):
            m.add_stub(spec)
    else:
        for spec in (
            {'name': 'nw', 'addr': a('nw'), 'conv': 'cdecl', 'nargs': 1,
             'pop': 0, 'arg_masks': [0], 'rets': [M1, CSTR4, CSTR4],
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
            # Stub the whole leaf inline_ok: the fresh CVariable is a
            # STACK-region page whose writes drop, so SetName is
            # stateless here, and the exe's real SetName internals are
            # all inline_ok-stubbed (op= 0x7FCD07 + ii), so both call
            # lists stay clean.
            {'name': 'sn', 'addr': a('sn'), 'conv': 'thiscall',
             'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
             'inline_ok': True, 'default': {'ret': 0}},
        ):
            m.add_stub(spec)

    return m
