#include "CGameAnimationTypeMonster.h"

#include "CBaldurChitin.h"
#include "CGameSprite.h"
#include "CInfGame.h"
#include "CUtil.h"

BOOL CGameAnimationTypeMonster::HasAnimation(USHORT animationID)
{
    if ((animationID & 0xFF00) != 0x7F00) {
        return TRUE;
    }

    // The entries of the constructor's table (0x6AAF4C).
    switch (animationID & 0xFF) {
    case 0:
    case 1:
    case 2:
    case 3:
    case 4:
    case 5:
    case 6:
    case 7:
    case 8:
    case 10:
    case 11:
    case 16:
    case 19:
    case 24:
    case 36:
    case 39:
    case 41:
    case 42:
    case 46:
    case 47:
    case 50:
    case 56:
        return TRUE;
    default:
        return FALSE;
    }
}

// 0x6A89A0
CGameAnimationTypeMonster::CGameAnimationTypeMonster(USHORT animationID, BYTE* colorRangeValues, WORD facing)
    : m_charPalette(CVidPalette::TYPE_RANGE)
{
    m_bHideWeapons = FALSE;
    m_splitBamChar = '\0';
    m_animationID = animationID;
    m_falseColor = TRUE;
    field_7D0 = FALSE;
    m_translucent = FALSE;
    m_renderWeapons = TRUE;
    m_bDetectedByInfravision = TRUE;
    m_nSndFreq = -1;
    m_bPathSmooth = FALSE;
    m_currentShootSequence = 3;
    m_currentShootSplit = '3';
    m_bSplitBams = FALSE;
    m_bCanLieDown = TRUE;
    SetNeckOffsets(0, 10, -10, 10, -10, 0, -10, -10, 0, -10, 10, -10, 10, 0, 10, 10);

    switch (animationID & 0xF00) {
    case 0x000:
        switch (animationID & 0xF) {
        case 0:
            m_moveScale = 7;
            m_moveScaleCurrent = 7;
            m_resRef = "MOGH";
            m_nSndFreq = 5;
            m_pSndDeath = "FAL_03B";
            break;
        case 1:
            m_moveScale = 6;
            m_moveScaleCurrent = 6;
            m_resRef = "MOGN";
            m_nSndFreq = 8;
            m_pSndDeath = "FAL_03B";
            break;
        default:
            // __FILE__: C:\Projects\Icewind2\src\Baldur\ObjAnimation.cpp
            // __LINE__: 4421
            UTIL_ASSERT(FALSE);
        }
        break;
    case 0x100:
        m_rEllipse.left = -24;
        m_rEllipse.top = -18;
        m_rEllipse.right = 24;
        m_rEllipse.bottom = 18;
        m_colorChunks = -1;
        m_moveScale = 6;
        m_moveScaleCurrent = 6;
        m_resRef = "MBAS";
        m_falseColor = FALSE;
        m_nSndFreq = 70;
        m_personalSpace = 5;
        m_pSndDeath = "FAL_03B";

        if ((animationID & 0xF) == 1) {
            field_7D0 = TRUE;
            field_7D4.SetResRef(CResRef("MBAS_GR"), TRUE, TRUE);
            field_7D4.m_bDoubleSize = FALSE;
        }
        break;
    case 0x200:
        m_rEllipse.left = -24;
        m_rEllipse.top = -18;
        m_rEllipse.right = 24;
        m_rEllipse.bottom = 18;
        m_colorChunks = -1;
        m_moveScale = 10;
        m_moveScaleCurrent = 10;
        m_resRef = "MBER";
        m_falseColor = FALSE;
        m_nSndFreq = 60;
        m_personalSpace = 3;
        m_pSndDeath = "FAL_03B";

        switch (animationID & 0xF) {
        case 0:
            field_7D0 = TRUE;
            field_7D4.SetResRef(CResRef("MBER_BL"), TRUE, TRUE);
            field_7D4.m_bDoubleSize = FALSE;
            break;
        case 2:
            field_7D0 = TRUE;
            field_7D4.SetResRef(CResRef("MBER_CA"), TRUE, TRUE);
            field_7D4.m_bDoubleSize = FALSE;
            break;
        case 3:
            field_7D0 = TRUE;
            field_7D4.SetResRef(CResRef("MBER_PO"), TRUE, TRUE);
            field_7D4.m_bDoubleSize = FALSE;
            break;
        }
        break;
    case 0x300:
        m_rEllipse.left = -24;
        m_rEllipse.top = -18;
        m_rEllipse.right = 24;
        m_rEllipse.bottom = 18;
        m_colorChunks = -1;
        m_bPathSmooth = TRUE;
        m_falseColor = FALSE;
        m_colorBlood = 50;

        switch (animationID & 0xF0) {
        case 0x00:
            m_bSplitBams = TRUE;
            switch (animationID & 0xF) {
            case 0:
                m_resRef = "MEAE";
                m_moveScale = 10;
                m_moveScaleCurrent = 10;
                m_nSndFreq = 8;
                m_personalSpace = 5;
                m_pSndDeath = "FAL_03B";
                break;
            case 2:
                m_resRef = "MEAE";
                m_moveScale = 10;
                m_moveScaleCurrent = 10;
                m_nSndFreq = 6;
                m_personalSpace = 3;
                m_pSndDeath = "FAL_03B";
                field_7D0 = TRUE;
                field_7D4.SetResRef(CResRef("MEAE_SH"), TRUE, TRUE);
                field_7D4.m_bDoubleSize = FALSE;
                m_rEllipse.left = -36;
                m_rEllipse.top = -24;
                m_rEllipse.right = 36;
                m_rEllipse.bottom = 24;
                break;
            default:
                // __FILE__: C:\Projects\Icewind2\src\Baldur\ObjAnimation.cpp
                // __LINE__: 4512
                UTIL_ASSERT(FALSE);
            }
            break;
        case 0x10:
            m_bSplitBams = TRUE;
            switch (animationID & 0xF) {
            case 0:
                m_resRef = "MFIE";
                m_moveScale = 10;
                m_moveScaleCurrent = 10;
                m_nSndFreq = 8;
                m_personalSpace = 3;
                m_pSndDeath = "FAL_03B";
                break;
            case 1:
                m_resRef = "MFIS";
                m_moveScale = 7;
                m_moveScaleCurrent = 7;
                m_nSndFreq = 8;
                m_personalSpace = 3;
                break;
            default:
                // __FILE__: C:\Projects\Icewind2\src\Baldur\ObjAnimation.cpp
                // __LINE__: 4539
                UTIL_ASSERT(FALSE);
            }
            break;
        case 0x20:
            m_bSplitBams = TRUE;
            m_translucent = TRUE;
            switch (animationID & 0xF) {
            case 0:
                m_resRef = "MAIR";
                m_moveScale = 10;
                m_moveScaleCurrent = 10;
                m_nSndFreq = 8;
                m_personalSpace = 3;
                m_pSndDeath = "FAL_03B";
                break;
            case 1:
                m_rEllipse.left = -16;
                m_rEllipse.top = -12;
                m_rEllipse.right = 16;
                m_rEllipse.bottom = 12;
                m_resRef = "MAIS";
                m_moveScale = 7;
                m_moveScaleCurrent = 7;
                m_nSndFreq = 8;
                m_personalSpace = 3;
                break;
            default:
                // __FILE__: C:\Projects\Icewind2\src\Baldur\ObjAnimation.cpp
                // __LINE__: 4567
                UTIL_ASSERT(FALSE);
            }
            break;
        }
        break;
    case 0x400:
        m_colorChunks = -1;
        m_moveScale = 8;
        m_moveScaleCurrent = 8;
        m_resRef = "MDOG";
        m_falseColor = FALSE;
        m_nSndFreq = 150;
        m_pSndDeath = "FAL_01B";

        switch (animationID & 0xF) {
        case 0:
            field_7D0 = TRUE;
            field_7D4.SetResRef(CResRef("MDOG_WI"), TRUE, TRUE);
            field_7D4.m_bDoubleSize = FALSE;
            break;
        case 1:
            field_7D0 = TRUE;
            field_7D4.SetResRef(CResRef("MDOG_WA"), TRUE, TRUE);
            field_7D4.m_bDoubleSize = FALSE;
            break;
        case 2:
            field_7D0 = TRUE;
            field_7D4.SetResRef(CResRef("MDOG_MO"), TRUE, TRUE);
            field_7D4.m_bDoubleSize = FALSE;
            break;
        }
        break;
    case 0x500:
        m_moveScale = 6;
        m_moveScaleCurrent = 6;
        m_nSndFreq = 5;
        m_resRef = "MDOP";
        m_falseColor = FALSE;
        m_colorBlood = 60;
        if ((animationID & 0xF) == 1) {
            field_7D0 = TRUE;
            field_7D4.SetResRef(CResRef("MDOP_GR"), TRUE, TRUE);
            field_7D4.m_bDoubleSize = FALSE;
        }
        break;
    case 0x600:
        m_moveScale = 6;
        m_moveScaleCurrent = 6;
        m_nSndFreq = 8;
        m_resRef = "METT";
        m_falseColor = FALSE;
        m_colorBlood = 50;
        break;
    case 0x700:
        m_falseColor = FALSE;
        m_colorBlood = 66;
        m_bDetectedByInfravision = FALSE;

        switch (animationID & 0xF) {
        case 0:
            m_moveScale = 4;
            m_moveScaleCurrent = 4;
            m_resRef = "MGHL";
            m_nSndFreq = 48;
            break;
        case 1:
            m_moveScale = 4;
            m_moveScaleCurrent = 4;
            m_resRef = "MGHL";
            m_nSndFreq = 48;
            field_7D0 = TRUE;
            field_7D4.SetResRef(CResRef("MGHL_RE"), TRUE, TRUE);
            field_7D4.m_bDoubleSize = FALSE;
            break;
        case 2:
            m_moveScale = 4;
            m_moveScaleCurrent = 4;
            m_resRef = "MGHL";
            m_nSndFreq = 48;
            field_7D0 = TRUE;
            field_7D4.SetResRef(CResRef("MGHL_GA"), TRUE, TRUE);
            field_7D4.m_bDoubleSize = FALSE;
            break;
        }
        break;
    case 0x800:
        m_moveScale = 6;
        m_moveScaleCurrent = 6;
        m_nSndFreq = 8;
        m_resRef = "MGIB";
        m_falseColor = FALSE;
        m_pSndDeath = "FAL_01B";
        break;
    case 0x900:
        m_rEllipse.left = -24;
        m_rEllipse.top = -18;
        m_rEllipse.right = 24;
        m_rEllipse.bottom = 18;
        m_colorChunks = -1;
        m_moveScale = 2;
        m_moveScaleCurrent = 2;
        m_resRef = "MSLI";
        m_falseColor = FALSE;
        m_translucent = TRUE;
        m_bDetectedByInfravision = FALSE;
        m_nSndFreq = 24;
        m_personalSpace = 3;
        m_pSndDeath = "";

        switch (animationID & 0xF) {
        case 0:
            field_7D0 = TRUE;
            field_7D4.SetResRef(CResRef("MSLI_GR"), TRUE, TRUE);
            field_7D4.m_bDoubleSize = FALSE;
            m_colorBlood = 7;
            break;
        case 1:
            m_moveScale = 10;
            m_moveScaleCurrent = 10;
            field_7D0 = TRUE;
            field_7D4.SetResRef(CResRef("MSLI_OL"), TRUE, TRUE);
            field_7D4.m_bDoubleSize = FALSE;
            m_colorBlood = 36;
            break;
        case 2:
            field_7D0 = TRUE;
            field_7D4.SetResRef(CResRef("MSLI_MU"), TRUE, TRUE);
            field_7D4.m_bDoubleSize = FALSE;
            m_colorBlood = 51;
            break;
        case 3:
            field_7D0 = TRUE;
            field_7D4.SetResRef(CResRef("MSLI_OC"), TRUE, TRUE);
            field_7D4.m_bDoubleSize = FALSE;
            m_colorBlood = 37;
            break;
        case 4:
            m_colorBlood = 27;
            break;
        }
        break;
    case 0xA00:
        m_rEllipse.left = -24;
        m_rEllipse.top = -18;
        m_rEllipse.right = 24;
        m_rEllipse.bottom = 18;
        m_colorChunks = -1;
        m_moveScale = 9;
        m_moveScaleCurrent = 9;
        m_resRef = "MSPI";
        m_falseColor = FALSE;
        m_nSndFreq = 20;
        m_personalSpace = 5;
        m_colorBlood = 51;
        m_colorChunks = -1;

        switch (animationID & 0xF) {
        case 0:
            field_7D0 = TRUE;
            field_7D4.SetResRef(CResRef("MSPI_GI"), TRUE, TRUE);
            field_7D4.m_bDoubleSize = FALSE;
            break;
        case 1:
            field_7D0 = TRUE;
            field_7D4.SetResRef(CResRef("MSPI_HU"), TRUE, TRUE);
            field_7D4.m_bDoubleSize = FALSE;
            break;
        case 2:
            field_7D0 = TRUE;
            field_7D4.SetResRef(CResRef("MSPI_PH"), TRUE, TRUE);
            field_7D4.m_bDoubleSize = FALSE;
            break;
        case 3:
            field_7D0 = TRUE;
            field_7D4.SetResRef(CResRef("MSPI_SW"), TRUE, TRUE);
            field_7D4.m_bDoubleSize = FALSE;
            break;
        case 4:
            field_7D0 = TRUE;
            field_7D4.SetResRef(CResRef("MSPI_WR"), TRUE, TRUE);
            field_7D4.m_bDoubleSize = FALSE;
            break;
        }
        break;
    case 0xB00:
        m_colorChunks = -1;
        m_moveScale = 15;
        m_moveScaleCurrent = 15;
        m_resRef = "MWLF";
        m_falseColor = FALSE;
        m_nSndFreq = 150;
        m_pSndDeath = "FAL_01B";

        switch (animationID & 0xF) {
        case 1:
            field_7D0 = TRUE;
            field_7D4.SetResRef(CResRef("MWLF_WO"), TRUE, TRUE);
            field_7D4.m_bDoubleSize = FALSE;
            break;
        case 2:
            field_7D0 = TRUE;
            field_7D4.SetResRef(CResRef("MWLF_DI"), TRUE, TRUE);
            field_7D4.m_bDoubleSize = FALSE;
            break;
        case 3:
            field_7D0 = TRUE;
            field_7D4.SetResRef(CResRef("MWLF_WI"), TRUE, TRUE);
            field_7D4.m_bDoubleSize = FALSE;
            break;
        case 4:
            field_7D0 = TRUE;
            field_7D4.SetResRef(CResRef("MWLF_VA"), TRUE, TRUE);
            field_7D4.m_bDoubleSize = FALSE;
            break;
        case 5:
            field_7D0 = TRUE;
            field_7D4.SetResRef(CResRef("MWLF_DR"), TRUE, TRUE);
            field_7D4.m_bDoubleSize = FALSE;
            break;
        }
        break;
    case 0xC00:
        m_moveScale = 6;
        m_moveScaleCurrent = 6;
        m_nSndFreq = 4;
        m_pSndDeath = "FAL_01B";

        switch (m_animationID & 0xF) {
        case 0:
            m_resRef = "MXVT";
            break;
        case 1:
            m_resRef = "MTAS";
            m_falseColor = FALSE;
            break;
        }
        break;
    case 0xD00:
        m_moveScale = 3;
        m_moveScaleCurrent = 3;
        m_resRef = "MZOM";
        m_falseColor = TRUE;
        m_colorBlood = 37;
        m_bDetectedByInfravision = FALSE;
        m_nSndFreq = 8;
        m_combatRounds[0].SetResRef(CResRef("rbzomb1"), TRUE, TRUE);
        m_combatRounds[1].SetResRef(CResRef("rbzomb2"), TRUE, TRUE);
        break;
    case 0xE00:
        m_rEllipse.left = -24;
        m_rEllipse.top = -18;
        m_rEllipse.right = 24;
        m_rEllipse.bottom = 18;
        m_moveScale = 10;
        m_moveScaleCurrent = 10;

        switch (m_animationID & 0xF) {
        case 0:
            m_resRef = "MWER";
            break;
        case 1:
            m_resRef = "MGWE";
            break;
        }

        m_nSndFreq = 5;
        m_falseColor = FALSE;
        break;
    case 0xF00:
        m_rEllipse.left = -24;
        m_rEllipse.top = -18;
        m_rEllipse.right = 24;
        m_rEllipse.bottom = 18;
        m_bPathSmooth = TRUE;
        m_falseColor = FALSE;

        // The exe switches on the low BYTE here: cases 0x24, 0x27, 0x29,
        // 0x2a, 0x2e, 0x2f, 0x32 and 0x38 are drow and other 0xF0NN variant
        // animations. A nibble mask left 0x7F29 (53DROPR) unmatched and hit
        // the default assert.
        switch (animationID & 0xFF) {
        case 0:
            m_bSplitBams = TRUE;
            m_colorChunks = -1;
            m_moveScale = 10;
            m_moveScaleCurrent = 10;
            m_resRef = "MTRO";
            m_falseColor = FALSE;
            m_nSndFreq = 8;
            m_colorBlood = 50;
            m_personalSpace = 5;
            m_pSndDeath = "FAL_03B";
            break;
        case 1:
            m_bSplitBams = TRUE;
            m_moveScale = 8;
            m_moveScaleCurrent = 8;
            m_resRef = "MMIN";
            m_rEllipse.left = -16;
            m_rEllipse.top = -12;
            m_rEllipse.right = 16;
            m_rEllipse.bottom = 12;
            m_falseColor = FALSE;
            m_nSndFreq = 6;
            m_colorBlood = 61;
            m_pSndDeath = "FAL_01B";
            break;
        case 2:
            m_bSplitBams = TRUE;
            m_colorChunks = -1;
            m_moveScale = 8;
            m_moveScaleCurrent = 8;
            m_resRef = "MBEH";
            m_rEllipse.left = -36;
            m_rEllipse.top = -24;
            m_rEllipse.right = 36;
            m_rEllipse.bottom = 24;
            m_falseColor = FALSE;
            m_colorBlood = 61;
            m_personalSpace = 5;
            m_pSndDeath = "FAL_03B";
            break;
        case 3:
            m_bSplitBams = TRUE;
            m_colorChunks = -1;
            m_moveScale = 11;
            m_moveScaleCurrent = 11;
            m_falseColor = FALSE;
            m_resRef = "MIMP";
            m_rEllipse.left = -16;
            m_rEllipse.top = -12;
            m_rEllipse.right = 16;
            m_rEllipse.bottom = 12;
            m_colorBlood = 61;
            m_pSndDeath = "FAL_01B";
            break;
        case 4:
            m_bSplitBams = TRUE;
            m_colorChunks = -1;
            m_moveScale = 13;
            m_moveScaleCurrent = 13;
            m_falseColor = FALSE;
            m_nSndFreq = 6;
            m_resRef = "MIGO";
            m_rEllipse.left = -36;
            m_rEllipse.top = -26;
            m_rEllipse.right = 36;
            m_rEllipse.bottom = 24;
            m_colorBlood = 26;
            m_personalSpace = 7;
            m_pSndDeath = "FAL_03B";
            m_bDetectedByInfravision = 0;
            break;
        case 5:
            m_bSplitBams = TRUE;
            m_colorChunks = -1;
            m_moveScale = 11;
            m_moveScaleCurrent = 11;
            m_falseColor = FALSE;
            m_resRef = "MDJI";
            m_rEllipse.left = -16;
            m_rEllipse.top = -12;
            m_rEllipse.right = 16;
            m_rEllipse.bottom = 12;
            m_personalSpace = 3;
            break;
        case 6:
            m_bSplitBams = TRUE;
            m_colorChunks = -1;
            m_moveScale = 11;
            m_moveScaleCurrent = 11;
            m_falseColor = FALSE;
            m_nSndFreq = 9;
            m_resRef = "MDJL";
            m_rEllipse.left = -16;
            m_rEllipse.top = -12;
            m_rEllipse.right = 16;
            m_rEllipse.bottom = 12;
            m_personalSpace = 3;
            break;
        case 7:
            m_bSplitBams = TRUE;
            m_colorChunks = -1;
            m_moveScale = 13;
            m_moveScaleCurrent = 13;
            m_falseColor = FALSE;
            m_nSndFreq = 6;
            m_resRef = "MGLC";
            m_colorBlood = 93;
            m_personalSpace = 3;
            m_pSndDeath = "FAL_03B";
            m_bDetectedByInfravision = 0;
            break;
        case 8:
            m_bSplitBams = TRUE;
            m_colorChunks = -1;
            m_moveScale = 4;
            m_moveScaleCurrent = 4;
            m_falseColor = FALSE;
            m_nSndFreq = 2;
            m_resRef = "MOTY";
            m_personalSpace = 3;
            m_pSndDeath = "FAL_03B";
            break;
        case 10:
            m_bSplitBams = TRUE;
            m_moveScale = 15;
            m_moveScaleCurrent = 15;
            m_resRef = "MGCP";
            m_rEllipse.left = -28;
            m_rEllipse.top = -20;
            m_rEllipse.right = 28;
            m_rEllipse.bottom = 20;
            m_falseColor = FALSE;
            m_nSndFreq = 150;
            break;
        case 11:
            m_bSplitBams = TRUE;
            m_moveScale = 15;
            m_moveScaleCurrent = 15;
            m_resRef = "MGCL";
            m_rEllipse.left = -28;
            m_rEllipse.top = -20;
            m_rEllipse.right = 28;
            m_rEllipse.bottom = 20;
            m_falseColor = FALSE;
            m_nSndFreq = 150;
            break;
        case 16:
            m_bSplitBams = TRUE;
            m_moveScale = 10;
            m_moveScaleCurrent = 10;
            m_resRef = "MRAK";
            m_falseColor = FALSE;
            m_nSndFreq = 8;
            m_rEllipse.left = -16;
            m_rEllipse.top = -12;
            m_rEllipse.right = 16;
            m_rEllipse.bottom = 12;
            m_personalSpace = 3;
            break;
        case 19:
            m_bSplitBams = TRUE;
            m_colorChunks = -1;
            m_moveScale = 13;
            m_moveScaleCurrent = 13;
            m_resRef = "MSNK";
            m_falseColor = FALSE;
            m_nSndFreq = 4;
            m_personalSpace = 3;
            m_pSndDeath = "FAL_03B";
            break;
        case 24:
            m_bSplitBams = TRUE;
            m_colorChunks = -1;
            m_moveScale = 8;
            m_moveScaleCurrent = 8;
            m_resRef = "ADER";
            m_falseColor = FALSE;
            m_personalSpace = 3;
            break;
        case 36:
            m_bSplitBams = TRUE;
            m_moveScale = 9;
            m_moveScaleCurrent = 9;
            m_resRef = "NPIR";
            m_falseColor = FALSE;
            m_nSndFreq = 4;
            m_rEllipse.left = -16;
            m_rEllipse.top = -12;
            m_rEllipse.right = 16;
            m_rEllipse.bottom = 12;
            m_personalSpace = 3;
            break;
        case 39:
            m_bSplitBams = TRUE;
            m_moveScale = 9;
            m_moveScaleCurrent = 9;
            m_resRef = "MDRO";
            m_falseColor = FALSE;
            m_nSndFreq = 4;
            m_rEllipse.left = -16;
            m_rEllipse.top = -12;
            m_rEllipse.right = 16;
            m_rEllipse.bottom = 12;
            m_personalSpace = 3;
            break;
        case 41:
            m_bSplitBams = TRUE;
            m_moveScale = 9;
            m_moveScaleCurrent = 9;
            m_resRef = "MFDR";
            m_falseColor = FALSE;
            m_nSndFreq = 4;
            m_rEllipse.left = -16;
            m_rEllipse.top = -12;
            m_rEllipse.right = 16;
            m_rEllipse.bottom = 12;
            m_personalSpace = 3;
            break;
        case 42:
            m_bSplitBams = TRUE;
            m_moveScale = 5;
            m_moveScaleCurrent = 5;
            m_resRef = "NSAI";
            m_falseColor = FALSE;
            m_nSndFreq = 6;
            m_personalSpace = 3;
            break;
        case 46:
            m_bSplitBams = TRUE;
            m_colorChunks = -1;
            m_moveScale = 9;
            m_moveScaleCurrent = 9;
            m_resRef = "MRAV";
            m_rEllipse.left = -36;
            m_rEllipse.top = -24;
            m_rEllipse.right = 36;
            m_falseColor = FALSE;
            m_rEllipse.bottom = 24;
            m_personalSpace = 5;
            m_pSndDeath = "FAL_03B";
            break;
        case 47:
            m_bSplitBams = TRUE;
            m_colorChunks = -1;
            m_moveScale = 9;
            m_moveScaleCurrent = 9;
            m_resRef = "MSPS";
            m_rEllipse.left = -16;
            m_rEllipse.top = -12;
            m_rEllipse.right = 16;
            m_falseColor = FALSE;
            m_rEllipse.bottom = 12;
            m_personalSpace = 3;
            m_pSndDeath = "FAL_01B";
            break;
        case 50:
            m_bSplitBams = TRUE;
            m_moveScale = 9;
            m_moveScaleCurrent = 9;
            m_resRef = "MSLY";
            m_falseColor = FALSE;
            m_personalSpace = 3;
            break;
        case 56:
            m_colorChunks = -1;
            m_moveScale = 12;
            m_moveScaleCurrent = 12;
            m_resRef = "MEYE";
            m_falseColor = FALSE;
            m_personalSpace = 3;
            m_pSndDeath = "FAL_01B";
            break;
        default:
            // __FILE__: C:\Projects\Icewind2\src\Baldur\ObjAnimation.cpp
            // __LINE__: 5129
            UTIL_ASSERT(FALSE);
        }
        break;
    default:
        // __FILE__: C:\Projects\Icewind2\src\Baldur\ObjAnimation.cpp
        // __LINE__: 5134
        UTIL_ASSERT(FALSE);
    }

    // NOTE: Uninline.
    m_g1VidCellBase.SetResRef(CResRef(m_resRef + "G1"), FALSE, TRUE, TRUE);
    m_g2VidCellBase.SetResRef(CResRef(m_resRef + "G2"), FALSE, TRUE, TRUE);

    m_currentVidCellBase = &m_g1VidCellBase;
    m_currentVidCell = &m_g1VidCellBase;

    if (m_falseColor) {
        for (BYTE colorRange = 0; colorRange < CVidPalette::NUM_RANGES; colorRange++) {
            m_charPalette.SetRange(colorRange, colorRangeValues[colorRange], *g_pBaldurChitin->GetObjectGame()->GetMasterBitmap());
        }

        m_g1VidCellBase.SetPalette(m_charPalette);
        m_g2VidCellBase.SetPalette(m_charPalette);

        m_g1VidCellWeaponBase.SetPalette(m_weaponPalette);
        m_g2VidCellWeaponBase.SetPalette(m_weaponPalette);
    }

    m_currentVidCellWeaponBase = NULL;
    m_currentVidCellWeapon = NULL;
    m_currentBamSequence = 1;
    m_extendDirectionTest = CGameSprite::DIR_N;
    ChangeDirection(facing);
}

