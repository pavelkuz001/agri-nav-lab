#!/usr/bin/env python
import os
import argparse
import rosbag


def main():
    parser = argparse.ArgumentParser()
    parser.add_argument("--inbag", required=True)
    parser.add_argument("--outbag", required=True)
    parser.add_argument("--imu-topic", default="/microstrain/imu/data")
    args = parser.parse_args()

    inbag = args.inbag
    outbag = args.outbag
    imu_topic = args.imu_topic

    outdir = os.path.dirname(outbag)
    if outdir and not os.path.exists(outdir):
        os.makedirs(outdir)

    imu_total = 0
    imu_retimed = 0

    with rosbag.Bag(inbag, "r") as ib, rosbag.Bag(outbag, "w") as ob:
        for topic, msg, t in ib.read_messages():
            if topic == imu_topic:
                imu_total += 1
                msg.header.stamp = t
                ob.write(topic, msg, t)
                imu_retimed += 1
            else:
                ob.write(topic, msg, t)

    print("imu_total: {}".format(imu_total))
    print("imu_retimed: {}".format(imu_retimed))
    print("output_bag: {}".format(outbag))


if __name__ == "__main__":
    main()