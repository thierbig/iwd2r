"""Compare two saved games file by file, as data.

Usage: python3 -I tools/savediff.py [--scope all|cre] SAVE_A SAVE_B

A save folder (mpsave/NNNNNNNNN-Name) holds the game file ICEWIND2.GAM,
the areas the party has seen in ICEWIND2.SAV, the world map WORLDMAP.WMP
and bitmaps. Two engines that saved the same game should write the same
data: replay crossload (tools/oracle.py) compares the save each engine made
with this before it loads them, so a field both our saver and our loader
get wrong, which the loaded states cannot show, still shows here.

- ICEWIND2.GAM byte by byte, ICEWIND2.SAV's entries decompressed (SAV
  V1.0, a list of (name length, name, uncompressed size, compressed size,
  zlib data)) byte by byte, an area (.ARE, V9.1) also by its parts
  (are_summary): the counts of entrances, regions, containers, vertices and
  doors, each region's vertex count, and each door's vertex counts and
  bounding boxes; WORLDMAP.WMP byte by byte.
- The bytes the original writes from memory it never set are masked
  (zeroed on both sides) first, each by the field that holds them
  (gam_masks, are_masks). The list holds what the saves seen so far show;
  it will grow as the saves cover more of the game.
- The CRE/sprite records inside ICEWIND2.GAM are also compared on their own
  (cre_sections): the CSavedGamePartyCreature entries (CGameSprite::Marshal
  0x70BEE0 / Unmarshal 0x70C600, 0x340 bytes each, named by field) and the
  embedded CRE V2.2 blocks their m_creatureOffset/m_creatureSize point at
  (CGameSprite::Marshal 0x70B2F0, named by header/offsets/spell/equipment/
  item/effect region).  --scope cre compares only those records and ignores
  the other save files and the GAM bytes outside them.
- The bitmaps (ICEWIND2.BMP, the screen shot, and PORTRT<n>.BMP) are what
  the renderer drew, not game state, and are not compared.

compare_saves returns (report lines, the number of files that differ); the
command prints the lines and exits 1 when any differs. Standard library
only.
"""

import os
import struct
import sys
import zlib

GAM = 'ICEWIND2.GAM'
SAV = 'ICEWIND2.SAV'
WMP = 'WORLDMAP.WMP'
SAV_SIGNATURE = b'SAV V1.0'
# A run of differing bytes ends after this many equal ones.
RUN_GAP = 4
RUNS_SHOWN = 8


class SaveError(Exception):
    pass


def read_sav(data):
    """{entry name: decompressed bytes} of a SAV V1.0 file's data."""
    if data[:8] != SAV_SIGNATURE:
        raise SaveError('not a SAV V1.0 file')
    pos, out = 8, {}
    try:
        while pos < len(data):
            n, = struct.unpack_from('<I', data, pos)
            pos += 4
            name = data[pos:pos + n].rstrip(b'\0').decode('latin-1')
            pos += n
            size, packed = struct.unpack_from('<II', data, pos)
            pos += 8
            raw = zlib.decompress(data[pos:pos + packed])
            pos += packed
            if len(raw) != size:
                raise SaveError('%s: %d bytes, the header says %d'
                                % (name, len(raw), size))
            out[name] = raw
    except (struct.error, zlib.error) as e:
        raise SaveError('truncated or corrupt at %d: %s' % (pos, e))
    return out


# The game file (GAM V2.2): the party's and the other creatures' tables,
# their (offset, count) at 0x20 and 0x30, entries of 0x340 bytes
# (CSavedGamePartyCreature).
GAM_PARTY_TABLE = 0x20
GAM_NPC_TABLE = 0x30
GAM_ENTRY_SIZE = 0x340
# CSavedGamePartyCreature::field_25E, a 32-byte name (a path fragment in the
# original's saves): the original copies it whole with the stack bytes
# after its NUL, ours writes zeros there.
GAM_ENTRY_NAME = (0x25E, 32)
# The area (ARE V9.1): its WED resref at 0x08 holds stack bytes after the
# NUL in the original's saves.
ARE_WED = (0x08, 8)
# A region (0xC4 bytes, from the offset at 0x6C, count at 0x6A): +0x88-0x8F
# (field_88, field_8C) are set only with flag 0x200 (the travel regions:
# CGameTrigger's constructor, 0x4CD07B-0x4CD095, reads them then), but
# Marshal writes them either way (0x4D020A-0x4D0222): without the flag the
# original's are whatever its memory held.
ARE_REGION_SIZE = 0xC4
ARE_REGION_FLAGS = 0x60
ARE_REGION_SET = 0x200
ARE_REGION_UNSET = (0x88, 8)


