#!/usr/bin/env python3
import rospy
from visualization_msgs.msg import Marker, MarkerArray

pub = None

def callback(msg):
    global pub
    if len(msg.markers) > 0:
        pub.publish(msg.markers[0])

def main():
    global pub
    rospy.init_node('markerarray_to_marker')
    pub = rospy.Publisher('/localmap', Marker, queue_size=1)
    rospy.Subscriber('/occupied_cells_vis_array', MarkerArray, callback)
    rospy.loginfo("MarkerArray to Marker converter started! (/occupied_cells_vis_array -> /localmap)")
    rospy.spin()

if __name__ == '__main__':
    main()
