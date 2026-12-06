from pathlib import Path
from PyQt6.QtCore import Qt
from PyQt6.QtWidgets import (
    QDialog, QFileDialog, QVBoxLayout, QHBoxLayout,
    QLabel, QLineEdit, QPushButton,
)
import sys


def choose_project_folder(parent=None) -> str:
    """Стандартный системный диалог выбора папки."""
    return QFileDialog.getExistingDirectory(
        parent,
        "Выберите проект(папку)",
        "",
        QFileDialog.Option.ShowDirsOnly | QFileDialog.Option.DontResolveSymlinks,
    )


class ProjectPathDialog(QDialog):
    """Диалог: ввести путь вручную или выбрать через системный диалог."""

    def __init__(self, parent=None, initial: str = ""):
        super().__init__(parent)
        self.setWindowTitle("Выберите проект(папку)")
        self.setModal(True)
        self.setMinimumWidth(520)

        layout = QVBoxLayout(self)
        layout.setContentsMargins(16, 16, 16, 16)
        layout.setSpacing(10)

        layout.addWidget(QLabel("Путь к проекту (папке):"))

        row = QHBoxLayout()
        row.setSpacing(6)
        self.path_edit = QLineEdit(initial)
        self.path_edit.setPlaceholderText("Введите путь или нажмите «Обзор…»")
        self.browse_button = QPushButton("Обзор…")
        self.browse_button.clicked.connect(self._browse)
        row.addWidget(self.path_edit, stretch=1)
        row.addWidget(self.browse_button)
        layout.addLayout(row)

        layout.addSpacing(6)

        buttons = QHBoxLayout()
        buttons.addStretch()
        self.ok_button = QPushButton("ОК")
        self.ok_button.setDefault(True)
        self.ok_button.clicked.connect(self._accept_if_valid)
        self.cancel_button = QPushButton("Отмена")
        self.cancel_button.clicked.connect(self.custom_reject)
        buttons.addWidget(self.ok_button)
        buttons.addWidget(self.cancel_button)
        layout.addLayout(buttons)

        self.path_edit.textChanged.connect(self._update_ok_state)
        self._update_ok_state()

    def _browse(self):
        folder = choose_project_folder(self)
        if folder:
            self.path_edit.setText(folder)

    def _update_ok_state(self):
        text = self.path_edit.text().strip()
        self.ok_button.setEnabled(bool(text) and Path(text).is_dir())

    def _accept_if_valid(self):
        if self.ok_button.isEnabled():
            self.accept()

    def selected_path(self) -> str:
        return self.path_edit.text().strip()

    def custom_reject(self):
        sys.exit()

    def closeEvent(self, a0):
        sys.exit()

def get_project_path(parent=None, initial: str = "") -> str:
    """Единая точка входа: открывает диалог, возвращает путь или ''."""
    dialog = ProjectPathDialog(parent, initial)
    if dialog.exec() == QDialog.DialogCode.Accepted:
        return dialog.selected_path()
    return ""