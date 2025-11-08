from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLineEdit, QPushButton,
    QListWidget, QListWidgetItem, QLabel, QComboBox
)
from PySide6.QtCore import Slot
from core.zmq_client import ZMQClient


class MainWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("Synced To-Do Dashboard")
        self.resize(600, 400)

        layout = QVBoxLayout(self)

        row = QHBoxLayout()
        self.input = QLineEdit()
        self.input.setPlaceholderText("Enter task...")
        self.add_btn = QPushButton("Add")
        row.addWidget(self.input)
        row.addWidget(self.add_btn)
        layout.addLayout(row)

        self.list = QListWidget()
        layout.addWidget(self.list)

        self.items = {}
        self.client = ZMQClient()
        self.client.emitter.broadcast.connect(self.handle_update)

        self.add_btn.clicked.connect(self.add_task)

    def add_task(self):
        name = self.input.text().strip()
        if name:
            self.client.send_action("add", name)
            self.input.clear()

    def make_item(self, name, status):
        widget = QWidget()
        layout = QHBoxLayout(widget)

        label = QLabel(name)
        combo = QComboBox()
        combo.addItems(["Pending", "Completed"])
        combo.setCurrentText(status)
        combo.currentTextChanged.connect(lambda _: self.client.send_action("toggle", name))

        delete_btn = QPushButton("🗑")
        delete_btn.clicked.connect(lambda: self.client.send_action("delete", name))

        layout.addWidget(label)
        layout.addStretch()
        layout.addWidget(combo)
        layout.addWidget(delete_btn)
        return widget, combo

    def upsert(self, name, status):
        if name in self.items:
            _, _, combo = self.items[name]
            combo.blockSignals(True)
            combo.setCurrentText(status)
            combo.blockSignals(False)
        else:
            item = QListWidgetItem()
            widget, combo = self.make_item(name, status)
            item.setSizeHint(widget.sizeHint())
            self.list.addItem(item)
            self.list.setItemWidget(item, widget)
            self.items[name] = (item, widget, combo)

    def remove(self, name):
        if name in self.items:
            item, widget, combo = self.items.pop(name)
            self.list.takeItem(self.list.row(item))

    @Slot(dict)
    def handle_update(self, msg):
        t = msg["type"]
        p = msg["payload"]

        if t in ("add", "toggle"):
            self.upsert(p["name"], p["status"])
        elif t == "delete":
            self.remove(p["name"])
        elif t == "snapshot":
            self.list.clear()
            self.items.clear()
            for tsk in p["tasks"]:
                self.upsert(tsk["name"], tsk["status"])
