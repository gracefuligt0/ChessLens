# ChessLens v1.4.1 — calmer evaluation bar

- Matched the standard Chess.com bar's measured centipawn-to-fill scale: 0.00 → 50%, +1.00 → 61.25%, +2.00 → 72.5%; ordinary scores stop at 5%/95%. Forced mates and final wins can fill the bar.
- Matched the browser bar's one-second ease-in animation.
- Removed shallow intermediate evaluation updates. The bar now displays the settled result of its position search.
- Removed the reset to 50% after every move. While calculating the next position, it holds the previous fill briefly, dims it and replaces the score with an analysing indicator. Brief capture animations retain the fill; another game resets it.
- Kept move assistance and the evaluation bar independent. Your saved choices are preserved.

The fill curve was compared against 17 inputs to Chess.com's standard public analysis bar. Regression checks cover scale, animation timing, orientation, pending state, capture animations, game changes, and toggles. ChessLens still uses its local Stockfish engine, whose scores may differ from Chess.com's search.

Download **ChessLens-v1.4.1-Windows-x64.zip**, extract it, and run ChessLens.exe. Update both the desktop app and connector, reload ChessLens in your browser's extensions page, confirm **1.4.1**, then refresh Chess.com. Source and checksums accompany the download.
