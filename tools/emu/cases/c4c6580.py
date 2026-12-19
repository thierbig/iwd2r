"""0x4C6580 CGameJournal::InsertEntryAfter(CString, UINT, UINT) -> BOOL.

3-arg wrapper.  exe (dis-4C6580.txt): SEH frame; esi=[chitin+0x1c54]
(m_pObjectGame, read inline); chapter chain INLINED -- 4 re-evaluated
blocks of GetVariables 0x4286A0 + virtual [vt+4] FindKey (CString by
value, copy-ctor 0x7FC98F from CHAPTER_GLOBAL 0x8e74f4) + null check +
eax=[pVar+0x28] (m_intValue) -- then clamp max(min(ch,6),0)
(NUM_CHAPTERS-1 = 6); nTime = [game+0x1b78] m_worldTime read DIRECTLY
(no GetWorldTimer call); GetCharactersControlled 0x5C1090 real call,
BYTE al; tail pushes the inner 6-arg InsertEntryAfter 0x4C66F0 args
right-to-left (nType, nCharacter byte-saved, nTime, nChapter, nEntry,
szText slot copy-constructed in place from the by-value param), mov
ecx,ebx (this), call inner; exit Free 0x7FCC1A on the param, eax =
inner result, ret 0xc.

ours (dis-ours-4C6580.txt): same clamp shape via ILT real calls
GetObjectGame + GetCurrentChapter (x4 branches, same re-eval), nTime =
[GetWorldTimer()+0] (CTimerWorld::m_gameTime, live layout), GetCharactersControlled via ILT, identical arg push order, inner via ILT to
ours 0x594090, param dtor ??1CString, ret 0xc.

Call-surface drift (all invisible, inline_ok): exe INLINES the chapter
chain (gv + vtable FindKey + copy-ctor per branch), ours calls
GetCurrentChapter (its FindKey copy folded inside the stubbed call) --
exe copy-ctor x(2..5) vs ours x1; exe reads m_worldTime inline, ours
calls GetWorldTimer.  The SEMANTIC pin is the visible inner-call stub
(both sides, receiver + 5 dword args compared; nCharacter low-byte
only -- exe round-trips al through a stack byte slot and reads back
the full dword with stale upper bytes).

Fixtures: chitin global -> [chitin+m_pObjectGame] -> game block (exe
writes m_worldTime at +0x1b78; ours GetWorldTimer stub returns a timer
block with m_gameTime at live offset); exe vars block vtable slot +4 =
find stub (exe 0x54FE90 per ghidra functions.tsv), find returns a
pVar block with m_intValue at +0x28 = chapter; ours getters (gog/gcc/
gw) stubbed wholesale with fixture rets -- ours' FindKey chain never
executes.

Sets (clamp is the pin; strText/nEntry/nType pass through unchanged):
  set1-mid       : ch 2  -> nChapter 2 (no clamp)
  set2-clamp-high: ch 99 -> nChapter 6 (NUM_CHAPTERS-1)
  set3-clamp-low : ch -3 -> nChapter 0 (max ... 0)
"""

import struct

EXE_CHITIN = 0x8CF6DC        # g_pBaldurChitin
EXE_MPOBJECTGAME = 0x1C54    # CBaldurChitin::m_pObjectGame
EXE_WORLDTIME = 0x1B78       # CInfGame::m_worldTime (pin 0x59CC84)
EXE_INTVALUE = 0x28          # CVariable::m_intValue
EXE_GV = 0x4286A0            # CInfGame::GetVariables
EXE_FINDKEY = 0x54FE90       # CVariableHash::FindKey (functions.tsv)
EXE_GCC = 0x5C1090           # CInfGame::GetCharactersControlled
EXE_COPY = 0x7FC98F          # CString::CString(const CString&)
EXE_FREE = 0x7FCC1A          # CString::Free
EXE_INSERT6 = 0x4C66F0       # inner 6-arg InsertEntryAfter

TIME = 0x12345678
NCHAR = 5
INDEX = 3
NTYPE = 0x11

SETS = {
    'set1-mid':        dict(ch=2),
    'set2-clamp-high': dict(ch=99),
    'set3-clamp-low':  dict(ch=-3),
}

CASE = {
    'name': 'CGameJournal::InsertEntryAfter',
    'short': 'CGameJournal-InsertEntryAfter',
    'exe': 0x4C6580,
    'ours': ('map', '?InsertEntryAfter@CGameJournal@@QAEHVCString@@II@Z'),
    'convention': 'thiscall',
    'this_class': 'CGameJournal',
    'this_size': 0x18,
    'members': (),
    'field_mapped': False,
    'returns': 'u32',            # BOOL in eax
    'vptr_norm': True,
    'extra': {
        'chitin_orig': EXE_CHITIN,
        'chitin_ours': ('map', '?g_pBaldurChitin@@3PAVCBaldurChitin@@A'),
        'insert6_orig': EXE_INSERT6,
        'insert6_ours': ('map',
                         '?InsertEntryAfter@CGameJournal@@'
                         'QAEHVCString@@IHHEG@Z'),
        'copy_orig': EXE_COPY,
        'copy_ours': ('map', '??0CString@@QAE@ABV0@@Z'),
        'gch_orig': EXE_GCC,
        'gch_ours': ('map', '?GetCharactersControlled@CInfGame@@QAEEXZ'),
        # exe-only: inlined chapter chain + param Free
        'gv': EXE_GV,
        'find': EXE_FINDKEY,
        'strf': EXE_FREE,
        # ours-only: getter calls + param dtor
        'gog': ('map', '?GetObjectGame@CBaldurChitin@@QAEPAVCInfGame@@XZ'),
        'gcc': ('map', '?GetCurrentChapter@CInfGame@@QAEHXZ'),
        'gw': ('map', '?GetWorldTimer@CInfGame@@QAEPAVCTimerWorld@@XZ'),
        'odt': ('map', '??1CString@@QAE@XZ'),
    },
}


