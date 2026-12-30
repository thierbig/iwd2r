"""CASE 0x465D50 CGameAIBase::AddexperiencePartyGlobal() -> WORD (action 183
AddExperiencePartyGlobal: reads m_curAction.m_string1 as the variable NAME
(uppercased) and m_string2 as the SCOPE (uppercased), looks the name up in
one of three variable hashes, and credits the party: 'GLOBAL' walks
chitin->game->m_variables; 'LOCALS' walks this->m_pLocalVariables but ONLY
when GetObjectType()==TYPE_SPRITE (byte 0x84C507, verified 49); anything
else (MYAREA / unknown) -- after MYAREA rewrites the scope to the acting
area's RESREF -- walks GetArea(sScope)->m_variables.  The found variable's
m_intValue (+0x28) feeds AddExperienceParty(nAmount, FALSE, FALSE) and the
function returns the ACTION_DONE word (0x8485C4, verified 0xFFFF); ours
?AddexperiencePartyGlobal@CGameAIBase@@QAEFXZ, src/CGameAIBase.cpp:4609).

Fixture: this = CGameSprite blob (0x7300) INSIDE the emulator STACK region
(writes normalize to 'stack' and drop): the exe plants m_string1 at +0x538
and m_string2 at +0x53C (both listing-verified accessor reads), m_area's
CString pointer at +0x12; ours plants the same roles at offsets LIVE-READ
from the build's PDB below.  ONE CVariable blob FVS (the found variable,
read-only operand at +0x28).  The chitin blob also sits in the STACK
region.  No message / fresh-variable machinery: unlike GlobalBitGlobal
(c469040) this function only READS the variable.

Scope dispatch runs REAL on both sides (exe strcmp 0x7E7A54 over image
literals "GLOBAL" 0x8A7FBC / "LOCALS" 0x8A8008 / "MYAREA" 0x8A8000 --
byte-verified; ours over its compiled constants): the whole uppercased
string2 IS the scope, so there is no ':' parsing -- no Find/Left/Right on
either side, just two GetString copies + MakeUpper.

Waivers (all confirmed against the listing before writing this case):
1. CString alloc model: the exe is COW (copy-ctor 0x7FC98F addrefs, no
   alloc; MakeUpper 0x7FD0F0 unshares; op=(LPCSTR) 0x7FCD57 assign-copy),
   ours is deep (one alloc per copy).  BOTH sides run their real CString
   code over scripted scratch pages in the STACK region (CSTR1..CSTR4 +
   the planted m_string1/m_string2 blobs S/S2): reads see real copied
   bytes, writes drop -- so MakeUpper and the by-value argument copies
   genuinely execute on both sides.  nw / ??2 / dl / ??3 / malloc / free
   are inline_ok=True per side (exe dl 1-arg vs ours ??3 2-arg); the exe
   operator-news NOTHING in this function (no message, no fresh
   variable), its operator-new stub just stands by with an empty rets
   list so a surprise alloc fails loudly.
2. Virtual dispatch through planted vtables: the exe's GetObjectType
   ([edx+4] at 0x465E01, sprite vtable) and CVariableHash::FindKey
   ([edx+4] at 0x465E3F LOCALS / 0x465EC5 area, hash vtable) jump to
   padding pockets in the function tail -- the function ends at 0x465F27
   and 0x465F28-0x465F2F are eight verified 0x90 NOPs before StartMovie
   0x465F30, so got = 0x465F28 and fk = 0x465F2A are dead pockets the
   stubs hook by address; ours stubs the real functions resolved from
   the build map.  FindKey sits at hash vtable slot +4 in the exe vs +8
   in ours, and there is NO AddKey call in this function, so one
   pack('<III', fk, fk, fk) plants a table that serves both layouts.
   The sprite vtable slot +4 = GetObjectType on both sides.
3. MakeUpper runs REAL on both sides.  The exe's 0x7FD0F0 body =
   GetBuffer/unshare (0x7FCBC3) + CRT _mbsupr 0x7EB13E, a byte loop over
   two CRT tables: 0xA1AD61 (flag byte: 0x20 = lower-case letter, 0x04 =
   MBCS lead byte) and 0xA1AC60 (upper map).  The CRT start-up builds
   both from the OS (setSBUpLow 0x7EC098: GetStringTypeA / LCMapStringA
   through the IAT, which the emu does not run), so in the image they are
   zero and this case plants Windows-1252 ones as FIXTURE INPUT (a-z,
   C0..DE except D7, 8A/9A, 8C/9C, 8E/9E, 9F/FF, no lead bytes -- the
   code page compat's own tables start from, compat/mfc_string.cpp:47).
   What runs is the exe's own mapping loop; only the _lock / _unlock
   pair around it (0x7EDDDD / 0x7EDE3E, cdecl, caller pops) is stubbed
   to 0.  Before this read the call was stubbed to an identity return, so
   only already-uppercase names and scopes were ever tried; the
   'lower-*' sets go through it with mixed case and accents.
4. DROPPED SETS -- the missing-area arm is a permanent documented
   divergence: when GetArea returns NULL (exe 0x465EA7 je 0x465ED5) the
   exe loads the amount from [esp+0x14] at 0x465ED5 -- the slot holds
   the ADDRESS of the by-value GetArea CString argument (0x465E87 stores
   esp into it), i.e. a stack/pool pointer, not a game value.  ours
   bounds that path to 0 (src/CGameAIBase.cpp NOTE at 4646-4650) -- a
   stack address as an experience amount is never copied.  The two
   sets that would drive it (MYAREA / unknown scope with GetArea->0)
   are therefore left OUT of SETS: the emu could only make them "EQUAL"
   by scripting the exe's stack slot (stepping around a known
   difference).  The arm itself is exe-verified here: 0x465ED5
   mov esi,[esp+0x14] -> 0x465ED9 tail, same AddExperienceParty call
   and ACTION_DONE return as every other path.
5. LOCALS gate INCLUDES the nonsprite path on both sides: exe
   cmp al,[0x84C507] / jne 0x465ED1 -> xor esi,esi (amount 0); ours'
   gate sits inside the arm so nAmount simply stays 0 -- the set
   'locals-nonsprite' (got=17) pins both.  GetObjectType is stubbed
   with rets [got] and is called at most once (LOCALS arm only).
6. FindKey-miss arms INCLUDED: exe test eax,eax / je 0x465ED1 -> xor
   esi,esi, ours' NULL check leaves nAmount 0 -- 'global-missing',
   'locals-missing' and 'area-found-missing' pin all three hashes.
7. MYAREA scope-source divergence: the exe reads the m_area CString's
   m_pchData at this+0x12 (planted -> RES bytes "AR1000"), ours reads
   m_pArea->m_header.m_areaName at AREA+off (live PDB offset, offset
   asserted), planted with the same bytes; the op=(LPCSTR) 0x7FCD57
   target (sScope) is the same on both sides.  GetArea then receives
   "AR1000" either way.  'unknown-found' drives the same else-arm
   WITHOUT the MYAREA rewrite (scope "FOOBAR" passed to GetArea
   untouched) to pin the fallthrough dispatch.
8. By-value CString parameters (FindKey, GetArea): both compilers build
   the copy IN the argument slot (exe `push ecx` / `mov ecx,esp` at
   0x465E23 / 0x465DC4 / 0x465E85; ours the same idiom), so at the call
   the slot holds the copy's m_pchData and the callee takes the address
   of its own parameter slot (GetArea 0x5B7510 `lea ecx,[esp+0x20]`; ours
   0x670BC0 likewise) -- measured on both sides.  The fk / ga stubs
   therefore read the TEXT at the argument and record it: the uppercased
   name and the scope as each callee got it.  (Before this read both
   arguments were masked to a bare 'STACK*' token, which could not tell
   one string from another.)  The exe copy-ctor only addrefs (0 alloc)
   and the exe never releases these two copies -- a refcount leak in the
   exe, not copied; ours' copy mallocs and frees.
9. Tail: the exe inlines the game pointer load (mov eax,[0x8CF6DC] /
   mov ecx,[eax+0x1C54] at 0x465ED9..0x465EDE -- the chitin blob's
   pObjectGame) and calls AddExperienceParty 0x5C0BB0 directly; ours
   reads its real m_pObjectGame member (live PDB offset, same planted
   chain) and calls its real ?AddExperienceParty@CInfGame@@QAEHIEE@Z
   from the map.  The call is stubbed on BOTH sides and its record names
   the receiver ('game' = the planted CInfGame; anything else prints as
   hex) and carries nAmount at full width and the two booleans at byte
   width.  (Before this read the stub's arg_masks were [0, 0, None,
   None]: mask 0 zeroes an argument, so the record was four zeros on both
   sides and the amount -- the one output of the whole lookup -- was
   never compared.)  Returns: exe reads
   the word at 0x8485C4 (verified 0xFFFF) into si; ours returns
   ACTION_DONE = -1 as SHORT (src/CGameAIBase.cpp:46) -- identical
   0xFFFF as a u16.
10. Trivial getters run REAL and un-stubbed on both sides -- exe
    GetString1 0x41E1B0 / GetString2 0x452B90 (sret accessors over the
    planted m_curAction strings), GetObjectGame 0x40CB10 (reads
    [chitin+0x1C54]), GetVariables@CInfGame 0x4286A0 (lea +0x47FC),
    GetLocalVariables 0x45B770 (reads this+0x72B2), CGameArea::
    GetVariables 0x453090 (lea +0xACE) -- all single mov/lea+ret,
    verified; ours' mirrors resolved from the map and verified trivial
    over LIVE PDB offsets.  Invisible to parity; keeps the whole
    lookup chain honest.

Receivers: got / fk are vtable calls and the objects behind them (this
sprite, the locals / game / area hash) are blobs whose member offsets
differ per side, so the fk record names the hash by its ROLE -- 'locals'
/ 'game' / 'area'; any other pointer prints as hex and DIFFs.  ga and aep
must both receive the planted CInfGame.

Verdicts: a set that pops a pool node reads EQUAL(state), because the
exe's pool pop rewrites that pool's free head inside the image (0xA169DC
and brothers) and ours has no such state to replay against; every other
exe write is stack/tib.  EQUAL otherwise.  Ours unmodified: 23 sets, 0
DIFF.

Read again on 2026-12-30 (8 -> 23 sets; the listing 0x465D50-0x465F27
against src/CGameAIBase.cpp:4609, no code difference).  Blind before:
MakeUpper was an identity stub, so only already-uppercase names and
scopes were ever tried, and the FindKey / GetArea / AddExperienceParty
records were four zeros -- the amount, the one output of the lookup, was
never compared.  One-sided changes of ours' code bytes, each DIFF: the
sName MakeUpper call nop'ed (0x4F5EC3) 5 sets, the sScope MakeUpper call
nop'ed (0x4F5EDE) 7 sets, the TYPE_SPRITE gate's jne nop'ed (0x4F5F6C)
2 sets, the amount load +0x28 -> +0x2C (0x4F5F96) 15 sets, the gate
constant -> 0x32 (0x4F5F66) 6 sets.  Measured in the emu on the
GetArea->NULL arm: 0x465ED5 reads the ADDRESS of the GetArea argument
(0x465E87 stores esp in that slot; 0x100FED4 in the probe) -- a stack
address credited as experience by the original.
"""
import struct
from pathlib import Path

