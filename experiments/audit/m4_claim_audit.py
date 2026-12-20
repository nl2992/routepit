"""ROADMAP_V3 M4: E2-style zero-context claim audit after the M3 restructure (D-069). One gpt-6.1-sol call at
medium effort, `codex exec --ephemeral` read-only, files inlined. Paper files and raw result files only: no logs,
decision log, tracker or executor summary. Writes the prompt and the raw response under .aris/traces/."""
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from routepit.llm.codex_chat import Codex  # noqa: E402

PAPER = ["paper/main.tex", "paper/sections_v2/method_v2.tex", "paper/sections_v2/results.tex", "paper/sections_v2/theory.tex", "paper/sections_v2/stat_checks.tex"]
RES = ["experiments/v2/results_" + x + ".json" for x in (
    "d1_d4", "b7_specs_v21", "b7_specs_v21_deepseek-flash", "b7_specs_v21_gemma3-12b", "e1_paired_bootstrap", "e1_pairs", "s1_salvage",
    "d3_deepseek_tokens", "b6b_transfer_oracle", "e07_decomposed_v3", "e06b_neutral_compare", "r21_model_repair",
    "b24_query_transfer_deepseek-flash", "b25_nli_transfer_deepseek-flash", "b26_direct_verified_transfer_deepseek-flash",
    "t1_blind_ceiling", "t3_monotone_check", "t3b_dense_grid", "m1_class_metrics", "m2_provider_level")] + ["experiments/analysis/results_null_contract.json"]
HEAD = """You are a paper-to-evidence auditor with ZERO prior context about this research. You receive only paper source files and raw result files, inlined below. Verify that every quantitative claim in the paper's main text (abstract to conclusion and limitations) and in the appendices "Systems and budget", "Formal properties" and "Statistical checks" matches the raw evidence. The appendix section "Results for the earlier formats", the per-template table and the named-assumptions appendix were audited separately and are out of scope; claims elsewhere that cite them only need a plausibility note.

Item counts per split: pilot 181, transfer 95, perturbation set 1 120, set 2 110, modality 126. Stored accuracies are rounded to 3 decimals; where a paper value differs from naive rounding, recover the count as round(value x n) and judge against count/n.

Protocol: (A) extract every number, comparison or scope statement (location, exact text, value); (B) trace each to the result file and key that supports it, giving the evidence value; (C) check for number inflation, best-run cherry-picking (ranges should span both runs), config mismatch (which verifier arm, which model, which label regime), aggregation mismatch, delta/arithmetic errors, caption-table mismatch, and scope overclaim. Facts from provider documentation, citations or code are outside the evidence: mark them missing_evidence briefly and move on.

Output: first a markdown table with columns claim_id | location | paper_text (short) | paper_value | evidence_file:key | evidence_value | status (exact_match / rounding_ok / ambiguous_mapping / missing_evidence / config_mismatch / aggregation_mismatch / number_mismatch / scope_overclaim / unsupported_claim) | details. Then a section "Issues" listing every non-match with the fix. Then a final line "Overall verdict: PASS | WARN | FAIL".
"""


def main():
    prompt = HEAD + "".join(f"\n===== FILE: {f} =====\n{(ROOT / f).read_text(encoding='utf-8')}" for f in PAPER + RES)
    out = ROOT / ".aris/traces/paper-claim-audit/2026-12-20_run03"
    out.mkdir(parents=True, exist_ok=True)
    (out / "prompt.txt").write_text(prompt, encoding="utf-8")
    print(len(prompt), "chars")
    if "--dry-run" in sys.argv:
        return
    cx = Codex(max_calls=1, model="gpt-6.1-sol", effort="medium", timeout_s=3000)
    try:
        text = cx.ask(prompt)
    except Exception as e:
        (out / "response.md").write_text(f"REVIEW_UNAVAILABLE: {type(e).__name__}: {e}", encoding="utf-8")
        print("REVIEW_UNAVAILABLE", e, cx.summary()); return
    (out / "response.md").write_text(text, encoding="utf-8")
    print(cx.summary()); print(text[-3000:])


if __name__ == "__main__":
    main()
