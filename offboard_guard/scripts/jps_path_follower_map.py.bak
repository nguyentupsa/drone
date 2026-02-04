#!/usr/bin/env python3
import math
import rospy
from nav_msgs.msg import Path
from geometry_msgs.msg import PoseStamped
from mavros_msgs.msg import PositionTarget, State
from mavros_msgs.srv import CommandBool, SetMode

class JPSPathFollowerMap:
    def __init__(self):
        self.state = State()
        rospy.Subscriber("/mavros/state", State, self.state_cb)

        self.pose = None
        rospy.Subscriber("/mavros/local_position/pose", PoseStamped, self.pose_cb)

        self.path = None
        self.idx = 0

        self.z_hold = rospy.get_param("~z_hold", 1.5)
        self.wp_reach = rospy.get_param("~wp_reach_xy", 0.3)
        self.rate_hz = rospy.get_param("~rate", 50)

        self.sp_pub = rospy.Publisher(
            "/mavros/setpoint_raw/local",
            PositionTarget,
            queue_size=20
        )

        rospy.Subscriber("/jps_path", Path, self.path_cb)

        self.arm_srv = rospy.ServiceProxy("/mavros/cmd/arming", CommandBool)
        self.mode_srv = rospy.ServiceProxy("/mavros/set_mode", SetMode)

    def state_cb(self, msg): self.state = msg
    def pose_cb(self, msg):  self.pose = msg

    def path_cb(self, msg):
        self.path = msg
        self.idx = 0
        rospy.loginfo(f"[FOLLOWER] New path: {len(msg.poses)} points")

    def make_sp(self, x, y, z):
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

    def warmup(self):
        r = rospy.Rate(self.rate_hz)
        for _ in range(self.rate_hz * 2):
            if self.pose:
                p = self.pose.pose.position
                self.sp_pub.publish(self.make_sp(p.x, p.y, self.z_hold))
            r.sleep()

    def run(self):
        rate = rospy.Rate(self.rate_hz)

        rospy.loginfo("[FOLLOWER] Waiting for MAVROS...")
        while not rospy.is_shutdown() and (not self.state.connected or self.pose is None):
            rate.sleep()

        self.warmup()

        if self.state.mode != "OFFBOARD":
            self.mode_srv(0, "OFFBOARD")
        if not self.state.armed:
            self.arm_srv(True)

        rospy.loginfo("[FOLLOWER] READY — click 2D Nav Goal")

        while not rospy.is_shutdown():
            cur = self.pose.pose.position

            if not self.path or len(self.path.poses) == 0:
                self.sp_pub.publish(self.make_sp(cur.x, cur.y, self.z_hold))
                rate.sleep()
                continue

            if self.idx >= len(self.path.poses):
                last = self.path.poses[-1].pose.position
                self.sp_pub.publish(self.make_sp(last.x, last.y, self.z_hold))
                rate.sleep()
                continue

            wp = self.path.poses[self.idx].pose.position
            if math.hypot(cur.x - wp.x, cur.y - wp.y) < self.wp_reach:
                self.idx += 1
                continue

            self.sp_pub.publish(self.make_sp(wp.x, wp.y, self.z_hold))
            rate.sleep()

if __name__ == "__main__":
    rospy.init_node("jps_path_follower_map")
    JPSPathFollowerMap().run()
