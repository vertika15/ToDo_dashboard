from PyQt5.QtWidgets import (
    QWidget, QVBoxLayout, QLineEdit, QPushButton,
    QListWidget, QListWidgetItem, QMessageBox, QHBoxLayout, QLabel
)
from PyQt5.QtCore import Qt
from core.zmq_client import ZMQClient
from core.data_classes import Task

class MainWindow(QWidget):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("✅ To-Do Dashboard (ZMQ + PyQt5)")
        self.layout = QVBoxLayout()
        self.zmq_client = ZMQClient()

        self.input_field = QLineEdit()
        self.input_field.setPlaceholderText("Enter a new task...")

        self.add_button = QPushButton("Add Task")
        self.task_list = QListWidget()

        self.layout.addWidget(self.input_field)
        self.layout.addWidget(self.add_button)
        self.layout.addWidget(self.task_list)
        self.setLayout(self.layout)

        self.add_button.clicked.connect(self.add_task)

    def add_task(self):
        task_name = self.input_field.text().strip()
        if not task_name:
            QMessageBox.warning(self, "Warning", "Please enter a task name.")
            return

        task = Task(name=task_name)
        response = self.zmq_client.send_task({"action": "add", "name": task.name})
        self.add_task_item(task, response["status"])
        self.input_field.clear()

    def add_task_item(self, task, status):
        """Creates a task row with status + delete buttons"""
        item_widget = QWidget()
        layout = QHBoxLayout()
        layout.setContentsMargins(5, 5, 5, 5)

        # Task name
        task_label = QLabel(task.name)
        task_label.setAlignment(Qt.AlignLeft | Qt.AlignVCenter)

        # Status toggle
        status_button = QPushButton(status)
        status_button.setCheckable(True)
        status_button.setChecked(status == "Completed")
        self._update_status_color(status_button, status)
        status_button.clicked.connect(lambda: self.toggle_status(task, status_button))

        # Delete button
        delete_button = QPushButton("🗑 Delete")
        delete_button.clicked.connect(lambda: self.delete_task(task, item_widget))

        layout.addWidget(task_label)
        layout.addWidget(status_button)
        layout.addWidget(delete_button)
        item_widget.setLayout(layout)

        item = QListWidgetItem()
        item.setSizeHint(item_widget.sizeHint())
        self.task_list.addItem(item)
        self.task_list.setItemWidget(item, item_widget)

    def _update_status_color(self, button, status):
        """Color-code the status button"""
        if status == "Completed":
            button.setStyleSheet("background-color: lightgreen;")
        else:
            button.setStyleSheet("background-color: lightcoral;")

    def toggle_status(self, task, button):
        """Toggles status (Pending/Completed) in UI & server"""
        response = self.zmq_client.send_task({"action": "toggle", "name": task.name})
        new_status = response["status"]
        button.setText(new_status)
        button.setChecked(new_status == "Completed")
        self._update_status_color(button, new_status)

    def delete_task(self, task, item_widget):
        """Deletes task in UI & server"""
        response = self.zmq_client.send_task({"action": "delete", "name": task.name})
        for i in range(self.task_list.count()):
            item = self.task_list.item(i)
            if self.task_list.itemWidget(item) == item_widget:
                self.task_list.takeItem(i)
                break
        QMessageBox.information(self, "Deleted", response["message"])