def build(side, inp, pe, addrs, ctx):
    from pathlib import Path

    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    this = blk_alloc(CASE['this_size'])
    cells = {k: blk_alloc(4) for k in ('strText', 'nEntry', 'nType')}
    src = blk_alloc(0x14)        # minimal CStringData: hdr + 4 chars
    m = Machine(side, pe, addrs[side], 'thiscall', this,
                CASE['this_size'],
                [(k, cells[k], 4, 'val')
                 for k in ('strText', 'nEntry', 'nType')])
    m.set_arg('strText', 0, struct.pack('<I', src))
    m.set_arg('nEntry', 0, struct.pack('<I', INDEX))
    m.set_arg('nType', 0, struct.pack('<I', NTYPE))
    w = m.uc.mem_write
    w(src, struct.pack('<iii', 1, 0, 4) + b'Text')

    chitin = blk_alloc(0x1D00)
    w(addrs['chitin_' + side], struct.pack('<I', chitin))

    if side == 'orig':
        game = blk_alloc(0x1B80)
        w(chitin + EXE_MPOBJECTGAME, struct.pack('<I', game))
        w(game + EXE_WORLDTIME, struct.pack('<I', TIME))
        vars_fx = blk_alloc(4)
        vt_fx = blk_alloc(8)
        pvar = blk_alloc(0x30)
        w(vars_fx, struct.pack('<I', vt_fx))
        w(vt_fx + 4, struct.pack('<I', addrs['find']))
        w(pvar + EXE_INTVALUE, struct.pack('<i', inp['ch']))
    else:
        import layout
        pdb = Path(pe.path).with_suffix('.pdb')
        mpog = layout.our_offsets(pdb, 'CBaldurChitin')['m_pObjectGame'][0]
        gt = layout.our_offsets(pdb, 'CTimerWorld')['m_gameTime'][0]
        game = blk_alloc(0x10)
        w(chitin + mpog, struct.pack('<I', game))
        timer = blk_alloc(0x10)
        w(timer + gt, struct.pack('<I', TIME))

    # visible pin: inner 6-arg call, receiver + args compared
    # (nCharacter low-byte only -- exe round-trips al through a stack
    # byte slot and reads back the full dword with stale upper bytes)
    m.add_stub({'name': 'insert6', 'kind': 'code',
                'addr': addrs['insert6_' + side], 'conv': 'thiscall',
                'nargs': 6, 'pop': 0x18,
                'arg_masks': [None, 0, None, None, None, 1, None],
                'default': {'ret': 1}})
    # both sides hit it, but counts differ (exe 5x copy per branch vs
    # ours 1x) -> invisible
    m.add_stub({'name': 'CString::copy-ctor', 'kind': 'code',
                'addr': addrs['copy_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, 0],
                'action': 'free', 'inline_ok': True})
    # GetCharactersControlled: real call both sides, BYTE al
    m.add_stub({'name': 'gch', 'kind': 'code',
                'addr': addrs['gch_' + side], 'conv': 'thiscall',
                'nargs': 0, 'pop': 0, 'arg_masks': [0],
                'default': {'ret': NCHAR}, 'inline_ok': True})
    # teardown / call-surface drift, invisible
    if side == 'orig':
        m.add_stub({'name': 'gv', 'kind': 'code', 'addr': addrs['gv'],
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'arg_masks': [0],
                    'default': {'ret': vars_fx}, 'inline_ok': True})
        m.add_stub({'name': 'find', 'kind': 'code', 'addr': addrs['find'],
                    'conv': 'thiscall', 'nargs': 1, 'pop': 4,
                    'arg_masks': [0, 0],
                    'default': {'ret': pvar}, 'inline_ok': True})
        m.add_stub({'name': 'strf', 'kind': 'code', 'addr': addrs['strf'],
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'action': 'free', 'inline_ok': True})
    else:
        for nm, ret in (('gog', game), ('gcc', inp['ch'] & 0xffffffff),
                        ('gw', timer)):
            m.add_stub({'name': nm, 'kind': 'code', 'addr': addrs[nm],
                        'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                        'arg_masks': [0],
                        'default': {'ret': ret}, 'inline_ok': True})
        m.add_stub({'name': 'odt', 'kind': 'code', 'addr': addrs['odt'],
                    'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                    'action': 'free', 'inline_ok': True})
    return m
