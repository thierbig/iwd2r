# What iwd2r can tell us, if you let it

The launcher asks you once: "May iwd2r tell us what you play with?" If you say no, or don't answer, nothing is ever sent. If you say no, it doesn't ask again.

Some versions don't have the question. Those never send anything.

## What for

We can't test every mix of game version, parts and mods. What people really play with shows us what to test and fix first, and how far into the game they get.

## What is sent

One short text, at most once a day: right after you say yes, and then when the launcher starts. It looks like this:

```json
{
  "format": 1,
  "number": "93db29b9eb056c45bb0af572c1526b2d",
  "iwd2r": "0.1.0",
  "system": "windows",
  "games": [ "original", "enhanced", "enhanced-mods" ],
  "enhanced_edition": { "version": "3.4.2", "parts": [ 1000, 30 ] },
  "hd_pack": [ { "part": "maps", "version": 3 } ],
  "mods": [ { "game": "enhanced-mods", "name": "cdtweaks", "version": "v18", "parts": [ 3083 ] } ],
  "other_mods": 1,
  "newest_saves": [
    { "game": "enhanced-mods", "chapter": 2, "hours": 412, "difficulty": 3, "heroes": [ { "fighter": 6 }, { "cleric": 5, "rogue": 1 } ] }
  ]
}
```

| | |
|---|---|
| `format` | the kind of text this is |
| `number` | a random number, made when you say yes. It is not made from anything on your computer. It lets us count you once, not once a day |
| `iwd2r`, `system` | the version of iwd2r; `windows`, `linux` or `mac` |
| `games` | which games are installed, and which of them with mods |
| `enhanced_edition` | the version of the Enhanced Edition and the numbers of its parts |
| `hd_pack` | the parts of the HD pack and their versions |
| `mods` | name, version and chosen parts of the mods that the launcher fetched from a public page on GitHub |
| `other_mods` | how many other mods there are. Their names are not sent |
| `newest_saves` | from the newest save of each game: the chapter, the hours that have passed in the game (not how long you have played), and the classes and levels of the party; and the difficulty from that game's settings |

"See what is sent" in the launcher shows the exact text for your computer, before you decide and at any time after.

Never sent: the names of your characters and saves, your saves themselves, your achievements, your name or your computer's name, folders and file names, the language of your system.

As with every website, your internet address is visible to the company that runs the server (Cloudflare) while the text arrives. We don't store it, don't log it and don't look at it.

## How to switch it off

Settings, "Sharing". From then on nothing is sent, and the random number is deleted from your computer. If you switch it on again later you get a new number, and we can't tell that it is you.

## How to have it deleted

1. Settings, "Sharing", shows your number while it is on. **Copy it before you switch this off**; afterwards nobody can tell which rows were yours.
2. Send it to us in [an issue](https://github.com/thierbig/iwd2r/issues) with the word "delete". The number says nothing about you.

We delete everything stored under it. Cloudflare's own backup forgets it 7 days later.

## Where it goes

To a small server of ours at Cloudflare. Its whole program is in [server/facts](../server/facts), and the part of the launcher that makes the text is [launcher/core/facts.cpp](../launcher/core/facts.cpp).