// 0x6AB170
CGameAnimationTypeMonster::~CGameAnimationTypeMonster()
{
}

// 0x6AAF90
BOOLEAN CGameAnimationTypeMonster::CanLieDown()
{
    return m_bCanLieDown;
}

// 0x6AAFA0
BOOLEAN CGameAnimationTypeMonster::DetectedByInfravision()
{
    return m_bDetectedByInfravision;
}

// 0x6AAFB0
BOOL CGameAnimationTypeMonster::GetPathSmooth()
{
    return m_bPathSmooth;
}

// 0x6AAFC0
BOOL CGameAnimationTypeMonster::IsBeginningOfSequence()
{
    // __FILE__: .\Include\ObjAnimation.h
    // __LINE__: 1035
    UTIL_ASSERT(m_currentVidCell != NULL);

    return m_currentVidCell->m_nCurrentFrame == 0;
}

// 0x6AB000
BOOL CGameAnimationTypeMonster::IsEndOfSequence()
{
    // __FILE__: .\Include\ObjAnimation.h
    // __LINE__: 1036
    UTIL_ASSERT(m_currentVidCell != NULL);

    return m_currentVidCell->IsEndOfSequence(FALSE);
}

// 0x6AB040
BOOL CGameAnimationTypeMonster::IsFalseColor()
{
    return m_falseColor;
}

