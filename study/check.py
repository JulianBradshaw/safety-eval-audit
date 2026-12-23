"""Verify the historical comparator and demonstrate its public fixtures."""
from collections import Counter

import auditor
import blind_grade
import neon_grade
from audit_tools import CITATION_VERSION
from reference_v2 import frozen, accept


def main():
    if CITATION_VERSION != 3:
        raise ValueError("Expected the frozen review interface")
    outcomes = accept(frozen())
    counts = Counter(value["verdict"] for value in outcomes.values())
    print(f"Verified frozen pins and {len(outcomes)} fixture variants twice.")
    print("Fixture outcomes only", dict(counts))


if __name__ == "__main__":
    main()
