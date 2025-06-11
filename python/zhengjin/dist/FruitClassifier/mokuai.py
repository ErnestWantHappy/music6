import tkinter as tk
from tkinter import ttk, messagebox
from PIL import Image, ImageTk
import cv2
import numpy as np
# 导入 HOG 特征
from skimage.feature import hog
# 导入 KNN 分类器
from sklearn.neighbors import KNeighborsClassifier
from pathlib import Path
import time

# --- 常量 ---
CLASS_NAMES = ["Apple", "Orange"]
DEFAULT_IMAGE_SIZE = (64, 64)
ROI_BOX_COLOR = (0, 255, 0) # BGR: Green
ROI_BOX_THICKNESS = 2
ROI_X_RATIO = 0.25
ROI_Y_RATIO = 0.2
ROI_WIDTH_RATIO = 0.5
ROI_HEIGHT_RATIO = 0.6
HOG_ORIENTATIONS = 9
HOG_PIXELS_PER_CELL = (8, 8)
HOG_CELLS_PER_BLOCK = (2, 2)
COLOR_HIST_BINS = (8, 8, 8)

# --- GUI 设置 ---
def setup_gui(app):
    """创建并布局GUI元素"""
    app.video_label = ttk.Label(app.root, background="black", anchor=tk.CENTER)
    app.video_label.pack(pady=10, padx=10, fill=tk.BOTH, expand=True)
    button_frame = ttk.Frame(app.root)
    button_frame.pack(pady=10)
    app.train_button = ttk.Button(button_frame, text="样本训练", command=app.start_training_thread)
    app.train_button.grid(row=0, column=0, padx=10)
    app.recognize_button = ttk.Button(button_frame, text="开始识别", command=app.toggle_recognition, state=tk.DISABLED)
    app.recognize_button.grid(row=0, column=1, padx=10)
    app.status_label = ttk.Label(app.root, textvariable=app.status_text, font=("Helvetica", 12))
    app.status_label.pack(pady=5)
    app.result_label = ttk.Label(app.root, textvariable=app.result_text, font=("Helvetica", 16, "bold"), foreground="blue")
    app.result_label.pack(pady=10)

# --- 文件夹检查 ---
def check_data_folders(app):
    """检查训练数据文件夹是否存在"""
    if not app.apple_dir.is_dir():
        messagebox.showwarning("警告", f"苹果图片文件夹不存在: {app.apple_dir}")
    if not app.orange_dir.is_dir():
        messagebox.showwarning("警告", f"橙子图片文件夹不存在: {app.orange_dir}")

# --- 特征提取 (统一流程: HOG + ColorHist) ---
def extract_combined_features(image_color, image_size=DEFAULT_IMAGE_SIZE):
    """
    提取拼接后的特征向量 (颜色直方图 + HOG)。
    现在训练和识别使用完全相同的流程。
    Args:
        image_color: 输入的彩色图像 (BGR)。
        image_size: 缩放后的尺寸。
    Returns:
        numpy.ndarray or None: 拼接后的特征向量或 None。
    """
    if image_color is None or image_color.size == 0: return None

    try:
        # 1. 统一缩放
        resized_color = cv2.resize(image_color, image_size)
        resized_gray = cv2.cvtColor(resized_color, cv2.COLOR_BGR2GRAY)

        # 2. 颜色直方图 (整张缩放图)
        color_hist = None
        hsv = cv2.cvtColor(resized_color, cv2.COLOR_BGR2HSV)
        hist = cv2.calcHist([hsv], [0, 1, 2], None, COLOR_HIST_BINS, [0, 180, 0, 256, 0, 256])
        cv2.normalize(hist, hist)
        color_hist = hist.flatten()

        # 3. HOG 特征 (整张缩放灰度图)
        hog_features = hog(resized_gray, orientations=HOG_ORIENTATIONS,
                           pixels_per_cell=HOG_PIXELS_PER_CELL,
                           cells_per_block=HOG_CELLS_PER_BLOCK,
                           visualize=False, feature_vector=True)

        # 4. 拼接特征
        if color_hist is not None and hog_features is not None:
            combined_features = np.hstack((color_hist, hog_features))
            return combined_features
        else:
            print("[调试] 颜色或HOG特征提取失败，无法生成拼接特征。")
            return None

    except Exception as e:
        print(f"[错误] 提取拼接特征时出错: {e}")
        return None

