"""0x5860F0 IcewindMisc::sub_5860F0(CGameSprite*, CGameEffect*) -- damage
resistance mod (static, cdecl).

void sub_5860F0(CGameSprite* pSprite, CGameEffect* pEffect)

exe 0x5860F0: gate `cmp [eff+0xC],0xC` (CGAMEEFFECT_DAMAGE,
src/CGameEffect.h:27) at 0x5860F5; then the arm selector loads m_dwFlags
[eff+0x1C] at 0x5860FF and MASKS IT TO ITS HIGH WORD -- 0x586102 `shr
eax,0x10` / 0x586105 `shl eax,0x10` -- before the unsigned compare chain
0x586108-0x5861CD.  Each arm reads ONE signed short straight out of the
sprite: Fire +0xA30 (0x586174-8), Cold +0xA32 (0x586134-8), Electricity
+0xA34 (0x586154-8), Acid +0xA36 (0x586144-8), Magic +0xA38
(0x5861D4-8), Poison +0xA3A (0x586181-5), Slashing +0xA3C (0x5861B9-BD),
Piercing +0xA3E (0x5861AC-B0), Crushing +0xA40 (0x5861E1-5); masked 0x0 /
0x4000000 / 0x8000000 all fall to the Crushing read (0x58611C /
0x586195 / 0x5861CB).  Tail 0x5861EC: zero stat -> leave (je 0x586219);
else ecx = [eff+0x38] diceSize * [eff+0x34] numDice (imul 0x5861F3),
`shr ecx,1` (0x5861FB), + m_effectAmount [eff+0x18] (esi, 0x5861FD),
* stat (imul 0x5861FF), SIGNED /100 by magic 0x51EB851F (imul 0x586207),
`sar edx,5` + `shr eax,0x1F` fixup (0x586209-0x586211), + esi, store
[eff+0x18] (0x586215).

TWO FINDINGS fixed in ours (src/IcewindMisc.cpp, both cite the exe):
1. ours switched on the FULL 32-bit m_dwFlags -- any nonzero low word
   (bits 0-15) made every compare miss -> no mod applied, where the exe
   ignores the low word and still fires the arm.  Fixed to
   `switch (pEffect->m_dwFlags & 0xFFFF0000u)`.
2. ours' tail divided UNSIGNED (`mul ecx; shr edx,5`, ours 0x86dcde-0x86dcе0)
   because m_numDice * m_diceSize is unsigned in ours; the exe divides
   SIGNED (magic imul + sar + shr fixup above), so a negative stat mod
   wrapped garbage into m_effectAmount in ours instead of subtracting.
   Fixed by casting the product to int before the /100 (the intermediate
   bit patterns were already identical -- low 32 bits of the multiply and
   the unsigned shr ecx,1 /2 agree).

OURS: same structure (src/IcewindMisc.cpp:978).  Ours reads the same
CGameEffect offsets (0xC/0x18/0x1C/0x34/0x38, read straight from ours
disasm 0x86dba6-0x86dc40; the header comments are stale).  Ours resolves
the stat reads through a REAL out-of-line call GetDerivedStats
(?GetDerivedStats@CGameSprite@@QAEPAVCDerivedStats@@XZ, ours 0x5c3390
via ILT 0x41e68c) -- the exe inlines them -- so ours-side stub
GetDerivedStats returns the STATS block (inline_ok=True: the exe never
calls it, so it stays out of calls_eq); arg registers are not compared.
STATS +0x110..+0x120 word offsets = exe sprite +0xA30..+0xA40 (constant
+0xA20), read as movzx word + cwde = the exe's movsx.

Fixtures: SPRITE 0x1000 / EFFECT 0x100 / STATS 0x400 in identical
allocation order; effect fields planted with the SAME literals both
sides; the nine stats planted POST-CONSTRUCTION (invisible to the state
compare, which replays run-time writes onto the at-construction
snapshots) and all NINE DISTINCT so a wrong or missed arm selection
surfaces as a wrong m_effectAmount, not silence.  No stub calls on the
exe side at all (fully inlined); the only run-time write either side is
the tail store eff+0x18.

Sets cover: every arm with its own distinct stat (9), the three shared
Crushing masks, the doubled Piercing/Magic masks, unknown masked values
no-op (two high bits set; bit 30), the TWO regression sets for the
findings (low word riding a real type bit -> Acid; low word only ->
Crushing), negative stat mod (exe 200 + (-50*206)/100 = 97), zero stat
no-op, non-damage effect id no-op, and truncation parity
(33*(10+2)/100 -> +3).

No ours-side address literals; ours' GetDerivedStats resolves via map
symbol; exe image constants (stat offsets 0xA30..) are exe-side literals
(allowed).
"""
import struct

