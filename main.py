import sys
from pathlib import Path
from PyQt6.QtCore import Qt, QRect, QEvent, QSize, QPoint, QDir, QModelIndex
from PyQt6.QtGui import QPainter, QPen, QColor, QIcon, QPixmap, QPainterPath, QGuiApplication, QFileSystemModel
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QLineEdit, QProgressBar, QTextEdit, QFileDialog,
    QMenuBar, QFrame, QGraphicsDropShadowEffect, QMenu, QSizePolicy
)
from ui.main_ui import Ui_Form as main_ui_form
from open_project_dialog import get_project_path
from files_view import FoldersFirstProxy, LeftChevronDelegate
import os


def get_icon(kind):
    if kind == "app":
        return QIcon("icons/icon.svg")
    elif kind == "min":
        return QIcon("icons/minsize.svg")
    elif kind == "max":
        return QIcon("icons/maxsize.svg")
    elif kind == "restore":
        return QIcon("icons/maxsize.svg")
    elif kind == "close":
        return QIcon("icons/close.svg")
    elif kind == "settings":
        return QIcon("icons/settings.svg")
    elif kind == "run":
        return QIcon("icons/run.svg")
    elif kind == "down_panel":
        return QIcon("icons/down_panel.svg")
    elif kind == "left_panel":
        return QIcon("icons/left_panel.svg")


def log(data):
    print(data)


def detach_all_widgets(layout):
    while layout.count():
        item = layout.takeAt(0)
        widget = item.widget()
        if widget is not None:
            widget.hide()          # прячем, чтобы не мелькал как отдельное окно
            widget.setParent(None)  # отсоединяем от родителя, НО не удаляем
        # если item.layout() — это вложенная компоновка, её тоже можно
        # отсоединить/удалить отдельно, если она больше не нужна


class StatusBar(QWidget):
    def __init__(self):
        super().__init__()
        self.setFixedHeight(24)
        self.setAttribute(Qt.WidgetAttribute.WA_StyledBackground, True)
        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 0, 12, 0)
        self.label = QLabel("Готово")
        self.label.setStyleSheet("color: white; background: transparent;")
        layout.addWidget(self.label)
        layout.addStretch()

    def paintEvent(self, event):
        painter = QPainter(self)
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        path = QPainterPath()
        r, w, h = 10, self.width(), self.height()
        path.moveTo(0, 0)
        path.lineTo(w, 0)
        path.lineTo(w, h - r)
        path.quadTo(w, h, w - r, h)
        path.lineTo(r, h)
        path.quadTo(0, h, 0, h - r)
        path.closeSubpath()
        painter.fillPath(path, QColor("#007acc"))
        painter.end()

    def showMessage(self, text, timeout=0):
        self.label.setText(text)


