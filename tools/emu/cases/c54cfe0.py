"""0x54CFE0 CStore::sub_54CFE0(INT nIndex, CItem& cItem) emu case.

    CString sResRef(cItem.cResRef.GetResRef());        (CResRef::GetResRef+
        CString(char*) ctor; ctor stubbed to plant the initial CStringData
        pointer, since the resource string is immediately overwritten)
    g_pBaldurChitin->GetObjectGame()->GetRuleTables()
        .sub_5463E0(sResRef);                          (stubbed: replaces the
        local CString's m_pchData with a planted randomized-result block)
    if (strcmp(sResRef, "") == 0) return FALSE;        (exe strcmp native,
        ours inline byte compare; driven both ways)
    cItem.SetResRef(CResRef(sResRef), TRUE);           (CResRef converting
        ctor + CItem::SetResRef stubbed -- the real SetResRef walks the live
        resource manager; the postcondition is modelled by planting the
        item's cResRef non-empty for success sets and empty for the
        SetResRef-failed set)
    if (cItem.cResRef == "") { sError.Format(...);     (error branch: exe
        CString_Format 0x7FAEE8 / ours CString::FormatPrintf via the inline
        Format template + FormatArg native; the formatted string is never
        used, stubbed)
        return FALSE; }
    sub_54D130(nIndex, cItem);                         (stubbed; its return
        value is discarded by BOTH sides -- returns TRUE unconditionally)
    return TRUE;

Fixture: CStore `this` (no direct fields read; passed through to
sub_54D130), one CItem block (cResRef at +0xC), fake chitin->game, and
planted CStringData blocks for the initial string, the randomized result
and the empty singleton.  CString and CResRef layouts are the same 4-byte
pointer / 8-byte array shapes on both sides; both CResRef::GetResRef (const)
and CResRef::operator==(const char*) run native on the planted bytes.

Stubs: CString(char const*) (store_this initial pointer), randomize
(writes result pointer through the CString& arg; ret scripted and unused),
CString::~CString, CResRef(const CString&), CItem::SetResRef,
CStore::sub_54D130 (ret scripted/unused), CString::Format / FormatPrintf.
Ours' default CString ctor in the error branch is inline_ok (exe
initialises sError from the nil-pool pointer with no call).

Returns 'u8' (BOOLEAN in AL).  Sets: success, empty-result-early,
setresref-fail, null-first-char (strcmp sees empty), edge-full-names,
long-result.
"""

import struct
from pathlib import Path

from layout import our_offsets

CHITIN_GLOBAL = 0x8CF6DC
GETRESREF = 0x78AA20           # exe CResRef::GetResRef() const
CTORSTR = 0x7FCC88             # exe CString(char const*) ctor
RANDOMIZE = 0x5463E0           # exe rule-table random treasure resolve
STRCMP = 0x7E7A54              # exe strcmp (native, not stubbed)
CRESREF_CTOR = 0x78A970        # exe CResRef::CResRef(const CString&)
CRESREF_EQ = 0x78ABB0          # exe CResRef::operator==(const char*)
SETRESREF = 0x4E8350           # exe CItem::SetResRef
STATS = 0x54D130               # exe CStore::sub_54D130
FORMAT = 0x7FAEE8              # exe CString::Format
CSTRINGDTOR = 0x7FCC1A         # exe CString::~CString

CASE = {
    'name': 'CStore::sub_54CFE0',
    'short': 'sub_54CFE0',
    'exe': 0x54CFE0,
    'ours': '?sub_54CFE0@CStore@@QAEEHAAVCItem@@@Z',
    'convention': 'thiscall',
    'this_class': 'CStore',
    'this_size': 0x130,
    'members': ('m_resRef', 'm_lInventory'),
    'field_mapped': False,
    'returns': 'u8',
    'extra': {
        'chitin_orig': CHITIN_GLOBAL,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'randomize_orig': RANDOMIZE,
        'randomize_ours': ('map',
                           '?sub_5463E0@CRuleTables@@QBEHAAVCString@@@Z'),
        'ctorstr_orig': CTORSTR,
        'ctorstr_ours': ('map', '??0CString@@QAE@PBD@Z'),
        'ctor0_ours': ('map', '??0CString@@QAE@XZ'),
        'cstringdtor_orig': CSTRINGDTOR,
        'cstringdtor_ours': ('map', '??1CString@@QAE@XZ'),
        'cresref_ctor_orig': CRESREF_CTOR,
        'cresref_ctor_ours': ('map', '??0CResRef@@QAE@ABVCString@@@Z'),
        'setresref_orig': SETRESREF,
        'setresref_ours': ('map', '?SetResRef@CItem@@QAEXABVCResRef@@H@Z'),
        'stat_orig': STATS,
        'stat_ours': ('map', '?sub_54D130@CStore@@QAEEHAAVCItem@@@Z'),
        'format_orig': FORMAT,
        'format_ours': ('map', '?FormatPrintf@CString@@AAAXPBDZZ'),
    },
}


