# Scene tunables are declared as data

Date: 2026-05-04. Status: accepted.

A scene looks right only after somebody has watched it on a real lamp and adjusted it.
Numbers buried in the scene's code are hard to find and easy to break.

Each scene therefore declares its tunables in a TOML file beside its code, and reads no number from anywhere else.
We accept one more file for each scene, and a loader.