class TitleBar(QWidget):
    BUTTON_SIZE = 28
    ICON_SIZE = 18

    def __init__(self, parent):
        super().__init__(parent)
        self.parent = parent
        self._drag_start = None
        self._pending_restore = False
        self.setObjectName("TitleBar")
        self.setFixedHeight(36)

        layout = QHBoxLayout(self)
        layout.setContentsMargins(12, 0, 8, 0)
        layout.setSpacing(6)

        self.w_icon = QLabel()
        self.w_icon.setPixmap(
            QPixmap("icons/icon.svg").scaled(self.ICON_SIZE, self.ICON_SIZE))
        self.w_icon.setMaximumSize(self.BUTTON_SIZE, self.BUTTON_SIZE)

        self.menu_bar = QMenuBar()
        self.menu_bar.setNativeMenuBar(False)
        self.menu_bar.setFixedHeight(self.BUTTON_SIZE)
        self.menu_bar.setSizePolicy(
            QSizePolicy.Policy.Maximum,     # ширина = sizeHint, не больше
            QSizePolicy.Policy.Fixed,       # высота фиксирована
        )
        layout.addWidget(self.w_icon, alignment=Qt.AlignmentFlag.AlignVCenter)
        layout.addWidget(self.menu_bar)
        layout.addStretch()

        self.left_panel_but = self._make_button("left_panel", "btnMin")
        self.down_panel_but = self._make_button("down_panel", "btnMin")

        self.btn_min = self._make_button("min", "btnMin", parent.showMinimized)
        self.btn_max = self._make_button(
            "max", "btnMax", self._toggle_maximize)
        self.btn_close = self._make_button("close", "btnClose", parent.close)

    def _make_button(self, kind, name, slot = None):
        button = QPushButton()
        button.setObjectName(name)
        button.setIcon(get_icon(kind))
        button.setIconSize(QSize(12, 12))
        button.setFixedSize(self.BUTTON_SIZE, self.BUTTON_SIZE)
        button.setCursor(Qt.CursorShape.ArrowCursor)
        if slot != None:
            button.clicked.connect(slot)
        self.layout().addWidget(button)
        return button

    def _toggle_maximize(self):
        if self.parent.isMaximized():
            self.parent.showNormal()
        else:
            self.parent.showMaximized()

    def mousePressEvent(self, event):
        if event.button() != Qt.MouseButton.LeftButton:
            return
        if self.parent.isMaximized():
            self._pending_restore = True
        else:
            self._drag_start = (
                event.globalPosition().toPoint()
                - self.parent.frameGeometry().topLeft()
            )

    def mouseMoveEvent(self, event):
        if not (event.buttons() & Qt.MouseButton.LeftButton):
            return

        if self._pending_restore:
            self._pending_restore = False
            gp = event.globalPosition().toPoint()

            old_title_width = self.width()
            y_in_title = int(event.position().y())
            x_in_title = int(event.position().x())

            # Сохраняем нормальную геометрию ДО showNormal()
            normal_geom = self.parent.normalGeometry()

            self.parent.showNormal()
            # Принудительно ставим тот же размер/позицию, что были до maximize
            self.parent.setGeometry(normal_geom)

            # Новая ширина шапки = ширина окна без отступов тени
            new_title_width = normal_geom.width() - 2 * self.parent.SHADOW_MARGIN

            # Пропорционально переносим x-позицию курсора в новую шапку
            new_local_x = int(x_in_title * new_title_width /
                              max(old_title_width, 1))

            # _drag_start — позиция курсора относительно верхнего-левого угла ОКНА
            self._drag_start = QPoint(
                self.parent.SHADOW_MARGIN + new_local_x,
                self.parent.SHADOW_MARGIN + y_in_title,
            )
            self.parent.move(
                gp.x() - self._drag_start.x(),
                gp.y() - self._drag_start.y(),
            )
            return

        if self._drag_start is not None:
            self.parent.move(
                event.globalPosition().toPoint() - self._drag_start)

    def mouseReleaseEvent(self, event):
        self._drag_start = None
        self._pending_restore = False

    def mouseDoubleClickEvent(self, event):
        self._toggle_maximize()


