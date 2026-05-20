import argparse
import json
from .parser import loads

def main():
    parser = argparse.ArgumentParser()

    parser.add_argument("file")

    args = parser.parse_args()

    with open(args.file) as f:
        content = f.read()

    data, report = loads(content)

    print(json.dumps(data, indent=2))

    print("\n--- Repair Report ---")

    print(json.dumps(
        {
            "valid": report.valid,
            "repaired": report.repaired,
            "confidence": report.confidence,
            "repairs": report.repair_count,
        },
        indent=2
    ))

if __name__ == "__main__":
    main()