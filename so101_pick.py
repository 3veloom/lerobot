"""Αυτόνομη pick-and-place ενός κύβου με το SO-101 στο Gazebo."""
import rclpy
from rclpy.action import ActionClient
from rclpy.node import Node
from control_msgs.action import FollowJointTrajectory
from trajectory_msgs.msg import JointTrajectoryPoint
from builtin_interfaces.msg import Duration

#5 arm joints for the arm controller
ARM_JOINTS = ['shoulder_pan', 'shoulder_lift', 'elbow_flex', 'wrist_flex', 'wrist_roll']
#gripper controller 1 joint
OPEN, CLOSED = 0.8, -0.03   # γωνία δαγκάνας σε rad

# Πόζες: [shoulder_pan, shoulder_lift, elbow_flex, wrist_flex, wrist_roll] σε rad
#Περιστροφή της βάσης του βραχίονα, Ανύψωση και κατέβασμα του πρώτου τμήματος, Κάμψη του αγκώνα, Κλίση του καρπού, Περιστροφή του καρπού
HOME    = [0.0,  0.0,    0.0,   0.0,   0.0]
A_HIGH  = [0.8, -0.228,  0.203, 1.595, 0.0]
A_MID   = [0.8, -0.192,  0.488, 1.275, 0.0]
A_LOW   = [0.8, -0.094,  0.620, 1.045, 0.0]
# Το Β είναι το καθρέφτισμα του Α: αλλάζει μόνο το shoulder_pan ώστε να κινηθει η δαγκάνα προς την αντίθετη πλευρά
B_HIGH, B_MID, B_LOW = ([-0.8] + p[1:] for p in (A_HIGH, A_MID, A_LOW))

# (όνομα βήματος, θέση βραχίονα, δαγκάνα, διάρκεια κίνησης σε s)
SEQUENCE = [
    ('πάνω από το Α',   A_HIGH, OPEN,   3),
    ('κατέβα',          A_MID,  OPEN,   2),
    ('κάτω στο Α',      A_LOW,  OPEN,   2),
    ('πιάσε',           A_LOW,  CLOSED, 1),
    ('σήκωσε',          A_MID,  CLOSED, 2),
    ('ψηλά',            A_HIGH, CLOSED, 2),
    ('πήγαινε στο Β',   B_HIGH, CLOSED, 4),
    ('κατέβα',          B_MID,  CLOSED, 2),
    ('κάτω στο Β',      B_LOW,  CLOSED, 2),
    ('άφησε',           B_LOW,  OPEN,   1),
    ('σήκω',            B_MID,  OPEN,   2),
    ('ψηλά',            B_HIGH, OPEN,   2),
    ('home',            HOME,   OPEN,   3),
]


class SO101Auto(Node):
    def __init__(self):
        super().__init__('so101_auto') #δημιουργεί τον so101 node
        self.arm = ActionClient( #δημιουργεί έναν actionclient για τον arm
            self, FollowJointTrajectory, '/arm_controller/follow_joint_trajectory')
        self.gripper = ActionClient( #δημιουργεί έναν actionclient για το gripper
            self, FollowJointTrajectory, '/gripper_controller/follow_joint_trajectory')

    def move(self, client, joints, positions, seconds):
        goal = FollowJointTrajectory.Goal()
        goal.trajectory.joint_names = joints #ορισμός των joints
        point = JointTrajectoryPoint() #δημιουργία του σημείου τροχιάς
        point.positions = [float(p) for p in positions] #παίρνει τις θέσεις
        point.velocities = [0.0] * len(joints)  #ορισμός ταχυτήτων
        point.time_from_start = Duration(sec=seconds) #ορισμός χρόνου
        goal.trajectory.points = [point] #προσθήκη του σημείου στο GOAL

        send = client.send_goal_async(goal) #αποστέλλεται η εντολή ασύγχρονα και επιστρέφεται το Future με το αποτέλεσμα
        rclpy.spin_until_future_complete(self, send) #περιμένουμε να απαντήσει ο controller
        handle = send.result() #παίρνουμε το αποτέλεσμα της αποστολής
        if not handle.accepted: #ελέγχουμε αν ο controller δεχτηκε την εντολή ή την απέρριψε
            self.get_logger().error('Ο controller απέρριψε τον στόχο')
            return False

        result = handle.get_result_async() #περιμένουμε να ολοκληρωθεί η κίνηση 
        rclpy.spin_until_future_complete(self, result)
        res = result.result().result #παιρνουμε το τελικό αποτέλεσμα
        if res.error_code != FollowJointTrajectory.Result.SUCCESSFUL: #ελέγχουμε αν ήταν επιτυχής η διαδικασία ή απέτυχε
            self.get_logger().error(f'Αποτυχία {res.error_code}: {res.error_string}')
            return False
        return True

    def run(self):
        self.get_logger().info('Περιμένω τους controllers...')
        self.arm.wait_for_server() #περιμένουμε μέχρι να είναι έτοιμος ο action server του βραχίονα
        self.gripper.wait_for_server() #περιμένουμε μέχρι να είναι έτοιμος ο action server της βαγκάνας
        # Μία φορά: μετά τη μεταφορά ο κύβος βρίσκεται στο Β, όχι στο Α
        for name, pose, grip, seconds in SEQUENCE:
            self.get_logger().info(f'Βήμα: {name}')
            if not self.move(self.arm, ARM_JOINTS, pose, seconds):
                return
            if not self.move(self.gripper, ['gripper'], [grip], 1):
                return
        self.get_logger().info('Τέλος')


def main():
    rclpy.init()
    node = SO101Auto()
    try:
        node.run()
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == '__main__':
    main()