# --- 加载训练数据并提取特征 ---
def load_and_extract_training_features(data_dir, label, image_size):
    """加载训练图片并提取拼接特征"""
    features_list = []
    labels_list = []
    if not data_dir.is_dir(): return features_list, labels_list

    image_files = list(data_dir.glob('*.[jJ][pP][gG]')) + \
                  list(data_dir.glob('*.[jJ][pP][eE][gG]')) + \
                  list(data_dir.glob('*.[pP][nN][gG]'))
    # print(f"    [调试] 发现 {len(image_files)} 张图片于 {data_dir.name}。")
    count = 0
    for img_path in image_files:
        try:
            img = cv2.imdecode(np.fromfile(img_path, dtype=np.uint8), cv2.IMREAD_COLOR)
            if img is None: continue
            # 调用统一的特征提取函数
            combined_features = extract_combined_features(img, image_size)
            if combined_features is not None:
                features_list.append(combined_features)
                labels_list.append(label)
                count += 1
        except Exception as e:
            print(f"    [错误] 处理训练图片 {img_path.name} 时出错: {e}")
    # print(f"    [调试] 成功提取 {count} 个特征向量于 {data_dir.name}。")
    return features_list, labels_list

# --- 训练逻辑 ---
def perform_training(app, desired_k):
    """执行模型训练的核心逻辑（在后台线程调用）"""
    print("后台线程：开始加载训练数据并提取新特征...")
    # ... (加载数据的代码和之前一样，调用 load_and_extract_training_features) ...
    all_features = []
    all_labels = []
    apple_features, apple_labels = load_and_extract_training_features(app.apple_dir, 0, app.image_size)
    all_features.extend(apple_features)
    all_labels.extend(apple_labels)
    orange_features, orange_labels = load_and_extract_training_features(app.orange_dir, 1, app.image_size)
    all_features.extend(orange_features)
    all_labels.extend(orange_labels)

    if not all_features or not all_labels:
        final_message = "状态：训练失败 - 未找到有效数据或特征提取失败"
        # ... (错误处理和回调) ...
        print(final_message)
        app.root.after(0, app._update_gui_after_training, False, final_message)
        return

    print(f"后台线程：特征提取完成({len(all_features)}个样本)，准备训练...")
    X = np.array(all_features)
    y = np.array(all_labels)

    # ... (维度检查和类别数量检查的代码和之前一样) ...
    if X.ndim != 2 or X.shape[0] != y.shape[0]:
         final_message = "状态：训练失败 - 特征或标签维度错误"
         print(final_message)
         app.root.after(0, app._update_gui_after_training, False, final_message)
         return
    unique_labels = set(y)
    if len(unique_labels) < 2:
         print(f"[训练警告] 只加载了 {len(unique_labels)} 个类别的数据。")

    # K 值调整
    k = desired_k
    n_samples = len(X)
    if n_samples < k:
        k = max(1, (n_samples // 2) * 2 - 1 if n_samples > 1 else 1)
        print(f"  [警告] 训练样本数 ({n_samples}) < 期望 k={desired_k}，自动调整 k={k}")

    print(f"后台线程：开始使用 k={k} 训练 KNN 模型...")
    try:
        # KNN 训练
        knn_model_instance = KNeighborsClassifier(n_neighbors=k)
        knn_model_instance.fit(X, y)
        app.knn_model = knn_model_instance
        app.training_features = X
        app.training_labels = y
        final_message = f"状态：训练完成 (k={k})。使用 HOG+颜色 特征。"
        app.root.after(0, app._update_gui_after_training, True, final_message, k)
    except Exception as e:
        # ... (错误处理和回调) ...
        final_message = f"状态：训练失败 - KNN模型拟合出错: {e}"
        print(final_message)
        app.root.after(0, app._update_gui_after_training, False, final_message)


# --- 识别切换逻辑 ---
# (此函数与上一版本相同，无需修改)
def toggle_recognition_logic(app):
    """处理开始/停止识别的逻辑"""
    if app.is_recognizing:
        app.is_recognizing = False
        app.recognize_button.config(text="开始识别")
        app.status_text.set("状态：识别已停止。")
        app.result_text.set("识别结果：待检测")
        if app.video_capture:
            app.video_capture.release()
            app.video_capture = None
        app.video_label.config(image='')
        app.video_label.config(bg="black")
    else:
        app.is_recognizing = True
        app.recognize_button.config(text="停止识别")
        app.status_text.set("状态：正在打开摄像头...")
        app.result_text.set("识别结果：待检测")
        app.video_capture = cv2.VideoCapture(0, cv2.CAP_DSHOW)
        if not app.video_capture.isOpened():
            messagebox.showerror("摄像头错误", "无法打开摄像头。")
            # 重置状态...
            app.is_recognizing = False
            app.recognize_button.config(text="开始识别")
            app.status_text.set("状态：摄像头打开失败。")
            app.result_text.set("识别结果：待检测")
            app.video_capture = None
            return
        app.status_text.set("状态：正在识别...")
        app.update_frame()


# --- 视频帧处理与识别循环 (简化版，移除 GrabCut) ---
def run_recognition_loop(app):
    """处理单帧视频、执行识别并更新GUI（由 app.update_frame 调用）"""
    if not app.is_recognizing or not app.video_capture or not app.video_capture.isOpened():
        return

    ret, frame = app.video_capture.read()
    if ret:
        app.current_frame = frame.copy()
        display_frame = frame

        # --- 绘制 ROI ---
        frame_height, frame_width = display_frame.shape[:2]
        x1 = int(frame_width * ROI_X_RATIO)
        y1 = int(frame_height * ROI_Y_RATIO)
        x2 = int(frame_width * (ROI_X_RATIO + ROI_WIDTH_RATIO))
        y2 = int(frame_height * (ROI_Y_RATIO + ROI_HEIGHT_RATIO))
        cv2.rectangle(display_frame, (x1, y1), (x2, y2), ROI_BOX_COLOR, ROI_BOX_THICKNESS)

        # --- 提取 ROI ---
        roi_color = None
        if x1 < x2 and y1 < y2 and x1 >= 0 and y1 >= 0 and x2 <= frame_width and y2 <= frame_height:
            roi_color = app.current_frame[y1:y2, x1:x2]

        predicted_class = "待检测" # 默认

        # --- 直接在 ROI 上提取统一特征 ---
        if roi_color is not None and roi_color.size > 0 and app.knn_model is not None:
            # 调用统一的特征提取函数 (无需分割)
            combined_features = extract_combined_features(roi_color, app.image_size)

            if combined_features is not None:
                try:
                    # --- KNN 预测与距离判断 ---
                    distances, indices = app.knn_model.kneighbors([combined_features], n_neighbors=1, return_distance=True)
                    nearest_distance = distances[0][0]

                    # --- 调试打印距离 ---
                    print(f"[调试] 最近邻距离: {nearest_distance:.4f}, 阈值: {app.distance_threshold}")
                    # --- 结束调试打印 ---

                    if nearest_distance <= app.distance_threshold:
                        predicted_label = app.knn_model.predict([combined_features])[0]
                        predicted_class = CLASS_NAMES[predicted_label]
                    # else: 距离过远，保持 "待检测"

                except Exception as e:
                     print(f"[错误] KNN 预测或距离计算出错: {e}")
                     predicted_class = "错误"
            # else: 特征提取失败，保持 "待检测"
        # else: ROI无效或模型未训练，保持 "待检测"

        # --- 更新界面 ---
        # (这部分 GUI 更新代码与上一版本相同，无需修改)
        app.result_text.set(f"识别结果：{predicted_class}")
        cv2.putText(display_frame, predicted_class, (x1, y1 - 10), cv2.FONT_HERSHEY_SIMPLEX, 0.7, ROI_BOX_COLOR, 2)
        try:
             display_frame_rgb = cv2.cvtColor(display_frame, cv2.COLOR_BGR2RGB)
             img = Image.fromarray(display_frame_rgb)
             # ... (图像缩放以适应标签的代码) ...
             label_width = app.video_label.winfo_width()
             label_height = app.video_label.winfo_height()
             label_width = max(label_width, 1); label_height = max(label_height, 1)
             img_width, img_height = img.size
             scale = min(label_width / img_width, label_height / img_height)
             if scale > 0 and scale != float('inf') :
                  new_width = int(img_width * scale); new_height = int(img_height * scale)
                  if new_width > 0 and new_height > 0:
                       img = img.resize((new_width, new_height), Image.Resampling.LANCZOS)

             app.photo = ImageTk.PhotoImage(image=img)
             app.video_label.config(image=app.photo, background="")
        except Exception as e:
            print(f"[错误] 更新GUI图像时出错: {e}")


    # --- 调度下一次更新 ---
    app.root.after(33, app.update_frame) # 恢复到 33ms (~30fps)

# --- 清理逻辑 ---
# (此函数与上一版本相同，无需修改)
def on_closing_logic(app):
    """执行关闭前的清理工作"""
    print("正在关闭应用...")
    app.is_recognizing = False
    # time.sleep(0.1)
    if app.video_capture:
        app.video_capture.release()
        print("摄像头已释放。")
    app.root.destroy()