def after_nul(data, start, size):
    """[(first, end)]: the bytes of the string at start after its NUL."""
    field = data[start:start + size]
    nul = field.find(b'\0')
    if nul < 0 or nul + 1 >= len(field):
        return []
    return [(start + nul + 1, start + len(field))]


def gam_masks(data):
    """[(first, end)] of a game file's bytes the original leaves unset."""
    out = []
    for table in (GAM_PARTY_TABLE, GAM_NPC_TABLE):
        try:
            offset, count = struct.unpack_from('<II', data, table)
        except struct.error:
            return out
        for i in range(min(count, 1000)):
            entry = offset + i * GAM_ENTRY_SIZE
            if entry + GAM_ENTRY_SIZE > len(data):
                break
            out += after_nul(data, entry + GAM_ENTRY_NAME[0],
                             GAM_ENTRY_NAME[1])
    return out


def are_masks(data):
    """[(first, end)] of an area file's bytes the original leaves unset."""
    out = after_nul(data, *ARE_WED)
    try:
        count, = struct.unpack_from('<H', data, 0x6A)
        offset, = struct.unpack_from('<I', data, 0x6C)
        for i in range(count):
            region = offset + i * ARE_REGION_SIZE
            flags, = struct.unpack_from('<I', data,
                                        region + ARE_REGION_FLAGS)
            if flags & ARE_REGION_SET == 0:
                first = region + ARE_REGION_UNSET[0]
                out.append((first, first + ARE_REGION_UNSET[1]))
    except struct.error:
        pass
    return out


def masked(data, masks):
    """data with the masks' bytes zeroed (masks: [(first, end)])."""
    out = bytearray(data)
    for first, end in masks:
        end = min(end, len(out))
        if first < end:
            out[first:end] = bytes(end - first)
    return bytes(out)


def mask_pair(a, b, masks_of):
    """a and b, each with the bytes either one leaves unset zeroed, and
    the number of bytes masked."""
    masks = masks_of(a) + masks_of(b)
    return masked(a, masks), masked(b, masks), \
        len(set(i for first, end in masks for i in range(first, end)))


def byte_runs(a, b, gap=RUN_GAP):
    """[(first, last)] of the runs of differing bytes in a and b, over
    their common length (a run ends after gap equal bytes)."""
    runs = []
    for i in range(min(len(a), len(b))):
        if a[i] != b[i]:
            if runs and i <= runs[-1][1] + gap:
                runs[-1][1] = i
            else:
                runs.append([i, i])
    return [tuple(r) for r in runs]


# The game file's sprite records (CSavedGamePartyCreature, 0x340 bytes) and
# the CRE V2.2 block they point at (CGameSprite::Marshal 0x70B2F0, through
# 0x70BEE0).  The record fields are FileFormat.h's class layout; the CRE
# regions are FileFormat.h's CCreatureFileHeader (at +0x008) and
# CCreatureFileOffsets (at +0x384), then the lists those offsets name.
GAM_SIGNATURE = b'GAMEV2.2'
CRE_SIGNATURE = b'CRE V2.2'
CRE_HEADER_OFFSET = 0x008
CRE_OFFSETS_OFFSET = 0x384

