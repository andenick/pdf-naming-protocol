# Reviewed filename plans

This example turns already-reviewed single readings into a CSV plan. It never opens a library or moves a file. Supply each title in its original language and desired sentence case. Include every file in the folder inventory so that the planner can detect existing destinations. Entries without a confident reading remain for review. The planner treats uncertain tracking prefixes conservatively.

Run these commands from the repository root.

```sh
python3 -I -B tests/test_plan_names.py
python3 -I -B tests/verify_package.py
```

To use the planner in a Python session from this examples directory

```python
from datetime import datetime, timezone
import hashlib, sys
from plan_names import Reading, plan, write_plan

data = b"sample bytes"
inventory = {"652.pdf": (hashlib.md5(data, usedforsecurity=False).hexdigest(), len(data))}
readings = [Reading("652.pdf", ("Martin",), "Study of work", "2008")]
rows = plan(readings, inventory, datetime.now(timezone.utc).isoformat(), scope="all")
write_plan(rows, sys.stdout)
```

The MD5 column is for compatibility with the audit format. The example does not authenticate documents. Treat CSV fields as text when importing untrusted names. The dry run checks case folding and Unicode composition. It does not implement OCR, reviewer voting, registry or link updates, live file operations or authorization. Any real operation still needs a fresh inventory, a reviewed plan and approval. The regression suite performs a round trip inside its own temporary folder only.
