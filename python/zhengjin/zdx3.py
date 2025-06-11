# -*- coding: utf-8 -*-
"""
水果识别系统主程序 (简化版 v1.4 - 统一特征提取)

使用说明:
1. 确保安装了必要的库: opencv-python, scikit-learn, Pillow, numpy, scikit-image
   在终端运行: pip install opencv-python scikit-learn Pillow numpy scikit-image
2. 确保此文件同目录下有 'mokuai.py' 文件。
3. 确保此文件同目录下有 'apple' 和 'orange' 文件夹，里面放了对应的训练图片。
4. 修改下面 "用户可配置参数" 部分的文件路径、K值或距离阈值 (如果需要)。 # 将改为从 config.ini 读取
5. 运行此文件: python zdx3.py
"""
import tkinter as tk
from tkinter import messagebox # 保留用于显示错误
from pathlib import Path
import threading
# import numpy as np # numpy 主要在 mokuai.py 中使用

# 导入我们自己编写的功能模块
import mokuai

# --- 新增导入 ---
import configparser
import sys
# --- 结束新增导入 ---

# --- 主应用类 ---
class FruitClassifierApp:
    """
    水果识别应用程序的主类。
    负责初始化窗口、配置参数、协调模块功能、处理用户交互。
    """
    def __init__(self, root):
        """
        初始化应用程序。
        Args:
            root: Tkinter 的主窗口 (tk.Tk())。
        """
        self.root = root
        self.root.title("水果识别系统 v1.4 (KNN+HOG+颜色 统一特征)")
        self.root.geometry("800x700") # 设置窗口大小

        # ============================================
        # === 配置加载 (从 config.ini) ===
        # ============================================

        # --- 确定基础路径 (兼容脚本运行和打包后运行) ---
        if getattr(sys, 'frozen', False) and hasattr(sys, '_MEIPASS'):
            # 如果是 PyInstaller 打包后的单文件程序，sys.executable 是程序路径
            # 对于 --onedir 模式, sys.executable 也是可执行文件路径
            self.base_dir = Path(sys.executable).parent
        else:
            # 如果是作为普通 .py 脚本运行
            self.base_dir = Path(__file__).parent

        config = configparser.ConfigParser()
        config_file_path = self.base_dir / "config.ini"

        try:
            if not config_file_path.exists():
                # 文件不存在的特定错误
                raise FileNotFoundError(f"错误：配置文件 'config.ini' 未在以下路径找到: {config_file_path}")

            # 使用 'utf-8-sig' 来处理可能存在的 BOM (Byte Order Mark)
            config.read(config_file_path, encoding='utf-8-sig')

            # 从 [KNN设置] 读取
            self.k_neighbors = config.getint('KNN设置', 'k_值')
            self.distance_threshold = config.getfloat('KNN设置', '距离阈值')

            # 从 [数据路径] 读取
            apple_folder_name = config.get('数据路径', '苹果文件夹')
            orange_folder_name = config.get('数据路径', '橙子文件夹')

            # 基于 base_dir 构建完整的文件夹路径
            self.apple_dir = self.base_dir / apple_folder_name
            self.orange_dir = self.base_dir / orange_folder_name

            print(f"程序将从以下目录加载训练图片 (由 config.ini 指定):")
            print(f"  苹果: {self.apple_dir}")
            print(f"  橙子: {self.orange_dir}")
            print(f"K 值 (由 config.ini 指定): {self.k_neighbors}")
            print(f"距离阈值 (由 config.ini 指定): {self.distance_threshold}")

        except FileNotFoundError as e:
            messagebox.showerror("配置错误", str(e))
            # 使用 after 延迟销毁窗口，给 messagebox 时间显示
            self.root.after(100, self.root.destroy)
            return # 提前返回，不继续初始化
        except (configparser.NoSectionError, configparser.NoOptionError) as e:
            messagebox.showerror("配置错误", f"读取 'config.ini' 出错：节或选项不存在。\n错误详情: {e}\n请检查 '{config_file_path}' 文件。")
            self.root.after(100, self.root.destroy)
            return
        except ValueError as e:
            messagebox.showerror("配置错误", f"读取 'config.ini' 出错：值类型不正确。\n错误详情: {e}\n请检查 '{config_file_path}' 中的数值格式。")
            self.root.after(100, self.root.destroy)
            return
        except Exception as e: # 捕获其他可能的解析错误
            messagebox.showerror("配置错误", f"解析 'config.ini' 时发生未知错误: {e}")
            self.root.after(100, self.root.destroy)
            return


        # 内部图像处理尺寸:
        # (这个参数目前看起来不是从 config.ini 读取的，如果需要，也可以加入)
        self.image_size = mokuai.DEFAULT_IMAGE_SIZE

        # print(f"警告：初始距离阈值设为 {self.distance_threshold}，需要根据调试信息重新调整！") # 这条可以注释或删除了，因为值来自config.ini

        # ============================================
        # === 内部状态变量 (通常不需要修改) ===
        # ============================================
        self.knn_model = None
        self.training_features = None
        self.training_labels = None
        self.is_trained = False
        self.is_recognizing = False
        self.video_capture = None
        self.current_frame = None
        self.photo = None

        # --- GUI 状态显示变量 ---
        self.status_text = tk.StringVar(value="状态：请先点击“样本训练”")
        self.result_text = tk.StringVar(value="识别结果：待检测")

        # --- 初始化界面和检查 ---
        # 检查 self.root 是否仍然存在 (如果配置加载失败，它可能已经被销毁了)
        if not self.root.winfo_exists():
            return

        print("调用模块创建用户界面...")
        mokuai.setup_gui(self)
        print("调用模块检查数据文件夹...")
        # check_data_folders 会使用 self.apple_dir 和 self.orange_dir，它们现在是从 config.ini 加载的
        mokuai.check_data_folders(self)
        self.root.protocol("WM_DELETE_WINDOW", self.on_closing)
        print("主程序初始化完成。等待用户操作。")

    # --- 按钮回调函数 ---
    def start_training_thread(self):
        """点击“样本训练”按钮后执行：启动后台线程进行训练。"""
        print("主程序：收到训练指令，准备启动后台训练...")
        if hasattr(self, 'train_button'): self.train_button.config(state=tk.DISABLED)
        if hasattr(self, 'recognize_button'): self.recognize_button.config(state=tk.DISABLED)
        self.status_text.set("状态：初始化训练...")
        self.result_text.set("识别结果：待检测")
        train_thread = threading.Thread(target=self.run_training_in_thread, daemon=True)
        train_thread.start()

    def run_training_in_thread(self):
        """此方法在后台线程运行，调用模块执行实际训练。"""
        print("后台线程：调用模块执行训练...")
        # 直接将配置的 K 值传给训练函数，调整逻辑在模块内完成
        mokuai.perform_training(self, self.k_neighbors) # self.k_neighbors 来自 config.ini

    def toggle_recognition(self):
        """点击“开始/停止识别”按钮后执行。"""
        print("主程序：收到开始/停止识别指令...")
        if not self.is_trained:
            messagebox.showwarning("提示", "模型尚未训练，请先点击 '样本训练'。")
            print("主程序：模型未训练，操作取消。")
            return
        # self.distance_threshold 会在 mokuai.run_recognition_loop 中使用
        mokuai.toggle_recognition_logic(self)

    # --- 视频帧更新与关闭处理 ---
    def update_frame(self):
        """定时器回调函数，持续处理视频帧。"""
        mokuai.run_recognition_loop(self) # 委托给模块处理

    def on_closing(self):
        """窗口关闭时执行的清理操作。"""
        print("主程序：收到关闭窗口指令...")
        mokuai.on_closing_logic(self) # 委托给模块处理

    # --- GUI 更新回调 (线程安全) ---
    def _update_gui_after_training(self, success, message, k_value=None):
        """【重要】在主线程中被安全调用，更新训练后的GUI状态。"""
        print(f"主程序：收到训练完成的回调信号，成功={success}")
        self.status_text.set(message)
        if success:
            self.is_trained = True
            if hasattr(self, 'recognize_button'): self.recognize_button.config(state=tk.NORMAL)
        else:
            self.is_trained = False
            if hasattr(self, 'recognize_button'): self.recognize_button.config(state=tk.DISABLED)
            messagebox.showerror("训练错误", message.replace("状态：", ""))
        if hasattr(self, 'train_button'): self.train_button.config(state=tk.NORMAL)

# --- 程序主入口 ---
if __name__ == "__main__":
    print("="*30)
    print("程序启动 (v1.4 - HOG+颜色)...")
    # 1. 创建 Tkinter 主窗口
    root = tk.Tk()
    # 2. 创建应用程序类的实例
    #    如果配置加载失败，app.__init__ 会处理窗口关闭
    app = FruitClassifierApp(root)
    # 3. 启动 Tkinter 的事件循环 (仅当窗口仍然存在时)
    if root.winfo_exists():
        print("启动界面主循环...")
        root.mainloop()
        # 4. (窗口关闭后) 程序结束
        print("程序正常退出。")
    else:
        print("由于配置错误，程序未能启动GUI。")
    print("="*30)