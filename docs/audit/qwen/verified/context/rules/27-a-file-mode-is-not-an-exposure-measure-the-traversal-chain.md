# REUSABLE — a file mode is not an exposure; measure the traversal chain


A permission bit on the leaf says what the leaf permits. It does not say who can
reach the leaf. `-rw-rw-r--` is only world-readable if every directory above it
grants `x` to other, and one `750` anywhere in the chain closes the whole branch
no matter how permissive everything below it is.

**Measured instance (2026-11-26).** S5 was filed with the audit log's modes
correctly measured — `775` on the directory, `0664` on each day's file — and
concluded both "group-writable" and "world-readable". The group half holds. The
world half does not: the chain is `/home` `755` -> **`/home/edible` `750`** ->
`.local` `775` -> `.local/share` `775` -> `pare` `775` -> `audit` `775`. Other
has no `x` on `$HOME`, so no second user reaches the directory at all. The leaf
mode was right and the exposure claim drawn from it was one hop too wide.

**The habit.** When filing or re-adjudicating any finding whose severity rests on
who can read or write a path, `stat` EVERY component from `/` down, not just the
target, and put the chain in the row. Two numbers decide a permissions finding:
the leaf's mode and the narrowest `x` above it. Reporting the first without the
second is how a correct measurement produces an overstated conclusion — the same
shape as rule 20's over-reporting case, but sourced from a real measurement
rather than a bad filter, which makes it harder to spot.

**Corollary for secrets.** The reverse also holds and is worth stating: a `0600`
file under a `771` directory is still protected by its own mode, but it is
protected by ONE bit. `~/.config/llama` is `700` and `token.env` is `600` — two
independent barriers, which is why that one is clean rather than merely lucky.
