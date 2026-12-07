# Open-Source Gap Fixes (开源缺口修复)

[中文](README.md) | English

> Reference implementations of upstream gaps discovered and fixed during open-source co-build work. Each entry corresponds to a published RFC/proposal, delivered as a "proposal + ready-made implementation" pair: once upstream accepts the direction, the cost of landing it is already minimal.

## Entry Index

| Entry | Upstream repo | Related proposal | Content |
| --- | --- | --- | --- |
| `memos-span-contract/` | MemTensor/MemOS | RFC [#2656](https://github.com/MemTensor/MemOS/issues/2656) (gap list #2527) | Span-level update contract: untouched-region verification + off/warn/enforce three-mode gating; includes a git patch against main @ 3a16e5f |
| `promptfoo-strict-eval/` | promptfoo/promptfoo | [#4321 comment](https://github.com/promptfoo/promptfoo/issues/4321) (false-green eval gating) | Opt-in `--strict` gate: warning on unknown top-level keys (with a "Did you mean defaultTest.assert?" hint) + failure on zero assertions; JS implementation |
| `mem0-journal-first/` | mem0ai/mem0 | [#7982](https://github.com/mem0ai/mem0/issues/7982) (cross-store atomicity) | Journal-first change path: PENDING→APPLIED accounting, startup recovery scan, and per-scope write locks closing the TOCTOU family |
| `openviking-delivery-receipt/` | volcengine/OpenViking | [#8232](https://github.com/volcengine/OpenViking/issues/8232) (unified delivery settlement contract) | Per-delivery receipt contract: dequeue returns (message_id, delivery_id), ack/retry conditional settlement, serial slot released only when the current delivery settles; includes RFC acceptance-scenario tests |
| `mempalace-wal-recovery/` | MemPalace/mempalace | [#3050](https://github.com/MemPalace/mempalace/issues/3050) (WAL recovery contract) | wal_id-correlated pairing (falls back to sequential pairing without IDs) + fsync on intent entries + idempotent replay with dry-run default |

## Red/Blue Hardening (2026-11-26)

All five entries have passed a round of red/blue adversarial verification:

- **Red team**: 16 attack vectors (reproductions of the original defects' PoCs plus new vectors: poisoned-row injection, double application, idempotency-key collisions, malformed JSONL, crash hangs, stale ACKs, clock rollback), hitting 11 of them on the original copies.
- **Blue team**: after fixing 4 kernel-level defects plus a supplementary fix for clock rollback (RT-J5), all 16/16 defenses held.
- **Regression**: all five original test suites green, zero regressions.
- The current content of this repository is the hardened, fixed version; the upstream defects remain on their respective main branches (line-number evidence in the follow-up comments of each proposal issue).

## Common Conventions

- All implementations are **self-contained, standard library only** (the promptfoo entry is standard JavaScript) and run standalone out of the box.
- Every entry ships with regression tests covering the corresponding proposal's acceptance scenarios (crash injection, interleaved writes, late-ACK injection, etc.).
- Implementations map onto real upstream attachment points (module/function names verified line by line in the corresponding proposal drafts), ready for upstream direct reference or porting.

## Running the Tests

```bash
# Python entries (memos-span-contract / mem0-journal-first / openviking-delivery-receipt / mempalace-wal-recovery)
python3 -m unittest discover -s <entry dir>/tests -v

# promptfoo entry (Node.js built-in test runner)
node --test promptfoo-strict-eval/test_strict_eval.cjs
```

## Related

- All proposals have been published publicly in their respective repositories (account tanbopiao) and are in a peer-feedback observation period.
- Mirror: this repository and the ModelScope dataset [zongyuanroot/open-source-gap-fixes](https://www.modelscope.cn/datasets/zongyuanroot/open-source-gap-fixes) have identical content and mirror each other.
- Gap-discovery method: line-by-line source verification + community issue-family attribution; see each entry's proposal text for details.

<!-- PORTAL:START (auto portal links, do not remove) -->

---

<p align="center">
  🌐 <a href="https://www.huodouai.com">Huodou Cloud AIOS · Official Site</a> ｜
  🧩 <a href="https://www.modelscope.cn/profile/zongyuanroot">ModelScope</a> ｜
  🧭 <a href="https://github.com/tanbopiao#从这里开始--start-here">More Works · Portal</a>
</p>

<p align="center"><sub>Portal links auto-appended · Powered by YUANSHU</sub></p>
<!-- PORTAL:END -->
