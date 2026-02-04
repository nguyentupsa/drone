#!/usr/bin/env python3
import math
import rospy
from geometry_msgs.msg import PoseStamped
from nav_msgs.msg import OccupancyGrid
from mavros_msgs.msg import PositionTarget

class CollisionGuardGrid:
    def __init__(self):
        self.grid = None
        self.pose = None
        self.last_safe_sp = None

        self.grid_topic = rospy.get_param("~grid_topic", "/occupancygrid")
        self.pose_topic = rospy.get_param("~pose_topic", "/mavros/local_position/pose")
        self.in_sp_topic = rospy.get_param("~in_sp_topic", "/setpoint_raw/local_desired")
        self.out_sp_topic = rospy.get_param("~out_sp_topic", "/mavros/setpoint_raw/local")

        self.occ_th = rospy.get_param("~occ_th", 50)          # cell >= 50 considered occupied
        self.radius_m = rospy.get_param("~radius_m", 0.45)     # safety radius around path
        self.lookahead_m = rospy.get_param("~lookahead_m", 0.9) # check ahead distance
        self.step_m = rospy.get_param("~step_m", 0.10)         # sampling step along direction
        self.rate_hz = rospy.get_param("~rate", 50)

        rospy.Subscriber(self.grid_topic, OccupancyGrid, self.grid_cb, queue_size=1)
        rospy.Subscriber(self.pose_topic, PoseStamped, self.pose_cb, queue_size=1)
        rospy.Subscriber(self.in_sp_topic, PositionTarget, self.sp_cb, queue_size=10)

        self.pub = rospy.Publisher(self.out_sp_topic, PositionTarget, queue_size=20)

    def grid_cb(self, msg): self.grid = msg
    def pose_cb(self, msg): self.pose = msg
    def sp_cb(self, msg):   self.last_safe_sp = msg  # keep latest desired sp

    def world_to_cell(self, x, y):
        g = self.grid
        res = g.info.resolution
        ox = g.info.origin.position.x
        oy = g.info.origin.position.y
        cx = int((x - ox) / res)
        cy = int((y - oy) / res)
        return cx, cy

    def is_occ_cell(self, cx, cy):
        g = self.grid
        if cx < 0 or cy < 0 or cx >= g.info.width or cy >= g.info.height:
            return True  # outside map treated as occupied
        v = g.data[cy * g.info.width + cx]
        if v < 0:        # unknown
            return True
        return v >= self.occ_th

    def is_safe_segment(self, x0, y0, x1, y1):
        # sample points from (x0,y0) toward (x1,y1), and check a radius around each sample
        g = self.grid
        res = g.info.resolution
        rad_cells = int(max(1, round(self.radius_m / res)))

        dx = x1 - x0
        dy = y1 - y0
        dist = math.hypot(dx, dy)
        if dist < 1e-6:
            return True

        ux = dx / dist
        uy = dy / dist
        max_d = min(self.lookahead_m, dist)

        d = 0.0
        while d <= max_d:
            sx = x0 + ux * d
            sy = y0 + uy * d
            cx, cy = self.world_to_cell(sx, sy)

            # check radius neighborhood
            for ix in range(-rad_cells, rad_cells + 1):
                for iy in range(-rad_cells, rad_cells + 1):
                    if ix*ix + iy*iy > rad_cells*rad_cells:
                        continue
                    if self.is_occ_cell(cx + ix, cy + iy):
                        return False
            d += self.step_m

        return True

    def make_hover_sp(self, x, y, z):
        sp = PositionTarget()
        sp.coordinate_frame = PositionTarget.FRAME_LOCAL_NED
        sp.type_mask = (
            PositionTarget.IGNORE_VX | PositionTarget.IGNORE_VY | PositionTarget.IGNORE_VZ |
            PositionTarget.IGNORE_AFX | PositionTarget.IGNORE_AFY | PositionTarget.IGNORE_AFZ |
            PositionTarget.IGNORE_YAW | PositionTarget.IGNORE_YAW_RATE
        )
        sp.position.x = x
        sp.position.y = y
        sp.position.z = z
        return sp

    def run(self):
        r = rospy.Rate(self.rate_hz)
        while not rospy.is_shutdown():
            if self.grid is None or self.pose is None or self.last_safe_sp is None:
                r.sleep()
                continue

            cur = self.pose.pose.position
            des = self.last_safe_sp.position

            safe = self.is_safe_segment(cur.x, cur.y, des.x, des.y)
            if safe:
                self.pub.publish(self.last_safe_sp)
            else:
                # HARD STOP: hover at current XY, keep desired Z (or current Z if you prefer)
                z = des.z if not math.isnan(des.z) else cur.z
                self.pub.publish(self.make_hover_sp(cur.x, cur.y, z))

            r.sleep()

if __name__ == "__main__":
    rospy.init_node("collision_guard_grid")
    CollisionGuardGrid().run()