# (name, offset, struct format, count); 'raw' is a byte string of count.
SPRITE_FIELDS = [
    ('m_wFlags', 0x0000, 'H', 1),
    ('m_portraitId', 0x0002, 'H', 1),
    ('m_creatureOffset', 0x0004, 'I', 1),
    ('m_creatureSize', 0x0008, 'I', 1),
    ('m_creatureResRef', 0x000C, 'raw', 8),
    ('m_creatureFacing', 0x0014, 'I', 1),
    ('m_areaName', 0x0018, 'raw', 8),
    ('m_posX', 0x0020, 'H', 1),
    ('m_posY', 0x0022, 'H', 1),
    ('m_posViewX', 0x0024, 'H', 1),
    ('m_posViewY', 0x0026, 'H', 1),
    ('m_nModalState', 0x0028, 'H', 1),
    ('m_nHappiness', 0x002A, 'h', 1),
    ('m_nNumberOfTimesInteractedWith', 0x002C, 'i', 24),
    ('m_quickWeaponsItemNum', 0x008C, 'h', 8),
    ('m_quickWeaponsAbilityNum', 0x009C, 'h', 8),
    ('m_quickSpellsSpellId', 0x00AC, 'raw', 72),
    ('m_quickSpellsClass', 0x00F4, 'B', 9),
    ('m_quickItemsItemNum', 0x00FE, 'h', 3),
    ('m_quickItemsAbilityNum', 0x0104, 'h', 3),
    ('m_quickInnatesSpellId', 0x010A, 'raw', 72),
    ('m_quickSongsSpellId', 0x0152, 'raw', 72),
    ('field_19A', 0x019A, 'i', 9),
    ('m_name', 0x01BE, 'raw', 32),
    ('m_nNumberOfTimesTalkedTo', 0x01DE, 'i', 1),
    ('m_strStrongestKillName', 0x01E2, 'I', 1),
    ('m_nStrongestKillXPValue', 0x01E6, 'I', 1),
    ('m_nPreviousTimeWithParty', 0x01EA, 'I', 1),
    ('m_nJoinPartyTime', 0x01EE, 'I', 1),
    ('m_bWithParty', 0x01F2, 'i', 1),
    ('m_nChapterKillsXPValue', 0x01F6, 'I', 1),
    ('m_nChapterKillsNumber', 0x01FA, 'I', 1),
    ('m_nGameKillsXPValue', 0x01FE, 'I', 1),
    ('m_nGameKillsNumber', 0x0202, 'I', 1),
    ('m_lSpellStatsName', 0x0206, 'raw', 32),
    ('m_lSpellStatsCount', 0x0226, 'h', 4),
    ('m_lWeaponStatsName', 0x022E, 'raw', 32),
    ('m_lWeaponStatsCount', 0x024E, 'h', 4),
    ('m_secondarySounds', 0x0256, 'raw', 8),
    ('field_25E', 0x025E, 'raw', 32),
    ('m_nLastSpellbookClassIndex', 0x027E, 'B', 1),
    ('m_nLastSpellbookSpellLevel', 0x027F, 'B', 1),
    ('field_280', 0x0280, 'B', 9),
    ('m_nWeaponSet', 0x0289, 'B', 1),
    ('field_28A', 0x028A, 'i', 5),
    ('field_29E', 0x029E, 'B', 9),
    ('field_2A7', 0x02A7, 'B', 8),
    ('m_nLastSong', 0x02AF, 'B', 1),
    ('field_2B0', 0x02B0, 'raw', 144),
]