class MainWindow(QMainWindow):
    RESIZE_BORDER = 8
    MIN_WIDTH = 800
    MIN_HEIGHT = 600
    SHADOW_MARGIN = 6

    def __init__(self):
        super().__init__()
        self.setWindowIcon(get_icon("app"))
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint)
        self.setAttribute(Qt.WidgetAttribute.WA_TranslucentBackground)
        self.resize(900 + 2 * self.SHADOW_MARGIN, 550 + 2 * self.SHADOW_MARGIN)
        self.setMinimumSize(self.MIN_WIDTH, self.MIN_HEIGHT)

        self._resize_edge = None
        self._start_geometry = None
        self._start_mouse = None
        self._center()

        self._load_stylesheet()
        self._build_ui()

        self.content_view_plugins_functions = {}
        self.run_code_plugins_functions = {}

        self.init_plugins()

        self.PROJECT_FOLDER = None

        QApplication.instance().installEventFilter(self)

    def _center(self):
        screen = self.screen() or QGuiApplication.primaryScreen()
        geo = self.frameGeometry()
        geo.moveCenter(screen.availableGeometry().center())
        self.move(geo.topLeft())

    def _build_ui(self):
        self.outer_container = QWidget()
        self.outer_layout = QVBoxLayout(self.outer_container)
        self.outer_layout.setContentsMargins(
            self.SHADOW_MARGIN, self.SHADOW_MARGIN,
            self.SHADOW_MARGIN, self.SHADOW_MARGIN,
        )
        self.setCentralWidget(self.outer_container)

        self.root_frame = QFrame()
        self.root_frame.setObjectName("rootFrame")
        self.outer_layout.addWidget(self.root_frame)
        self._apply_shadow(True)

        inner = QVBoxLayout(self.root_frame)
        inner.setContentsMargins(0, 0, 0, 0)
        inner.setSpacing(0)
        self.title_bar = TitleBar(self)
        inner.addWidget(self.title_bar)
        self.main_widget = self._create_content()
        inner.addWidget(self.main_widget, stretch=1)
        self.custom_status_bar = StatusBar()
        inner.addWidget(self.custom_status_bar)
        self._build_menu()

    def _build_menu(self):
        self.file_menu = QMenu("Файл", self)
        self.open_action = self.file_menu.addAction("Открыть папку")
        self.save_action = self.file_menu.addAction("Сохранить")
        self.save_as_action = self.file_menu.addAction("Сохранить как")
        self.title_bar.menu_bar.addMenu(self.file_menu)

    def _apply_shadow(self, visible):
        if not visible:
            self.root_frame.setGraphicsEffect(None)
            return
        shadow = QGraphicsDropShadowEffect(self)
        shadow.setBlurRadius(28)
        shadow.setOffset(0, 4)
        shadow.setColor(QColor(0, 0, 0, 160))
        self.root_frame.setGraphicsEffect(shadow)

    def _load_stylesheet(self):
        css = Path(__file__).parent / "color_themes" / "dark_plus.css"
        self.setStyleSheet(css.read_text(encoding="utf-8"))

    def _create_content(self):
        return MainForm(self)

    def changeEvent(self, event):
        if event.type() == QEvent.Type.WindowStateChange:
            maximized = self.isMaximized()
            if maximized:
                self.outer_layout.setContentsMargins(0, 0, 0, 0)
                self._apply_shadow(False)
                self.root_frame.setStyleSheet(
                    "#rootFrame { border-radius: 0; border: none; }"
                )
            else:
                self.outer_layout.setContentsMargins(
                    self.SHADOW_MARGIN, self.SHADOW_MARGIN,
                    self.SHADOW_MARGIN, self.SHADOW_MARGIN,
                )
                self._apply_shadow(True)
                self.root_frame.setStyleSheet("")
            self._resize_edge = None
            self._start_geometry = None
            self._start_mouse = None
            self.title_bar.btn_max.setIcon(
                get_icon("restore" if maximized else "max")
            )
        super().changeEvent(event)

    def _detect_edge(self, local_pos):
        if self.isMaximized():
            return None
        x, y = local_pos.x(), local_pos.y()
        width, height = self.width(), self.height()
        border = self.RESIZE_BORDER
        at_right = x > width - border - self.SHADOW_MARGIN
        at_bottom = y > height - border - self.SHADOW_MARGIN
        if at_right and at_bottom:
            return "br"
        if at_right:
            return "r"
        if at_bottom:
            return "b"
        return None

    def eventFilter(self, obj, event):
        if not self.isVisible() or not self.isActiveWindow():
            return False

        event_type = event.type()
        has_global_pos = hasattr(event, "globalPosition")
        global_pos = event.globalPosition().toPoint() if has_global_pos else None

        if event_type == QEvent.Type.MouseMove and global_pos:
            local_pos = self.mapFromGlobal(global_pos)
            if self._resize_edge:
                self._do_resize(global_pos)
                return True
            edge = self._detect_edge(local_pos)
            self.setCursor({
                "r": Qt.CursorShape.SizeHorCursor,
                "b": Qt.CursorShape.SizeVerCursor,
                "br": Qt.CursorShape.SizeFDiagCursor,
            }.get(edge, Qt.CursorShape.ArrowCursor))

        elif (event_type == QEvent.Type.MouseButtonPress
              and event.button() == Qt.MouseButton.LeftButton
              and global_pos):
            local_pos = self.mapFromGlobal(global_pos)
            edge = self._detect_edge(local_pos)
            if edge:
                self._resize_edge = edge
                self._start_geometry = self.geometry()
                self._start_mouse = global_pos
                return True

        elif event_type == QEvent.Type.MouseButtonRelease:
            self._resize_edge = None
            self._start_geometry = None
            self._start_mouse = None

        return False

    def _do_resize(self, global_pos):
        delta = global_pos - self._start_mouse
        geometry = QRect(self._start_geometry)

        min_w = self.MIN_WIDTH + 2 * self.SHADOW_MARGIN
        min_h = self.MIN_HEIGHT + 2 * self.SHADOW_MARGIN

        if "r" in self._resize_edge:
            new_width = geometry.width() + delta.x()
            if new_width >= min_w:
                geometry.setWidth(new_width)

        if "b" in self._resize_edge:
            new_height = geometry.height() + delta.y()
            if new_height >= min_h:
                geometry.setHeight(new_height)

        self.setGeometry(geometry)

    def init_plugins(self):
        enabled_plugins = os.listdir("plugins/enabled")
        for plug in enabled_plugins:
            if plug.split(".")[-1] == "py":
                self.start_plugin(f"plugins/enabled/{plug}")
            else:
                log(f"Error load plugin {plug} - it is not PY file")

    def start_plugin(self, filepath: str):
        with open(filepath, "r", encoding="utf-8") as file:
            data = file.read()
            file.close()
        exec(data, {"main_widget": self.main_widget,
                    "title_bar": self.title_bar,
                    "status_bar": self.custom_status_bar,
                    "self": self,
                    "clear_layout": detach_all_widgets,
                    })

    def init_folder(self):
        self.PROJECT_FOLDER = get_project_path(self)
        self.main_widget.init_project()