def _cstring_data(uc, val):
    from machine import blk_alloc
    hdr = blk_alloc(12 + len(val) + 1)
    uc.mem_write(hdr, struct.pack('<iii', 1, len(val), len(val)) + val + b'\0')
    return hdr + 12


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc
    if side == 'ours':
        pdb = Path(pe.path).with_suffix('.pdb')
        chitin_game = our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        c_resref = our_offsets(pdb, 'CItem')['cResRef'][0]
        size = max(CASE['this_size'], ctx.get('our_end') or 0)
    else:
        chitin_game = 0x1C54
        c_resref = 0x0C
        size = CASE['this_size']

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(size)
    item = blk_alloc(0x100)
    idxb = blk_alloc(4)
    itemb = blk_alloc(4)
    chitin = blk_alloc(0x2000)
    game = blk_alloc(0x100)

    m = Machine(side, pe, addrs[side], 'thiscall', this, size,
                [('nIndex', idxb, 4, 'val'), ('cItem', itemb, 4, 'val')])
    m.set_arg('nIndex', 0, struct.pack('<i', inp.get('nIndex', 3)))
    m.set_arg('cItem', 0, struct.pack('<I', item))

    init_data = _cstring_data(m.uc, inp.get('initResRef', inp['cResRef']))
    result_data = _cstring_data(m.uc, inp['randResRef'])
    empty_data = _cstring_data(m.uc, b'')

    m.uc.mem_write(chitin + chitin_game, struct.pack('<I', game))
    m.uc.mem_write(addrs['chitin_' + side], struct.pack('<I', chitin))
    m.uc.mem_write(item + c_resref,
                   bytes(inp['cResRef']).ljust(8, b'\0')[:8])

    # CString(char const*) ctor: store the planted initial data pointer into
    # the local CString object (ECX).
    m.add_stub({'name': 'CString::CString(char const *)', 'kind': 'code',
                'addr': addrs['ctorstr_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'action': 'store_this',
                'stores': [(0, 4, init_data)], 'ret': 'ecx'})
    # rule-table randomize: overwrite sResRef.m_pchData through the CString&
    # stack arg; return scripted (unused by the caller).
    m.add_stub({'name': 'CRuleTables::sub_5463E0', 'kind': 'code',
                'addr': addrs['randomize_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4,
                'default': {'writes': [(0, [result_data])],
                            'ret': inp.get('randRet', 0)}})
    m.add_stub({'name': 'CString::~CString', 'kind': 'code',
                'addr': addrs['cstringdtor_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'default': {'ret': 0}})
    m.add_stub({'name': 'CResRef::CResRef(const CString&)', 'kind': 'code',
                'addr': addrs['cresref_ctor_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'ret': 'ecx'})
    m.add_stub({'name': 'CItem::SetResRef', 'kind': 'code',
                'addr': addrs['setresref_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8, 'default': {'ret': 0}})
    m.add_stub({'name': 'CStore::sub_54D130', 'kind': 'code',
                'addr': addrs['stat_' + side], 'conv': 'thiscall',
                'nargs': 2, 'pop': 8,
                'rets': [inp.get('tailRet', 0)]})
    # error-branch Format: exe CString_Format(this, fmt, arg) cdecl;
    # ours FormatPrintf(this=stack, fmt=image literal, arg=result data ptr).
    m.add_stub({'name': 'CString::Format', 'kind': 'code',
                'addr': addrs['format_' + side], 'conv': 'cdecl',
                'nargs': 3, 'pop': 0, 'arg_masks': [None, 0, None],
                'default': {'ret': 0}})
    if side == 'ours':
        # exe initialises the unused sError from the nil-pool pointer with no
        # call; ours calls the default ctor in the error arm only.
        m.add_stub({'name': 'CString::CString', 'kind': 'code',
                    'addr': addrs['ctor0_ours'], 'conv': 'thiscall',
                    'nargs': 0, 'pop': 0, 'action': 'store_this',
                    'stores': [(0, 4, empty_data)], 'ret': 'ecx',
                    'inline_ok': True})
    return m


SETS = {
    # non-empty random result, item cResRef non-empty (SetResRef success):
    # full success path, tail's return value discarded, returns TRUE
    'set1-success': dict(
        cResRef=b'RNDTRES', initResRef=b'RNDTRES',
        randResRef=b'AX012345', randRet=1, tailRet=1, nIndex=3),
    # randomize returns empty string -> strcmp==0 early FALSE, no SetResRef
    'set2-empty-result': dict(
        cResRef=b'RNDTRES', initResRef=b'RNDTRES',
        randResRef=b'', randRet=1, tailRet=0, nIndex=0),
    # randomized result non-empty but item cResRef is still empty after the
    # (stubbed, failed) SetResRef: error Format branch, returns FALSE
    'set3-setresref-fail': dict(
        cResRef=b'', initResRef=b'', randResRef=b'AX012345',
        randRet=0, tailRet=0, nIndex=7),
    # result CString has length 4 but starts with NUL -> strcmp sees empty
    # early return FALSE
    'set4-null-first-char': dict(
        cResRef=b'RNDTRES', initResRef=b'RNDTRES',
        randResRef=b'\0ABC', randRet=0, tailRet=1, nIndex=-1),
    # full 8-char resrefs with no NUL; tail returns 0 (ignored) -> TRUE
    'set5-edge-full-names': dict(
        cResRef=b'ABCDEFGH', initResRef=b'ABCDEFGH',
        randResRef=b'ZZZZZZZZ', randRet=0, tailRet=0, nIndex=0x7FFFFFFF),
    # long randomized CString content (>8 chars; CResRef copy is stubbed)
    'set6-long-result': dict(
        cResRef=b'RNDTRES', initResRef=b'RNDTRES',
        randResRef=b'LONG_RANDOM_ITEM_NAME_123456', randRet=1, tailRet=1,
        nIndex=42),
}
