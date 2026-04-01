from pathlib import Path

from PySide6.QtCore import Qt
from PySide6.QtWidgets import (
    QMainWindow, QWidget, QPushButton, QLabel,
    QVBoxLayout, QHBoxLayout, QFileDialog, QMessageBox
)

from app.yolo_utils import load_yolo_boxes, save_yolo_boxes
from app.canvas import BoxCanvas


class MainWindow(QMainWindow):
    def __init__(self):
        super().__init__()
        self.setWindowTitle("SAM2 框修整工具")
        self.resize(1100, 750)

        self.image_dir = None
        self.label_dir = None
        self.output_dir = None
        self.image_paths = []
        self.current_image_index = 0

        # 按钮
        self.open_img_btn = QPushButton("选择图片目录")
        self.open_label_btn = QPushButton("选择标签目录")
        self.open_output_btn = QPushButton("选择输出目录")
        self.show_btn = QPushButton("显示当前图片和框")
        self.prev_btn = QPushButton("上一张")
        self.next_btn = QPushButton("下一张")
        self.add_box_btn = QPushButton("中央新增框")
        self.draw_box_btn = QPushButton("画新框")
        self.delete_box_btn = QPushButton("删除选中框")
        self.save_btn = QPushButton("保存当前标签")

        self.open_img_btn.clicked.connect(self.choose_image_dir)
        self.open_label_btn.clicked.connect(self.choose_label_dir)
        self.open_output_btn.clicked.connect(self.choose_output_dir)
        self.show_btn.clicked.connect(self.show_current_image_with_boxes)
        self.prev_btn.clicked.connect(self.show_prev_image)
        self.next_btn.clicked.connect(self.show_next_image)
        self.add_box_btn.clicked.connect(self.add_box)
        self.draw_box_btn.clicked.connect(self.enable_draw_box_mode)
        self.delete_box_btn.clicked.connect(self.delete_selected_box)
        self.save_btn.clicked.connect(self.save_current_labels)

        # 信息文字
        self.info_label = QLabel("还没有选择目录")
        self.info_label.setAlignment(Qt.AlignCenter)

        self.selected_info_label = QLabel("当前没有选中任何框")
        self.selected_info_label.setAlignment(Qt.AlignCenter)

        # 画布
        self.canvas = BoxCanvas()
        self.canvas.box_selected.connect(self.on_box_selected)

        # 布局
        top_layout = QHBoxLayout()
        top_layout.addWidget(self.open_img_btn)
        top_layout.addWidget(self.open_label_btn)
        top_layout.addWidget(self.open_output_btn)
        top_layout.addWidget(self.show_btn)
        top_layout.addWidget(self.prev_btn)
        top_layout.addWidget(self.next_btn)
        top_layout.addWidget(self.add_box_btn)
        top_layout.addWidget(self.draw_box_btn)
        top_layout.addWidget(self.delete_box_btn)
        top_layout.addWidget(self.save_btn)

        main_layout = QVBoxLayout()
        main_layout.addLayout(top_layout)
        main_layout.addWidget(self.info_label)
        main_layout.addWidget(self.selected_info_label)
        main_layout.addWidget(self.canvas)

        container = QWidget()
        container.setLayout(main_layout)
        self.setCentralWidget(container)

    def choose_image_dir(self):
        folder = QFileDialog.getExistingDirectory(self, "选择图片目录")
        if not folder:
            return

        self.image_dir = Path(folder)
        exts = [".jpg", ".jpeg", ".png", ".bmp"]
        self.image_paths = sorted(
            [p for p in self.image_dir.iterdir() if p.suffix.lower() in exts]
        )

        if not self.image_paths:
            QMessageBox.warning(self, "提示", "这个目录里没有图片")
            self.info_label.setText("这个目录里没有图片")
            return

        self.current_image_index = 0
        self.info_label.setText(f"已加载图片目录：{folder}，共 {len(self.image_paths)} 张图片")

    def choose_label_dir(self):
        folder = QFileDialog.getExistingDirectory(self, "选择标签目录")
        if not folder:
            return

        self.label_dir = Path(folder)
        self.info_label.setText(f"已加载标签目录：{folder}")

    def choose_output_dir(self):
        folder = QFileDialog.getExistingDirectory(self, "选择输出目录")
        if not folder:
            return

        self.output_dir = Path(folder)
        self.info_label.setText(f"已加载输出目录：{folder}")

    def show_current_image_with_boxes(self):
        if not self.image_paths:
            QMessageBox.warning(self, "提示", "请先选择图片目录")
            return

        if self.label_dir is None:
            QMessageBox.warning(self, "提示", "请先选择标签目录")
            return

        image_path = self.image_paths[self.current_image_index]
        self.canvas.load_image(image_path)

        label_path = self.label_dir / (image_path.stem + ".txt")
        boxes = load_yolo_boxes(
            label_path,
            self.canvas.original_pixmap.width(),
            self.canvas.original_pixmap.height()
        )
        self.canvas.set_boxes(boxes)

        self.info_label.setText(
            f"当前第 {self.current_image_index + 1} / {len(self.image_paths)} 张："
            f"{image_path.name}    当前共有 {len(boxes)} 个框"
        )
        self.selected_info_label.setText("当前没有选中任何框")

    def show_prev_image(self):
        if not self.image_paths:
            return

        if self.current_image_index > 0:
            self.current_image_index -= 1
            self.show_current_image_with_boxes()
        else:
            QMessageBox.information(self, "提示", "已经是第一张了")

    def show_next_image(self):
        if not self.image_paths:
            return

        if self.current_image_index < len(self.image_paths) - 1:
            self.current_image_index += 1
            self.show_current_image_with_boxes()
        else:
            QMessageBox.information(self, "提示", "已经是最后一张了")

    def add_box(self):
        self.canvas.add_box()
        self.update_box_count_text()

    def delete_selected_box(self):
        self.canvas.delete_selected_box()
        self.update_box_count_text()

    def save_current_labels(self):
        if not self.image_paths:
            QMessageBox.warning(self, "提示", "请先选择图片目录")
            return

        if self.output_dir is None:
            QMessageBox.warning(self, "提示", "请先选择输出目录")
            return

        if self.canvas.original_pixmap is None:
            QMessageBox.warning(self, "提示", "当前没有加载图片")
            return

        image_path = self.image_paths[self.current_image_index]
        output_label_path = self.output_dir / f"{image_path.stem}.txt"

        save_yolo_boxes(
            output_label_path,
            self.canvas.current_boxes,
            self.canvas.original_pixmap.width(),
            self.canvas.original_pixmap.height()
    )

    # 保存后自动跳到下一张
        if self.current_image_index < len(self.image_paths) - 1:
            self.current_image_index += 1
            self.show_current_image_with_boxes()
            next_image_name = self.image_paths[self.current_image_index].name
            self.info_label.setText(
                f"已保存 {image_path.name}，已自动跳转到下一张：{next_image_name}"
        )
        else:
            self.info_label.setText(
                f"已保存 {image_path.name}，当前已经是最后一张"
        )

    def on_box_selected(self, index):
        if index == -1:
            self.selected_info_label = QLabel("当前没有选中任何框    快捷键：S=保存并下一张")
        else:
            box = self.canvas.current_boxes[index]
            self.selected_info_label.setText(
                f"当前选中第 {index + 1} 个框："
                f"class={box['class_id']}, "
                f"({int(box['x1'])}, {int(box['y1'])}) - ({int(box['x2'])}, {int(box['y2'])})"
            )

    def update_box_count_text(self):
        if not self.image_paths:
            return

        image_path = self.image_paths[self.current_image_index]
        box_count = len(self.canvas.current_boxes)
        self.info_label.setText(
            f"当前第 {self.current_image_index + 1} / {len(self.image_paths)} 张："
            f"{image_path.name}    当前共有 {box_count} 个框"
        )
    def keyPressEvent(self, event):
        if event.key() == Qt.Key_S:
            self.save_current_labels()
        elif event.key() == Qt.Key_Delete:
            self.delete_selected_box()
        else:
            super().keyPressEvent(event)
    def enable_draw_box_mode(self):
        self.canvas.enable_draw_new_box_mode()
        self.selected_info_label.setText("请在图片上按下鼠标并拖动，画一个新框")