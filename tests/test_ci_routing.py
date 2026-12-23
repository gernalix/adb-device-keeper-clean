"""Static contract for the single, public-only GitHub-hosted CI job."""
from pathlib import Path
import re
import unittest


WORKFLOW = (Path(__file__).resolve().parents[1] / ".github/workflows/ci.yml").read_text()


class PublicRunnerTests(unittest.TestCase):
    def test_only_public_free_runner(self):
        self.assertIn("jobs:\n  deterministic:\n", WORKFLOW)
        self.assertEqual(re.findall(r"(?m)^\s*runs-on: (.+)$", WORKFLOW), ["ubuntu-latest"])
        self.assertEqual(re.findall(r"(?m)^    if: (.+)$", WORKFLOW), [
            "$" + "{{ github.event.repository.visibility == 'public' && "
            "(github.event_name != 'workflow_dispatch' || github.sha == inputs.expected_sha) }}"
        ])
        self.assertNotRegex(WORKFLOW, r"CI_JIT|self-hosted|secrets\.|pull_request_target|write-all|: write")

    def test_read_only_pinned_checkout(self):
        self.assertIn("permissions:\n  contents: read\n", WORKFLOW)
        uses = re.findall(r"(?m)^\s*- uses: ([^ ]+)", WORKFLOW)
        self.assertEqual(len(uses), 1)
        self.assertRegex(uses[0], r"^actions/checkout@[0-9a-f]{40}$")
        self.assertIn("persist-credentials: false", WORKFLOW)
        self.assertIn("ref: $" + "{{ github.sha }}", WORKFLOW)
        self.assertIn('test "$(git rev-parse HEAD)" = "$EXPECTED_SHA"', WORKFLOW)
        self.assertIn("bash tests/test_keeper.sh", WORKFLOW)
        self.assertIn("python3 -B -m unittest discover -s tests -v", WORKFLOW)


if __name__ == "__main__":
    unittest.main()
