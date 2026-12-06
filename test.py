import sys
from PyQt6.QtCore import Qt, QPoint, QRect, QEvent, QSize
from PyQt6.QtGui import QPainter, QPen, QColor, QIcon, QPixmap
from PyQt6.QtWidgets import (
    QApplication, QMainWindow, QWidget, QVBoxLayout, QHBoxLayout,
    QLabel, QPushButton, QLineEdit, QProgressBar, QTextEdit,
    QMenuBar, QSpacerItem, QSizePolicy
)


def icon(kind, s=10, color="#cccccc"):
    pm = QPixmap(s, s); pm.fill(Qt.GlobalColor.transparent)
    p = QPainter(pm); p.setRenderHint(QPainter.RenderHint.Antialiasing)
    p.setPen(QPen(QColor(color), 1.2))
    if kind == "min": p.drawLine(2, s//2, s-2, s//2)
    elif kind == "max": p.drawRect(2, 2, s-4, s-4)
    elif kind == "restore":
        p.drawRect(2, 4, s-5, s-5); p.drawLine(4, 4, s-2, 4); p.drawLine(s-2, 4, s-2, s-4)
    elif kind == "close": p.drawLine(2, 2, s-2, s-2); p.drawLine(s-2, 2, 2, s-2)
    p.end(); return QIcon(pm)


class TitleBar(QWidget):
    def __init__(self, parent):
        super().__init__(parent)
        self.p, self.drag = parent, None
        self.setFixedHeight(35)
        self.setStyleSheet("""
            QWidget { background:#3c3c3c; color:#ccc; }
            QPushButton { background:transparent; border:none; }
            #btnMin:hover, #btnMax:hover { background:#505050; }
            #btnClose:hover { background:#c42b1c; }
            QMenuBar { background:transparent; color:#ccc; }
            QMenuBar::item { padding:4px 10px; border-radius:3px; }
            QMenuBar::item:selected { background:#505050; }
            QMenu { background:#252526; color:#ccc; border:1px solid #454545; }
            QMenu::item { padding:4px 24px; }
            QMenu::item:selected { background:#094771; }
        """)
        lay = QHBoxLayout(self); lay.setContentsMargins(8, 0, 0, 0); lay.setSpacing(0)

        self.menu = QMenuBar(); self.menu.setNativeMenuBar(False)
        lay.addWidget(self.menu)
        self.menu.addMenu("Файл").addAction("Выход", parent.close)
        self.menu.addMenu("Правка").addAction("Отменить")
        self.menu.addMenu("Вид").addAction("Терминал")

        lay.addSpacerItem(QSpacerItem(0, 0, QSizePolicy.Policy.Expanding, QSizePolicy.Policy.Minimum))

        self.bmin, self.bmax, self.bclose = self._btn("min", "btnMin"), self._btn("max", "btnMax"), self._btn("close", "btnClose")
        for b in (self.bmin, self.bmax, self.bclose):
            b.setFixedSize(46, 35); lay.addWidget(b)

        self.bmin.clicked.connect(parent.showMinimized)
        self.bmax.clicked.connect(self.toggle_max)
        self.bclose.clicked.connect(parent.close)

    def _btn(self, kind, name):
        b = QPushButton(); b.setObjectName(name)
        b.setIcon(icon(kind)); b.setIconSize(QSize(10, 10)); return b

    def toggle_max(self):
        if self.p.isMaximized():
            self.p.showNormal(); self.bmax.setIcon(icon("max"))
        else:
            self.p.showMaximized(); self.bmax.setIcon(icon("restore"))

    def mousePressEvent(self, e):
        if e.button() == Qt.MouseButton.LeftButton:
            self.drag = e.globalPosition().toPoint() - self.p.frameGeometry().topLeft()

    def mouseMoveEvent(self, e):
        if self.drag and e.buttons() & Qt.MouseButton.LeftButton:
            self.p.move(e.globalPosition().toPoint() - self.drag)

    def mouseReleaseEvent(self, e):
        self.drag = None

    def mouseDoubleClickEvent(self, e):
        self.toggle_max()


class MainWindow(QMainWindow):
    BORDER = 8

    def __init__(self):
        super().__init__()
        self.setup_frameless_window()
        self.resize(800, 500)
        self.setStyleSheet("""
            QMainWindow, QWidget { background:#1e1e1e; color:#ccc; }
            QLineEdit { background:#3c3c3c; border:1px solid #454545; border-radius:3px; padding:4px; }
            QTextEdit { background:#1e1e1e; color:#d4d4d4; border:1px solid #454545; border-radius:3px; font-family:Consolas, monospace; }
            QPushButton { background:#0e639c; color:white; border:none; border-radius:3px; padding:6px 14px; }
            QPushButton:hover { background:#1177bb; }
            QProgressBar { background:#3c3c3c; border:1px solid #454545; border-radius:3px; text-align:center; color:white; }
            QProgressBar::chunk { background:#0e639c; }
            QStatusBar { background:#007acc; color:white; }
        """)

        c = QWidget(); self.setCentralWidget(c)
        root = QVBoxLayout(c); root.setContentsMargins(0, 0, 0, 0); root.setSpacing(0)
        root.addWidget(TitleBar(self))

        content = QWidget(); cl = QVBoxLayout(content)
        cl.setContentsMargins(20, 20, 20, 20); cl.setSpacing(10)
        cl.addWidget(QLabel("Тестовый контент:"))
        cl.addWidget(QLineEdit(placeholderText="Введите текст..."))
        btn = QPushButton("Нажми меня")
        btn.clicked.connect(lambda: self.statusBar().showMessage("Кнопка нажата!", 2000))
        cl.addWidget(btn)
        bar = QProgressBar(); bar.setValue(60); cl.addWidget(bar)
        cl.addWidget(QTextEdit("Многострочный текст...\nСтрока 2\nСтрока 3"))
        cl.addStretch()
        root.addWidget(content)

        self.statusBar().showMessage("Готово")

    def setup_frameless_window(self):
        self.setWindowFlags(Qt.WindowType.FramelessWindowHint)
        self._edge = self._g0 = self._m0 = None
        QApplication.instance().installEventFilter(self)

    def _hit(self, pos):
        if not self.rect().contains(pos): return False
        x, y, w, h, b = pos.x(), pos.y(), self.width(), self.height(), self.BORDER
        return x > w - b or y > h - b  # только справа и снизу

    def eventFilter(self, obj, ev):
        if not self.isVisible(): return False
        gp = ev.globalPosition().toPoint() if hasattr(ev, "globalPosition") else None
        if ev.type() == QEvent.Type.MouseMove and gp:
            lp = self.mapFromGlobal(gp)
            if self._edge: self._do_resize(gp); return True
            if self.rect().contains(lp):
                x, y, w, h, b = lp.x(), lp.y(), self.width(), self.height(), self.BORDER
                c = None
                if x > w - b and y > h - b: c = Qt.CursorShape.SizeFDiagCursor
                elif x > w - b: c = Qt.CursorShape.SizeHorCursor
                elif y > h - b: c = Qt.CursorShape.SizeVerCursor
                self.setCursor(c or Qt.CursorShape.ArrowCursor)
        elif ev.type() == QEvent.Type.MouseButtonPress and ev.button() == Qt.MouseButton.LeftButton and gp:
            lp = self.mapFromGlobal(gp)
            if self._hit(lp):
                x, y, w, h, b = lp.x(), lp.y(), self.width(), self.height(), self.BORDER
                self._edge = "br" if x > w - b and y > h - b else ("r" if x > w - b else "b")
                self._g0, self._m0 = self.geometry(), gp
                return True
        elif ev.type() == QEvent.Type.MouseButtonRelease:
            self._edge = self._g0 = self._m0 = None
        return False

    def _do_resize(self, gp):
        d = gp - self._m0; g = QRect(self._g0); e = self._edge
        if "r" in e and (g.right() + d.x()) - g.left() >= 400: g.setRight(g.right() + d.x())
        if "b" in e and (g.bottom() + d.y()) - g.top() >= 300: g.setBottom(g.bottom() + d.y())
        self.setGeometry(g)


if __name__ == "__main__":
    app = QApplication(sys.argv)
    w = MainWindow(); w.show()
    sys.exit(app.exec())