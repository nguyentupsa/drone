#!/usr/bin/env python3
import rospy
import tf2_ros
from geometry_msgs.msg import PoseStamped, TransformStamped

class PoseToTF:
    def __init__(self):
        rospy.init_node('pose_to_tf_broadcaster')
        self.tf_broadcaster = tf2_ros.TransformBroadcaster()
        self.pose_sub = rospy.Subscriber(
            '/mavros/local_position/pose', 
            PoseStamped, 
            self.pose_callback,
            queue_size=10
        )
        rospy.loginfo("Pose to TF Broadcaster started! (map -> base_link)")
        
    def pose_callback(self, msg):
        t = TransformStamped()
        t.header.stamp = msg.header.stamp
        t.header.frame_id = 'map'
        t.child_frame_id = 'base_link'
        t.transform.translation.x = msg.pose.position.x
        t.transform.translation.y = msg.pose.position.y
        t.transform.translation.z = msg.pose.position.z
        t.transform.rotation = msg.pose.orientation
        self.tf_broadcaster.sendTransform(t)

if __name__ == '__main__':
    try:
        PoseToTF()
        rospy.spin()
    except rospy.ROSInterruptException:
        pass
