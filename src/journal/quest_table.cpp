#include "journal/quest_table.h"

namespace iwd2 {
namespace journal {

    // A title says what the quest is about when it opens, never how it ends.
    // clang-format off
const QuestRow kQuestRows[] = {
    // Targos
    { "docks", 1, "CHAPTER>=1", "Goblins on the docks of Targos",
      "739o 15154c 27866c 1479c 797e 6178e" },
    { "warehouse", 1, "BROGAN_QUEST>=2", "Brogan's warehouse",
      "27682o 27686c 27683c 27684c 27685e" },
    { "wounded-soldier", 1, "", "The wounded soldier on the docks",
      "1476o 1478c 27591m 1477e" },
    { "captains-mother", 1, "", "Captain Hedron's mother",
      "2568o 466m 467c 754c 2569e 2571e" },
    { "missing-cat", 1, "", "Firtha's missing cat",
      "1346e" },
    { "braehg", 1, "", "Guthewulfe's drinking bet",
      "7424o 7425e" },
    { "weeping-widow", 1, "VEIRA_QUEST_END>=1", "The ghost of the Weeping Widow",
      "7236o 9714o 28054o 7237c 745c 28052c 28053c 28048c 28049c 28050c 28051m 7235e" },
    { "strange-bottle", 1, "ELYTHARRA_TEAR>=1", "The bottle nobody wants to open",
      "7238o 7890c 276c 277c 9728c 28053c 28050c" },
    { "traitor", 1, "EXPOSE_PHAEN_QUEST>=2", "A traitor in Targos",
      "275o 9616m 9718m 9619c 9620c 283e 285e" },
    { "sick-diviner", 1, "VALIN_SAVED>=2", "The sick diviner",
      "5132o 282o 8068c 8058c 8059c 8067c 284e" },
    { "mend-palisade", 1, "CHAPTER>=1", "Mending the Palisade",
      "800o 15592c 15593c 15595c 1438c 15693c 15159c 27867c 1439c 15694c 17060c 802e 10779e" },
    { "arrows", 1, "CHAPTER>=1", "Arrows for the archers",
      "802o 10779o 11565c 15712c 15713c 15714c 20728c 20730c 10780e" },
    { "dead-goblin", 1, "CHAPTER>=1", "What the dead goblin knows",
      "10780o 4686m 9719c 9720c 9721c 10781e 10782e" },
    { "iron-collar", 1, "CHAPTER>=1", "The Iron Collar mercenaries",
      "10781o 10782o 1505m 1506c 28151c 37697c 1548c 11522c 37771c 10783e 10784e" },
    { "palisade-attack", 1, "CHAPTER>=1", "The attack on the Palisade",
      "10783o 10784o 27868c 29429c 6179e" },
    { "catapult", 1, "CATAPULT_QUEST>=3", "Caulder's catapult",
      "12735o 14622c 14725c 14822e" },
    { "barrel-bet", 1, "", "Gable's bet",
      "12737o 12738e" },
    { "thirsty-mercenary", 1, "", "A drink for Niles",
      "10633o 10634e 10636e" },
    { "love-letter", 4, "50DRAGON>=5", "A letter to Captain Mariner",
      "28450o 25120c 28451c 25119c 961c 966e 967m 32557e" },

    // Shaengarne and the Horde Fortress
    { "shaengarne-bridge", 1, "CHAPTER>=2", "The Shaengarne Bridge",
      "6179o 36490c 36491c 36494c 27883c 6181e 6186e" },
    { "horde-fortress", 1, "CHAPTER>=2", "The horde fortress",
      "6181o 6186o 16061c 16063c 16066m 15928c 635c 636c 16069c 6187e" },
    { "dereths-home", 1, "SR_CLEARED_HOUSE>=4", "Orcs in Dereth's home",
      "22466o 35654e 35655e" },
    { "dereths-wife", 1, "", "Dereth's missing wife",
      "183o 35656o 35891c 2215m 2216m 33415m 2124e 35657e" },
    { "captive-villagers", 1, "", "The captive villagers",
      "35941o 35942o 2386o 2387o 2388m 36263m 2445m 2447m 35943e 35944e 35946e 35947e 2389e" },
    { "orc-chieftain", 1, "SR_TORAK_DEAD>=1 SR_SLAY_TORAK>=5", "The chieftain of the orcs",
      "36210o 36211c 2389o 2390e" },
    { "dam", 1, "DESTROY_DAM_QUEST>=4", "The dam on the Shaengarne",
      "2138o 35945o 35949c 35948m 28186e 2139e 32127e" },
    { "moonblade", 1, "", "Emma's stolen sword",
      "2287o 2288o 2289o 2290o 36400o 36401o 2446c 2292e 36402e 36403e 36404e 36405e 36406e" },
    { "rebuild-village", 1, "", "Rebuilding the logging village",
      "2393o 2394e" },
    { "orc-lookout", 1, "", "The orc lookout on the river",
      "35892o 2219m" },
    { "war-drums", 1, "", "The war drums of the horde",
      "16064o" },
    { "braston", 1, "", "Ennelia's friend Braston",
      "16065o 16067m 637e 16068e" },
    { "warren-feud", 1, "30YQUOG_QUEST>=3 KRUNBARS_BRACERS_QUEST>=3", "The quarrel of Yquog and Kruntur",
      "31638o 31802o 31796c 31658c 31645c 31800e 31661e 31666e 31801e 31809e" },
    { "goblin-food", 1, "", "Food for Pondmuk",
      "15776o 15777e 15778e 15901m" },

    // The Western Pass and the ice temple
    { "reinforcements", 2, "CHAPTER>=3", "The reinforcements at the Western Pass",
      "6187o 18913c 18914c 7502e 7477e" },
    { "wake-oswald", 2, "40OSWALDAWAKE>=2", "Waking Oswald",
      "18915o 23696c 18917e" },
    { "airship", 2, "40MENDINGSPELL>=3", "Repairing the airship",
      "18853o 19139o 19143c 29233m 19272e 24164e 24165e" },
    { "oswalds-equipment", 2, "", "Oswald's lost equipment",
      "18851o 18862e" },
    { "beetle-nest", 2, "", "The beetle nest by the airship",
      "18852o 18863e 18864e" },
    { "verbeeg", 2, "GOUBLIKA_DEAD>=1", "Goublika and his giants",
      "18079o 34676o 28785m 18089e 18091e 18092e 34219e 34220e 28780e 28781e 28782e" },
    { "captain-yurst", 2, "", "A cry for help in the foothills",
      "34762o 20802o 21668c 21669c 21671e" },
    { "foothill-traps", 2, "40YURSTTRAPS>=2", "Traps in the foothills",
      "23531o" },
    { "foothill-cult", 2, "BEODAEWN_DEAD>=1", "The cult in the foothills",
      "18561o 7722c 7728c" },
    { "glacier", 2, "CHAPTER>=3", "The glacier across the pass",
      "18850o 6957c 6983c 24153c 24155c 24156c 24158c 22009c 31895c 31896c 34857c 29008c 18557c "
      "21698c 21724c 24161c 24159c 24160e" },
    { "ice-doors", 2, "", "The doors of ice",
      "22964o 22965e" },
    { "ice-blockade", 2, "", "The blocked way through the glacier",
      "22968o 22969e 22970e" },
    { "free-nathaniel", 2, "41NATEFREEQUEST>=3", "The prisoner who knows us",
      "39794o 24120o 23489m 23490o 33679m 24121e 24146e" },
    { "nathaniels-equipment", 2, "41NATEEQUIPMENTQUEST>=3", "Nathaniel's equipment",
      "24147o 40881m 40882m 24162m 24163m 24148e" },
    { "zack", 2, "", "A note from Zack",
      "22971o 18898e" },
    { "spider-mount", 2, "", "Zack's missing mount",
      "32188o 32189e" },
    { "temple-facts", 2, "", "Zack's questions about the temple",
      "32200o 32201e" },
    { "white-abishai", 2, "", "The voice in Xhaan's head",
      "31584o 33680m 33681m 31585e" },

    // The Wandering Village, the Fell Wood and the river caves
    { "road-to-kuldahar", 4, "CHAPTER>=5", "The road to Kuldahar",
      "24160o 7477o 6097c 6099c 28868m" },
    { "suomas-favours", 4, "50SUOMA_HELP>=5", "Favours for the Wandering Village",
      "2703o 2704c 2705c 2706c 2707e" },
    { "missing-children", 4, "50VENLA_CHILDREN>=2", "The missing children",
      "3175o 8461o 8462o 3191c 8463c 8126c 8127c 8128c 34747c 3173e" },
    { "frostrose", 4, "50VENLA_ROSE>=2", "Frostrose for Venla",
      "3180o 3179e" },
    { "barrow-wight", 4, "50TAHVO_WIGHT>=2", "The furious ghost of the hunting grounds",
      "4403o 4406c 5665c 5666c 38410c 4404e" },
    { "kyosti", 4, "50KURTTU_GHOST>=2", "What happened to Kyosti",
      "4733o 4735c 4737c 4738c 6157c 8421c 8422c 8305c 37610m 4734e" },
    { "restless-dead", 4, "", "The ghost-lights of the Fell Wood",
      "8421o 33454m 33728c 31887e 2710e" },
    { "fell-wood", 4, "AR5003_DARK_TREE_CLEAR>=2", "The way through the Fell Wood",
      "2707o 8419o 8420c 37865m 40885m 38160m 38361m 33414e" },
    { "hunters-love", 4, "50JARI_GIFT>=2", "Jari's hunting contest",
      "5061o 5062e 5063e" },
    { "river-caves", 4, "51BARUD_OFFER>=3", "Barud and the river caves",
      "9177o 9178c 29165c 9214e 34400e" },
    { "barud-and-monks", 4, "51BARUD_MONKS>=2", "Barud and the monks",
      "9214o 34400o 9215c 28813c 10130m 9216e 34402e" },
    { "mining-tools", 4, "", "Mining tools for the river caves",
      "8670o 9176e" },
    { "crossbow", 4, "", "The duergar's crossbow",
      "31048m 31049o 31050e 31051e 31052e 31053e" },

    // The Black Raven Monastery and the Underdark
    { "underdark-passage", 4, "52MOROHEM_MASTER>=9", "The passage to the Underdark",
      "10462o 10742o 10463c 10464c 10465c 10743c 10745c 10747c 32061c 32062c 9878m 47027m 10931c "
      "10932c 10746e 10466e" },
    { "ravens-tomb", 4, "", "Ven and the Black Raven's tomb",
      "10025o 10026c 10027e 10028e 10498e 10744e" },
    { "lost-ring", 4, "52NONIN_RING>=4", "Nonin's lost ring",
      "9831o 9832c 9833e" },
    { "sersas-training", 4, "52SERSA_TRAIN>=2", "Sersa's training",
      "9955o 9994c 9956e 9957e" },
    { "driders", 4, "VICISCAMERA_QUEST>=2", "What makes the driders",
      "32857o 22420m 22313m 35736c 39488c 22513e" },
    { "ginafae", 4, "", "Malavon's sister",
      "32857o 22313m 22314c 22315c 32866e 32859e" },
    { "assassins", 4, "", "The assassins in the great cavern",
      "38814o 35617e" },
    { "flesh-golem", 4, "53PCGOLEM_PROTECT>=1", "The inanimate golem",
      "27325o 35735c 27327c" },
    { "flayers-stone", 4, "", "The mind flayer's stone",
      "22747o 22748e 22749e" },
    { "citadel", 4, "CHAPTER>=5", "The portals of the Z'hinda Citadel",
      "22513o 22278c" },

    // Kuldahar, Chult, Dragon's Eye and the Fields of Slaughter
    { "priest-of-bane", 6, "60HIEPHERUS_QUEST>=2", "The priest of Bane in Kuldahar Pass",
      "28868o 28869c 28870c 28871c 38815c 39077c 38817e" },
    { "watchtower-key", 6, "60KEY_QUEST>=3", "Gerbash and the watchtower key",
      "38816o 28909c 39167c 38062c 38063c 39283c 39078c 38818e" },
    { "sheemish", 6, "", "Word for Sheemish's father",
      "39166o 39165m 28906m 28907e 28908e" },
    { "orricks-tower", 6, "", "The guard of Orrick's tower",
      "38572o 38573e" },
    { "mourning-spirit", 6, "60EGENIA_GONE>=1", "The spirit in the burned house",
      "38952o 38953c 38954c 38955c 38956c 39075c 38957c 39076e" },
    { "crossroads", 6, "CROSSROADS_QUEST>=4", "The crossroads to Chult",
      "29273o 31234c 32426c 32525c 24016c 29274e" },
    { "chult-envoy", 6, "CROSSROADS_QUEST>=4", "The envoy from Dragon's Eye",
      "32282o 32430o 32526o 32967m 32287m 32290e 24016e 159e" },
    { "serpent-treasury", 6, "60TREASURY_DOORS_OPENED>=1", "The lock of the temple treasury",
      "41241o 31312o 32960c 31313c" },
    { "cabal-duel", 6, "60DUEL_CCS>=5", "A duel with the Coiled Cabal",
      "31269o 31270e" },
    { "road-to-hand", 6, "CHAPTER>=6", "The road to the Severed Hand",
      "29274o 35065m" },
    { "prison-gate", 6, "61NHEEROGATEQUEST>=4", "The prison gate in Dragon's Eye",
      "24633o 25799c 35047c 34983c" },
    { "nheeros-companion", 6, "61NHEEROFINDQUEST>=4", "Nheero's missing companion",
      "35053o 35068c 35756m 35758c 34990c" },
    { "nheeros-brew", 6, "61NHEEROMISSIONQUEST>=9", "Nheero's brew",
      "35056o 35051m 35052m 34992c 35059c 35060c 35061c 35062c 41362c 35063e" },
    { "lost-boy", 6, "", "The lost boy in Dragon's Eye",
      "35227o 35228c 35229e" },
    { "same-day", 6, "AR6200_REVEALED>=1", "The same day again",
      "35850o 36734o 35806c 35851c 35852c 35853c 35871c 36055c 36056c 36057c 36058c 36559c 36077c "
      "36311m 36312m 36828m 36829m 35828m 35829c 35830c 36025m 36076m 36102m 36103m 36104m 36105m "
      "41371m 41383c 41384c 41385c 41386c 41387c 41388c" },
    { "lich", 6, "KILL_MDARFEIN_QUEST>=5", "The lich and the dread orcs",
      "16652o" },
    { "escaped-cleric", 6, "FIND_ELVEN_CLERIC>=2", "The escaped elf",
      "16653o 3003e" },
    { "fields", 6, "PURIFY_FIELDS>=2", "The restless Fields of Slaughter",
      "3003o 24964c 24955e 25735e" },

    // The Severed Hand
    { "zaems-death", 6, "SH_CEDRIN_DEAD>=1", "The death of Zaem Astyr",
      "36980o 29753o 36981c 36982c 36983c 36984c 36985o 36986o 29754c 29755o 29756o 29758c 29759c "
      "29831c 29832c 29833c 29834c 29836c 29893c 29894c 29895c 29896c 29897c 29898c 29634c 36988c "
      "36989c 36990c 36991c 37142c 37300c 37301c 37302c 37383c 37384c 37385c 29835e 30324e 30325e "
      "30326e 37298e 37303e 37386e" },
    { "food-thief", 6, "SH_FOOD_THIEF>=4", "Who steals the slaves' food",
      "25999o 26000o 26001o 26002c 26003c 29529c 29630m 29631c 29632c 37141c 26004e 26005e" },
    { "hungry-creature", 6, "SH_FIND_FOOD_SCROLLS>=4", "Food for a starving creature",
      "29633o 37143o 29635e 37144e" },
    { "vylu", 6, "SH_HELP_VYLU>=5", "Vylu's pranks",
      "26057o 26058o 26059o 26060o 29990c 39735c 26062c 27061c 29991c 26061e 26063e" },
    { "wrong-plans", 6, "SH_ALTER_PLANS>=4", "Ysha's building plans",
      "27775o 29892c 37304c 27776e" },
    { "portal-puzzle", 6, "SH_TOWER_PUZZLE>=4", "The portals of the Mage's Tower",
      "30317o 30318o 30319o 30320e 30321e" },
    { "vese-errand", 6, "", "An errand for Vese",
      "30321o 30322e" },
    { "immortal-demons", 6, "", "The demons that do not die",
      "26387o 26591o 26592c 26593c 26486m 26487c 26488c 26489m 26490o 41361e" },
    { "slaves", 6, "SH_FREE_SLAVES>=4", "Freedom for the slaves",
      "26390o 26394m 26391e 26392e" },
    { "delegate-pass", 6, "SH_HAS_PASS>=1", "A pass from the Minister",
      "6231o 36175o 36176o 36177o 27058o 27060o 25862e 37463e" },
    { "jailed-envoy", 6, "", "The envoy who brought the cakes",
      "25860o 37461o 25861c 37462c" },
    { "ilmater-ritual", 6, "SH_PERFORM_ILLMATER_RITUAL>=5", "The ritual of Ilmater",
      "32254o 24973o 32699c 24355e 24974e" },
    { "xvim-pact", 6, "SH_KILL_SLAVES>=5", "The bargain with Iyachtu Xvim",
      "24408o 25416e 25437e" },
    { "radiant-pool", 6, "SH_PURIFY_POOL>=4", "The radiant pool",
      "33757o 33758o 24975e" },
    { "barracks", 6, "SH_STOP_GUARDS>=5", "The barracks on the fourth floor",
      "31418o 31419o 31420o 31421o 31423e" },
    { "dragonkin", 6, "UNHIDE_BUVAI>=1", "The envoy of the dragonkin",
      "31422o 32255o 24537c 24561c 24562c 24563c 24699c" },
    { "ormis", 6, "SH_ORMIS_ANTIDOTE>=2", "The prisoner who is no man",
      "24710o 47032o 24708e 24709e 41332e" },
    { "puddy", 6, "SH_PUDDY_HOME>=4", "A way home for Puddy",
      "23111o 33761c 23112e" },
    { "mythal", 6, "", "The corrupted mythal",
      "33759o 33760e" },
};
    // clang-format on