# (name, offset in CCreatureFileHeader, size)
CRE_HEADER_FIELDS = [
    ('m_name', 0x000, 4), ('m_apparentName', 0x004, 4),
    ('m_flags', 0x008, 4), ('m_xpValue', 0x00C, 4),
    ('m_xp', 0x010, 4), ('m_gold', 0x014, 4),
    ('m_generalState', 0x018, 4), ('m_hitPoints', 0x01C, 2),
    ('m_maxHitPointsBase', 0x01E, 2), ('m_animationType', 0x020, 2),
    ('field_22', 0x022, 2), ('m_colors', 0x024, 7),
    ('m_effectVersion', 0x02B, 1), ('m_portraitSmall', 0x02C, 8),
    ('m_portraitLarge', 0x034, 8), ('m_reputation', 0x03C, 1),
    ('field_3D', 0x03D, 1), ('field_3E', 0x03E, 2),
    ('m_armorClassCrushingAdjustment', 0x040, 2),
    ('m_armorClassMissileAdjustment', 0x042, 2),
    ('m_armorClassPiercingAdjustment', 0x044, 2),
    ('m_armorClassSlashingAdjustment', 0x046, 2),
    ('m_attackBase', 0x048, 1),
    ('m_numberOfAttacksBase', 0x049, 1),
    ('m_saveVSFortitudeBase', 0x04A, 1),
    ('m_saveVSReflexBase', 0x04B, 1),
    ('m_saveVSWillBase', 0x04C, 1),
    ('m_resistFireBase', 0x04D, 1),
    ('m_resistColdBase', 0x04E, 1),
    ('m_resistElectricityBase', 0x04F, 1),
    ('m_resistAcidBase', 0x050, 1),
    ('m_resistMagicBase', 0x051, 1),
    ('m_resistMagicFireBase', 0x052, 1),
    ('m_resistMagicColdBase', 0x053, 1),
    ('m_resistSlashingBase', 0x054, 1),
    ('m_resistCrushingBase', 0x055, 1),
    ('m_resistPiercingBase', 0x056, 1),
    ('m_resistMissileBase', 0x057, 1),
    ('m_resistMagicDamageBase', 0x058, 1),
    ('field_59', 0x059, 1), ('field_5A', 0x05A, 1),
    ('field_5B', 0x05B, 1), ('field_5C', 0x05C, 1),
    ('m_fatigue', 0x05D, 1), ('m_intoxication', 0x05E, 1),
    ('m_luckBase', 0x05F, 1), ('m_turnUndeadLevel', 0x060, 1),
    ('field_60', 0x061, 33), ('m_characterLevel', 0x082, 1),
    ('m_classLevels', 0x083, 11), ('field_8E', 0x08E, 22),
    ('m_speech', 0x0A4, 252), ('m_biography', 0x1A0, 4),
    ('m_scriptTeam', 0x1A4, 8), ('m_scriptSpecial1', 0x1AC, 8),
    ('field_1B4', 0x1B4, 4), ('m_feats', 0x1B8, 12),
    ('field_1C4', 0x1C4, 12),
    ('m_featBow', 0x1D0, 1), ('m_featCrossbow', 0x1D1, 1),
    ('m_featMissile', 0x1D2, 1), ('m_featAxe', 0x1D3, 1),
    ('m_featMace', 0x1D4, 1), ('m_featFlail', 0x1D5, 1),
    ('m_featPolearm', 0x1D6, 1), ('m_featHammer', 0x1D7, 1),
    ('m_featQuarterStaff', 0x1D8, 1), ('m_featGreatSword', 0x1D9, 1),
    ('m_featLargeSword', 0x1DA, 1), ('m_featSmallBlade', 0x1DB, 1),
    ('m_featToughness', 0x1DC, 1), ('m_featArmoredArcana', 0x1DD, 1),
    ('m_featCleave', 0x1DE, 1), ('m_featArmorProficiency', 0x1DF, 1),
    ('m_featFocusEnchantment', 0x1E0, 1),
    ('m_featFocusEvocation', 0x1E1, 1),
    ('m_featFocusNecromancy', 0x1E2, 1),
    ('m_featFocusTransmutation', 0x1E3, 1),
    ('m_featSpellPenetration', 0x1E4, 1),
    ('m_featExtraRage', 0x1E5, 1),
    ('m_featExtraShapeshifting', 0x1E6, 1),
    ('m_featExtraSmiting', 0x1E7, 1),
    ('m_featExtraTurning', 0x1E8, 1),
    ('m_featBastardSword', 0x1E9, 1), ('field_1EA', 0x1EA, 38),
    ('m_skills', 0x210, 64), ('field_250', 0x250, 1),
    ('field_251', 0x251, 1), ('field_252', 0x252, 1),
    ('m_favoredEnemies', 0x253, 8), ('m_subrace', 0x25B, 1),
    ('field_25C', 0x25C, 1), ('m_sex', 0x25D, 1),
    ('m_STRBase', 0x25E, 1), ('m_INTBase', 0x25F, 1),
    ('m_WISBase', 0x260, 1), ('m_DEXBase', 0x261, 1),
    ('m_CONBase', 0x262, 1), ('m_CHRBase', 0x263, 1),
    ('m_morale', 0x264, 1), ('m_moraleBreak', 0x265, 1),
    ('m_moraleRecoveryTime', 0x266, 2),
    ('m_specialization', 0x268, 4), ('m_scriptOverRide', 0x26C, 8),
    ('m_scriptSpecial2', 0x274, 8), ('m_scriptCombat', 0x27C, 8),
    ('m_scriptSpecial3', 0x284, 8), ('m_scriptMovement', 0x28C, 8),
    ('field_294', 0x294, 1), ('field_295', 0x295, 77),
    ('field_2E2', 0x2E2, 1), ('field_2E3', 0x2E3, 1),
    ('field_2E4', 0x2E4, 2), ('field_2E6', 0x2E6, 2),
    ('field_2E8', 0x2E8, 1), ('field_2E9', 0x2E9, 1),
    ('field_2EA', 0x2EA, 6), ('field_2F0', 0x2F0, 7),
    ('field_2F7', 0x2F7, 1), ('field_2F8', 0x2F8, 1),
    ('field_2F9', 0x2F9, 1), ('m_fadeSpeed', 0x2FA, 1),
    ('field_2FB', 0x2FB, 1), ('field_2FC', 0x2FC, 1),
    ('field_2FD', 0x2FD, 2), ('field_2FF', 0x2FF, 1),
    ('field_300', 0x300, 124),
]

