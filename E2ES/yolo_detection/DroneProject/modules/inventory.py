from collections import deque, Counter
import time
import config

class SmartInventory:
    def __init__(self):
        # Initialize history deque for each item based on config
        self.history = {
            cid: deque(maxlen=config.HISTORY_LENGTH) 
            for cid in config.INVENTORY_CONFIG
        }
        self.missing_start_time = {}

    def update(self, current_frame_counts):
        """Update history with counts from the current frame"""
        for cid in self.history:
            count = current_frame_counts.get(cid, 0)
            self.history[cid].append(count)

    def get_stable_count(self, cid):
        """Get the max stable count"""
        if not self.history[cid]:
            return 0
        return max(self.history[cid])

    def check_status(self):
        """
        Return the status list of the entire inventory
        Returns: List of dict [{name, current, required, status_label, color}]
        """
        status_report = []
        orders = []

        for cid, info in config.INVENTORY_CONFIG.items():
            required = info['required']
            name = info['name']
            
            stable_qty = self.get_stable_count(cid)
            
            item_status = {
                "name": name,
                "current": stable_qty,
                "required": required,
                "status_label": "FULL",
                "color": (0, 255, 0) # Green (Default)
            }

            if stable_qty < required:
                # Delay Logic
                if cid not in self.missing_start_time:
                    self.missing_start_time[cid] = time.time()
                
                duration = time.time() - self.missing_start_time[cid]
                missing_amt = required - stable_qty

                if duration > config.ORDER_DELAY_SECONDS:
                    item_status["status_label"] = f"LOW -{missing_amt}"
                    item_status["color"] = (0, 0, 255) # Red
                    orders.append(f"REFILL {missing_amt} x {name}")
                else:
                    item_status["status_label"] = "CHECKING..."
                    item_status["color"] = (0, 255, 255) # Yellow
            else:
                # Reset timer if inventory is sufficient
                if cid in self.missing_start_time:
                    del self.missing_start_time[cid]

            status_report.append(item_status)

        return status_report, orders