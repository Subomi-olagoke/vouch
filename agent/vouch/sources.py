"""Sample real-world-asset source documents.

These stand in for the authoritative documents an RWA-data market would index
(bond prospectuses, invoice agreements, loan terms). Each `field` is a fact a
client wants attested on-chain; the truth lives in `text` and is provable by a
verbatim quote. In production these are fetched/hashed from a document store;
here they are committed so the demo is reproducible.
"""

from dataclasses import dataclass


@dataclass
class SourceDoc:
    source_id: str
    asset: str
    text: str


@dataclass
class Job:
    job_id: int
    source_id: str
    question: str
    # ground truth, used only by the challenger/scoring — never shown to workers
    truth_value: str


DOCS = {
    "acme-notes-2031": SourceDoc(
        source_id="acme-notes-2031",
        asset="ACME Corp 6.25% Senior Notes due 2031",
        text=(
            "ACME CORP SENIOR NOTES — PROSPECTUS SUPPLEMENT\n"
            "The Notes will bear interest at a fixed rate of 6.25% per annum, "
            "payable semi-annually in arrears on June 30 and December 31 of each "
            "year. The Notes mature on December 31, 2031. The aggregate principal "
            "amount outstanding as of the issue date is $50,000,000. The Notes are "
            "senior unsecured obligations of the Company and rank equally with all "
            "other senior unsecured indebtedness."
        ),
    ),
    "northwind-invoice-4471": SourceDoc(
        source_id="northwind-invoice-4471",
        asset="Northwind Traders invoice #4471 (receivable)",
        text=(
            "INVOICE #4471 — NORTHWIND TRADERS LTD\n"
            "Bill to: Globex Corporation. Invoice date: 2026-05-12. Net terms: 60 days. "
            "Total amount due: $128,400.00, payable by 2026-07-11. A late fee of 1.5% "
            "per month applies to balances unpaid after the due date. Goods: 1,200 units "
            "industrial fasteners, delivered and accepted 2026-05-10."
        ),
    ),
    "harbor-loan-tranche-b": SourceDoc(
        source_id="harbor-loan-tranche-b",
        asset="Harbor Logistics term loan, Tranche B",
        text=(
            "HARBOR LOGISTICS — CREDIT AGREEMENT, TRANCHE B\n"
            "Tranche B is a senior secured term loan in the amount of $12,500,000 "
            "bearing interest at SOFR plus a margin of 4.50% per annum. The maturity "
            "date is March 15, 2029. The loan is secured by a first-priority lien on "
            "the Borrower's fleet and amortizes at 1.00% of principal per quarter."
        ),
    ),
}


JOBS = [
    Job(0, "acme-notes-2031", "What is the fixed coupon rate per annum on the Notes?", "6.25%"),
    Job(1, "northwind-invoice-4471", "What is the total amount due on the invoice?", "$128,400.00"),
    Job(2, "harbor-loan-tranche-b", "What is the interest margin over SOFR on Tranche B?", "4.50%"),
    Job(3, "acme-notes-2031", "On what date do the Notes mature?", "December 31, 2031"),
    Job(4, "northwind-invoice-4471", "What is the late fee rate per month?", "1.5%"),
]