# (name, offset in CCreatureFileOffsets, size)
CRE_OFFSET_FIELDS = [
    ('m_enemyAlly', 0x000, 1), ('m_general', 0x001, 1),
    ('m_race', 0x002, 1), ('m_class', 0x003, 1),
    ('m_specifics', 0x004, 1), ('m_gender', 0x005, 1),
    ('m_specialCase', 0x006, 5), ('m_alignment', 0x00B, 1),
    ('m_instance', 0x00C, 4), ('m_name', 0x010, 32),
    ('m_avClass', 0x030, 1), ('field_31', 0x031, 1),
    ('m_classMask', 0x032, 4),
    ('m_spellListOffset', 0x036, 252),
    ('m_spellListCount', 0x132, 252),
    ('m_domainListOffset', 0x22E, 36),
    ('m_domainListCount', 0x252, 36),
    ('m_innateListOffset', 0x276, 4),
    ('m_innateListCount', 0x27A, 4),
    ('m_songListOffset', 0x27E, 4),
    ('m_songListCount', 0x282, 4),
    ('m_shapeListOffset', 0x286, 4),
    ('m_shapeListCount', 0x28A, 4),
    ('m_equipmentListOffset', 0x28E, 4),
    ('m_itemListOffset', 0x292, 4),
    ('m_itemListCount', 0x296, 4),
    ('m_effectListOffset', 0x29A, 4),
    ('m_effectListCount', 0x29E, 4),
    ('m_dialog', 0x2A2, 8),
]


def _printable(raw):
    """A 32-byte name/resref for the report."""
    return raw.split(b'\0', 1)[0].decode('latin-1', 'replace') or '-'


def gam_entries(data):
    """The sprite records of a GAM V2.2 file: {'table': 'party'|'global',
    'index', 'offset', 'name', 'creatureOffset', 'creatureSize'}; None for
    a file that is not a GAM V2.2 (too short or bad signature)."""
    if len(data) < 0x38 or data[:8] != GAM_SIGNATURE:
        return None
    out = []
    for table, label in ((GAM_PARTY_TABLE, 'party'),
                         (GAM_NPC_TABLE, 'global')):
        try:
            offset, count = struct.unpack_from('<II', data, table)
        except struct.error:
            return None
        for i in range(min(count, 1000)):
            entry = offset + i * GAM_ENTRY_SIZE
            if entry + GAM_ENTRY_SIZE > len(data):
                break
            cre_offset, cre_size = struct.unpack_from('<II', data,
                                                       entry + 0x04)
            name = _printable(data[entry + 0x1BE:entry + 0x1BE + 32])
            if name == '-':
                name = _printable(data[entry + 0x0C:entry + 0x0C + 8])
            out.append({'table': label, 'index': i, 'offset': entry,
                        'name': name, 'creatureOffset': cre_offset,
                        'creatureSize': cre_size})
    return out


def sprite_field_diffs(entry_a, entry_b):
    """The named field differences of two 0x340-byte sprite records."""
    lines = []
    for name, offset, kind, count in SPRITE_FIELDS:
        if kind == 'raw':
            a = entry_a[offset:offset + count]
            b = entry_b[offset:offset + count]
            if a != b:
                lines.append('%s (+0x%04X): %r / %r' % (name, offset,
                                                        a, b))
            continue
        fmt = '<%d%s' % (count, kind)
        a = struct.unpack_from(fmt, entry_a, offset)
        b = struct.unpack_from(fmt, entry_b, offset)
        if a == b:
            continue
        if count == 1:
            lines.append('%s (+0x%04X): %d / %d' % (name, offset, a[0],
                                                    b[0]))
        else:
            for i, (x, y) in enumerate(zip(a, b)):
                if x != y:
                    lines.append('%s[%d] (+0x%04X): %d / %d' % (
                        name, i, offset + i * struct.calcsize(kind), x, y))
    return lines


def _u32(data, offset):
    try:
        return struct.unpack_from('<I', data, offset)[0]
    except struct.error:
        return None


