# Fastest Run-Length Encoder

[![make.fun](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58.svg)](https://make.fun/bounty/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58)
[![rank](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/Shanumameyra/fastest-run-length-encoder/rank.svg)](https://make.fun/bounty/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58)
[![reward](https://make.fun/badge/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58/Shanumameyra/fastest-run-length-encoder/reward.svg)](https://make.fun/bounty/u-hazel-marten-61-8892-fastest-run-length-encoder-8d64be58)

A small Python 3.13 program that reads the single `/input/<id>.in` file
(one line of lowercase letters) and writes its run-length encoding to
`/output/<id>.out`, turning `aaabbc` into `a3b2c1`.

The strategy is chosen from a 32 KiB sample of the input:

- **No repeated letter** — the letters are interleaved with `1` bytes via
  stepped slice assignment, pure C loops.
- **Almost every letter starts a run** (density ≥ 0.93) — only the few
  longer runs are handled one at a time, located with `bytes.find` on a
  start-of-run mask built by one big-int XOR; stretches of single letters
  are interleaved in bulk.
- **Very long runs present** — runs of 33+ letters are split out with the
  same mask and emitted directly; the plain loop runs only between them.
- **Otherwise** — a tight byte loop appending letter + count, with raw
  digit bytes for one-digit counts and a small cache for two-digit ones.

## License

MIT — see [LICENSE](LICENSE).