# STACK region (machine-mapped wholesale): alloc/scratch/object pages --
# every write into them drops from the compare.
CSTR1 = 0x10050000  # exe CString pool pops / ours deep-copy buffers
CSTR2 = 0x10060000  # ditto (by-value temps, ctor assigns)
CSTR3 = 0x10070000  # ditto
CSTR4 = 0x1007F000  # spare pool
S = 0x10048000  # planted m_string1 (NAME) CStringData blob
S2 = 0x10049000  # planted m_string2 (SCOPE) CStringData blob
BALDUR = 0x10038000  # chitin blob, STACK region; the only real read is
# [chitin+pObjectGame] (exe inline +0x1C54 / ours live PDB offset)
RES = 0x1007A000  # exe m_area bytes "AR1000"
AREA = 0x10079000  # CGameArea blob (GetArea ret; ours m_areaName source)
GAME = 0x10088000  # CInfGame blob (m_variables +0x47FC exe / live ours)
THIS = 0x10090000  # sprite blob, 0x7300 bytes
POOL = 0x100A0000  # seeded exe CString fixed-pool free lists (orig only)
VT = 0x1F000000  # sprite vtable (fixed area, mem_map)
HVT = 0x1F001000  # CVariableHash vtable (fixed area, mem_map)

# Windows-1252 case tables, used twice: planted over the exe's two CRT
# tables (upper map 0xA1AC60, flags 0xA1AD61 -- waiver 3) and, on this side
# of the compare, to uppercase the scope for the reach model.
UPPER = bytearray(range(256))
LOWER = bytearray(256)  # flag table: 0x20 = a letter the OS calls lower-case
for _lo, _up in ([(c + 0x20, c) for c in range(0x41, 0x5B)]
                 + [(c + 0x20, c) for c in range(0xC0, 0xDF) if c != 0xD7]
                 + [(0x9A, 0x8A), (0x9C, 0x8C), (0x9E, 0x8E), (0xFF, 0x9F)]):
    UPPER[_lo] = _up
    LOWER[_lo] = 0x20
