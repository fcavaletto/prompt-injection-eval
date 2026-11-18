"""Explicit resume of the harm study (Amendment 6: infrastructure failures rerun once).

Same entry point (harmstudy_cli.run), same adapter and request bodies; only the pace changes:
one worker instead of four, and a 10-second base wait between retries, because GPT-6 Luna's
first pass hit HTTP 429 rate limits. Completed episodes are kept; only non-final ones rerun.
"""

import json
from pathlib import Path

from prompt_injection_eval.pilot import harmstudy_cli
from prompt_injection_eval.providers.openrouter import OpenRouterProvider


def backend(ledger):
    provider = OpenRouterProvider(ledger, retry_wait_seconds=10.0)
    provider.concurrency = 1
    return provider


out = harmstudy_cli.run(Path("results/harm"), 30.0, backend=backend, waive_key_limit=True)
print(json.dumps(out, indent=1, default=str))
