import cv2
import time
import os
from modules.detector import DroneDetector
from modules.inventory import SmartInventory
from modules.visualizer import DroneUI
import config


def main():
    # 1. Initialize modules
    print("--- SYSTEM INITIALIZATION ---")
    detector = DroneDetector()
    inventory = SmartInventory()
    ui = DroneUI()

    # Create screenshot directory if it doesn't exist
    if not os.path.exists("assets/screenshots"):
        os.makedirs("assets/screenshots")

    # 2. Open Video Source
    cap = cv2.VideoCapture(config.VIDEO_SOURCE)
    if not cap.isOpened():
        print(f"Error: Cannot open video {config.VIDEO_SOURCE}")
        return

    # Prepare video output writer
    w = int(cap.get(cv2.CAP_PROP_FRAME_WIDTH))
    h = int(cap.get(cv2.CAP_PROP_FRAME_HEIGHT))
    fps_video = int(cap.get(cv2.CAP_PROP_FPS))
    out = cv2.VideoWriter(
        config.OUTPUT_FILE, cv2.VideoWriter_fourcc(*"MJPG"), fps_video, (w, h)
    )

    print("--- START PROCESSING ---")
    print("Controls: 'q' to Quit | 'p' to Pause/Resume | 's' to Screenshot")

    prev_time = time.time()
    frame_number = 0
    paused = False
    current_frame = None  # To store the last frame for pausing

    while True:
        # If NOT paused, read new frame and process
        if not paused:
            success, frame = cap.read()
            if not success:
                break

            frame_number += 1
            current_frame = frame  # Update current frame

            # --- STEP 1: DETECTION ---
            detection_result = detector.detect(current_frame)

            # --- STEP 2: AGGREGATE RAW DATA ---
            current_counts = {}
            for box in detection_result.boxes:
                cls_id = int(box.cls[0])
                if cls_id in config.INVENTORY_CONFIG:
                    current_counts[cls_id] = current_counts.get(cls_id, 0) + 1

            # --- STEP 3: INVENTORY LOGIC ---
            inventory.update(current_counts)
            status_report, orders = inventory.check_status()

            # --- STEP 4: VISUALIZATION ---
            curr_time = time.time()
            fps = 1 / (curr_time - prev_time) if (curr_time - prev_time) > 0 else 0
            prev_time = curr_time

            ui.draw_bboxes(current_frame, detection_result.boxes)
            ui.draw_hud(
                current_frame, status_report, orders, fps, detector.device.upper()
            )

            # Save to video output (only when playing)
            out.write(current_frame)

        # If paused, we show the 'current_frame' (the last processed one)
        # We can add a "PAUSED" text overlay here if desired
        display_frame = (
            current_frame.copy()
            if current_frame is not None
            else np.zeros((h, w, 3), dtype=np.uint8)
        )

        if paused:
            # Draw a simple PAUSED overlay
            cv2.putText(
                display_frame,
                "PAUSED",
                (w // 2 - 100, h // 2),
                cv2.FONT_HERSHEY_SIMPLEX,
                2,
                (0, 0, 255),
                3,
            )

        if config.SHOW_WINDOW:
            cv2.namedWindow("Drone Inventory", cv2.WINDOW_NORMAL)
            cv2.imshow("Drone Inventory", display_frame)

        # --- KEYBOARD CONTROLS ---
        # If paused, wait longer (reduces CPU usage). If playing, wait 1ms.
        wait_time = 30 if paused else 1
        key = cv2.waitKey(wait_time) & 0xFF

        if key == ord("q"):  # Quit
            print("Quitting...")
            break

        elif key == ord("p"):  # Pause/Resume
            paused = not paused
            state = "PAUSED" if paused else "RESUMED"
            print(f"Video {state}")
            # Reset time to prevent FPS spike when resuming
            prev_time = time.time()

        elif key == ord("s"):  # Screenshot
            # Save the frame WITH the UI (Bounding boxes + HUD)
            filename = f"assets/screenshots/frame_{frame_number:05d}.jpg"
            cv2.imwrite(filename, display_frame)
            print(f"Screenshot saved: {filename}")

    cap.release()
    out.release()
    cv2.destroyAllWindows()
    print(f"Done! Video saved at: {config.OUTPUT_FILE}")


if __name__ == "__main__":
    main()
