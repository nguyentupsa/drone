import cv2
import config

class DroneUI:
    def __init__(self):
        self.font = cv2.FONT_HERSHEY_SIMPLEX
        
    def draw_bboxes(self, frame, boxes):
        """Draw bounding boxes around objects"""
        for box in boxes:
            x1, y1, x2, y2 = map(int, box.xyxy[0])
            cls_id = int(box.cls[0])
            conf = float(box.conf[0])
            
            # Get color and name from Config
            if cls_id in config.INVENTORY_CONFIG:
                item_config = config.INVENTORY_CONFIG[cls_id]
                color = item_config['color']
                name = item_config['name']
                
                # 1. Draw Box
                cv2.rectangle(frame, (x1, y1), (x2, y2), color, 2)
                
                # 2. Draw Label with background (High Contrast Fix)
                label = f"{name} {conf:.2f}"
                (w, h), _ = cv2.getTextSize(label, self.font, 0.6, 2)
                
                # Handle label position to prevent it from going off-screen
                y_label = y1 - h - 10 if y1 - h - 10 > 0 else y1
                y_text = y1 - 5 if y1 - h - 10 > 0 else y1 + h + 5
                
                # Draw colored background
                if y1 - h - 10 > 0:
                    cv2.rectangle(frame, (x1, y_label), (x1 + w, y1), color, -1)
                else:
                    cv2.rectangle(frame, (x1, y1), (x1 + w, y1 + h + 10), color, -1)
                
                # Draw bold black text
                cv2.putText(frame, label, (x1, y_text), self.font, 0.6, (0, 0, 0), 2)

    def draw_hud(self, frame, status_report, orders, fps, device_name):
        """Draw Heads-Up Display (HUD)"""
        h, w, _ = frame.shape
        
        # --- LEFT PANEL: INVENTORY ---
        self._draw_panel(frame, 20, 20, 450, 220, "SMART INVENTORY")
        
        y_offset = 110
        for item in status_report:
            # Name + Quantity
            text_info = f"{item['name']}: {item['current']}/{item['required']}"
            cv2.putText(frame, text_info, (40, y_offset), self.font, 0.9, (220, 220, 220), 2)
            
            # Status (Right-aligned)
            status_text = item['status_label']
            (tw, _), _ = cv2.getTextSize(status_text, self.font, 0.9, 2)
            cv2.putText(frame, status_text, (450 - tw, y_offset), self.font, 0.9, item['color'], 2)
            
            y_offset += 40

        # --- RIGHT PANEL: ORDER (If any) ---
        if orders:
            panel_h = 80 + len(orders) * 40
            x_right = w - 480 - 20
            
            # Draw red warning background
            overlay = frame.copy()
            cv2.rectangle(overlay, (x_right, 20), (w-20, 20 + panel_h), (0, 0, 100), -1)
            cv2.addWeighted(overlay, 0.6, frame, 0.4, 0, frame)
            cv2.rectangle(frame, (x_right, 20), (w-20, 20 + panel_h), (0, 0, 255), 3)
            
            cv2.putText(frame, "!!! ORDER REQUEST !!!", (x_right + 40, 70), self.font, 1.0, (0, 255, 255), 3)
            
            y_ord = 120
            for order in orders:
                cv2.putText(frame, f">> {order}", (x_right + 20, y_ord), self.font, 0.8, (255, 255, 255), 2)
                y_ord += 40

        # --- FOOTER: FPS & DEVICE ---
        info = f"Device: {device_name} | FPS: {fps:.1f}"
        (tw, th), _ = cv2.getTextSize(info, self.font, 0.8, 2)
        cv2.rectangle(frame, (w - tw - 30, h - 50), (w, h), (0,0,0), -1)
        cv2.putText(frame, info, (w - tw - 15, h - 15), self.font, 0.8, (0, 255, 255), 2)

    def _draw_panel(self, frame, x, y, w, h, title):
        """Helper to draw panel background"""
        overlay = frame.copy()
        cv2.rectangle(overlay, (x, y), (x + w, y + h), (0, 0, 0), -1)
        cv2.addWeighted(overlay, config.BOX_OPACITY, frame, 1 - config.BOX_OPACITY, 0, frame)
        cv2.rectangle(frame, (x, y), (x + w, y + h), (255, 255, 255), 2)
        cv2.putText(frame, title, (x + 20, y + 40), self.font, 1.0, (255, 255, 255), 3)
        cv2.line(frame, (x + 20, y + 55), (x + w - 20, y + 55), (150, 150, 150), 2)