class MainForm(QWidget, main_ui_form):
    def __init__(self, core : MainWindow):
        super().__init__()
        self.core = core
        self.setupUi(self)
        self.init_ui()

    def init_ui(self):
        self.verticalLayout_3.addWidget(
            QLabel("Не стоит ни одного расширения на просмотр содержимого файлов"))
        self.down_panel_content.addWidget(
            QLabel("Не стоит ни одного расширения на контент для нижней панели"))
        self.files_button.setObjectName("left_pad_menu_button")


        self.settings_button.setObjectName("left_pad_menu_button")
        self.settings_button.setText("")
        self.settings_button.setIcon(get_icon("settings"))
        self.settings_button.setIconSize(QSize(32, 32))

        self.down_panel_close_but.setText("")
        self.down_panel_close_but.setObjectName("icon_but")
        self.down_panel_close_but.setIcon(get_icon("close"))
        self.down_panel_close_but.setIconSize(QSize(12, 12))
        self.down_panel_close_but.setFixedSize(QSize(16, 16))

        self.core.title_bar.left_panel_but.clicked.connect(self.left_panel_turn)
        self.core.title_bar.down_panel_but.clicked.connect(self.down_panel_turn)

    def init_project(self):
        name = os.path.split(self.core.PROJECT_FOLDER)[1]
        self.explorer_label.setText(f"Проводник ({name})")
        self.init_files_view()

    def init_files_view(self):
        root = self.core.PROJECT_FOLDER

        self._file_model = QFileSystemModel(self)
        self._file_model.setFilter(
            QDir.Filter.AllDirs | QDir.Filter.Files | QDir.Filter.NoDotAndDotDot
        )
        self._file_model.setRootPath(root)

        self._proxy = FoldersFirstProxy(self)
        self._proxy.setSourceModel(self._file_model)
        self._proxy.setDynamicSortFilter(True)

        self.FILES_view.setModel(self._proxy)
        self.FILES_view.setRootIndex(
            self._proxy.mapFromSource(self._file_model.index(root))
        )
        self.FILES_view.setHeaderHidden(True)
        self.FILES_view.setAnimated(False)
        self.FILES_view.setUniformRowHeights(True)
        self.FILES_view.setSortingEnabled(True)
        self.FILES_view.sortByColumn(0, Qt.SortOrder.AscendingOrder)
        self.FILES_view.setRootIsDecorated(False)

        for col in (1, 2, 3):
            self.FILES_view.hideColumn(col)

        self.FILES_view.clicked.connect(self._on_file_clicked)
        self.FILES_view.doubleClicked.connect(self._on_file_double_clicked)

    def _on_file_clicked(self, proxy_index: QModelIndex):
        if not proxy_index.isValid():
            return
        src = self._proxy.mapToSource(proxy_index)
        if self._file_model.isDir(src):
            self.FILES_view.setExpanded(
                proxy_index, not self.FILES_view.isExpanded(proxy_index)
            )
        else:
            self.core.custom_status_bar.showMessage(
                self._file_model.filePath(src))

    def _on_file_double_clicked(self, proxy_index: QModelIndex):
        src = self._proxy.mapToSource(proxy_index)
        if not self._file_model.isDir(src):
            self.core.open_file(self._file_model.filePath(src))

    def refresh_files_view(self):
        """Ручной refresh — если файлы создаются/удаляются из кода."""
        root = self.core.PROJECT_FOLDER
        if os.path.isdir(root):
            self._file_model.setRootPath(root)
            self.FILES_view.setRootIndex(
                self._proxy.mapFromSource(self._file_model.index(root))
            )

    def left_panel_turn(self):
        new_sost = not self.left_panel.isVisible()
        self.left_panel.setVisible(new_sost)
        print(new_sost)

    def down_panel_turn(self):
        new_sost = not self.down_panel.isVisible()
        self.down_panel.setVisible(new_sost)
        print(new_sost)

if __name__ == "__main__":
    app = QApplication(sys.argv)
    window = MainWindow()
    window.show()
    if window.PROJECT_FOLDER is None:
        window.init_folder()
    sys.exit(app.exec())