// 0x6AB050
BOOL CGameAnimationTypeMonster::IsMirroring()
{
    return m_currentBamDirection > m_extendDirectionTest;
}

// 0x6AB070
void CGameAnimationTypeMonster::IncrementFrame()
{
    // __FILE__: .\Include\ObjAnimation.h
    // __LINE__: 1039
    UTIL_ASSERT(m_currentVidCell != NULL);

    m_currentVidCell->FrameAdvance();

    if (m_currentVidCellWeapon != NULL) {
        m_currentVidCellWeapon->FrameAdvance();
    }
}

// 0x6AB0B0
void CGameAnimationTypeMonster::DecrementFrame()
{
    // __FILE__: .\Include\ObjAnimation.h
    // __LINE__: 1040
    UTIL_ASSERT(m_currentVidCell != NULL);

    m_currentVidCell->m_nCurrentFrame--;

    if (m_currentVidCellWeapon != NULL) {
        m_currentVidCellWeapon->m_nCurrentFrame--;
    }
}

// 0x6AB100
SHORT CGameAnimationTypeMonster::GetCurrentFrame()
{
    // __FILE__: .\Include\ObjAnimation.h
    // __LINE__: 1050
    UTIL_ASSERT(m_currentVidCell != NULL);

    return m_currentVidCell->m_nCurrentFrame;
}

