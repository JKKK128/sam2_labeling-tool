from PySide6.QtCore import Qt, Signal, QPoint
from PySide6.QtGui import QPixmap, QPainter, QPen, QColor, QBrush
from PySide6.QtWidgets import QLabel


class BoxCanvas(QLabel):
    box_selected = Signal(int)

    def __init__(self):
        super().__init__()
        self.setAlignment(Qt.AlignCenter)
        self.setMinimumSize(800, 500)
        self.setStyleSheet("border: 1px solid gray;")

        self.original_pixmap = None
        self.current_boxes = []
        self.selected_box_index = -1

        # 操作状态
        self.drag_mode = None          # None / "move" / "resize" / "draw"
        self.drag_offset_x = 0
        self.drag_offset_y = 0
        self.resize_corner = None      # "tl" / "tr" / "bl" / "br"

        # 画新框模式
        self.is_draw_new_box_mode = False
        self.draw_start_point = None

        self.handle_size = 8

    def load_image(self, image_path):
        pixmap = QPixmap(str(image_path))
        self.original_pixmap = pixmap
        self.update_display()

    def set_boxes(self, boxes):
        self.current_boxes = boxes
        self.selected_box_index = -1
        self.drag_mode = None
        self.resize_corner = None
        self.is_draw_new_box_mode = False
        self.draw_start_point = None
        self.update_display()

    def add_box(self):
        if self.original_pixmap is None:
            return

        img_w = self.original_pixmap.width()
        img_h = self.original_pixmap.height()

        box_w = img_w * 0.2
        box_h = img_h * 0.2
        center_x = img_w / 2
        center_y = img_h / 2

        x1 = center_x - box_w / 2
        y1 = center_y - box_h / 2
        x2 = center_x + box_w / 2
        y2 = center_y + box_h / 2

        self.current_boxes.append({
            "class_id": 0,
            "x1": x1,
            "y1": y1,
            "x2": x2,
            "y2": y2
        })

        self.selected_box_index = len(self.current_boxes) - 1
        self.update_display()
        self.box_selected.emit(self.selected_box_index)

    def enable_draw_new_box_mode(self):
        self.is_draw_new_box_mode = True
        self.drag_mode = None
        self.resize_corner = None

    def delete_selected_box(self):
        if 0 <= self.selected_box_index < len(self.current_boxes):
            self.current_boxes.pop(self.selected_box_index)
            self.selected_box_index = -1
            self.drag_mode = None
            self.resize_corner = None
            self.update_display()
            self.box_selected.emit(-1)

    def update_display(self):
        if self.original_pixmap is None:
            self.setText("图片会显示在这里")
            return

        pixmap = self.original_pixmap.copy()
        painter = QPainter(pixmap)

        for i, box in enumerate(self.current_boxes):
            x1 = int(min(box["x1"], box["x2"]))
            y1 = int(min(box["y1"], box["y2"]))
            x2 = int(max(box["x1"], box["x2"]))
            y2 = int(max(box["y1"], box["y2"]))

            if i == self.selected_box_index:
                pen = QPen(QColor(0, 255, 0), 3)
            else:
                pen = QPen(QColor(255, 0, 0), 2)
            painter.setPen(pen)
            painter.drawRect(x1, y1, x2 - x1, y2 - y1)
            painter.drawText(x1, max(15, y1), f'class {box["class_id"]}')

            # 选中框显示四个角点
            if i == self.selected_box_index:
                painter.setBrush(QBrush(QColor(0, 255, 0)))
                for hx, hy in [(x1, y1), (x2, y1), (x1, y2), (x2, y2)]:
                    painter.drawRect(
                        hx - self.handle_size // 2,
                        hy - self.handle_size // 2,
                        self.handle_size,
                        self.handle_size
                    )

        painter.end()

        scaled_pixmap = pixmap.scaled(
            self.size(),
            Qt.KeepAspectRatio,
            Qt.SmoothTransformation
        )
        self.setPixmap(scaled_pixmap)

    def resizeEvent(self, event):
        super().resizeEvent(event)
        self.update_display()

    def mousePressEvent(self, event):
        if self.original_pixmap is None:
            return
        if event.button() != Qt.LeftButton:
            return

        mapped_point = self.map_to_original_image(event.position().toPoint())
        if mapped_point is None:
            return

        # 模式1：画新框
        if self.is_draw_new_box_mode:
            self.current_boxes.append({
                "class_id": 0,
                "x1": mapped_point.x(),
                "y1": mapped_point.y(),
                "x2": mapped_point.x(),
                "y2": mapped_point.y()
            })
            self.selected_box_index = len(self.current_boxes) - 1
            self.draw_start_point = mapped_point
            self.drag_mode = "draw"
            self.update_display()
            self.box_selected.emit(self.selected_box_index)
            return

        # 先判断有没有点中角点
        corner_hit = self.find_corner_at_point(mapped_point)
        if corner_hit is not None:
            box_index, corner_name = corner_hit
            self.selected_box_index = box_index
            self.resize_corner = corner_name
            self.drag_mode = "resize"
            self.update_display()
            self.box_selected.emit(self.selected_box_index)
            return

        # 再判断有没有点中框内部
        clicked_index = self.find_box_at_point(mapped_point)
        self.selected_box_index = clicked_index
        self.update_display()
        self.box_selected.emit(clicked_index)

        if clicked_index != -1:
            box = self.current_boxes[clicked_index]
            self.drag_mode = "move"
            self.drag_offset_x = mapped_point.x() - min(box["x1"], box["x2"])
            self.drag_offset_y = mapped_point.y() - min(box["y1"], box["y2"])
        else:
            self.drag_mode = None

    def mouseMoveEvent(self, event):
        if self.original_pixmap is None:
            return
        if self.drag_mode is None:
            return
        if self.selected_box_index == -1:
            return

        mapped_point = self.map_to_original_image(event.position().toPoint())
        if mapped_point is None:
            return

        box = self.current_boxes[self.selected_box_index]
        img_w = self.original_pixmap.width()
        img_h = self.original_pixmap.height()

        # 1) 移动整个框
        if self.drag_mode == "move":
            x1 = min(box["x1"], box["x2"])
            y1 = min(box["y1"], box["y2"])
            x2 = max(box["x1"], box["x2"])
            y2 = max(box["y1"], box["y2"])

            box_w = x2 - x1
            box_h = y2 - y1

            new_x1 = mapped_point.x() - self.drag_offset_x
            new_y1 = mapped_point.y() - self.drag_offset_y
            new_x2 = new_x1 + box_w
            new_y2 = new_y1 + box_h

            if new_x1 < 0:
                new_x1 = 0
                new_x2 = box_w
            if new_y1 < 0:
                new_y1 = 0
                new_y2 = box_h
            if new_x2 > img_w:
                new_x2 = img_w
                new_x1 = img_w - box_w
            if new_y2 > img_h:
                new_y2 = img_h
                new_y1 = img_h - box_h

            box["x1"] = new_x1
            box["y1"] = new_y1
            box["x2"] = new_x2
            box["y2"] = new_y2

        # 2) 拖角缩放
        elif self.drag_mode == "resize":
            px = max(0, min(img_w, mapped_point.x()))
            py = max(0, min(img_h, mapped_point.y()))

            if self.resize_corner == "tl":
                box["x1"] = px
                box["y1"] = py
            elif self.resize_corner == "tr":
                box["x2"] = px
                box["y1"] = py
            elif self.resize_corner == "bl":
                box["x1"] = px
                box["y2"] = py
            elif self.resize_corner == "br":
                box["x2"] = px
                box["y2"] = py

        # 3) 画新框
        elif self.drag_mode == "draw":
            px = max(0, min(img_w, mapped_point.x()))
            py = max(0, min(img_h, mapped_point.y()))
            box["x2"] = px
            box["y2"] = py

        self.update_display()
        self.box_selected.emit(self.selected_box_index)

    def mouseReleaseEvent(self, event):
        if event.button() != Qt.LeftButton:
            return

        # 画新框结束后退出“画新框模式”
        if self.drag_mode == "draw":
            self.is_draw_new_box_mode = False
            self.draw_start_point = None

        self.drag_mode = None
        self.resize_corner = None

    def map_to_original_image(self, label_point):
        if self.original_pixmap is None:
            return None

        label_w = self.width()
        label_h = self.height()
        img_w = self.original_pixmap.width()
        img_h = self.original_pixmap.height()

        scale = min(label_w / img_w, label_h / img_h)
        scaled_w = img_w * scale
        scaled_h = img_h * scale

        offset_x = (label_w - scaled_w) / 2
        offset_y = (label_h - scaled_h) / 2

        x = label_point.x()
        y = label_point.y()

        if x < offset_x or x > offset_x + scaled_w:
            return None
        if y < offset_y or y > offset_y + scaled_h:
            return None

        original_x = (x - offset_x) / scale
        original_y = (y - offset_y) / scale

        return QPoint(int(original_x), int(original_y))

    def find_box_at_point(self, point):
        x = point.x()
        y = point.y()

        for i in range(len(self.current_boxes) - 1, -1, -1):
            box = self.current_boxes[i]
            x1 = min(box["x1"], box["x2"])
            x2 = max(box["x1"], box["x2"])
            y1 = min(box["y1"], box["y2"])
            y2 = max(box["y1"], box["y2"])

            if x1 <= x <= x2 and y1 <= y <= y2:
                return i

        return -1

    def find_corner_at_point(self, point):
        """
        判断是否点中了某个框的四个角点之一
        返回 (box_index, corner_name) 或 None
        """
        px = point.x()
        py = point.y()
        tol = 10

        for i in range(len(self.current_boxes) - 1, -1, -1):
            box = self.current_boxes[i]
            x1 = min(box["x1"], box["x2"])
            y1 = min(box["y1"], box["y2"])
            x2 = max(box["x1"], box["x2"])
            y2 = max(box["y1"], box["y2"])

            corners = {
                "tl": (x1, y1),
                "tr": (x2, y1),
                "bl": (x1, y2),
                "br": (x2, y2),
            }

            for name, (cx, cy) in corners.items():
                if abs(px - cx) <= tol and abs(py - cy) <= tol:
                    return i, name

        return None