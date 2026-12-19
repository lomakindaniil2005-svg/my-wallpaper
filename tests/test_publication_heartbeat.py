from pathlib import Path
import unittest


class PublicationHeartbeatWorkflowTests(unittest.TestCase):
    def test_last_success_is_written_only_after_pages_deployment_succeeds(self):
        workflow = Path(".github/workflows/update-wallpaper.yml").read_text(encoding="utf-8")
        start = workflow.index("- name: Record successful publication")
        end = workflow.index("\n\n  recover-once:", start)
        step = workflow[start:end]

        self.assertIn(
            "if: steps.deployment.outcome == 'success' && steps.checkout.outcome == 'success'",
            step,
        )
        self.assertIn('"last_success_at": now', step)
        self.assertIn('"publication_step_status": "success"', step)
        self.assertNotIn("always()", step)
        self.assertNotIn("PUBLISH_STATUS", step)


if __name__ == "__main__":
    unittest.main()