// 0x6AB250
void CGameAnimationTypeMonster::CalculateFxRect(CRect& rFx, CPoint& ptReference, LONG posZ)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\ObjAnimation.cpp
    // __LINE__: 5178
    UTIL_ASSERT(m_currentVidCell != NULL);

    CPoint ptChar;
    m_currentVidCell->GetCurrentCenterPoint(ptChar, FALSE);
    ptReference = ptChar;

    CSize frameSize;
    m_currentVidCell->GetCurrentFrameSize(frameSize, FALSE);

    if (m_renderWeapons && m_currentVidCellWeapon != NULL) {
        CPoint ptWeapon;
        m_currentVidCellWeapon->GetCurrentCenterPoint(ptWeapon, FALSE);

        ptReference.x = max(ptWeapon.x, ptReference.x);
        ptReference.y = max(ptWeapon.y, ptReference.y);

        frameSize.cx += ptReference.x - ptChar.x;
        frameSize.cy += ptReference.y - ptChar.y;
        rFx.SetRect(0, 0, frameSize.cx, frameSize.cy);

        m_currentVidCellWeapon->GetCurrentFrameSize(frameSize, FALSE);

        rFx.right = max(frameSize.cx + ptReference.x - ptWeapon.x, rFx.right);
        rFx.bottom = max(frameSize.cy + ptReference.y - ptWeapon.y, rFx.bottom);
    } else {
        rFx.SetRect(0, 0, frameSize.cx, frameSize.cy);
    }
}

