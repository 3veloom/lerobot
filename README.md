# SO-101 Pick and Place στο Gazebo

Ο βραχίονας SO-101 πιάνει έναν κύβο από το σημείο Α και τον αφήνει στο σημείο Β, αυτόματα, σε προσομοίωση.

## Απαιτήσεις

- ROS 2 Humble (δοκιμάστηκε σε Docker container πάνω σε Windows)
- Gazebo Fortress (`ign gazebo` 6)
- `colcon` και `rosdep`

Το LeRobot **δεν** χρειάζεται.

## Περιεχόμενα

| Αρχείο | Τι κάνει |
|---|---|
| `so101_pick.py` | Το πρόγραμμα της κίνησης |
| `cube.sdf`, `target.sdf` | Ο κύβος και το σημάδι προορισμού |
| `spawn_objects.sh` | Βάζει τα αντικείμενα στο Gazebo |
| `src/` | Μοντέλο του βραχίονα και ρυθμίσεις Gazebo |
| `fix_collisions.py` | Τεκμηρίωση της αλλαγής στις συγκρούσεις (**μην το τρέξεις**, έχει ήδη εφαρμοστεί) |

## Ξεκινώντας από την αρχή

1. Εγκατάστησε το ROS 2 Humble σε Ubuntu 22.04 (ή σε Docker), από τις [επίσημες οδηγίες](https://docs.ros.org/en/humble/Installation.html).
2. Εγκατάστησε τα απαραίτητα πακέτα:

```bash
sudo apt update
sudo apt install git python3-colcon-common-extensions python3-rosdep \
  ros-humble-ros-gz ros-humble-gz-ros2-control ros-humble-ros2-control \
  ros-humble-ros2-controllers ros-humble-xacro
```

3. Ακολούθησε την «Εγκατάσταση» και μετά την «Εκτέλεση» παρακάτω.

## Εκκίνηση με Docker Compose

Αυτή η ενότητα αφορά το περιβάλλον `ros2_docker`. Το `docker-compose.yml` δεν περιλαμβάνεται στο repository.

Σε terminal των Windows:

```bash
cd ~/ros2_docker
docker compose up -d
docker compose exec -u rosuser ros2 bash
```

Για δεύτερο terminal, άνοιξε νέο παράθυρο και τρέξε ξανά τις `cd` και `docker compose exec`.

**Προσοχή:** αν το container ξαναδημιουργηθεί (π.χ. μετά από `docker compose down`), χάνονται τα πακέτα που εγκατέστησες με το χέρι. Έλεγξέ τα μέσα στο container:

```bash
dpkg -l | grep -E "joint-state-broadcaster|joint-trajectory-controller"
```

Αν δεν εμφανιστούν και τα δύο, βγες με `exit` και από terminal των Windows εγκατέστησέ τα ως root (δεν χρειάζεται password):

```bash
cd ~/ros2_docker
docker compose exec -u root ros2 bash
apt update
apt install -y ros-humble-ros2-control ros-humble-ros2-controllers
exit
```

Μετά ξαναμπές ως `rosuser` και κάνε launch από την αρχή.

## Εγκατάσταση (μία φορά)

Σε Docker χωρίς password για `sudo`, τρέξε τις εντολές `apt` και `rosdep` ως root (`docker compose exec -u root ros2 bash`) χωρίς `sudo`. Το `colcon build` τρέχει ως `rosuser`.

```bash
git clone https://github.com/USERNAME/so101-pick-and-place.git
cd so101-pick-and-place
source /opt/ros/humble/setup.bash
sudo apt update
sudo rosdep init      # αν πει ότι υπάρχει ήδη, συνέχισε
rosdep update --include-eol-distros
rosdep install --from-paths src --ignore-src -r -y
colcon build --symlink-install
```

## Εκτέλεση

**Terminal 1: Gazebo** (μένει ανοιχτό)

```bash
cd so101-pick-and-place
source /opt/ros/humble/setup.bash
source install/setup.bash
ros2 launch so101_bringup gz.launch.py
```

**Terminal 2: controllers, αντικείμενα, κίνηση**

```bash
cd so101-pick-and-place
source /opt/ros/humble/setup.bash
source install/setup.bash
ros2 service call /controller_manager/list_controllers controller_manager_msgs/srv/ListControllers
```

Και οι τρεις controllers (`joint_state_broadcaster`, `arm_controller`, `gripper_controller`) πρέπει να είναι `active`. Μετά:

```bash
bash spawn_objects.sh
python3 so101_pick.py
```

Στο τέλος το πρόγραμμα γράφει `Τέλος`. Πριν το ξανατρέξεις, διάγραψε τον κύβο στο Gazebo και ξανατρέξε το `spawn_objects.sh` (το μήνυμα για το `target` που υπάρχει ήδη αγνόησέ το).

## Πώς λειτουργεί

`so101_pick.py` → action `FollowJointTrajectory` → controller → αρθρώσεις στο Gazebo

- `ARM_JOINTS`: τα ονόματα των 5 αρθρώσεων.
- `HOME`, `A_HIGH`, `A_MID`, `A_LOW`, `B_*`: πόζες σε rad, με τη σειρά του `ARM_JOINTS`.
- `OPEN`, `CLOSED`: γωνίες της δαγκάνας.
- `SEQUENCE`: τα βήματα (όνομα, πόζα, δαγκάνα, διάρκεια σε δευτερόλεπτα).
- `move()`: στέλνει έναν στόχο και περιμένει να ολοκληρωθεί.

Για νέα κίνηση αλλάζεις τις πόζες ή το `SEQUENCE`. Αν αλλάξεις τις θέσεις Α ή Β, άλλαξε αντίστοιχα και το `spawn_objects.sh`.

## Συχνά προβλήματα

**«Ο controller απέρριψε τον στόχο»** ή **controller `inactive`**

```bash
ros2 service call /controller_manager/switch_controller controller_manager_msgs/srv/SwitchController "{activate_controllers: ['joint_state_broadcaster', 'arm_controller', 'gripper_controller'], strictness: 1}"
```

**Άδεια λίστα `controller=[]`** ή το πρόγραμμα μένει στο «Περιμένω τους controllers»: φόρτωσέ τους έναν-έναν.

```bash
ros2 run controller_manager spawner joint_state_broadcaster
ros2 run controller_manager spawner arm_controller
ros2 run controller_manager spawner gripper_controller
```

**`Failed loading controller`**: έλεγξε ότι είναι εγκατεστημένα τα πακέτα των controllers (δες «Εκκίνηση με Docker Compose») και κάνε ξανά launch.

**`waiting for service to become available`**: το Gazebo δεν τρέχει.

**Έμεινε ανοιχτή παλιά προσομοίωση**: `pkill -f "ign gazebo"` ή restart του container.

**Πολύ αργή προσομοίωση**: δες το ποσοστό κάτω δεξιά στο Gazebo και κλείσε βαριά προγράμματα.

## Περιορισμοί

- Οι συγκρούσεις του μοντέλου είναι απλοποιημένες για ταχύτητα, οπότε μέρη του βραχίονα μπορεί να περνούν μέσα από αντικείμενα.
- Οι θέσεις είναι σταθερές: δεν υπάρχει κάμερα που να εντοπίζει τον κύβο.
- Δοκιμάστηκε μόνο σε προσομοίωση, όχι σε πραγματικό βραχίονα.

## Πώς δημιουργήθηκε


Το μοντέλο του SO-101 προέρχεται από το [hub2vu/SO-101-arm](https://github.com/hub2vu/SO-101-arm):

```bash
git clone https://github.com/hub2vu/SO-101-arm.git
```

Το αρχικό repository είναι γραμμένο για ROS 2 Jazzy, ενώ εδώ χρησιμοποιείται Humble. Μετά το `fix_collisions.py` απλοποίησε τις συγκρούσεις του μοντέλου, ώστε να μην είναι αργή η προσομοίωση.



## Πηγές και άδεια

Το μοντέλο και οι ρυθμίσεις στο `src/` προέρχονται από το [hub2vu/SO-101-arm](https://github.com/hub2vu/SO-101-arm) (Apache-2.0), με τροποποιημένες τις συγκρούσεις του μοντέλου. Δες τα `LICENSE` και `NOTICE`.