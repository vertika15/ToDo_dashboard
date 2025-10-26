import zmq

class ZMQClient:
    def __init__(self):
        """Initialize ZeroMQ client (REQ socket)"""
        self.context = zmq.Context()
        self.socket = self.context.socket(zmq.REQ)
        self.socket.connect("tcp://localhost:5555")

    def send_task(self, task_data):
        """
        Send task details to the ZMQ server and wait for response.
        task_data = {"action": "add"/"toggle"/"delete", "name": "task name"}
        """
        self.socket.send_json(task_data)
        message = self.socket.recv_json()
        return message
