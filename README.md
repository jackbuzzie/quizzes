# Quizzes

JetPunk-style browser quizzes, led by **The Train Game**: name every station on the Sydney rail network.

**▶ Play:** https://jackbuzzie.com/quizzes/

![Quiz home page](home.png)

## The Train Game

![The Train Game](screenshot.png)

- **195 stations** across all nine Sydney Trains lines and three metro lines (M1, plus M2 and M3 under construction), on the network map
- One guess reveals a station on every line it serves, and the map glides to it
- Clock starts on your first guess; per-line timers freeze as each line is completed
- Zoomable, pannable map, plus a "Boxes" list view
- Shared online [leaderboards](https://jackbuzzie.com/quizzes/leaderboard.html): overall and per line, saved as you play

## Patch notes

| Version | Changes |
|---|---|
| **1.0** | Text quiz: name the T1, T9 and Metro stations before a 15-minute countdown runs out. |
| **1.1** | Redesign with a start screen and a timer for each line. |
| **1.2** | Hints that reveal a station one letter at a time. |
| **2.0** | First map version: the M1 Metro on a zoomable, pannable map. Found stations pulse, and common nicknames are accepted. |
| **3.0** | The full network: 176 stations across all nine Sydney Trains lines and the M1. Shared stations only need one guess. |
| **3.1** | "Boxes" list view as an alternative to the map. |
| **3.2** | Map redrawn in the style of TripView's network map, with labels angled like the official map. Adds the future metro lines (195 stations), and the map can be explored after the game ends. |
| **3.3** | Official-style station markers: a dot per line, grey pills at interchanges, and Ⓜ roundels on the metro. |
| **4.0** | Built on the official Transport for NSW network map artwork, with each answer revealed exactly where its name prints on the real map. |
| **Since 4.0** | Shared Google Sheets leaderboards (overall and per line, ranked by stations named, then time) that save as you play, plus a [leaderboard page](https://jackbuzzie.com/quizzes/leaderboard.html). The clock starts on your first guess, the map glides to each station you name, and the future lines are now M2 and M3. Hints are hidden for now, and the start screen works on phones. The other quizzes got the same leaderboards. |

## Also in the collection

- **Taylor Swift Discography Quiz:** name as many tracks as you can from her studio albums against the clock
- **Blue Mountains Suburbs Quiz:** name every suburb along the Great Western Highway, east to west
- **Northern Beaches Quiz:** name every major ocean beach on the peninsula, north to south
- **[make10](https://make10game.com/):** the Sydney train carriage game, now at its own address and in [its own repo](https://github.com/jackbuzzie/make10). Use all four digits of a carriage number to make 10. A timed daily puzzle with shareable results, or unlimited play. Choose Easy (join digits), Normal (any order) or Hard (digits in order), with Simple (+ − × ÷) or Advanced (adds powers, square roots and factorials) operators

## Tech

Plain HTML, CSS and JavaScript, with no frameworks or build step. `index.html` is the hub page.

| File | Used by |
|---|---|
| `site.js` | Every page: feedback box, tap-twice confirm, no-name warning |
| `quiz.js` | Blue Mountains, Northern Beaches, Taylor Swift: leaderboard and phone layout |
| `route-quiz.js`, `route-quiz.css` | Blue Mountains and Northern Beaches: the game and its map |
| `icons/` | Tab and home-screen icons |

Each quiz page holds its own data (places, tracks, map drawing) and loads the shared files.

It's a personal side project. The Train Game went through several versions (1.0 → 4.0), growing from a plain list into a full interactive network map.

## Credits

The Train Game map is adapted from the [Sydney Rail Network Map](https://transportnsw.info/sydney-trains-network-map) © Transport for NSW, used under [CC BY](https://creativecommons.org/licenses/by/4.0/). This project is not affiliated with or endorsed by Transport for NSW.