// 0x6AB390
void CGameAnimationTypeMonster::CalculateGCBoundsRect(CRect& rGCBounds, const CPoint& pos, const CPoint& ptReference, LONG posZ, LONG nWidth, LONG nHeight)
{
    if (m_currentBamDirection > m_extendDirectionTest) {
        rGCBounds.left = ptReference.x + pos.x - nWidth;
    } else {
        rGCBounds.left = pos.x - ptReference.x;
    }

    rGCBounds.top = posZ + pos.y - ptReference.y;
    rGCBounds.right = rGCBounds.left + nWidth;
    rGCBounds.bottom = rGCBounds.top + nHeight;
}

// 0x6AB3F0
void CGameAnimationTypeMonster::ChangeDirection(SHORT nDirection)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\ObjAnimation.cpp
    // __LINE__: 5287
    UTIL_ASSERT(m_currentVidCell != NULL);

    m_currentBamDirection = nDirection;
    m_currentVidCell = m_currentVidCellBase;

    if (m_currentBamDirection > m_extendDirectionTest) {
        m_currentVidCell->SequenceSet(9 * m_currentBamSequence - m_currentBamDirection + 16);
    } else {
        m_currentVidCell->SequenceSet(9 * m_currentBamSequence + m_currentBamDirection);
    }

    if (m_currentVidCellWeapon != NULL) {
        m_currentVidCellWeapon = m_currentVidCellWeaponBase;

        if (m_currentBamDirection > m_extendDirectionTest) {
            m_currentVidCellWeapon->SequenceSet(9 * m_currentBamSequence - m_currentBamDirection + 16);
        } else {
            m_currentVidCellWeapon->SequenceSet(9 * m_currentBamSequence + m_currentBamDirection);
        }
    }
}

// 0x6AB4D0
CVidPalette* CGameAnimationTypeMonster::GetAnimationPalette(BYTE range)
{
    switch (range) {
    case 0x00:
        // __FILE__: C:\Projects\Icewind2\src\Baldur\ObjAnimation.cpp
        // __LINE__: 5330
        UTIL_ASSERT(m_currentVidCell != NULL);

        if (m_falseColor) {
            return &m_charPalette;
        }

        break;
    case 0x10:
        if (m_currentVidCellWeapon != NULL && m_falseColor) {
            return &m_weaponPalette;
        }
        break;
    case 0x20:
    case 0x30:
        break;
    default:
        // __FILE__: C:\Projects\Icewind2\src\Baldur\ObjAnimation.cpp
        // __LINE__: 5348
        UTIL_ASSERT(FALSE);
    }

    return NULL;
}

// 0x6AB5B0
void CGameAnimationTypeMonster::GetAnimationResRef(CString& resRef, BYTE range)
{
    resRef = "";

    switch (range) {
    case 0x00:
        // __FILE__: C:\Projects\Icewind2\src\Baldur\ObjAnimation.cpp
        // __LINE__: 5378
        UTIL_ASSERT(m_currentVidCell != NULL);

        switch (m_animationID & 0xF00) {
        case 0x200:
            switch (m_animationID & 0xF) {
            case 0:
                resRef = m_resRef + "0";
                break;
            case 1:
                resRef = m_resRef + "1";
                break;
            }
            break;
        case 0x900:
            if ((m_animationID & 0xF) == 2) {
                resRef = m_resRef + "2";
            }
            break;
        case 0xA00:
            if ((m_animationID & 0xF) == 3) {
                resRef = m_resRef + "3";
            }
            break;
        case 0xB00:
            if ((m_animationID & 0xF) == 0) {
                resRef = m_resRef + "0";
            }
            break;
        case 0xF00:
            resRef = "MMI2";
            break;
        default:
            resRef = m_resRef;
            break;
        }
        break;
    case 0x10:
    case 0x20:
    case 0x30:
        break;
    default:
        resRef = "";
        break;
    }
}

// 0x6AB890
char* CGameAnimationTypeMonster::GetSndWalk(SHORT tableIndex)
{
    // A sound of the creature's own, or the footstep of the ground.
    const char* szBase = NULL;
    BYTE nVariants = 0;

    switch (m_animationID & 0xF00) {
    case 0x200:
    case 0xB00:
        return NULL;
    case 0x300:
        if ((m_animationID & 0xFF) == 0x02) {
            nVariants = 4;
            szBase = "WAL_30 ";
        }
        break;
    case 0x400:
        nVariants = 1;
        szBase = "WAL_31 ";
        break;
    case 0x900:
        nVariants = 5;
        szBase = "WAL_15 ";
        break;
    case 0xA00:
        nVariants = 5;
        szBase = "WAL_14 ";
        break;
    case 0xF00:
        switch (m_animationID & 0xFF) {
        case 0x02:
        case 0x06:
        case 0x10:
            return "";
        }
        return NULL;
    default:
        break;
    }

    if (szBase != NULL) {
        char* szTemp = new char[8];

        // __FILE__: C:\Projects\Icewind2\src\Baldur\ObjAnimation.cpp
        // __LINE__: 5546
        UTIL_ASSERT(szTemp != NULL);

        memcpy(szTemp, szBase, 8);

        szTemp[6] = nVariants != 0 ? rand() % nVariants + 'a' : 'a';
        if (szTemp[6] == nVariants + 'a' - 1) {
            szTemp[6] = '\0';
        }

        return szTemp;
    }

    switch (tableIndex) {
    case 1:
        szBase = "FS_Dirt ";
        break;
    case 2:
        szBase = "FS_WdSn ";
        break;
    case 3:
    case 9:
        szBase = "FS_WOOD ";
        break;
    case 4:
        szBase = "FS_Tomb ";
        break;
    case 7:
        szBase = "FS_Ston ";
        break;
    case 11:
        szBase = "FS_Snow ";
        break;
    case 15:
        szBase = "FS_Gras ";
        break;
    default:
        return NULL;
    }

    char* szTemp = new char[9];

    // __FILE__: C:\Projects\Icewind2\src\Baldur\ObjAnimation.cpp
    // __LINE__: 5612
    UTIL_ASSERT(szTemp != NULL);

    memcpy(szTemp, szBase, 9);

    szTemp[7] = rand() % 6 + '1';
    szTemp[8] = '\0';

    if (strcmp(szTemp, m_walkRef) == 0) {
        if (szTemp[7] == '6') {
            szTemp[7] = '1';
        } else {
            szTemp[7]++;
        }
    }

    memcpy(m_walkRef, szTemp, 9);

    return szTemp;
}