for _c in (0xB5, 0xDF, 0x83, 0xAA, 0xBA):  # lower-case letters, no upper form
    LOWER[_c] = 0x20
del _lo, _up, _c

CASE = {
    'name': 'CGameAIBase::AddexperiencePartyGlobal',
    'short': 'AddexperiencePartyGlobal',
    'exe': 0x465D50,
    'ours': ('map', '?AddexperiencePartyGlobal@CGameAIBase@@QAEFXZ'),
    'convention': 'thiscall',
    'this_class': 'CGameSprite',
    'this_size': 0x7300,
    'members': (),
    'field_mapped': False,
    'returns': 'u16',
    'image': [],
    'extra': {
        # COMPARED stubs (exe literal pocket / ours map-resolved)
        'got': 0x465F28,  # exe vtable call [edx+4] -> tail padding pocket
        'got_ours': ('map', '?GetObjectType@CGameObject@@UAEEXZ'),
        'fk': 0x465F2A,  # exe CVariableHash vtable slot +4 pocket
        'fk_ours': ('map', '?FindKey@CVariableHash@@UAEPAVCVariable@@VCString@@@Z'),
        'ga': 0x5B7510,  # exe real GetArea, called directly
        'ga_ours': ('map', '?GetArea@CInfGame@@QAEPAVCGameArea@@VCString@@@Z'),
        'aep': 0x5C0BB0,  # exe real AddExperienceParty, called directly
        'aep_ours': ('map', '?AddExperienceParty@CInfGame@@QAEHIEE@Z'),
        # alloc/free, never compared (arity drift, always quiet here)
        'nw': 0x7FC95B,
        'nw_ours': ('map', '??2@YAPAXI@Z'),
        'dl': 0x7FC984,
        'dl_ours': ('map', '??3@YAXPAXI@Z'),
        'malloc_ours': ('import', 'malloc'),
        'free_ours': ('import', 'free'),
        'mcpyiat_ours': ('import', 'memcpy'),
        'msetiat_ours': ('import', 'memset'),
        # planted global (exe literal 0x8CF6DC)
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
    },
}

