from PyQt6.QtCore import Qt,QSortFilterProxyModel
from PyQt6.QtGui import (
    QIcon, QPainter, QPainterPath, QPalette, QPen
)
from PyQt6.QtWidgets import (
    QStyle, QStyleOptionViewItem, QStyledItemDelegate,
)


class FoldersFirstProxy(QSortFilterProxyModel):
    """Сначала папки по алфавиту, затем файлы по алфавиту."""

    def lessThan(self, left, right):
        model = self.sourceModel()
        a, b = model.fileInfo(left), model.fileInfo(right)
        if a.isDir() != b.isDir():
            return a.isDir()
        return a.fileName().lower() < b.fileName().lower()

class LeftChevronDelegate(QStyledItemDelegate):
    """Тонкая галочка ▸/▾ слева для папок (как в VS Code)."""

    SIZE = 8           # размер галочки
    THICKNESS = 1.5    # толщина линии
    MARGIN = 6         # отступ от левого края
    TEXT_OFFSET = 18   # сдвиг текста, чтобы не наезжал на галочку

    def __init__(self, tree):
        super().__init__(tree)
        self.tree = tree

    def paint(self, painter, option, index):
        opt = QStyleOptionViewItem(option)
        self.initStyleOption(opt, index)
        opt.icon = QIcon()

        model = index.model()
        src = model.mapToSource(index) if hasattr(model, "mapToSource") else index
        src_model = model.sourceModel() if hasattr(model, "sourceModel") else model
        is_dir = src_model.isDir(src)

        if is_dir:
            opt.rect = opt.rect.adjusted(self.TEXT_OFFSET, 0, 0, 0)

        super().paint(painter, opt, index)

        if not is_dir:
            return

        color = (
            option.palette.color(QPalette.ColorRole.HighlightedText)
            if option.state & QStyle.StateFlag.State_Selected
            else option.palette.color(QPalette.ColorRole.Text)
        )

        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)

        pen = QPen(color)
        pen.setWidthF(self.THICKNESS)
        pen.setCapStyle(Qt.PenCapStyle.RoundCap)
        pen.setJoinStyle(Qt.PenJoinStyle.RoundJoin)
        painter.setPen(pen)
        painter.setBrush(Qt.BrushStyle.NoBrush)

        # геометрия галочки
        x = option.rect.left() + self.MARGIN
        cy = option.rect.center().y()
        s = self.SIZE

        path = QPainterPath()
        if self.tree.isExpanded(index):
            # ▽ (раскрыто): линия слева-сверху → центр-снизу → справа-сверху
            path.moveTo(x, cy - s / 2)
            path.lineTo(x + s / 2, cy + s / 2)
            path.lineTo(x + s, cy - s / 2)
        else:
            # ▷ (свёрнуто): слева-сверху → центр-справа → слева-снизу
            path.moveTo(x, cy - s / 2)
            path.lineTo(x + s / 2, cy)
            path.lineTo(x, cy + s / 2)

        painter.drawPath(path)
        painter.restore()
    """Рисует ▸ / ▾ в правом краю строки для папок."""

    SIZE = 10
    MARGIN = 10

    def __init__(self, tree):
        super().__init__(tree)
        self.tree = tree

    def paint(self, painter, option, index):
        opt = QStyleOptionViewItem(option)
        self.initStyleOption(opt, index)
        opt.icon = QIcon()                       # убираем иконку папки/файла
        super().paint(painter, opt, index)

        model = index.model()
        src = model.mapToSource(index) if hasattr(model, "mapToSource") else index
        src_model = model.sourceModel() if hasattr(model, "sourceModel") else model
        if not src_model.isDir(src):
            return

        color = (
            option.palette.color(QPalette.ColorRole.HighlightedText)
            if option.state & QStyle.StateFlag.State_Selected
            else option.palette.color(QPalette.ColorRole.Text)
        )

        painter.save()
        painter.setRenderHint(QPainter.RenderHint.Antialiasing)
        painter.setPen(Qt.PenStyle.NoPen)
        painter.setBrush(color)

        x = option.rect.right() - self.SIZE - self.MARGIN
        y = option.rect.center().y() - self.SIZE // 2

        path = QPainterPath()
        if self.tree.isExpanded(index):
            path.moveTo(x, y)
            path.lineTo(x + self.SIZE, y)
            path.lineTo(x + self.SIZE // 2, y + self.SIZE)
        else:
            path.moveTo(x, y)
            path.lineTo(x, y + self.SIZE)
            path.lineTo(x + self.SIZE, y + self.SIZE // 2)
        path.closeSubpath()
        painter.drawPath(path)
        painter.restore()