# ChessLens v1.4.0 — evaluation bar

Added a position evaluation bar immediately left of the board. It updates on both players' turns using a separate Stockfish search and works with move assistance turned off.

## Use evaluation only

Open **Options**, switch **Move assistance** off, and switch **Evaluation bar** on. Both options are also available in the tray menu, and the choices are saved. This hides all best-move, idea, natural-move and premove markers and recommendation rows while keeping the bar active.

The white/black segments follow board orientation. Numeric scores always use White's perspective: positive favours White, negative favours Black. Mate and game-over results have corresponding labels. A fresh position shows an analysing placeholder while its score loads. Old position/tab scores are discarded; pause hides and stops the bar.

## Download and update

Download **ChessLens-v1.4.0-Windows-x64.zip**, choose **Extract All**, and run **ChessLens.exe** from the extracted folder. The complete desktop app and both browser connectors are included. Keep the companion files beside the executable.

**Update both the desktop app and browser connector.** Reload ChessLens at your browser's extensions page, confirm connector version **1.4.0**, then refresh Chess.com. Chrome, Edge and Brave use Browser-Connector; Firefox uses Firefox-Connector/manifest.json through Load Temporary Add-on. Full instructions are in the README and SETUP.html.

Validated with 98 desktop/engine regression checks, 12 browser layout checks, and evaluation-only integration tests in Chrome, Edge, Brave and Firefox. Source and checksums accompany the portable Windows download.
