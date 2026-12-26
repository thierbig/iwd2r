"""0x585D50 IcewindMisc::GetSneakAttackRolls(CGameSprite*) -> INT [static].

Sneak-attack dice per level (end 0x585DA0, cdecl, 1 stack arg, returns
eax).  exe decode (0x585d50-0x585d79):
  mov esi,[esp+8]; mov eax,[esi]; mov ecx,esi; call [eax+0x10]
    -- VIRTUAL CGameObject::GetAIType() (slot +0x10, returns
    const CAIObjectType&), 0x585d59
  mov ecx,[eax+0x18]; test ch,1; je 0x585d7a
    -- m_nClassMask dword at CAIObjectType+0x18, CLASSMASK_ROGUE bit
    (0x100) via the high byte (0x585d5c-0x585d62); clear ->
    xor eax,eax / pop esi / ret (0x585d7a)
  push 9                          -- CAIOBJECTTYPE_C_ROGUE (0x585d64)
  lea ecx,[esi+0x920]             -- GetDerivedStats() INLINED: exe
    computes the embedded CDerivedStats address directly (0x585d66)
  call 0x447990                   -- CDerivedStats::GetClassLevel
    (thiscall, ret 4) (0x585d6c)
  dec eax; cdq; sub eax,edx; sar eax,1; inc eax; pop esi; ret
    -- signed (level-1)/2+1, truncate-toward-zero division
    (0x585d71-0x585d79).
Matches ours (src/IcewindMisc.cpp): same virtual GetAIType read of
m_nClassMask & CLASSMASK_ROGUE (both constants pinned by static_assert,
CAIObjectType+0x18 / CGameSprite+0x920), CAIOBJECTTYPE_C_ROGUE 9
(src/CAIObjectType.h), and the identical signed (x-1)/2+1 epilogue.

Stub doctrine: GetAIType is a SHARED VSTUB reached through a planted
fake sprite vtable slot +0x10 on both images (c405e00 pattern); the
stub returns the CAIObjectType fixture whose +0x18 mask dword drives
the branch.  GetClassLevel is a same-named stub on both sides (exe
0x447990 / ours ('map', ...), thiscall nargs 1 pop 4, arg_masks
[0, None]: receiver masked, the class arg COMPARED -- both sides push
9), default ret = the per-set level.  GetDerivedStats is NOT stubbed:
exe inlines lea [esi+0x920] while ours executes its real one-line leaf
(`return &m_derivedStats;`, unwatched native, c405e00 "ours real
accessors" precedent); the sprite blob pointer is padded per side so
ours' pobj+m_derivedStats lands on the exe's absolute sprite+0x920 and
the GetClassLevel receiver would still record identically even if the
receiver were compared (it is masked, so a future layout drift can not
rot the fixture).  Compared surface: branch on the mask bit + the
pushed class constant + the returned (level-1)/2+1 value.
"""

import struct

CASE = {
    'name': 'IcewindMisc::GetSneakAttackRolls',
    'short': 'GetSneakAttackRolls',
    'exe': 0x585D50,
    'ours': ('map', '?GetSneakAttackRolls@IcewindMisc@@SAHPAVCGameSprite@@@Z'),
    'convention': 'cdecl',
    'this_class': None,
    'this_size': 0x930,         # pSprite blob (needs embedded +0x920 stats)
    'members': (),
    'field_mapped': False,
    'returns': 'u32',           # INT return, eax compared
    'vptr_norm': False,
    'extra': {
        'gcl_orig': 0x447990,
        'gcl_ours': ('map', '?GetClassLevel@CDerivedStats@@QAEIH@Z'),
    },
}

_DS_EXE = 0x920               # exe inline lea [esi+0x920]
_MASK_OFF = 0x18              # CAIObjectType m_nClassMask (pinned both)


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, STUB_PAGE, Machine, blk_alloc
    BLK_PTR[0] = BLK_LO
    pack = struct.pack

    sprite = blk_alloc(0x930)       # pSprite blob, stats at +0x920
    sprvt = blk_alloc(0x40)         # fake CGameSprite vtable
    aiobj = blk_alloc(0x20)         # CAIObjectType fixture
    argcell = blk_alloc(4)
    aiv = STUB_PAGE + 0x100         # shared GetAIType vstub

    ds_off = _DS_EXE
    if side == 'ours':
        import layout
        from pathlib import Path
        pdb = Path(pe.path).with_suffix('.pdb')
        ds_off = (layout.our_offsets(pdb, 'CGameSprite')
                  ['m_derivedStats'][0])
    pobj = sprite + (_DS_EXE - ds_off)   # stats land at sprite+0x920

    m = Machine(side, pe, addrs[side], 'cdecl', sprite, 0x930,
                [('pSprite', argcell, 4, 'val')])
    m.uc.mem_write(argcell, pack('<I', pobj))
    m.uc.mem_write(aiobj + _MASK_OFF, pack('<I', inp['mask'] & 0xFFFFFFFF))
    m.uc.mem_write(sprvt + 0x10, pack('<I', aiv))   # GetAIType slot
    m.uc.mem_write(pobj, pack('<I', sprvt))          # sprite vptr

    m.add_stub({'name': 'CGameObject::GetAIType', 'kind': 'code',
                'addr': aiv, 'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'arg_masks': [0], 'default': {'ret': aiobj}})
    m.add_stub({'name': 'CDerivedStats::GetClassLevel', 'kind': 'code',
                'addr': addrs['gcl_' + side], 'conv': 'thiscall',
                'nargs': 1, 'pop': 4, 'arg_masks': [0, None],
                'default': {'ret': inp['lvl']}})
    return m


_BASE = dict(mask=0x100, lvl=0)

SETS = {k: dict(_BASE, **v) for k, v in {
    # CLASSMASK_ROGUE clear: straight 0, GetClassLevel never called
    # (per-set lvl proves it is not consumed on this arm).
    's1-not-rogue':      dict(mask=0x00000000, lvl=42),
    # other class bits set, rogue bit still clear -> 0.
    's2-not-rogue-othr': dict(mask=0x0000FEFF, lvl=3),
    # rogue: (lvl-1)/2+1 signed -- lvl 0 -> (-1)/2+1 == 0+1 == 1.
    's3-rogue-lvl0':     dict(mask=0x00000100, lvl=0),
    's4-rogue-lvl1':     dict(mask=0x00000100, lvl=1),   # -> 1
    's5-rogue-lvl3':     dict(mask=0x00000100, lvl=3),   # -> 2
    's6-rogue-lvl10':    dict(mask=0x00000100, lvl=10),  # -> 5
    # full-range level: 0x7FFFFFFF -> 0x40000000.
    's7-rogue-max':      dict(mask=0x00000100, lvl=0x7FFFFFFF),
    # rogue bit among other class bits (byte1 + byte2).
    's8-rogue-multibit': dict(mask=0x00010100, lvl=4),   # -> 2
}.items()}