def cre_regions(data):
    """[(first, end, name)] covering a CRE V2.2 block's named fields and
    variable sections (offsets from its CCreatureFileOffsets block)."""
    regions = [(0, 8, 'signature')]
    for name, offset, size in CRE_HEADER_FIELDS:
        start = CRE_HEADER_OFFSET + offset
        regions.append((start, start + size, 'header.' + name))
    offsets = {}
    for name, offset, size in CRE_OFFSET_FIELDS:
        start = CRE_OFFSETS_OFFSET + offset
        regions.append((start, start + size, 'offsets.' + name))
        if name.endswith('Offset') or name.endswith('Count'):
            offsets[name] = _u32(data, start)
    if len(data) < CRE_OFFSETS_OFFSET + 0x2AA:
        return regions

    def add(start, end, name):
        if start is not None and end is not None and \
                0 <= start < end <= len(data):
            regions.append((start, end, name))

    field_offsets = dict((x[0], x[1]) for x in CRE_OFFSET_FIELDS)
    names = ('m_spellListOffset', 'm_domainListOffset',
             'm_innateListOffset', 'm_songListOffset', 'm_shapeListOffset')
    counts = ('m_spellListCount', 'm_domainListCount', 'm_innateListCount',
              'm_songListCount', 'm_shapeListCount')
    sizes = [(7, 9, 'm_spells'), (9, 1, 'm_domain'),
             (1, 1, 'm_innate'), (1, 1, 'm_song'), (1, 1, 'm_shape')]
    for n, c, (outer, inner, label) in zip(names, counts, sizes):
        for i in range(outer):
            for j in range(inner):
                k = i * inner + j
                off = _u32(data, CRE_OFFSETS_OFFSET + field_offsets[n]
                           + k * 4)
                cnt = _u32(data, CRE_OFFSETS_OFFSET + field_offsets[c]
                           + k * 4)
                if off is None or cnt is None:
                    continue
                tag = '%s[%d][%d]' % (label, i, j) if inner > 1 \
                    else '%s[%d]' % (label, i)
                add(off, off + cnt * 16, tag)
                add(off + cnt * 16, off + cnt * 16 + 8, tag + '.field_14_18')
    eq = offsets.get('m_equipmentListOffset')
    add(eq, eq + 0x68 if eq is not None else None, 'equipment')
    item_off = offsets.get('m_itemListOffset')
    item_cnt = offsets.get('m_itemListCount')
    if item_off is not None and item_cnt is not None:
        for i in range(item_cnt):
            add(item_off + i * 0x14, item_off + (i + 1) * 0x14,
                'items[%d]' % i)
    eff_off = offsets.get('m_effectListOffset')
    eff_cnt = offsets.get('m_effectListCount')
    if eff_off is not None and eff_cnt is not None:
        for i in range(eff_cnt):
            add(eff_off + i * 0x108, eff_off + (i + 1) * 0x108,
                'effects[%d]' % i)
    return regions


def _region_at(regions, pos):
    for first, end, name in regions:
        if first <= pos < end:
            return name
    return 'unparsed +0x%X' % pos


def cre_block_diffs(a, b):
    """The named field differences of two CRE V2.2 blocks."""
    lines = []
    if len(a) != len(b):
        lines.append('length: %d / %d bytes' % (len(a), len(b)))
    ra, rb = cre_regions(a), cre_regions(b)
    groups = []
    for i in range(min(len(a), len(b))):
        if a[i] == b[i]:
            continue
        na, nb = _region_at(ra, i), _region_at(rb, i)
        name = na if na == nb else '%s / %s' % (na, nb)
        if groups and groups[-1][2] == name and i == groups[-1][1] + 1:
            groups[-1][1] = i
        else:
            groups.append([i, i, name])
    for first, last, name in groups:
        end = min(last + 1, first + 16)
        lines.append('%s (+0x%04X): %s / %s' % (
            name, first, a[first:end].hex(), b[first:end].hex()))
    if len(lines) > RUNS_SHOWN * 4:
        lines = lines[:RUNS_SHOWN * 4] + ['... %d more' % (
            len(lines) - RUNS_SHOWN * 4)]
    return lines


