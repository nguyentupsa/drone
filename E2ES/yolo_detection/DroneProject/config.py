import os

# --- DETECT ENVIRONMENT ---
# Kiểm tra xem code có đang chạy trong Docker không (dựa trên đường dẫn mount)
IS_DOCKER = os.path.exists("/root/DroneProject")

# --- PATH CONFIGURATION ---
# Nếu chạy trong Docker, dùng đường dẫn tuyệt đối mà ta đã mount volume
# Nếu chạy local, dùng đường dẫn tương đối như cũ
BASE_PATH = "/root/DroneProject" if IS_DOCKER else "."

# --- VIDEO CONFIGURATION ---
# Trong Sim, biến này không dùng (vì lấy từ ROS topic), nhưng để đường dẫn ảo cho đỡ lỗi
VIDEO_SOURCE = "0"
OUTPUT_FILE = os.path.join(BASE_PATH, "assets/output/drone_sim_output.avi")
SHOW_WINDOW = True

# --- MODEL CONFIGURATION ---
# Lưu ý: Trong giả lập nên dùng model 'n' (nano) để giảm lag vì phải chạy cả Gazebo + ROS
MODEL_NAME = "yolo11n.pt"
MODEL_PATH = os.path.join(BASE_PATH, "assets", MODEL_NAME)

CONF_THRESHOLD = 0.5
DEVICE = "0"  # '0' cho GPU. Docker của bạn đã có --gpus all nên cái này OK.

# --- INVENTORY CONFIGURATION (SIMULATION MATCHING) ---
# Quan trọng: Cập nhật danh sách này khớp với những gì có trong giả lập Gazebo
# Trong script run_indoor_yolo.sh của bạn có: Bottle (39), Cup (41), nhưng KO CÓ Apple.
# Thay Apple bằng Book (73) hoặc Laptop (63) để test được logic refill.
INVENTORY_CONFIG = {
    39: {"name": "BOTTLE", "required": 1, "color": (255, 0, 0)},  # Có trong Sim
    41: {"name": "CUP", "required": 2, "color": (0, 255, 0)},  # Có trong Sim
    # 47: {"name": "APPLE", ...} -> Sim mặc định không có Táo, đổi sang Sách nhé
    73: {
        "name": "BOOK",
        "required": 3,
        "color": (0, 0, 255),
    },  # Có trong Sim (class 73)
}

# --- LOGIC CONFIGURATION ---
HISTORY_LENGTH = 30
ORDER_DELAY_SECONDS = 5.0

# --- UI CONFIGURATION ---
FONT_SCALE = 1.5
FONT_THICKNESS = 3
BOX_OPACITY = 0.6
