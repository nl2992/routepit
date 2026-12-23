"""ARIS auto-review-loop round on the compiled manuscript only (D-113). One gpt-6.1-sol call at medium effort,
`codex exec --ephemeral` read-only, the PDF text inlined. No repo files, logs or executor summary.
Usage: aris_round_review.py <run_dir_name> [--dry-run]"""
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))
from routepit.llm.codex_chat import Codex  # noqa: E402

HEAD = """You are a senior reviewer for ACL/EMNLP (long paper track). You see only the submitted manuscript below (text extracted from the compiled PDF; tables may be flattened). Review it as a real venue reviewer would.

1. Give ACL scores: Soundness (1-5), Excitement (1-5), Overall (1-5), and also a single 1-10 score for a top venue.
2. List the remaining weaknesses ranked by severity. For each, give the MINIMUM fix: a text change, an analysis of results the paper already has, or a small experiment. Say which fixes would change the score most.
3. List the paper's real strengths, briefly, and say whether the paper sells them as strongly as its evidence allows. Point out any place where the writing undersells a result or adds caveats beyond what the evidence requires, as well as any place it oversells.
4. Verdict: ready / almost / not ready for submission.

Be adversarial but fair; do not manufacture findings. Do not propose replacing human gold labels with model output. Keep fixes within an 8-page body (cuts preferred over additions).

Output format: "Score: X/10" on its own line, "Verdict: ..." on its own line, then the sections above.
"""


def main():
    run = sys.argv[1]
    txt = subprocess.run(["pdftotext", "-enc", "UTF-8", "-layout", str(ROOT / "paper/main.pdf"), "-"], capture_output=True, text=True, encoding="utf-8").stdout
    prompt = HEAD + "\n===== MANUSCRIPT =====\n" + txt
    out = ROOT / ".aris/traces/auto-review-loop" / run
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
    print(cx.summary()); print(text[:6000])


if __name__ == "__main__":
    main()
