# Property tests for liquidpy

Tests encode general invariants restored by historical fixes: round-trips,
idempotence, ordering stability, nil/type propagation, alias equivalence,
sandbox overlay behavior, and parser state isolation. Offline and deterministic;
temp files only under tmp_path.

Run from the worktree:

    /home/pwwang/github/liquidpy/.venv/bin/python -m pytest tests/property -p no:cacheprovider -o addopts="" -q

Hypothesis uses settings(max_examples=50, deadline=None, database=None), with
reduced max_examples (15-25) on heavier multi-mode tests to stay under 30 s.