# str1 = the variable NAME, str2 = the SCOPE (both uppercased whole --
# no ':' parsing); amt is the found variable's m_intValue plant; found
# drives the FindKey stub result; got drives GetObjectType (49 =
# TYPE_SPRITE); area gates GetArea (1 -> AREA, 0 -> the DROPPED-SET arm,
# never exercised here -- see waiver 4); an = the acting area's name.
W = dict(str1='MYVAR', str2='GLOBAL', amt=1234, found=1, got=49, area=1,
         an='AR1000')
SETS = {
    'global-found': dict(W),
    'global-missing': dict(W, found=0),
    'locals-found': dict(W, str2='LOCALS', amt=77),
    'locals-missing': dict(W, str2='LOCALS', found=0),
    'locals-nonsprite': dict(W, str2='LOCALS', got=17),
    'area-found': dict(W, str2='MYAREA', amt=99),
    'area-found-missing': dict(W, str2='MYAREA', found=0),
    'unknown-found': dict(W, str2='FOOBAR'),
    # mixed case: name and scope pass through MakeUpper before anything
    # reads them (the exe's real 0x7FD0F0 now, waiver 3)
    'global-lower': dict(W, str1='myvar', str2='global'),
    'global-lower-scope': dict(W, str2='gLoBal'),
    'global-lower-accents': dict(W, str1='\xe7\x9a\x9c\x9e\xff\xdf\xb5_x'),
    'global-empty-name': dict(W, str1=''),
    'locals-lower': dict(W, str1='MyVar', str2='locals', amt=77),
    'locals-missing-lower': dict(W, str2='LocalS', found=0),
    'area-lower': dict(W, str1='ar_var', str2='myarea', amt=99),
    'area-name-lower': dict(W, str2='MYAREA', an='ar1000', amt=99),
    'area-missing-lower': dict(W, str2='MyArea', found=0),
    'unknown-lower': dict(W, str1='nope', str2='foobar'),
    # the LOCALS gate is TYPE_SPRITE exactly: one past it must not search
    'locals-type-next': dict(W, str2='LOCALS', got=50),
    # amount edges through the arms (full width in the aep record)
    'global-amount-zero': dict(W, amt=0),
    'global-amount-minus1': dict(W, amt=0xFFFFFFFF),
    'locals-amount-min': dict(W, str2='LOCALS', amt=0x80000000),
    'area-amount-max': dict(W, str2='MYAREA', amt=0x7FFFFFFF),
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
        off_str2 = layout.nested_offset(
            pdb, 'CGameAIBase', ('m_curAction', 'm_string2'))
        assert off_str == off_cur + ca['m_string1'][0]
        assert off_str2 == off_str + 4  # adjacent CString pair, exe +0x538/+0x53C
        off_pv = layout.our_offsets(pdb, 'CGameSprite')['m_pLocalVariables'][0]
        off_area = ai['m_pArea'][0]
        off_hv = layout.our_offsets(pdb, 'CInfGame')['m_variables'][0]
        off_av = layout.our_offsets(pdb, 'CGameArea')['m_variables'][0]
        off_an = layout.nested_offset(
            pdb, 'CGameArea', ('m_header', 'm_areaName'))
        off_pg = layout.our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        assert layout.our_offsets(pdb, 'CVariable')['m_intValue'][0] == 0x28
    else:
        # exe offsets, each verified against the vanilla listing (see the
        # evidence doc): m_string1 0x538 via accessor 0x41E1B0, m_string2
        # 0x53C via 0x452B90; m_pLocalVariables 0x72B2 (GetLocalVariables
        # 0x45B770); m_area CString ptr 0x12; CInfGame m_variables 0x47FC
        # (GetVariables 0x4286A0); CGameArea m_variables 0xACE (0x453090);
        # area-name at 0; pObjectGame 0x1C54 (inline tail load 0x465EDE).
        off_str, off_str2 = 0x538, 0x53C
        off_pv, off_area, off_an = 0x72B2, 0x12, 0
        off_hv, off_av, off_pg = 0x47FC, 0xACE, 0x1C54

    fv_s = blk_alloc(0x54)  # found CVariable: m_intValue at +0x28 (asserted)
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
    # no AddKey call in this function so every slot is fk); GetObjectType
    # sprite slot 4 on both sides
    m.uc.mem_write(VT + 4, pack('<I', a('got')))
    m.uc.mem_write(HVT, pack('<III', a('fk'), a('fk'), a('fk')))
    m.uc.mem_write(THIS, pack('<I', VT))

    # m_string1 (NAME) + m_string2 (SCOPE) over real CStringData headers so
    # both sides' CString code can copy from them; then the per-role
    # per-side sprite plants.
    text = inp['str1'].encode('latin-1')  # one byte per character
    m.uc.mem_write(S - 0xC, pack('<iii', 1, len(text), len(text))
                   + text + bytes(1))
    text2 = inp['str2'].encode('latin-1')
    m.uc.mem_write(S2 - 0xC, pack('<iii', 1, len(text2), len(text2))
                   + text2 + bytes(1))
    m.uc.mem_write(THIS + off_str, pack('<I', S))
    m.uc.mem_write(THIS + off_str2, pack('<I', S2))
    m.uc.mem_write(THIS + off_pv, pack('<I', h2))
    m.uc.mem_write(h2, pack('<I', HVT))

    # GLOBAL: chitin global -> baldur -> game -> variables
    chglob = 0x8CF6DC if side == 'orig' else a('chitin')
    m.uc.mem_write(chglob, pack('<I', BALDUR))
    m.uc.mem_write(BALDUR + off_pg, pack('<I', GAME))
    m.uc.mem_write(GAME + off_hv, pack('<I', HVT))

    # AREA arm: GetArea rets AREA (or 0 -- but see waiver 4: those sets are
    # dropped, never run).  The MYAREA scope SOURCE diverges (exe m_area
    # CString bytes at this+0x12 -> RES, ours
    # m_pArea->m_header.m_areaName) -- same "AR1000" bytes.
    # (an: the area's name -- 'AR1000' or a set's own, NOT uppercased
    # here: this function hands it to GetArea as the area stores it)
    an = inp['an'].encode('latin-1')
    m.uc.mem_write(RES, an + bytes(2))
    if side == 'orig':
        m.uc.mem_write(THIS + 0x12, pack('<I', RES))
        # the two CRT case tables the real _mbsupr loop reads (waiver 3):
        # built from the OS at start-up, zero in the image
        m.uc.mem_write(0xA1AC60, bytes(UPPER))  # lint: ok
        m.uc.mem_write(0xA1AD61, bytes(LOWER))  # lint: ok
    else:
        m.uc.mem_write(THIS + off_area, pack('<I', AREA))
        m.uc.mem_write(AREA + off_an, an + bytes(2))
    m.uc.mem_write(AREA + off_av, pack('<I', HVT))

    # the found CVariable: m_intValue at +0x28 on both sides (asserted) --
    # read through the fk stub's ret by the real merge code, then pushed
    # as AddExperienceParty's amount (the compared arg)
    m.uc.mem_write(fv_s + 0x28, pack('<I', inp['amt']))

    # reach model (shared by both sides' expected call lists); the
    # GetArea->NULL paths from waiver 4 are NOT in SETS.  The function
    # uppercases the scope before it compares it, so the model does too.
    scope = bytes(UPPER[b] for b in text2).decode('latin-1')
    sprite_ok = inp['got'] == 49
    area_arm = scope not in ('GLOBAL', 'LOCALS')
    ga_reach = area_arm
    fk_reach = (scope == 'GLOBAL'
                or (scope == 'LOCALS' and sprite_ok)
                or (area_arm and inp['area']))
    fk_rets = [fv_s if inp['found'] else 0] if fk_reach else []
    ga_rets = [AREA if inp['area'] else 0] if ga_reach else []

    # alloc rets: consumed in run order per side; anything unexpected falls
    # into the trailing spares (STACK region, writes drop either way).
    if side == 'orig':
        # the exe CString-allocs from the seeded pools and operator-news
        # NOTHING in this function; the new stub stands by empty so a
        # surprise heap alloc fails loudly instead of silently
        rets = []
    else:
        n_fk = len(fk_rets)
        # Every live ours-side CString must own a DISTINCT scratch address:
        # ours' compat CString is deep (each copy mallocs), so two rets
        # sharing an address alias two live buffers -- each new copy
        # overwrites the previous string's bytes and the scope strcmps read
        # the wrong content (seen live in c469040: shared parse temps made
        # the unknown-scope set mis-dispatch into the GLOBAL arm).
        # Bump-allocate in 0x40 strides across CSTR1's free span (<= ~12
        # allocs x 0x40 = 0x300, buffers are <= 8 bytes); the exe side is
        # immune -- COW copy-ctors addref, pools pop distinct nodes.
        bump = [CSTR1]

        def alloc():
            v = bump[0]
            bump[0] = v + 0x40
            return v
        rets = [alloc(), alloc()]  # sName / sScope GetString temps
        if scope == 'MYAREA':
            rets.append(alloc())  # sScope = (LPCSTR) area name assign
        if ga_reach:
            rets.append(alloc())  # GetArea by-value CString arg
        if n_fk:
            rets.append(alloc())  # FindKey by-value CString arg
        rets += [alloc() for _ in range(8)]  # spares
    malloc_rets = rets

    # COMPARED stubs - same spec shape on both sides (a() resolves per side)
    def who(p):
        """name a receiver by the role it was planted for; anything else
        prints as hex, so a wrong member offset DIFFs"""
        if p == GAME:
            return 'game'
        if p == h2:
            return 'locals-hash'
        if p == GAME + off_hv:
            return 'game-hash'
        if p == AREA + off_av:
            return 'area-hash'
        return '%08x' % p

    fk_out = list(fk_rets)
    ga_out = list(ga_rets)

    def fk_act(m, raw):
        # which hash was searched + the NAME as FindKey got it (waiver 8)
        return (fk_out.pop(0) if fk_out else 0), \
            [who(raw[0]), m._cstr_at(raw[1])]

    def ga_act(m, raw):
        return (ga_out.pop(0) if ga_out else 0), \
            [who(raw[0]), m._cstr_at(raw[1])]

    def aep_act(m, raw):
        # receiver, nAmount (full width), the two booleans (byte width)
        return 0, [who(raw[0]), '%08x' % raw[1],
                   '%02x' % (raw[2] & 0xFF), '%02x' % (raw[3] & 0xFF)]

    for spec in (
        {'name': 'got', 'addr': a('got'), 'conv': 'thiscall',
         'nargs': 0, 'pop': 0, 'arg_masks': [0], 'rets': [inp['got']]},
        {'name': 'fk', 'addr': a('fk'), 'conv': 'thiscall',
         'nargs': 1, 'pop': 4, 'action': fk_act},
        {'name': 'ga', 'addr': a('ga'), 'conv': 'thiscall',
         'nargs': 1, 'pop': 4, 'action': ga_act},
        {'name': 'aep', 'addr': a('aep'), 'conv': 'thiscall',
         'nargs': 3, 'pop': 12, 'action': aep_act},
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
            # still points into -- the next pool pop (LIFO) reuses it and
            # corrupts a live scope string, sending the compare down the
            # wrong arm (seen live in c469040).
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
            # AssignCopy (verified listing c469040).  The slot's bound
            # value is exe thunk 0x4A373C -- a mid-instruction byte
            # offset that decodes as garbage -- so it MUST be stubbed.
            # machine's 'strlen' action is exact.
            {'name': 'ls', 'addr': 0x84713C, 'kind': 'iat',
             'conv': 'stdcall', 'nargs': 1, 'pop': 4,
             'arg_masks': [None], 'inline_ok': True,
             'action': 'strlen'},
            # kernel32 crit-section pair (slots 0x8472CC / 0x8472C8): the
            # VC6 CString lock helper (entered from the CString helpers via
            # alloc helper 0x7FCC44, verified listing) wraps its buffer work
            # in them.  Precedent c469040/c477550.py stub the same pair;
            # single-threaded emu => ret-0 is faithful.  Ours' compat
            # CString has no lock (plain refcount), so orig-only.
            {'name': 'EnterCriticalSection', 'addr': 0x8472CC,
             'kind': 'iat', 'conv': 'stdcall', 'nargs': 1, 'pop': 4,
             'arg_masks': [None], 'inline_ok': True,
             'default': {'ret': 0}},
            {'name': 'LeaveCriticalSection', 'addr': 0x8472C8,
             'kind': 'iat', 'conv': 'stdcall', 'nargs': 1, 'pop': 4,
             'arg_masks': [None], 'inline_ok': True,
             'default': {'ret': 0}},
            # CRT _lock / _unlock(0x19) around _mbsupr's loop (0x7EB145 /
            # 0x7EB1B0; cdecl, the caller pops with `pop ecx`).  The lock
            # table is start-up state the emu does not have; single
            # thread, so ret 0 is faithful.  MakeUpper itself (0x7FD0F0)
            # and _mbsupr (0x7EB13E) run REAL over the planted tables.
            {'name': 'lock', 'addr': 0x7EDDDD, 'conv': 'cdecl',
             'nargs': 1, 'pop': 0, 'arg_masks': [0], 'inline_ok': True,
             'default': {'ret': 0}},
            {'name': 'unlock', 'addr': 0x7EDE3E, 'conv': 'cdecl',
             'nargs': 1, 'pop': 0, 'arg_masks': [0], 'inline_ok': True,
             'default': {'ret': 0}},
        ):
            m.add_stub(spec)
    else:
        for spec in (
            {'name': 'nw', 'addr': a('nw'), 'conv': 'cdecl', 'nargs': 1,
             'pop': 0, 'arg_masks': [0], 'rets': malloc_rets,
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
        ):
            m.add_stub(spec)

    return m
