import zmq
import time

def print_task_summary(tasks):
    print("\n📋 Current Task List:")
    if not tasks:
        print("  (No tasks yet)")
    else:
        for name, status in tasks.items():
            print(f"  • {name}: {status}")
    print("──────────────────────────────\n")

def run_server():
    context = zmq.Context()
    socket = context.socket(zmq.REP)
    socket.bind("tcp://*:5555")

    print("✅ ZMQ Server running at tcp://*:5555")

    tasks = {}

    while True:
        message = socket.recv_json()
        task_name = message.get("name")
        action = message.get("action")

        if action == "add":
            tasks[task_name] = "Pending"
            response = {"message": f"Task '{task_name}' added.", "status": "Pending"}

        elif action == "toggle":
            current = tasks.get(task_name, "Pending")
            new_status = "Completed" if current == "Pending" else "Pending"
            tasks[task_name] = new_status
            response = {"message": f"Task '{task_name}' updated to {new_status}.", "status": new_status}

        elif action == "delete":
            if task_name in tasks:
                del tasks[task_name]
                response = {"message": f"Task '{task_name}' deleted."}
            else:
                response = {"message": f"Task '{task_name}' not found."}

        else:
            response = {"message": "Invalid action."}

        # 🖥️ Real-time console log
        print(f"🕒 [{time.strftime('%H:%M:%S')}] Action: {action.upper()} | Task: {task_name}")
        print_task_summary(tasks)

        socket.send_json(response)

if __name__ == "__main__":
    run_server()
