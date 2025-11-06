
from PySide6.QtWidgets import (
    QWidget, QVBoxLayout, QHBoxLayout, QLineEdit,
    QPushButton, QListWidget, QListWidgetItem, QLabel, QComboBox, QMessageBox
)
from PySide6.QtCore import Qt, Slot
from core.zmq_client import ZMQClient

class MainWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("todo_dashboard")
        self.resize(560, 420)

        main_layout = QVBoxLayout(self)

        input_row = QHBoxLayout()
        self.input = QLineEdit()
        self.input.setPlaceholderText("Enter a new task...")
        self.add_btn = QPushButton("Add Task")
        input_row.addWidget(self.input)
        input_row.addWidget(self.add_btn)
        main_layout.addLayout(input_row)

        self.list_widget = QListWidget()
        main_layout.addWidget(self.list_widget)

        self._items = {}

        self.client = ZMQClient()
        self.client.emitter.broadcast.connect(self.on_broadcast)

        self.add_btn.clicked.connect(self.on_add_clicked)

    def on_add_clicked(self):
        name = self.input.text().strip()
        if not name:
            QMessageBox.warning(self, "Empty task", "Please enter a task name.")
            return
        self.client.send_action("add", name=name)
        self.input.clear()

    def _create_row_widget(self, name, status):
        widget = QWidget()
        layout = QHBoxLayout()
        layout.setContentsMargins(6, 3, 6, 3)

        label = QLabel(name)
        label.setMinimumWidth(220)


        combo = QComboBox()
        combo.addItems(["Pending", "Completed"])
        combo.setCurrentText(status)
        combo.currentTextChanged.connect(lambda new, n=name: self._on_status_changed(n, new))

        delete_btn = QPushButton("🗑")
        delete_btn.setFixedWidth(36)
        delete_btn.clicked.connect(lambda _, n=name: self._on_delete_clicked(n))

        layout.addWidget(label)
        layout.addStretch()
        layout.addWidget(combo)
        layout.addWidget(delete_btn)
        widget.setLayout(layout)
        return widget, combo

    def _add_item(self, name, status):
        if name in self._items:
            self._update_item(name, status)
            return
        item = QListWidgetItem()
        widget, combo = self._create_row_widget(name, status)
        item.setSizeHint(widget.sizeHint())
        self.list_widget.addItem(item)
        self.list_widget.setItemWidget(item, widget)
        self._items[name] = (item, widget, combo)

    def _update_item(self, name, status):
        if name not in self._items:
            self._add_item(name, status)
            return
        item, widget, combo = self._items[name]

        combo.blockSignals(True)
        combo.setCurrentText(status)
        combo.blockSignals(False)

    def _remove_item(self, name):
        if name not in self._items:
            return
        item, widget, combo = self._items.pop(name)
        for i in range(self.list_widget.count()):
            if self.list_widget.item(i) is item:
                self.list_widget.takeItem(i)
                return


    def _on_status_changed(self, name, new_status):

        self.client.send_action("toggle", name=name)

    def _on_delete_clicked(self, name):
        self.client.send_action("delete", name=name)

    @Slot(dict)
    def on_broadcast(self, msg: dict):
        mtype = msg.get("type")
        payload = msg.get("payload", {})

        if mtype == "add":
            name = payload.get("name")
            status = payload.get("status", "Pending")
            self._add_item(name, status)

        elif mtype == "toggle":
            name = payload.get("name")
            status = payload.get("status", "Pending")
            self._update_item(name, status)

        elif mtype == "delete":
            name = payload.get("name")
            self._remove_item(name)

        elif mtype == "snapshot":
            tasks = payload.get("tasks", [])
            snap_names = {t["name"] for t in tasks}
            local_names = set(self._items.keys())
            for missing in local_names - snap_names:
                self._remove_item(missing)
            for t in tasks:
                self._add_item(t["name"], t["status"])
        else:
            print("Unknown broadcast type:", mtype)
