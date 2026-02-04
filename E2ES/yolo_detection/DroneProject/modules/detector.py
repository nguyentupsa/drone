import torch
from ultralytics import YOLO
import config

class DroneDetector:
    def __init__(self):
        # Automatically select device
        self.device = config.DEVICE if torch.cuda.is_available() else "cpu"
        print(f"--- DETECTOR INITIALIZED ON: {self.device.upper()} ---")
        
        self.model = YOLO(config.MODEL_PATH)
        # Get list of Class IDs to detect from config
        self.target_classes = list(config.INVENTORY_CONFIG.keys())

    def detect(self, frame):
        """
        Return raw detection results from YOLO
        """
        results = self.model.predict(
            frame, 
            conf=config.CONF_THRESHOLD, 
            classes=self.target_classes, 
            device=self.device, 
            verbose=False
        )
        return results[0]
    
    def get_class_name(self, class_id):
        # Get original name from YOLO model (if needed) or use name in config
        return self.model.names[class_id]