import sys
import unittest
from pathlib import Path
from unittest.mock import DEFAULT, patch

PROJECT_DIR = Path(__file__).resolve().parent.parent
sys.path.insert(0, str(PROJECT_DIR / "src"))

import pipeline


class TestPipelineFailureHandling(unittest.TestCase):
    def setUp(self):
        patcher = patch.multiple(
            pipeline,
            calculate_fingerprint=DEFAULT,
            get_checkpoint=DEFAULT,
            read_next_batch=DEFAULT,
            create_run=DEFAULT,
            stage_batch=DEFAULT,
            load_target_batch=DEFAULT,
            save_checkpoint=DEFAULT,
            finish_run=DEFAULT,
        )
        self.mocks = patcher.start()
        self.addCleanup(patcher.stop)

        self.mocks["calculate_fingerprint"].return_value = "fingerprint"
        self.mocks["get_checkpoint"].side_effect = [0, 0]
        self.mocks["read_next_batch"].return_value = iter([[{"id": "1"}]])
        self.mocks["create_run"].return_value = 42
        self.mocks["load_target_batch"].return_value = (42, 1, 1, 0)

    def test_target_load_failure_marks_run_failed_without_advancing_checkpoint(self):
        self.mocks["load_target_batch"].side_effect = RuntimeError("target load failed")

        with self.assertRaisesRegex(RuntimeError, "target load failed"):
            pipeline.run_pipeline()

        self.mocks["save_checkpoint"].assert_not_called()
        self.mocks["finish_run"].assert_called_once()
        args, kwargs = self.mocks["finish_run"].call_args
        self.assertEqual(args[0], 42)
        self.assertEqual(args[1], "FAILED")
        self.assertIn("target load failed", kwargs["error_message"])

    def test_checkpoint_save_failure_marks_run_failed(self):
        self.mocks["save_checkpoint"].side_effect = RuntimeError("checkpoint write failed")

        with self.assertRaisesRegex(RuntimeError, "checkpoint write failed"):
            pipeline.run_pipeline()

        self.mocks["finish_run"].assert_called_once()
        args, kwargs = self.mocks["finish_run"].call_args
        self.assertEqual(args[0], 42)
        self.assertEqual(args[1], "FAILED")
        self.assertIn("checkpoint write failed", kwargs["error_message"])

    def test_checkpoint_change_during_run_stops_before_advancing(self):
        self.mocks["get_checkpoint"].side_effect = [0, 5]

        with self.assertRaisesRegex(RuntimeError, "Checkpoint changed during run"):
            pipeline.run_pipeline()

        self.mocks["save_checkpoint"].assert_not_called()
        self.mocks["finish_run"].assert_called_once()
        args, kwargs = self.mocks["finish_run"].call_args
        self.assertEqual(args[1], "FAILED")
        self.assertIn("Checkpoint changed", kwargs["error_message"])

    def test_empty_batch_does_not_create_run(self):
        self.mocks["read_next_batch"].return_value = iter([])

        pipeline.run_pipeline()

        self.mocks["create_run"].assert_not_called()
        self.mocks["stage_batch"].assert_not_called()
        self.mocks["load_target_batch"].assert_not_called()
        self.mocks["finish_run"].assert_not_called()

    def test_success_status_failure_attempts_failed_status_with_recovery_warning(self):
        self.mocks["finish_run"].side_effect = [
            RuntimeError("success status write failed"),
            None,
        ]

        with self.assertRaisesRegex(RuntimeError, "success status write failed"):
            pipeline.run_pipeline()

        self.assertEqual(self.mocks["finish_run"].call_count, 2)
        success_call = self.mocks["finish_run"].call_args_list[0]
        failed_call = self.mocks["finish_run"].call_args_list[1]

        self.assertEqual(success_call.args[1], "SUCCESS")
        self.assertEqual(failed_call.args[1], "FAILED")
        self.assertIn("Checkpoint advanced", failed_call.kwargs["error_message"])
        self.mocks["save_checkpoint"].assert_called_once()


if __name__ == "__main__":
    unittest.main()
