#!/usr/bin/env python3
"""YOLO Detection cho E2ES - ROS1 version (GUI in main thread to avoid freezing)"""
import rospy
from sensor_msgs.msg import Image
from cv_bridge import CvBridge
import cv2, sys, os, time, datetime, json
from threading import Lock

SCRIPT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.append(os.path.join(SCRIPT_DIR, 'DroneProject'))

from modules.detector import DroneDetector
from modules.inventory import SmartInventory
from modules.visualizer import DroneUI
import config


class OrderManager:
    def __init__(self):
        self.output_dir = os.path.join(SCRIPT_DIR, "DroneProject/assets/output")
        self.orders_dir = os.path.join(self.output_dir, "orders")
        os.makedirs(self.orders_dir, exist_ok=True)
        self.pending_orders = {}
        self.created_orders = []

    def check_and_create_order(self, status_report, orders_needed):
        if not orders_needed:
            self.pending_orders.clear()
            return None

        current_time = time.time()
        for order_text in orders_needed:
            parts = order_text.replace("REFILL ", "").split(" x ")
            if len(parts) == 2:
                qty, item = int(parts[0]), parts[1]
                if item not in self.pending_orders:
                    self.pending_orders[item] = {"quantity": qty, "first_seen": current_time}
                else:
                    self.pending_orders[item]["quantity"] = qty

        items_to_order = [
            {"item": item, "quantity": data["quantity"]}
            for item, data in self.pending_orders.items()
            if current_time - data["first_seen"] >= 5.0
        ]
        if items_to_order:
            return self._create_order_file(items_to_order, status_report)
        return None

    def _create_order_file(self, items, status_report):
        timestamp = datetime.datetime.now()
        order_id = f"ORD-{timestamp.strftime('%Y%m%d%H%M%S')}"

        for created in self.created_orders:
            if (timestamp - created["timestamp"]).seconds < 30:
                return None

        order_data = {
            "order_id": order_id,
            "timestamp": timestamp.isoformat(),
            "status": "SUBMITTED",
            "items": items
        }

        filepath = os.path.join(self.orders_dir, f"{order_id}.json")
        with open(filepath, 'w') as f:
            json.dump(order_data, f, indent=2)

        self.created_orders.append({"order_id": order_id, "timestamp": timestamp})
        rospy.loginfo(f"ORDER CREATED: {order_id}")

        for item in [i["item"] for i in items]:
            self.pending_orders.pop(item, None)

        return filepath

    def save_final_report(self, status_report):
        timestamp = datetime.datetime.now()
        report = {
            "report_type": "FINAL_INVENTORY",
            "timestamp": timestamp.isoformat(),
            "inventory": [
                {
                    "item": s["name"],
                    "current": s["current"],
                    "required": s["required"],
                    "status": s["status_label"],
                }
                for s in status_report
            ]
        }

        filepath = os.path.join(
            self.output_dir, f"report_{timestamp.strftime('%Y%m%d_%H%M%S')}.json"
        )
        with open(filepath, 'w') as f:
            json.dump(report, f, indent=2)
        rospy.loginfo(f"Report saved: {filepath}")


class YOLONode:
    def __init__(self):
        # keep node name stable for easier debug
        rospy.init_node('yolo_detection', anonymous=False)

        self.camera_topic = rospy.get_param('~camera_topic', '/camera/color/image_raw')
        self.br = CvBridge()

        rospy.loginfo("Loading YOLO...")
        self.detector = DroneDetector()
        self.inventory = SmartInventory()
        self.ui = DroneUI()
        self.order_manager = OrderManager()

        self.prev_time = time.time()
        self.last_status = []

        # GUI frame buffer (written by callback, read by main thread)
        self.lock = Lock()
        self.last_vis_frame = None
        self.last_frame_ts = 0.0

        cv2.namedWindow('YOLO E2ES', cv2.WINDOW_NORMAL)
        cv2.resizeWindow('YOLO E2ES', 1024, 768)
        # optional: helps some environments
        try:
            cv2.startWindowThread()
        except Exception:
            pass

        rospy.loginfo(f"Subscribing to: {self.camera_topic}")
        self.sub = rospy.Subscriber(
            self.camera_topic, Image, self.callback,
            queue_size=1, buff_size=2**24
        )

        rospy.on_shutdown(self.shutdown)
        rospy.loginfo("YOLO Node Ready!")

    def callback(self, msg):
        rospy.loginfo_throttle(1.0, "callback alive")
        try:
            frame = self.br.imgmsg_to_cv2(msg, "bgr8")

            # YOLO inference timing
            t0 = time.time()
            result = self.detector.detect(frame)
            dt = time.time() - t0
            rospy.loginfo_throttle(1.0, f"detect dt={dt:.3f}s")

            current_counts = {}
            for box in result.boxes:
                cls_id = int(box.cls[0])
                if cls_id in config.INVENTORY_CONFIG:
                    current_counts[cls_id] = current_counts.get(cls_id, 0) + 1

            self.inventory.update(current_counts)
            status, orders = self.inventory.check_status()
            self.last_status = status

            if orders:
                self.order_manager.check_and_create_order(status, orders)

            now = time.time()
            fps = 1.0 / max(now - self.prev_time, 1e-6)
            self.prev_time = now

            vis = frame.copy()
            self.ui.draw_bboxes(vis, result.boxes)
            self.ui.draw_hud(vis, status, orders, fps, self.detector.device.upper())

            with self.lock:
                self.last_vis_frame = vis
                self.last_frame_ts = now

        except Exception as e:
            rospy.logerr(f"Error: {e}")

    def spin_gui(self):
        rate = rospy.Rate(30)
        while not rospy.is_shutdown():
            vis = None
            ts = 0.0
            with self.lock:
                if self.last_vis_frame is not None:
                    vis = self.last_vis_frame
                    ts = self.last_frame_ts

            if vis is not None:
                cv2.imshow('YOLO E2ES', vis)
            # keep UI responsive even if no frames yet
            key = cv2.waitKey(1) & 0xFF
            if key == ord('q'):
                rospy.signal_shutdown("User quit")

            if ts and (time.time() - ts > 2.0):
                rospy.logwarn_throttle(2.0, "No new frames for >2s (camera stream stalled?)")

            rate.sleep()

    def shutdown(self):
        if self.last_status:
            self.order_manager.save_final_report(self.last_status)
        cv2.destroyAllWindows()


if __name__ == '__main__':
    node = YOLONode()
    node.spin_gui()
