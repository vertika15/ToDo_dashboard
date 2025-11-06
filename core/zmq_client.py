import zmq
import json
from threading import Thread
from PySide6.QtCore import QObject, Signal
import time

PUB_ADDR = "tcp://localhost:5556"
PUSH_ADDR = "tcp://localhost:5557"

class ZmqSignalEmitter(QObject):
    broadcast = Signal(dict)

class ZMQClient:

    def __init__(self):
        self.context = zmq.Context()


        self.push = self.context.socket(zmq.PUSH)
        self.push.setsockopt(zmq.IMMEDIATE, 1)
        self.push.connect(PUSH_ADDR)

        self.sub = self.context.socket(zmq.SUB)
        self.sub.setsockopt_string(zmq.SUBSCRIBE, "")
        self.sub.setsockopt(zmq.IMMEDIATE, 1)
        self.sub.connect(PUB_ADDR)

        self.emitter = ZmqSignalEmitter()

        self._running = True
        self._thread = Thread(target=self._listen_loop, daemon=True)
        self._thread.start()

        time.sleep(0.1)

        self.send_action("sync")

    def _listen_loop(self):
        while self._running:
            try:
                raw = self.sub.recv_string(flags=0)
                try:
                    data = json.loads(raw)
                except json.JSONDecodeError:
                    continue

                self.emitter.broadcast.emit(data)
            except Exception as e:

                print("ZMQ SUB listen error:", e)
                time.sleep(0.2)

    def send_action(self, action: str, name: str = None):
        payload = {"action": action}
        if name is not None:
            payload["name"] = name
        try:
            self.push.send_json(payload)
        except Exception as e:
            print("ZMQ PUSH error:", e)

    def close(self):
        self._running = False
        try:
            self.push.close()
            self.sub.close()
            self.context.term()
        except:
            pass
