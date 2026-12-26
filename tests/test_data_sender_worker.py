import unittest
from queue import Empty

from src.application.runtime.state import RuntimeControls, UiControls
from src.application.runtime.workers.data_sender_worker import data_sender_process


class _Queue:
    def __init__(self, items=()):
        self.items = list(items)

    def get(self, timeout=None):
        if not self.items:
            raise Empty
        return self.items.pop(0)

    def get_nowait(self):
        return self.get()

    def empty(self):
        return not self.items


class _Silent:
    def __getattr__(self, name):
        return lambda *args, **kwargs: None


class DataSenderWorkerTest(unittest.TestCase):
    def test_speed_returns_after_yellow_light_when_no_new_lane_data_arrives(self):
        shared = RuntimeControls({"RUNNING": True, "SENDER_COM": "N/A"})
        objects = _Queue()
        sent = []
        ticks = {"n": 0}

        class Serial(_Silent):
            def ensure_connection(self):
                return True

            def send(self, payload, verbose=False):
                sent.append(payload)
                ticks["n"] += 1
                if ticks["n"] == 2:
                    objects.items.append({"TRAFFIC_LIGHT_DATA": 1})
                if ticks["n"] == 4:
                    objects.items.append({"TRAFFIC_LIGHT_DATA": 2})
                if ticks["n"] == 120:
                    shared["RUNNING"] = False

        data_sender_process(
            lane_queue=_Queue([{"CAR_SPEED_DATA": 200, "CAR_DIRECTION_DATA": 90}]),
            object_queue=objects,
            shared_controls=shared,
            tk_controls=UiControls({"StopDecelerationStep": 10, "StopRampInterval": 0.0}),
            logger_factory=lambda *a, **k: _Silent(),
            serial_communicator_factory=lambda **k: Serial(),
            priority_setter=lambda level: None,
        )

        self.assertEqual(ticks["n"], 120)
        self.assertLess(min(payload[1] for payload in sent), 200)
        self.assertEqual(sent[-1][1], 200)

    def test_screen_stop_holds_while_safety_monitor_clears_emergency_flag(self):
        shared = RuntimeControls({"RUNNING": True, "SENDER_COM": "N/A"})
        sent = []

        class Serial(_Silent):
            def ensure_connection(self):
                return True

            def send(self, payload, verbose=False):
                sent.append(payload)
                shared.emergency_stop = 0
                if len(sent) == 3:
                    shared.ui_stop = True
                if len(sent) == 30:
                    shared["RUNNING"] = False

        lanes = [{"CAR_SPEED_DATA": 200, "CAR_DIRECTION_DATA": 90}] * 30
        data_sender_process(
            lane_queue=_Queue(lanes),
            object_queue=_Queue(),
            shared_controls=shared,
            tk_controls=UiControls({}),
            logger_factory=lambda *a, **k: _Silent(),
            serial_communicator_factory=lambda **k: Serial(),
            priority_setter=lambda level: None,
        )

        self.assertEqual(sent[0][1], 200)
        self.assertEqual([payload[1] for payload in sent[3:]], [0] * 27)


if __name__ == "__main__":
    unittest.main()