def cre_sections(gam_a, gam_b):
    """(lines, equal) for the CRE/sprite records of two GAM files: the
    CSavedGamePartyCreature entries and the CRE V2.2 blocks they point at.
    A file that is not a GAM V2.2 yields (['  not a GAM V2.2 file'], False)
    only when the other is one; two non-GAM files are not compared (the
    caller's byte compare covers them)."""
    ea, eb = gam_entries(gam_a), gam_entries(gam_b)
    if ea is None and eb is None:
        return [], True
    lines = ['  ICEWIND2.GAM CRE/sprite records:']
    if ea is None or eb is None:
        lines.append('    %s: not a GAM V2.2 file' % ('A' if ea is None
                                                     else 'B'))
        return lines, False
    equal = True
    count = max(len(ea), len(eb))
    blocks_a = blocks_b = 0
    for i in range(count):
        x = ea[i] if i < len(ea) else None
        y = eb[i] if i < len(eb) else None
        label = ('%s[%d] %s' % (x['table'], x['index'], x['name'])
                 if x else 'record[%d]' % i)
        if x is None or y is None:
            lines.append('    %s: MISSING in %s' % (
                label, 'A' if x is None else 'B'))
            equal = False
            continue
        if x['offset'] + GAM_ENTRY_SIZE > len(gam_a) or \
                y['offset'] + GAM_ENTRY_SIZE > len(gam_b):
            lines.append('    %s: entry out of range' % label)
            equal = False
            continue
        fa = gam_a[x['offset']:x['offset'] + GAM_ENTRY_SIZE]
        fb = gam_b[y['offset']:y['offset'] + GAM_ENTRY_SIZE]
        diffs = sprite_field_diffs(fa, fb)
        if diffs:
            equal = False
            lines.append('    %s sprite record: DIFFERENT' % label)
            lines += ['      ' + line for line in diffs]
        blocks = []
        for entry, data in ((x, gam_a), (y, gam_b)):
            size = entry['creatureSize']
            off = entry['creatureOffset']
            if size == 0:
                blocks.append(None)
            elif off + size > len(data) or \
                    data[off:off + len(CRE_SIGNATURE)] != CRE_SIGNATURE:
                blocks.append(('bad', off, size, data[off:off + size]))
            else:
                blocks.append(('ok', off, size, data[off:off + size]))
        ba, bb = blocks
        if ba is None or bb is None:
            if (ba is None) != (bb is None):
                equal = False
                lines.append('    %s CRE V2.2: %s' % (
                    label, 'missing in B' if bb is None else 'missing in A'))
            continue
        if ba[0] != 'ok' or bb[0] != 'ok':
            equal = False
            lines.append('    %s CRE V2.2: bad offset/signature (%s at '
                         '0x%X size %d / %s at 0x%X size %d)' % (
                             label, ba[0], ba[1], ba[2],
                             bb[0], bb[1], bb[2]))
            if ba[0] == bb[0] == 'bad':
                lines += ['      ' + line for line in
                          cre_block_diffs(ba[3], bb[3])]
            continue
        blocks_a += 1 if x is not None else 0
        blocks_b += 1 if y is not None else 0
        if ba[3] == bb[3]:
            continue
        equal = False
        lines.append('    %s CRE V2.2: DIFFERENT (%d and %d bytes)' % (
            label, len(ba[3]), len(bb[3])))
        lines += ['      ' + line for line in cre_block_diffs(ba[3], bb[3])]
    if equal:
        lines.append('    the same: %d sprite record(s), %d CRE V2.2 '
                     'block(s)' % (len(ea), blocks_a))
    return lines, equal


def are_summary(data):
    """An area file's parts (ARE V9.1, IESDP: the V1.0 header with 16
    bytes more at 0x54): {'counts': {...}, 'regions': [(name, vertices)],
    'doors': [(name, open vertices, closed vertices, open box, closed
    box)]}; None for a file too short to hold them."""
    try:
        regions_count, = struct.unpack_from('<H', data, 0x6A)
        regions_offset, = struct.unpack_from('<I', data, 0x6C)
        entrances_offset, entrances_count = struct.unpack_from('<II', data,
                                                               0x78)
        containers_count, = struct.unpack_from('<H', data, 0x84)
        vertices_count, = struct.unpack_from('<H', data, 0x90)
        doors_count, doors_offset = struct.unpack_from('<II', data, 0xB4)
        regions = []
        for i in range(regions_count):
            o = regions_offset + i * 0xC4
            name = data[o:o + 32].rstrip(b'\0').decode('latin-1')
            count, = struct.unpack_from('<H', data, o + 0x2A)
            regions.append((name, count))
        doors = []
        for i in range(doors_count):
            o = doors_offset + i * 0xC8
            name = data[o:o + 32].rstrip(b'\0').decode('latin-1')
            opened, closed = struct.unpack_from('<HH', data, o + 0x30)
            boxes = struct.unpack_from('<8H', data, o + 0x38)
            doors.append((name, opened, closed, boxes[:4], boxes[4:]))
    except struct.error:
        return None
    return {'counts': {'entrances': entrances_count,
                       'regions': regions_count,
                       'containers': containers_count,
                       'vertices': vertices_count, 'doors': doors_count},
            'regions': regions, 'doors': doors}


def are_lines(a, b):
    """The lines naming how two area files' parts differ."""
    sa, sb = are_summary(a), are_summary(b)
    if sa is None or sb is None:
        return ['    the area header is truncated']
    lines = []
    for key in sa['counts']:
        if sa['counts'][key] != sb['counts'][key]:
            lines.append('    %s: %d, %d' % (key, sa['counts'][key],
                                             sb['counts'][key]))
    for x, y in zip(sa['regions'], sb['regions']):
        if x != y:
            lines.append('    region %s: %d vertices; %s%d' % (
                x[0], x[1], '' if x[0] == y[0] else y[0] + ': ', y[1]))
    for x, y in zip(sa['doors'], sb['doors']):
        if x != y:
            lines.append('    door %s: vertices %d open, %d closed, boxes %s '
                         '%s; %s%d, %d, %s %s' % (
                             x[0], x[1], x[2], x[3], x[4],
                             '' if x[0] == y[0] else y[0] + ': ',
                             y[1], y[2], y[3], y[4]))
    return lines