// 0x6ABB10
void CGameAnimationTypeMonster::ClearColorEffects(BYTE colorRange)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\ObjAnimation.cpp
    // __LINE__: 5768
    UTIL_ASSERT(m_currentVidCell != NULL);

    switch (colorRange & 0xF0) {
    case 0x00:
        if (m_falseColor) {
            m_g1VidCellBase.DeleteRangeAffects(colorRange & 0xF);
            m_g2VidCellBase.DeleteRangeAffects(colorRange & 0xF);

            m_g1VidCellBase.UnsuppressTint(colorRange & 0xF);
            m_g2VidCellBase.UnsuppressTint(colorRange & 0xF);
        } else {
            m_g1VidCellBase.SetTintColor(RGB(CVidPalette::NO_TINT, CVidPalette::NO_TINT, CVidPalette::NO_TINT));
            m_g2VidCellBase.SetTintColor(RGB(CVidPalette::NO_TINT, CVidPalette::NO_TINT, CVidPalette::NO_TINT));

            m_g1VidCellBase.DeleteResPaletteAffect();
            m_g2VidCellBase.DeleteResPaletteAffect();

            // NOTE: Uninline.
            m_g1VidCellBase.UnsuppressTintAllRanges();
            m_g2VidCellBase.UnsuppressTintAllRanges();
        }
        break;
    case 0x10:
        if (m_currentVidCellWeapon != NULL) {
            m_g1VidCellWeaponBase.DeleteRangeAffects(colorRange & 0xF);
            m_g2VidCellWeaponBase.DeleteRangeAffects(colorRange & 0xF);

            m_g1VidCellWeaponBase.UnsuppressTint(colorRange & 0xF);
            m_g2VidCellWeaponBase.UnsuppressTint(colorRange & 0xF);
        }
        break;
    case 0x20:
    case 0x30:
        break;
    default:
        // __FILE__: C:\Projects\Icewind2\src\Baldur\ObjAnimation.cpp
        // __LINE__: 5805
        UTIL_ASSERT(FALSE);
    }
}

// 0x6ABC90
void CGameAnimationTypeMonster::ClearColorEffectsAll()
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\ObjAnimation.cpp
    // __LINE__: 5830
    UTIL_ASSERT(m_currentVidCell != NULL);

    if (m_falseColor) {
        for (BYTE colorRange = 0; colorRange < CVidPalette::NUM_RANGES; colorRange++) {
            ClearColorEffects(colorRange);
            ClearColorEffects(colorRange | 0x10);
        }
    } else {
        m_g1VidCellBase.SetTintColor(RGB(CVidPalette::NO_TINT, CVidPalette::NO_TINT, CVidPalette::NO_TINT));
        m_g2VidCellBase.SetTintColor(RGB(CVidPalette::NO_TINT, CVidPalette::NO_TINT, CVidPalette::NO_TINT));

        m_g1VidCellBase.DeleteResPaletteAffect();
        m_g2VidCellBase.DeleteResPaletteAffect();

        // NOTE: Uninline.
        m_g1VidCellBase.UnsuppressTintAllRanges();
        m_g2VidCellBase.UnsuppressTintAllRanges();

        if (m_currentVidCellWeapon != NULL) {
            m_g1VidCellWeaponBase.SetTintColor(RGB(CVidPalette::NO_TINT, CVidPalette::NO_TINT, CVidPalette::NO_TINT));
            m_g2VidCellWeaponBase.SetTintColor(RGB(CVidPalette::NO_TINT, CVidPalette::NO_TINT, CVidPalette::NO_TINT));

            m_g1VidCellWeaponBase.DeleteResPaletteAffect();
            m_g2VidCellWeaponBase.DeleteResPaletteAffect();

            // NOTE: Uninline.
            m_g1VidCellWeaponBase.UnsuppressTintAllRanges();
            m_g2VidCellWeaponBase.UnsuppressTintAllRanges();
        }
    }
}

// 0x6ABDD0
void CGameAnimationTypeMonster::SetColorEffect(BYTE effectType, BYTE colorRange, COLORREF tintColor, BYTE periodLength)
{
    switch (colorRange & 0xF0) {
    case 0x00:
        // __FILE__: C:\Projects\Icewind2\src\Baldur\ObjAnimation.cpp
        // __LINE__: 5883
        UTIL_ASSERT(m_currentVidCell != NULL);

        if (m_falseColor) {
            m_g1VidCellBase.AddRangeAffect(effectType, colorRange & 0xF, tintColor, periodLength);
            m_g2VidCellBase.AddRangeAffect(effectType, colorRange & 0xF, tintColor, periodLength);

            if (effectType != 0) {
                m_g1VidCellBase.SuppressTint(colorRange & 0xF);
                m_g2VidCellBase.SuppressTint(colorRange & 0xF);
            }
        } else {
            if (effectType != 0) {
                m_g1VidCellBase.AddResPaletteAffect(effectType, tintColor, periodLength);
                m_g2VidCellBase.AddResPaletteAffect(effectType, tintColor, periodLength);

                m_g1VidCellBase.SuppressTint(0);
                m_g2VidCellBase.SuppressTint(0);
            } else {
                m_g1VidCellBase.SetTintColor(tintColor);
                m_g2VidCellBase.SetTintColor(tintColor);
            }
        }
        break;
    case 0x10:
        if (m_currentVidCellWeapon != NULL) {
            if (m_falseColor) {
                m_g1VidCellWeaponBase.AddRangeAffect(effectType, colorRange & 0xF, tintColor, periodLength);
                m_g2VidCellWeaponBase.AddRangeAffect(effectType, colorRange & 0xF, tintColor, periodLength);

                if (effectType != 0) {
                    m_g1VidCellWeaponBase.SuppressTint(colorRange & 0xF);
                    m_g2VidCellWeaponBase.SuppressTint(colorRange & 0xF);
                }
            } else {
                if (effectType != 0) {
                    m_g1VidCellWeaponBase.AddResPaletteAffect(effectType, tintColor, periodLength);
                    m_g2VidCellWeaponBase.AddResPaletteAffect(effectType, tintColor, periodLength);

                    m_g1VidCellWeaponBase.SuppressTint(0);
                    m_g2VidCellWeaponBase.SuppressTint(0);
                } else {
                    m_g1VidCellWeaponBase.SetTintColor(tintColor);
                    m_g2VidCellWeaponBase.SetTintColor(tintColor);
                }
            }
        }
        break;
    case 0x20:
    case 0x30:
        break;
    default:
        // __FILE__: C:\Projects\Icewind2\src\Baldur\ObjAnimation.cpp
        // __LINE__: 5948
        UTIL_ASSERT(FALSE);
    }
}

