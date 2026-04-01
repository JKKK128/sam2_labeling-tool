from pathlib import Path


def load_yolo_boxes(label_path, img_w, img_h):
    """
    读取 YOLO 标签文件，并转换成像素坐标框列表
    """
    label_path = Path(label_path)
    boxes = []

    if not label_path.exists():
        return boxes

    with open(label_path, "r", encoding="utf-8") as f:
        lines = f.readlines()

    for line in lines:
        parts = line.strip().split()
        if len(parts) != 5:
            continue

        class_id = int(parts[0])
        x_center = float(parts[1])
        y_center = float(parts[2])
        width = float(parts[3])
        height = float(parts[4])

        box_w = width * img_w
        box_h = height * img_h
        center_x = x_center * img_w
        center_y = y_center * img_h

        x1 = center_x - box_w / 2
        y1 = center_y - box_h / 2
        x2 = center_x + box_w / 2
        y2 = center_y + box_h / 2

        boxes.append({
            "class_id": class_id,
            "x1": x1,
            "y1": y1,
            "x2": x2,
            "y2": y2
        })

    return boxes


def save_yolo_boxes(label_path, boxes, img_w, img_h):
    """
    把像素坐标框保存成 YOLO 标签文件
    """
    label_path = Path(label_path)
    label_path.parent.mkdir(parents=True, exist_ok=True)

    lines = []

    for box in boxes:
        x1 = min(box["x1"], box["x2"])
        y1 = min(box["y1"], box["y2"])
        x2 = max(box["x1"], box["x2"])
        y2 = max(box["y1"], box["y2"])
        class_id = int(box["class_id"])

        box_w = x2 - x1
        box_h = y2 - y1
        center_x = x1 + box_w / 2
        center_y = y1 + box_h / 2

        # 像素坐标 -> YOLO 归一化坐标
        x_center = center_x / img_w
        y_center = center_y / img_h
        width = box_w / img_w
        height = box_h / img_h

        # 防止数值超界
        x_center = max(0.0, min(1.0, x_center))
        y_center = max(0.0, min(1.0, y_center))
        width = max(0.0, min(1.0, width))
        height = max(0.0, min(1.0, height))

        lines.append(
            f"{class_id} {x_center:.6f} {y_center:.6f} {width:.6f} {height:.6f}"
        )

    with open(label_path, "w", encoding="utf-8") as f:
        f.write("\n".join(lines))