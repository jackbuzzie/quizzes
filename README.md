# Quizzes

JetPunk-style browser quizzes, led by the **Sydney Trains Quiz**: name every station on the Sydney rail network.

**▶ Play:** https://jackbuzzie.com/quizzes/

![Quiz home page](home.png)

## Sydney Trains Quiz

![Sydney Trains Quiz](screenshot.png)

- **195 stations** across all nine Sydney Trains lines and three metro lines (M1, plus M2 and M3 under construction), on the network map
- One guess reveals a station on every line it serves, and the map glides to it
- Clock starts on your first guess; per-line timers freeze as each line is completed
- Zoomable, pannable map, plus a "Boxes" list view
- Shared online [leaderboards](https://jackbuzzie.com/quizzes/leaderboard): overall and per line, saved as you play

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
| **Since 4.0** | Shared leaderboards (overall and per line, ranked by stations named, then time) that save as you play, plus a [leaderboard page](https://jackbuzzie.com/quizzes/leaderboard). The clock starts on your first guess, the map glides to each station you name, and the future lines are now M2 and M3. Hints are hidden for now, and the start screen works on phones. The other quizzes got the same leaderboards. |

## Also in the collection

- **Taylor Swift Quiz:** name as many tracks as you can from her studio albums against the clock
- **5SOS Quiz:** name every track from 5 Seconds of Summer's studio albums (standard editions)
- **Blue Mountains Quiz:** name every suburb along the Great Western Highway, east to west
- **Northern Beaches Quiz:** name every major ocean beach on the peninsula, north to south
- **[make10](https://make10game.com/):** use all four digits to make 10 | a new game every day. Now at its own address and in [its own repo](https://github.com/jackbuzzie/make10).

## Tech

Plain HTML, CSS, and JavaScript, with no frameworks or build step. `index.html` is the hub page.

| File | Used by |
|---|---|
| `site.js` | Every page: feedback box, tap-twice confirm, no-name warning |
| `quiz.js` | Blue Mountains, Northern Beaches, Taylor Swift, 5SOS: leaderboard and phone layout |
| `route-quiz.js`, `route-quiz.css` | Blue Mountains and Northern Beaches: the game and its map |
| `music-quiz.js`, `music-quiz.css` | Taylor Swift and 5SOS: the game and its look |
| `official-map.js`, `simple-map.js` | Sydney Trains Quiz: the two map drawings |
| `icons/`, `previews/` | Tab and home-screen icons, and link previews |
| `api/` | The leaderboard and feedback server (a Cloudflare Worker) |
| `tools/simple_map.py` | Draws `simple-map.js` |
| [`site.css`](https://github.com/jackbuzzie/jackbuzzie.github.io/blob/main/site.css) | The hub: header, colours, and footer shared with jackbuzzie.com |

Each quiz page holds its own data (places, tracks, map drawing) and loads the shared files.

It's a personal side project. The Sydney Trains Quiz went through several versions (1.0 → 4.0), growing from a plain list into a full interactive network map.

## Credits

The Sydney Trains Quiz map is adapted from the [Sydney Rail Network Map](https://transportnsw.info/sydney-trains-network-map) © Transport for NSW, used under [CC BY](https://creativecommons.org/licenses/by/4.0/). This project is not affiliated with or endorsed by Transport for NSW.