CASE = {
    'name': 'IcewindMisc::sub_5860F0', 'short': 'DamageMod',
    'exe': 0x5860F0,
    'ours': ('map', '?sub_5860F0@IcewindMisc@@SAXPAVCGameSprite@@'
                    'PAVCGameEffect@@@Z'),
    'convention': 'cdecl', 'this_class': None, 'this_size': 0,
    'members': (), 'field_mapped': False,
    'returns': 'void', 'vptr_norm': True,
    'extra': {
        'getstats_ours': ('map',
                          '?GetDerivedStats@CGameSprite@@QAEPAVCDerivedStats@@XZ'),
    },
}

# fire, cold, elec, acid, magic, poison, slash, pierce, crush -- all
# distinct so arm selection is pinned by the resulting m_effectAmount
W = dict(id=0xC, flags=0x80000, amt=200, ndice=2, dsize=6,
         mods=[11, 22, 33, 44, 55, 66, 77, 88, 99])
SETS = {
    'fire': W,
    'cold': dict(W, flags=0x20000),
    'elec': dict(W, flags=0x40000),
    'acid': dict(W, flags=0x10000),
    'magic': dict(W, flags=0x400000),
    'poison': dict(W, flags=0x200000),
    'slash': dict(W, flags=0x1000000),
    'pierce': dict(W, flags=0x100000),
    'crush-zero': dict(W, flags=0x0),
    'crush-4000000': dict(W, flags=0x4000000),
    'crush-8000000': dict(W, flags=0x8000000),
    'pierce-2000000': dict(W, flags=0x2000000),
    'magic-10000000': dict(W, flags=0x10000000),
    'unknown-two-bits': dict(W, flags=0x30000),
    'unknown-bit30': dict(W, flags=0x40000000),
    # finding 1 regressions: low word must not block the arm
    'lowword-with-type': dict(W, flags=0x10005),
    'lowword-only': dict(W, flags=0x5),
    # finding 2 regression: negative mod subtracts (200 + (-50*206)/100)
    'negative-mod': dict(W, flags=0x1000000,
                         mods=[11, 22, 33, 44, 55, 66, -50, 88, 99]),
    'zero-stat': dict(W, mods=[0, 22, 33, 44, 55, 66, 77, 88, 99]),
    'non-damage-id': dict(W, id=0x42),
    'truncation-parity': dict(W, amt=10, ndice=1, dsize=4,
                              mods=[33, 22, 33, 44, 55, 66, 77, 88, 99]),
}

# exe sprite +0xA30.. / ours STATS +0x110.. (constant +0xA20), word each
EXE_STAT_OFFS = [0xA30, 0xA32, 0xA34, 0xA36, 0xA38, 0xA3A, 0xA3C, 0xA3E,
                 0xA40]
OURS_STAT_OFFS = [0x110, 0x112, 0x114, 0x116, 0x118, 0x11A, 0x11C, 0x11E,
                  0x120]


def build(side, inp, pe, addrs, ctx):
    from machine import BLK_LO, BLK_PTR, Machine, blk_alloc

    BLK_PTR[0] = BLK_LO
    pack = struct.pack
    pack_into = struct.pack_into
    a = lambda n: addrs[n + '_ours']

    # identical allocation order both sides so pointers stay cross-side
    # stable; SPRITE/STATS are read-only to the emulated code
    SPRITE = blk_alloc(0x1000)
    EFF = blk_alloc(0x100)
    STATS = blk_alloc(0x400)

    m = Machine(side, pe, addrs[side], CASE['convention'], 0, 0,
                [('sprite', SPRITE, 0x1000, 'ref'),
                 ('effect', EFF, 0x100, 'ref')])

    # CGameEffect fields -- SAME literals both sides (offsets read from
    # ours disasm 0x86dba6-0x86dc40 == exe 0x5860F5-0x5861F8)
    m.uc.mem_write(EFF + 0x0C, pack('<I', inp['id']))
    m.uc.mem_write(EFF + 0x18, pack('<I', inp['amt']))
    m.uc.mem_write(EFF + 0x1C, pack('<I', inp['flags']))
    m.uc.mem_write(EFF + 0x34, pack('<I', inp['ndice']))
    m.uc.mem_write(EFF + 0x38, pack('<I', inp['dsize']))

    # nine stats, post-construction, distinct values; exe reads them from
    # the sprite, ours from the GetDerivedStats() return block
    for i, v in enumerate(inp['mods']):
        m.uc.mem_write(SPRITE + EXE_STAT_OFFS[i], pack('<h', v))
        m.uc.mem_write(STATS + OURS_STAT_OFFS[i], pack('<h', v))

    # ours-only stub: exe inlines the stat reads, ours calls the real
    # out-of-line getter -- inline_ok keeps it out of calls_eq
    m.add_stub({'name': 'GetDerivedStats', 'kind': 'code', 'addr': a('getstats'),
                'conv': 'thiscall', 'nargs': 0, 'pop': 0,
                'inline_ok': True, 'rets': [STATS]})
    return m