def data_lines(name, a, b):
    """'' when a and b are equal, else the lines describing how."""
    if a == b:
        return []
    runs = byte_runs(a, b)
    lines = ['  %s: DIFFERENT (%d and %d bytes, %d run%s of differing bytes)'
             % (name, len(a), len(b), len(runs), '' if len(runs) == 1
                else 's')]
    for first, last in runs[:RUNS_SHOWN]:
        lines.append('    0x%04X-0x%04X: %s / %s' % (
            first, last, a[first:last + 1][:16].hex(),
            b[first:last + 1][:16].hex()))
    if len(runs) > RUNS_SHOWN:
        lines.append('    ... %d more' % (len(runs) - RUNS_SHOWN))
    if name.upper().endswith('.ARE'):
        lines += are_lines(a, b)
    return lines


def file_named(folder, name):
    for entry in os.listdir(folder):
        if entry.lower() == name.lower():
            return os.path.join(folder, entry)
    return None


def read_file(folder, name):
    path = file_named(folder, name)
    if path is None:
        return None
    with open(path, 'rb') as f:
        return f.read()


def compare_saves(a, b, scope='all'):
    """(lines, files that differ) for the save folders a and b. scope
    'all' compares every file; 'cre' compares only the CRE/sprite records
    of ICEWIND2.GAM (cre_sections)."""
    lines = []
    different = 0

    def missing(name, x, y):
        nonlocal different
        if x is None and y is None:
            return True
        if x is None or y is None:
            lines.append('  %s: MISSING in %s' % (name, a if x is None
                                                  else b))
            different += 1
            return True
        return False

    gam_a, gam_b = read_file(a, GAM), read_file(b, GAM)
    if scope == 'cre':
        if missing(GAM, gam_a, gam_b):
            return lines, different
        x, y, count = mask_pair(gam_a, gam_b, gam_masks)
        cre_lines, equal = cre_sections(x, y)
        lines += cre_lines
        return lines, 0 if equal else 1
    if not missing(GAM, gam_a, gam_b):
        x, y, count = mask_pair(gam_a, gam_b, gam_masks)
        found = data_lines(GAM, x, y)
        different += bool(found)
        lines += found or ['  %s: same (%d unset bytes masked)'
                           % (GAM, count)]
        cre_lines, _ = cre_sections(x, y)
        lines += cre_lines
    sav_a, sav_b = read_file(a, SAV), read_file(b, SAV)
    if not missing(SAV, sav_a, sav_b):
        try:
            entries_a, entries_b = read_sav(sav_a), read_sav(sav_b)
        except SaveError as e:
            lines.append('  %s: unreadable: %s' % (SAV, e))
            different += 1
            entries_a = entries_b = {}
        for name in sorted(set(entries_a) | set(entries_b)):
            label = '%s:%s' % (SAV, name)
            x, y = entries_a.get(name), entries_b.get(name)
            if missing(label, x, y):
                continue
            count = 0
            if name.upper().endswith('.ARE'):
                x, y, count = mask_pair(x, y, are_masks)
            found = data_lines(label, x, y)
            different += bool(found)
            lines += found or ['  %s: same%s' % (
                label, ' (%d unset bytes masked)' % count if count else '')]
    wmp_a, wmp_b = read_file(a, WMP), read_file(b, WMP)
    if not missing(WMP, wmp_a, wmp_b):
        found = data_lines(WMP, wmp_a, wmp_b)
        different += bool(found)
        lines += found or ['  %s: same' % WMP]
    return lines, different


def main(argv=None):
    args = list(sys.argv[1:] if argv is None else argv)
    scope = 'all'
    if args and args[0] == '--scope':
        if len(args) < 2 or args[1] not in ('all', 'cre'):
            print(__doc__.split('\n\n')[1])
            return 2
        scope = args[1]
        args = args[2:]
    if len(args) != 2:
        print(__doc__.split('\n\n')[1])
        return 2
    for folder in args:
        if not os.path.isdir(folder):
            print('savediff: %s is not a folder' % folder)
            return 2
    lines, different = compare_saves(*args, scope=scope)
    for line in lines:
        print(line)
    if scope == 'cre':
        print('savediff: CRE/sprite records %s' % (
            'differ' if different else 'hold the same data'))
    else:
        print('savediff: %s' % ('%d file%s' % (
            different, ' differs' if different == 1 else 's differ')
            if different else 'the saves hold the same data'))
    return 1 if different else 0


if __name__ == '__main__':
    sys.exit(main())
