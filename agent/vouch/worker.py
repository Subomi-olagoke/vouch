"""Worker agents — the labor side of the Vouch market.

An honest worker reads the source document and extracts the answer to a job's
question, backed by a verbatim quote (Claude, structured output). An adversarial
worker fabricates — it returns a plausible-but-false value/quote that the
deterministic challenger will catch and slash. Both stake CSPR to participate.

Model defaults to claude-opus-4-8; set VOUCH_WORKER_MODEL=claude-haiku-4-5 to
cut cost on the high-volume extraction loop (your call — Haiku is ~5x cheaper).
Without an ANTHROPIC_API_KEY the worker runs a deterministic offline path so the
market is testable with zero spend.
"""

import os
from dataclasses import dataclass

from .sources import DOCS, Job
from .verifier import normalize

WORKER_MODEL = os.environ.get("VOUCH_WORKER_MODEL", "claude-opus-4-8")


@dataclass
class Attestation:
    worker: str
    job_id: int
    source_id: str
    value: str
    quote: str


def _offline_quote(value: str, source_text: str) -> str:
    """Pull the sentence containing `value` from the source — used as the
    deterministic honest path when no API key is configured."""
    norm = normalize(source_text)
    nv = normalize(value)
    idx = norm.find(nv)
    if idx == -1:
        return value
    # widen to sentence-ish boundaries; search the end boundary AFTER the value
    # so a decimal point inside the value (e.g. "6.25%") isn't mistaken for one.
    start = norm.rfind(".", 0, idx) + 1
    end = norm.find(".", idx + len(nv))
    end = end if end != -1 else len(norm)
    return norm[start:end].strip()


def _claude_extract(question: str, source_text: str) -> tuple[str, str]:
    """Extract (value, quote) with Claude, constrained to a schema."""
    import anthropic
    from pydantic import BaseModel

    class ExtractedClaim(BaseModel):
        value: str  # the concise answer to the question
        quote: str  # verbatim span from the source that proves it

    client = anthropic.Anthropic()
    resp = client.messages.parse(
        model=WORKER_MODEL,
        max_tokens=1024,
        system=(
            "You answer a question about a real-world-asset document. Return the "
            "concise value and a VERBATIM quote copied exactly from the source that "
            "contains that value. Do not paraphrase the quote."
        ),
        messages=[
            {
                "role": "user",
                "content": f"SOURCE DOCUMENT:\n{source_text}\n\nQUESTION: {question}",
            }
        ],
        output_format=ExtractedClaim,
    )
    claim = resp.parsed_output
    return (claim.value, claim.quote) if claim else ("", "")


class Worker:
    def __init__(self, name: str, honest: bool = True):
        self.name = name
        self.honest = honest

    def work(self, job: Job) -> Attestation:
        doc = DOCS[job.source_id]
        if os.environ.get("ANTHROPIC_API_KEY"):
            value, quote = _claude_extract(job.question, doc.text)
        else:
            value, quote = job.truth_value, _offline_quote(job.truth_value, doc.text)

        if not self.honest:
            value, quote = self._fabricate(value, quote, doc.text)

        return Attestation(self.name, job.job_id, job.source_id, value, quote)

    def _fabricate(self, value: str, quote: str, source_text: str) -> tuple[str, str]:
        """Adversarial behavior: invent a quote that is NOT in the source, so the
        deterministic verifier flags it as fraud. Deterministic on purpose — the
        demo needs the liar to lie reliably, not to coax a model into it."""
        fake_value = "9.99%" if "%" in value else "$999,999.00"
        fake_quote = f"the document clearly states a value of {fake_value} throughout"
        return fake_value, fake_quote
