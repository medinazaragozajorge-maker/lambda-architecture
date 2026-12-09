import queue
import threading
import unittest
from unittest.mock import patch

import main_launcher


class FakeCanvas:
    def __init__(self, item_id):
        self.item_id = item_id
        self.item_updates = []

    def find_all(self):
        return (self.item_id,)

    def itemconfig(self, item_id, fill):
        self.item_updates.append((threading.get_ident(), item_id, fill))

    def winfo_children(self):
        return []


class FakeRoot:
    def __init__(self, children):
        self.children = children
        self.scheduled_callbacks = []

    def winfo_children(self):
        return self.children

    def after(self, delay_ms, callback):
        self.scheduled_callbacks.append((delay_ms, callback))


class FakeConsole:
    def __init__(self):
        self.lines = []

    def config(self, **kwargs):
        pass

    def insert(self, index, text, *tags):
        self.lines.append(text)

    def see(self, index):
        pass


class FakeProcess:
    def wait(self):
        return 0


class MainLauncherThreadDispatchTests(unittest.TestCase):
    def test_process_exit_updates_led_only_when_main_loop_handles_event(self):
        led_item_id = 17
        canvas = FakeCanvas(led_item_id)
        console = FakeConsole()
        process = FakeProcess()

        app = main_launcher.LambdaCommandCenter.__new__(
            main_launcher.LambdaCommandCenter
        )
        app.root = FakeRoot([canvas])
        app.modules = {"SENSOR": {"color": "#10b981"}}
        app.leds = {"SENSOR": led_item_id}
        app.consoles = {"SENSOR": console}
        app.msg_queue = queue.Queue()
        app.processes = {"SENSOR": process}

        worker = threading.Thread(target=app.wait_proc, args=(process, "SENSOR"))
        worker.start()
        worker.join(timeout=2)

        self.assertFalse(worker.is_alive(), "wait_proc did not finish")
        self.assertEqual(canvas.item_updates, [])
        self.assertNotIn("SENSOR", app.processes)

        main_thread_id = threading.get_ident()
        with patch.object(main_launcher.tk, "Canvas", FakeCanvas):
            app.update_loop()

        self.assertEqual(
            canvas.item_updates,
            [(main_thread_id, led_item_id, "#475569")],
        )
        self.assertIn("⏹ PROCESO FINALIZADO (Cerrado)\n", console.lines)
        self.assertEqual(app.root.scheduled_callbacks[0][0], 50)


if __name__ == "__main__":
    unittest.main()
