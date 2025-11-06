import zmq
import time
import json

PUB_BIND = "tcp://*:5556"
PULL_BIND = "tcp://*:5557"

def make_pub_message(msg_type, payload):
    return json.dumps({"type": msg_type, "payload": payload})

def run_server():
    context = zmq.Context()


    pub_socket = context.socket(zmq.PUB)
    pub_socket.setsockopt(zmq.IMMEDIATE, 1)
    pub_socket.bind(PUB_BIND)

    time.sleep(0.5)

    pull_socket = context.socket(zmq.PULL)
    pull_socket.setsockopt(zmq.IMMEDIATE, 1)
    pull_socket.bind(PULL_BIND)

    print("Server running. PUB on 5556, PULL on 5557")

    tasks = {}

    while True:
        try:
            msg = pull_socket.recv_json()
            action = msg.get("action")
            name = msg.get("name")

            if action == "add":
                if name and name not in tasks:
                    tasks[name] = "Pending"
                    pub_msg = make_pub_message("add", {"name": name, "status": "Pending"})
                    pub_socket.send_string(pub_msg)
                    print(f"[{time.strftime('%H:%M:%S')}] ADD {name}")
                else:
                    print(f"[{time.strftime('%H:%M:%S')}] ADD ignored or exists: {name}")

            elif action == "toggle":
                if name in tasks:
                    new_status = "Completed" if tasks[name] == "Pending" else "Pending"
                    tasks[name] = new_status
                    pub_msg = make_pub_message("toggle", {"name": name, "status": new_status})
                    pub_socket.send_string(pub_msg)
                    print(f"[{time.strftime('%H:%M:%S')}] TOGGLE {name} -> {new_status}")
                else:
                    print(f"[{time.strftime('%H:%M:%S')}] TOGGLE ignored (not found): {name}")

            elif action == "delete":
                if name in tasks:
                    del tasks[name]
                    pub_msg = make_pub_message("delete", {"name": name})
                    pub_socket.send_string(pub_msg)
                    print(f"[{time.strftime('%H:%M:%S')}] DELETE {name}")
                else:
                    print(f"[{time.strftime('%H:%M:%S')}] DELETE ignored (not found): {name}")

            elif action == "sync":
                snapshot = [{"name": n, "status": s} for n, s in tasks.items()]
                pub_msg = make_pub_message("snapshot", {"tasks": snapshot})
                pub_socket.send_string(pub_msg)
                print(f"[{time.strftime('%H:%M:%S')}] SNAPSHOT sent (sync request)")

            else:
                print(f"[{time.strftime('%H:%M:%S')}] Unknown action: {action}")

        except Exception as e:
            print("Server error:", e)
            time.sleep(0.2)

if __name__ == "__main__":
    run_server()