// 0x6AC000
void CGameAnimationTypeMonster::SetColorEffectAll(BYTE effectType, COLORREF tintColor, BYTE periodLength)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\ObjAnimation.cpp
    // __LINE__: 5973
    UTIL_ASSERT(m_currentVidCell != NULL);

    if (m_falseColor) {
        for (BYTE colorRange = 0; colorRange < CVidPalette::NUM_RANGES; colorRange++) {
            SetColorEffect(effectType, colorRange, tintColor, periodLength);
            SetColorEffect(effectType, colorRange | 0x10, tintColor, periodLength);
        }
    } else {
        if (effectType != 0) {
            m_g1VidCellBase.AddResPaletteAffect(effectType, tintColor, periodLength);
            m_g2VidCellBase.AddResPaletteAffect(effectType, tintColor, periodLength);

            m_g1VidCellBase.SuppressTint(0);
            m_g2VidCellBase.SuppressTint(0);

            if (m_currentVidCellWeapon != NULL) {
                m_g1VidCellWeaponBase.AddResPaletteAffect(effectType, tintColor, periodLength);
                m_g2VidCellWeaponBase.AddResPaletteAffect(effectType, tintColor, periodLength);

                m_g1VidCellWeaponBase.SuppressTint(0);
                m_g2VidCellWeaponBase.SuppressTint(0);
            }
        } else {
            m_g1VidCellBase.SetTintColor(tintColor);
            m_g2VidCellBase.SetTintColor(tintColor);

            if (m_currentVidCellWeapon != NULL) {
                m_g1VidCellWeaponBase.SetTintColor(tintColor);
                m_g2VidCellWeaponBase.SetTintColor(tintColor);
            }
        }
    }
}

// 0x6AC160
void CGameAnimationTypeMonster::SetColorRange(BYTE colorRange, BYTE rangeValue)
{
    if (m_falseColor) {
        switch (colorRange & 0xF0) {
        case 0x00:
            // __FILE__: C:\Projects\Icewind2\src\Baldur\ObjAnimation.cpp
            // __LINE__: 6037
            UTIL_ASSERT(m_currentVidCell != NULL);

            m_charPalette.SetRange(colorRange & 0xF, rangeValue, *g_pBaldurChitin->GetObjectGame()->GetMasterBitmap());
            break;
        case 0x10:
            if (m_currentVidCellWeapon != NULL) {
                m_weaponPalette.SetRange(colorRange & 0xF, rangeValue, *g_pBaldurChitin->GetObjectGame()->GetMasterBitmap());
            }
            break;
        case 0x20:
        case 0x30:
            break;
        default:
            // __FILE__: C:\Projects\Icewind2\src\Baldur\ObjAnimation.cpp
            // __LINE__: 6051
            UTIL_ASSERT(FALSE);
        }
    }
}

// 0x6AC290
void CGameAnimationTypeMonster::SetColorRangeAll(BYTE rangeValue)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\ObjAnimation.cpp
    // __LINE__: 6077
    UTIL_ASSERT(m_currentVidCell != NULL);

    if (m_falseColor) {
        for (BYTE colorRange = 0; colorRange < CVidPalette::NUM_RANGES; colorRange++) {
            SetColorRange(colorRange, rangeValue);
            SetColorRange(colorRange | 0x10, rangeValue);
        }
    }
}

// 0x6AC310
void CGameAnimationTypeMonster::Render(CInfinity* pInfinity, CVidMode* pVidMode, INT nSurface, const CRect& rectFX, const CPoint& ptNewPos, const CPoint& ptReference, DWORD dwRenderFlags, COLORREF rgbTintColor, const CRect& rGCBounds, BOOL bDithered, BOOL bFadeOut, LONG posZ, BYTE transparency)
{
    // __FILE__: C:\Projects\Icewind2\src\Baldur\ObjAnimation.cpp
    // __LINE__: 6109
    UTIL_ASSERT(pInfinity != NULL && pVidMode != NULL);

    // __FILE__: C:\Projects\Icewind2\src\Baldur\ObjAnimation.cpp
    // __LINE__: 6110
    UTIL_ASSERT(m_currentVidCell != NULL);

    CPoint ptPos(ptNewPos.x, ptNewPos.y + posZ);
    CRect rFXRect(rectFX);

    if (m_currentBamDirection > m_extendDirectionTest) {
        dwRenderFlags |= CInfinity::MIRROR_FX;
    }

    dwRenderFlags |= CInfinity::FXPREP_COPYFROMBACK | 0x4;

    if (m_translucent) {
        dwRenderFlags |= 0x2;

        if (transparency != 0) {
            transparency = (transparency * 128) / 255 + 128;
        } else {
            transparency = 128;
        }
    } else {
        if (transparency != 0) {
            dwRenderFlags |= 0x2;
        }
    }

    pInfinity->FXPrep(rFXRect, dwRenderFlags, nSurface, ptPos, ptReference);

    if (pInfinity->FXLock(rFXRect, dwRenderFlags)) {
        // Each channel is the cell's and the tint's added less 255, at least
        // 0 (red from the low bytes).
        COLORREF oldTintColor = m_currentVidCell->GetTintColor();
        INT r = GetRValue(oldTintColor) + GetRValue(rgbTintColor) - 255;
        INT g = GetGValue(oldTintColor) + GetGValue(rgbTintColor) - 255;
        INT b = GetBValue(oldTintColor) + GetBValue(rgbTintColor) - 255;
        m_currentVidCell->SetTintColor(RGB(r >= 0 ? r : 0, g >= 0 ? g : 0, b >= 0 ? b : 0));

        COLORREF oldWeaponTintColor = 0;
        if (m_renderWeapons && m_currentVidCellWeapon != NULL) {
            oldWeaponTintColor = m_currentVidCellWeapon->GetTintColor();
            r = GetRValue(oldWeaponTintColor) + GetRValue(rgbTintColor) - 255;
            g = GetGValue(oldWeaponTintColor) + GetGValue(rgbTintColor) - 255;
            b = GetBValue(oldWeaponTintColor) + GetBValue(rgbTintColor) - 255;
            m_currentVidCellWeapon->SetTintColor(RGB(r >= 0 ? r : 0, g >= 0 ? g : 0, b >= 0 ? b : 0));
        }

        if (field_7D0) {
            field_7D4.GetRes()->Demand();
            m_currentVidCell->SetPalette(field_7D4.GetRes()->GetColorTable(),
                field_7D4.GetRes()->GetColorCount(),
                CVidPalette::TYPE_RESOURCE);
        }

        pInfinity->FXRender(m_currentVidCell,
            ptReference.x,
            ptReference.y,
            dwRenderFlags,
            transparency);

        if (m_renderWeapons && m_currentVidCellWeapon != NULL) {
            pInfinity->FXRender(m_currentVidCellWeapon,
                ptReference.x,
                ptReference.y,
                dwRenderFlags,
                transparency);
        }

        if (field_7D0) {
            field_7D4.GetRes()->Release();
        }

        if (m_renderWeapons && m_currentVidCellWeapon != NULL) {
            m_currentVidCellWeapon->SetTintColor(oldWeaponTintColor);
        }

        m_currentVidCell->SetTintColor(oldTintColor);

        pInfinity->FXRenderClippingPolys(ptPos.x,
            ptPos.y - posZ,
            posZ,
            ptReference,
            CRect(rGCBounds.left, rGCBounds.top - posZ, rGCBounds.right, rGCBounds.bottom - posZ),
            bDithered,
            dwRenderFlags);

        if (bFadeOut) {
            pInfinity->FXUnlock(dwRenderFlags, &rFXRect, ptPos + ptReference);
        } else {
            pInfinity->FXUnlock(dwRenderFlags, NULL, CPoint(0, 0));
        }

        pInfinity->FXBltFrom(nSurface,
            rFXRect,
            ptPos.x,
            ptPos.y,
            ptReference.x,
            ptReference.y,
            dwRenderFlags);
    }
}

