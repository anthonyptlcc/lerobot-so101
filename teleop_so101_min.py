
import time
from lerobot.robots.so_follower import SO101Follower, SO101FollowerConfig

f = SO101Follower(SO101FollowerConfig(port="/dev/ttyACM0", use_degrees=True, max_relative_target=None))
f.connect(calibrate=False)

obs0 = f.get_observation()
p0 = obs0["shoulder_pan.pos"]
print("before =", p0)

# déplacement volontaire très visible
target = p0 + 40.0
action = {k: obs0[k] for k in obs0 if k.endswith(".pos")}
action["shoulder_pan.pos"] = target

sent = f.send_action(action)
print("sent shoulder_pan.pos =", sent["shoulder_pan.pos"])

time.sleep(1.5)

obs1 = f.get_observation()
p1 = obs1["shoulder_pan.pos"]
print("after  =", p1)

f.disconnect()