    const int kQuestRowCount = static_cast<int>(sizeof(kQuestRows) / sizeof(kQuestRows[0]));

    const char* const kNoQuestEntries =
        // the tales between the chapters
        "14448 14449 14450 14452 14453 14454 19435 "
        // Targos
        "792 1350 7239 9722 9727 12736 15164 24278 24279 24280 "
        // Shaengarne and the Horde Fortress
        "2125 2137 2391 2392 2395 2480 2481 2482 13925 36362 37968 "
        // the Western Pass and the ice temple
        "18539 23488 23697 23970 23971 23972 28783 33609 34231 40877 40878 40879 40880 41010 "
        // the Wandering Village and the river caves
        "6100 6572 6594 7747 8492 8493 8494 8597 8669 9217 9218 9219 9220 9327 9328 9329 11464 13923 "
        // the monastery and the Underdark
        "22419 22421 22511 22512 22900 27313 27322 32905 35518 35616 35730 35731 35732 35733 35734 "
        // Kuldahar, Chult, Dragon's Eye and the Fields of Slaughter
        "2953 9099 21763 30653 31180 32431 32527 32939 35029 35030 35049 35050 35064 35067 35069 35070 "
        "35072 35073 35075 35076 35081 35082 35083 35084 35314 35315 35316 35469 35846 35847 35848 35849 "
        "36037 36569 36570 39071 "
        // three item texts the yuan-ti treasurer's dialogue adds by mistake
        "32629 32630 32631 "
        // the Severed Hand
        "25858 25859 25863 26386 26576 26590 27939 28602 30174 30278 33756 34051 34097 34129 34178 34202 "
        "34931 36979 37459 37460 37464 ";

} // namespace journal
} // namespace iwd2