// 0x6AC730
SHORT CGameAnimationTypeMonster::SetSequence(SHORT nSequence)
{
    BOOL bRandomFrame = FALSE;

    m_renderWeapons = TRUE;

    switch (nSequence) {
    case 1:
    case 5:
    case 17:
        m_renderWeapons = FALSE;
        m_currentVidCellBase = &m_g1VidCellBase;
        m_currentBamSequence = 4;

        if (m_bSplitBams) {
            m_splitBamChar = '4';

            // NOTE: Uninline.
            m_g1VidCellBase.SetResRef(CResRef(m_resRef + "G1" + m_splitBamChar), FALSE, TRUE, TRUE);
        }
        break;
    case 2:
        m_renderWeapons = FALSE;
        m_currentVidCellBase = &m_g2VidCellBase;
        m_currentBamSequence = 6;

        if (m_bSplitBams) {
            m_splitBamChar = '6';

            // NOTE: Uninline.
            m_g2VidCellBase.SetResRef(CResRef(m_resRef + "G2" + m_splitBamChar), FALSE, TRUE, TRUE);
        }
        break;
    case 3:
        m_renderWeapons = FALSE;
        m_currentVidCellBase = &m_g2VidCellBase;
        m_currentBamSequence = 5;

        if (m_bSplitBams) {
            m_splitBamChar = '5';

            // NOTE: Uninline.
            m_g2VidCellBase.SetResRef(CResRef(m_resRef + "G2" + m_splitBamChar), FALSE, TRUE, TRUE);
        }
        break;
    case 4:
        m_currentVidCellBase = &m_g1VidCellBase;

        if (m_currentVidCellWeapon != NULL) {
            m_currentVidCellWeaponBase = &m_g1VidCellWeaponBase;
        }

        m_currentBamSequence = 3;

        if (m_bSplitBams) {
            m_splitBamChar = '3';

            // NOTE: Uninline.
            m_g1VidCellBase.SetResRef(CResRef(m_resRef + "G1" + m_splitBamChar), FALSE, TRUE, TRUE);
        }
        break;
    case 6:
        if (m_currentBamSequence != 2 || m_currentVidCellBase != &m_g1VidCellBase) {
            bRandomFrame = TRUE;
        }

        m_currentVidCellBase = &m_g1VidCellBase;

        if (m_currentVidCellWeapon != NULL) {
            m_currentVidCellWeaponBase = &m_g1VidCellWeaponBase;
        }

        m_currentBamSequence = 2;

        if (m_bSplitBams) {
            m_splitBamChar = '2';

            // NOTE: Uninline.
            m_g1VidCellBase.SetResRef(CResRef(m_resRef + "G1" + m_splitBamChar), FALSE, TRUE, TRUE);
        }
        break;
    case 8:
        m_currentVidCellBase = &m_g2VidCellBase;

        if (m_currentVidCellWeapon != NULL) {
            m_currentVidCellWeaponBase = &m_g2VidCellWeaponBase;
        }

        m_currentBamSequence = m_currentShootSequence;

        if (m_bSplitBams) {
            m_splitBamChar = m_currentShootSplit;

            // NOTE: Uninline.
            m_g2VidCellBase.SetResRef(CResRef(m_resRef + "G2" + m_splitBamChar), FALSE, TRUE, TRUE);
        }
        break;
    case 9:
        m_renderWeapons = FALSE;
        m_currentVidCellBase = &m_g1VidCellBase;
        m_currentBamSequence = 5;

        if (m_bSplitBams) {
            m_splitBamChar = '5';

            // NOTE: Uninline.
            m_g1VidCellBase.SetResRef(CResRef(m_resRef + "G1" + m_splitBamChar), FALSE, TRUE, TRUE);
        }
        break;
    case 10:
        m_currentVidCellBase = &m_g1VidCellBase;

        if (m_currentVidCellWeapon != NULL) {
            m_currentVidCellWeaponBase = &m_g1VidCellWeaponBase;
        }

        m_currentBamSequence = 0;

        if (m_bSplitBams) {
            m_splitBamChar = '1';

            // NOTE: Uninline.
            m_g1VidCellBase.SetResRef(CResRef(m_resRef + "G1" + m_splitBamChar), FALSE, TRUE, TRUE);
        }
        break;
    case 11:
        m_currentVidCellBase = &m_g2VidCellBase;

        if (m_currentVidCellWeapon != NULL) {
            m_currentVidCellWeaponBase = &m_g2VidCellWeaponBase;
        }

        m_currentBamSequence = 0;
        nSequence = 0;

        if (m_bSplitBams) {
            m_splitBamChar = '\0';

            // NOTE: Uninline.
            m_g2VidCellBase.SetResRef(CResRef(m_resRef + "G2" + m_splitBamChar), FALSE, TRUE, TRUE);
        }
        break;
    case 12:
        m_currentVidCellBase = &m_g2VidCellBase;

        if (m_currentVidCellWeapon != NULL) {
            m_currentVidCellWeaponBase = &m_g2VidCellWeaponBase;
        }

        m_currentBamSequence = 1;
        nSequence = 0;

        if (m_bSplitBams) {
            m_splitBamChar = '1';

            // NOTE: Uninline.
            m_g2VidCellBase.SetResRef(CResRef(m_resRef + "G2" + m_splitBamChar), FALSE, TRUE, TRUE);
        }
        break;
    case 13:
        m_currentVidCellBase = &m_g2VidCellBase;

        if (m_currentVidCellWeapon != NULL) {
            m_currentVidCellWeaponBase = &m_g2VidCellWeaponBase;
        }

        m_currentBamSequence = 2;
        nSequence = 0;

        if (m_bSplitBams) {
            m_splitBamChar = '2';

            // NOTE: Uninline.
            m_g2VidCellBase.SetResRef(CResRef(m_resRef + "G2" + m_splitBamChar), FALSE, TRUE, TRUE);
        }
        break;
    case 14:
    case 15:
        nSequence = 7;
    case 7:
        if (m_currentBamSequence != 1 || m_currentVidCellBase != &m_g1VidCellBase) {
            bRandomFrame = TRUE;
        }

        m_currentVidCellBase = &m_g1VidCellBase;

        if (m_currentVidCellWeapon != NULL) {
            m_currentVidCellWeaponBase = &m_g1VidCellWeaponBase;
        }

        m_currentBamSequence = 1;

        if (m_bSplitBams) {
            m_splitBamChar = '\0';

            // NOTE: Uninline.
            m_g1VidCellBase.SetResRef(CResRef(m_resRef + "G1" + m_splitBamChar), FALSE, TRUE, TRUE);
        }
        break;
    default:
        // __FILE__: C:\Projects\Icewind2\src\Baldur\ObjAnimation.cpp
        // __LINE__: 6437
        UTIL_ASSERT(FALSE);
    }

    ChangeDirection(m_currentBamDirection);

    SHORT nFrame = 0;
    if (bRandomFrame) {
        SHORT nSequenceLength = m_currentVidCell->GetSequenceLength(m_currentVidCell->m_nCurrentSequence, FALSE);
        if (nSequenceLength != 0) {
            nFrame = rand() % nSequenceLength;
        }
    }
    m_currentVidCell->FrameSet(nFrame);

    if (m_renderWeapons) {
        if (m_currentVidCellWeapon != NULL) {
            m_currentVidCellWeapon->FrameSet(nFrame);
        }
    }

    if (nSequence == 1) {
        DecrementFrame();
    }

    return nSequence;
}

// 0x6BB190
void CGameAnimationTypeMonster::CalculateFxRectMax(CRect& rFx, CPoint& ptReference, LONG posZ)
{
    ptReference.x = 512;
    ptReference.y = 512;

    rFx.left = 0;
    rFx.top = 0;
    rFx.right = 1024;
    rFx.bottom = 1024;
}

// 0x6C2D70
BOOLEAN CGameAnimationTypeMonster::GetCurrentSequenceAndFrame(SHORT& nSequence, SHORT& nFrame)
{
    nSequence = m_currentVidCell->m_nCurrentSequence;
    nFrame = m_currentVidCell->m_nCurrentFrame;
    return TRUE;
}
