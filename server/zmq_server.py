import zmq
import time
import json
import os
import sys   # <-- ensures live terminal output
import sqlite3

PUB_BIND = "tcp://*:5556"
PULL_BIND = "tcp://*:5557"


def init_db():
    base_dir = os.path.dirname(os.path.abspath(__file__))
    db_path = os.path.join(base_dir, "tasks.db")

    conn = sqlite3.connect(db_path)
    cursor = conn.cursor()
    cursor.execute("""
        CREATE TABLE IF NOT EXISTS tasks (
            name TEXT PRIMARY KEY,
            status TEXT NOT NULL
        );
    """)
    conn.commit()
    return conn


def load_tasks(conn):
    cursor = conn.cursor()
    cursor.execute("SELECT name, status FROM tasks")
    return {name: status for name, status in cursor.fetchall()}


def save_task(conn, name, status):
    cursor = conn.cursor()
    cursor.execute("REPLACE INTO tasks (name, status) VALUES (?, ?)", (name, status))
    conn.commit()


def delete_task_db(conn, name):
    cursor = conn.cursor()
    cursor.execute("DELETE FROM tasks WHERE name=?", (name,))
    conn.commit()



def make_pub_message(msg_type, payload):
    return json.dumps({"type": msg_type, "payload": payload})



def run_server():
    context = zmq.Context()

    # Server broadcasts updates
    pub = context.socket(zmq.PUB)
    pub.bind(PUB_BIND)
    time.sleep(0.5)


    pull = context.socket(zmq.PULL)
    pull.bind(PULL_BIND)

    print("Server started ")
    sys.stdout.flush()

    conn = init_db()
    tasks = load_tasks(conn)

    pub.send_string(make_pub_message("snapshot", {
        "tasks": [{"name": n, "status": s} for n, s in tasks.items()]
    }))
    print("Tasks loaded from DB")
    sys.stdout.flush()

    while True:
        try:
            msg = pull.recv_json(flags=zmq.NOBLOCK)
        except zmq.Again:
            time.sleep(0.05)
            continue

        action = msg.get("action")
        name = msg.get("name")

        if action == "add":
            if name not in tasks:
                tasks[name] = "Pending"
                save_task(conn, name, "Pending")
                pub.send_string(make_pub_message("add", {"name": name, "status": "Pending"}))
                print(f"[ADD] {name}")
                sys.stdout.flush()

        elif action == "toggle":
            if name in tasks:
                new_status = "Completed" if tasks[name] == "Pending" else "Pending"
                tasks[name] = new_status
                save_task(conn, name, new_status)
                pub.send_string(make_pub_message("toggle", {"name": name, "status": new_status}))
                print(f"[TOGGLE] {name} → {new_status}")
                sys.stdout.flush()

        elif action == "delete":
            if name in tasks:
                del tasks[name]
                delete_task_db(conn, name)
                pub.send_string(make_pub_message("delete", {"name": name}))
                print(f"[DELETE] {name}")
                sys.stdout.flush()

        elif action == "sync":
            pub.send_string(make_pub_message("snapshot", {
                "tasks": [{"name": n, "status": s} for n, s in tasks.items()]
            }))
            print("[SYNC] Snapshot re-sent")
            sys.stdout.flush()


if __name__ == "__main__":
    run_server()
